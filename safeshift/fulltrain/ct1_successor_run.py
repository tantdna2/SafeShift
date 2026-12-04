"""80/240 ADF durable journal. Native entry remains closed; rehearsal is synthetic.

No historical48 admission/execution helpers or grants are used. The journal is
job-owned, single-writer, and must be quiescent before reconstruction/export.
"""

from dataclasses import asdict
from pathlib import Path
import re
import stat
import tempfile
import time
from uuid import uuid4
from zipfile import ZipFile

from safeshift.data.saved_reports import checked, json_bytes, sha256
from safeshift.evaluation.ct1_successor import _plan_slots, _replay_slot, lock_panel
from safeshift.evaluation.ct1_successor_contract import checked_contract
from safeshift.evaluation.ct1_e2 import _jobs
from safeshift.fulltrain.ct1_run import publish_slot, publish_optional_memory, read_controller_record, read_sealed, stability, IMAGE_BYTES, CONTROLLER_RECORD_BYTES
from safeshift.ct1_pilot import read_regular
from safeshift.fulltrain.qwen_semantics import strict_json, fields
from safeshift.pilot.artifacts import safe, write_bytes, export as archive_export, verify_archive

RECORDS = {"intent.json", "tokens.json", "raw.json", "result.json", "failure.json", "memory.json"}
PENDING = re.compile(r'\.(intent|tokens|raw|result|failure|memory)\.json\.[a-f0-9]{32}\.pending')
HEX = re.compile(r'[a-f0-9]{64}')
SLOT_DATA_RECORD_BYTES = 512 * 2**10
COMPRESSED_ARCHIVE_BYTES = 32 * 2**20
# Six-digit IDs at 4800+768, seconds=1.0:135630 bytes/slot (~31.1 MiB/240).
# 96 MiB leaves >64 MiB for raw output, metadata and four job snapshots/history.
# This is a separate admission cap, not permission to fill every record bound.
EXPANDED_ARCHIVE_BYTES = 96 * 2**20


def read_slot_record(sample, name):
    """Slot data may exceed small controller receipts, including forensic partials.

    Keep publication bytes unchanged. Only tokens/raw and their exact pending
    names use the larger bound; all other records retain the controller bound.
    """
    partial = PENDING.fullmatch(name)
    if name not in ('tokens.json', 'raw.json') and not (partial and partial[1] in ('tokens', 'raw')):
        return read_controller_record(sample, name)
    path = safe(sample, name)
    for component in (*reversed(path.parents), path):
        info = component.lstat()
        if stat.S_ISLNK(info.st_mode) or getattr(info, 'st_file_attributes', 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT:
            raise ValueError('SUCCESSOR_SLOT_RECORD_ALIAS')
    return read_regular(path, SLOT_DATA_RECORD_BYTES)


def _read_journal_record(root, name):
    if re.fullmatch(r'calls/[0-9]{3}/[^/]+', name):
        parent, leaf = name.rsplit('/', 1)
        return read_slot_record(safe(root, parent), leaf)
    return read_controller_record(root, name)


class OptionalTelemetryError(RuntimeError):
    """Completed generation survives optional telemetry failure."""


def require_native_release():
    # No boolean, environment variable, legacy grant or caller-supplied approval opens it.
    raise PermissionError("SUCCESSOR_NOT_GRANTED_NATIVE_NOT_RUN")


def _plan_contract(plan_raw):
    plan = strict_json(plan_raw.decode("utf-8") if type(plan_raw) is bytes else plan_raw)
    version = plan.get('successor_contract_version', 1)
    if version not in (1, 2, 3, 4, 5) or type(version) is not int:
        raise ValueError('SUCCESSOR_CONTRACT_VERSION')
    return checked_contract(version=version)


def admit(plan_raw, *, plan_sha256, source_commit):
    plan = strict_json(checked(plan_raw, plan_sha256).decode("utf-8"))
    if plan["source_commit"] != source_commit:raise ValueError("SUCCESSOR_SOURCE_LOCK")
    version = plan.pop('successor_contract_version', 1)
    if version not in (1, 2, 3, 4, 5) or type(version) is not int:
        raise ValueError('SUCCESSOR_CONTRACT_VERSION')
    contract=checked_contract(version=version)
    if version in (2, 3, 4, 5) and plan['runtime_sha256']!=sha256(json_bytes(contract.runtime())):
        raise ValueError('SUCCESSOR_FORMAT_RUNTIME_HASH')
    return _plan_slots(plan, plan_sha256, contract)


def schedule(plan_raw, *, plan_sha256, source_commit):
    return admit(plan_raw, plan_sha256=plan_sha256, source_commit=source_commit)


def initialize(root, plan_raw, *, plan_sha256, source_commit):
    slots = admit(plan_raw, plan_sha256=plan_sha256, source_commit=source_commit)
    contract = _plan_contract(plan_raw)
    root = Path(root);safe(root.parent, root.name);root.mkdir(parents=False, exist_ok=False)
    write_bytes(root / "plan.json", plan_raw)
    publish_slot(root / "binding.json", {"schema": "ct1-successor-80-adf-v1", "source_commit": source_commit,
                 "plan_sha256": plan_sha256, "implementation_sha256": contract.implementation_sha256,
                 "route": "SYNTHETIC_CPU_REHEARSAL", "native": "NOT_GRANTED"})
    for slot in slots:(root / "calls" / f"{slot.ordinal:03}").mkdir(parents=True)


def _binding(root):
    value = strict_json(read_controller_record(root, "binding.json"))
    _validate_binding(value)
    plan = read_sealed(safe(root, "plan.json"), value["plan_sha256"], 65536)
    contract = _plan_contract(plan)
    if value["implementation_sha256"] != contract.implementation_sha256:
        raise ValueError("SUCCESSOR_JOURNAL_BINDING")
    return value, plan, admit(plan, plan_sha256=value["plan_sha256"], source_commit=value["source_commit"])


def _validate_binding(value):
    fields(value, {"schema", "source_commit", "plan_sha256", "implementation_sha256", "route", "native"})
    allowed = {checked_contract(version=v).implementation_sha256 for v in (1, 2, 3, 4, 5)}
    if (value["schema"] != "ct1-successor-80-adf-v1" or value["implementation_sha256"] not in allowed
            or value["route"] != "SYNTHETIC_CPU_REHEARSAL" or value["native"] != "NOT_GRANTED"):
        raise ValueError("SUCCESSOR_JOURNAL_BINDING")
    if (type(value['plan_sha256']) is not str or not HEX.fullmatch(value['plan_sha256'])
            or type(value['source_commit']) is not str or not re.fullmatch('[a-f0-9]{40}',value['source_commit'])):
        raise ValueError('SUCCESSOR_BINDING_LOCKS')


def identity(root):
    return dict(_binding(Path(root))[0])


def _job_rows(root):
    directory=safe(root,'jobs')
    if not directory.exists():return []
    names=sorted(p.name for p in directory.iterdir())
    if names != [f'{i:03}.json' for i in range(1,len(names)+1)] or len(names)>4:
        raise ValueError('SUCCESSOR_JOBS_PARTIAL_OR_NONPREFIX')
    rows=[];previous=None
    for name in names:
        raw=read_controller_record(directory,name);record=strict_json(raw)
        fields(record,{'previous_sha256','job'})
        if record['previous_sha256']!=previous:raise ValueError('SUCCESSOR_JOB_CHAIN')
        rows.append(record['job']);previous=sha256(raw)
    _jobs(rows)
    return rows


def append_jobs(root, rows):
    """Commit only a measured/current attempt; future jobs are never predeclared.

    Atomic publication leaves a pending file on a crash. Such a partial job is
    unknown cost and blocks continuation, rather than disappearing from totals.
    """
    root=Path(root);producer_stability(root)
    if (root/'checksums.json').exists():raise ValueError('SUCCESSOR_SEALED_JOURNAL_RESTORE_REQUIRED')
    old=_job_rows(root);_jobs(rows)
    if rows[:len(old)]!=old or len(rows) not in (len(old),len(old)+1):
        raise ValueError('SUCCESSOR_JOBS_IMMUTABLE_PREFIX')
    if len(rows)==len(old):return
    if old:
        for slot in _binding(root)[2]:
            sample=safe(root,f'calls/{slot.ordinal:03}')
            if any(PENDING.fullmatch(p.name) for p in sample.iterdir()) and not (sample/'intent.json').exists():
                claim=safe(root,f'claims/{slot.ordinal:03}.json')
                if not claim.exists():publish_slot(claim,{'attempt_id':old[-1]['attempt_id'],'identity':asdict(slot)})
    directory=safe(root,'jobs');directory.mkdir(exist_ok=True)
    previous=sha256(read_controller_record(directory,f'{len(old):03}.json')) if old else None
    publish_slot(directory/f'{len(rows):03}.json',{'previous_sha256':previous,'job':rows[-1]})


def _snapshot(root):
    return {p.relative_to(root).as_posix():sha256(_read_journal_record(root,p.relative_to(root).as_posix()))
            for folder in ('calls','jobs','claims','diagnostics') if (root/folder).exists()
            for p in (root/folder).rglob('*') if p.is_file()}


def producer_stability(root):
    """CPU callbacks close synchronously; this is never a native process receipt.

    A missing end (busy callback or crashed/unknown producer) blocks export and
    continuation. Finalized records commit an immutable prefix of actual files.
    """
    root=Path(root);binding=sha256(read_controller_record(root,'binding.json'))
    directory=safe(root,'producers')
    if not directory.exists():return {'route':'SYNTHETIC_CPU_REHEARSAL','status':'QUIESCENT_NO_PRODUCER'}
    for run in directory.iterdir():
        if not re.fullmatch('[0-9a-f]{32}',run.name) or not run.is_dir():raise ValueError('SUCCESSOR_PRODUCER_MEMBERSHIP')
        if {p.name for p in run.iterdir()}!={'begin.json','end.json','snapshot'}:raise ValueError('SUCCESSOR_PRODUCER_BUSY_OR_UNKNOWN')
        begin=strict_json(read_controller_record(run,'begin.json'));end=strict_json(read_controller_record(run,'end.json'))
        fields(begin,{'binding_sha256','attempt_id','route'});fields(end,{'begin_sha256','status','snapshot_chunks'})
        if (begin['binding_sha256']!=binding or begin['route']!='SYNTHETIC_CPU_REHEARSAL'
                or end['begin_sha256']!=sha256(read_controller_record(run,'begin.json'))
                or end['status']!='SYNCHRONOUS_CALLBACK_RETURNED'):
            raise ValueError('SUCCESSOR_PRODUCER_CLOSURE')
        if (type(end['snapshot_chunks']) is not dict
                or any(not re.fullmatch(r'snapshot/[0-9]{3}\.json', chunk) for chunk in end['snapshot_chunks'])):
            raise ValueError('SUCCESSOR_SNAPSHOT_CHUNK_PATH')
        if {p.name for p in (run/'snapshot').iterdir()}!={Path(p).name for p in end['snapshot_chunks']}:
            raise ValueError('SUCCESSOR_SNAPSHOT_MEMBERSHIP')
        for chunk,digest in end['snapshot_chunks'].items():
            raw=checked(read_controller_record(run,chunk),digest)
            for name,file_digest in strict_json(raw).items():
                checked(_read_journal_record(root,name),file_digest)
    return {'route':'SYNTHETIC_CPU_REHEARSAL','status':'SYNCHRONOUS_CALLBACKS_CLOSED'}


def supervised_stability(root, read_receipt):
    """Validate actual supervisor evidence, separately from CPU callback closure.

    The supervisor must bind its receipt set to this journal identity. This
    function does not create receipts or grant a live route.
    """
    binding=read_controller_record(Path(root),'binding.json')
    raw=read_receipt('successor-identity.json')
    if type(raw) is not bytes or len(raw)>CONTROLLER_RECORD_BYTES:raise ValueError('SUCCESSOR_SUPERVISOR_IDENTITY_BOUND')
    lock=strict_json(raw)
    fields(lock,{'binding_sha256','receipt_sha256'})
    if lock['binding_sha256']!=sha256(binding):raise ValueError('SUCCESSOR_SUPERVISOR_IDENTITY')
    result=stability(read_receipt)
    if result['process_receipts_sha256']!=lock['receipt_sha256']:raise ValueError('SUCCESSOR_SUPERVISOR_RECEIPTS')
    return result


def _tokens(tokens):
    fields(tokens, {"input_ids", "returned_ids", "seconds"})
    prefix, returned = tokens["input_ids"], tokens["returned_ids"]
    if (type(prefix) is not list or not 0 < len(prefix) <= 4800 or type(returned) is not list
            or len(returned) != 1 or type(returned[0]) is not list or returned[0][:len(prefix)] != prefix
            or not 0 < len(returned[0])-len(prefix) <= 768
            or any(type(i) is not int or i < 0 for i in prefix+returned[0])
            or type(tokens["seconds"]) not in (int, float) or not 0 <= tokens["seconds"] <= 5400):
        raise ValueError("SUCCESSOR_TOKEN_CUSTODY")


def _row(root, slot, jobs, contract=None):
    contract = checked_contract() if contract is None else contract
    sample = safe(root, f"calls/{slot.ordinal:03}")
    for member in sample.iterdir():
        read_slot_record(sample,member.name)  # Includes forensic partials; never follow aliases/directories.
    names = {p.name for p in sample.iterdir()}
    # Orphan .pending names remain forensic evidence and permanently consume this slot.
    if any(name not in RECORDS and not PENDING.fullmatch(name) for name in names):
        raise ValueError("SUCCESSOR_SLOT_MEMBERSHIP")
    if not names:return None
    if {'result.json','memory.json'} & names and 'raw.json' not in names:raise ValueError('SUCCESSOR_RESULT_OR_MEMORY_WITHOUT_RAW')
    if 'failure.json' in names and 'raw.json' in names:raise ValueError('SUCCESSOR_FAILURE_WITH_RAW')
    if "intent.json" not in names:
        if any(name in RECORDS for name in names) or not jobs:raise ValueError('SUCCESSOR_UNBOUND_RECORD')
        claim=safe(root,f'claims/{slot.ordinal:03}.json')
        attempt=next(reversed(jobs))
        if claim.exists():
            bound=strict_json(read_controller_record(claim.parent,claim.name));fields(bound,{'identity','attempt_id'})
            if bound['identity']!=asdict(slot):raise ValueError('SUCCESSOR_ORPHAN_IDENTITY')
            attempt=bound['attempt_id']
        row=dict(identity=asdict(slot),attempt_id=attempt,acquisition='TECHNICAL_ERROR',intent=True,consumed=True,
                 raw_text=None,raw_sha256=None,error='UNCERTAIN_ORPHAN_PENDING_NO_RETRY',cost=None)
        _replay_slot(slot,row,jobs,contract)
        return row
    intent = strict_json(read_controller_record(sample, "intent.json"))
    fields(intent, {"identity", "attempt_id", "detail"})
    if json_bytes(intent["identity"]) != json_bytes(asdict(slot)) or intent["attempt_id"] not in jobs:
        raise ValueError("SUCCESSOR_INTENT_IDENTITY")
    row = dict(identity=asdict(slot), attempt_id=intent["attempt_id"], acquisition="TECHNICAL_ERROR",
               intent=True, consumed=True, raw_text=None, raw_sha256=None, error="CONSUMED_PARTIAL_UNVERIFIED", cost=None)
    tokens = None
    if "tokens.json" in names:
        tokens = strict_json(read_slot_record(sample, "tokens.json"));_tokens(tokens)
    if "raw.json" in names:
        raw = strict_json(read_slot_record(sample, "raw.json"))
        fields(raw, {"raw_text", "raw_sha256", "tokens_sha256", "cost"})
        if tokens is None or sha256(read_slot_record(sample, "tokens.json")) != raw["tokens_sha256"]:
            raise ValueError("SUCCESSOR_RAW_TOKEN_BINDING")
        checked(raw["raw_text"].encode("utf-8"), raw["raw_sha256"])
        row.update(acquisition="RETURNED",raw_text=raw["raw_text"],raw_sha256=raw["raw_sha256"],cost=raw["cost"],error=None)
        cost = raw["cost"]
        if cost["output_tokens"] != len(tokens["returned_ids"][0])-len(tokens["input_ids"]) or cost["generate_ms"] != round(tokens["seconds"]*1000):
            raise ValueError("SUCCESSOR_MEASURED_TOKEN_COST_BINDING")
    if "failure.json" in names:
        failure = strict_json(read_controller_record(sample, "failure.json"))
        if failure.get("automatic_retry") is not False:raise ValueError("SUCCESSOR_RETRY_FORBIDDEN")
    stage, _ = _replay_slot(slot, row, jobs, contract)
    if "result.json" in names:
        result = strict_json(read_controller_record(sample, "result.json"))
        if result != {"status": stage.status, "raw_sha256": stage.raw_sha256}:
            raise ValueError("SUCCESSOR_PARSE_RECONSTRUCTION_MISMATCH")
    return row


def reconstruct(root):
    root = Path(root);binding, plan, slots = _binding(root)
    contract = _plan_contract(plan)
    rows = _job_rows(root);jobs = _jobs(rows)
    expected = {f"{s.ordinal:03}" for s in slots}
    if {p.name for p in safe(root, 'calls').iterdir()} != expected:raise ValueError("SUCCESSOR_240_SLOT_DIRECTORIES")
    records = [r for s in slots if (r := _row(root,s,jobs,contract)) is not None]
    ledger = json_bytes({"plan_sha256": binding["plan_sha256"], "jobs": rows, "records": records})
    return lock_panel(plan, ledger, plan_sha256=binding["plan_sha256"], ledger_sha256=sha256(ledger), source_commit=binding["source_commit"])


def slot_state(root, ordinal):
    if type(ordinal) is not int or not 1<=ordinal<=240:raise ValueError('SUCCESSOR_SLOT_ORDINAL')
    root=Path(root);_, plan, slots = _binding(root);slot=slots[ordinal-1]
    contract=_plan_contract(plan)
    return _replay_slot(slot,_row(root,slot,_jobs(_job_rows(root)),contract),_jobs(_job_rows(root)),contract)[0]


def rehearse(root, synthetic_call, *, attempt_id, jobs, deadline):
    """Explicit CPU test callback: (identity, begin, record_tokens) -> raw descriptor.

    This interface supplies no image or production backend. Only HANDWRITTEN
    synthetic packets belong here. Existing native entry cannot reach it.
    """
    return _drive(root, synthetic_call, attempt_id=attempt_id, jobs=jobs, deadline=deadline)


def _drive(root, call, *, attempt_id, jobs, deadline, after_slot=None):
    root=Path(root);producer_stability(root)
    jobmap=_jobs(jobs)
    if (attempt_id not in jobmap or attempt_id != jobs[-1]['attempt_id']
            or jobmap[attempt_id].phase=='qualification'):raise ValueError('SUCCESSOR_ATTEMPT')
    if (root/'checksums.json').exists():raise ValueError('SUCCESSOR_SEALED_JOURNAL_RESTORE_REQUIRED')
    append_jobs(root,jobs)
    run=safe(root,'producers/'+uuid4().hex);run.mkdir(parents=True)
    publish_slot(run/'begin.json',{'binding_sha256':sha256(read_controller_record(root,'binding.json')),
                                 'attempt_id':attempt_id,'route':'SYNTHETIC_CPU_REHEARSAL'})
    try:
        return _drive_slots(root,call,attempt_id=attempt_id,jobs=jobs,deadline=deadline,after_slot=after_slot)
    finally:
        snapshot=sorted(_snapshot(root).items());chunks={};(run/'snapshot').mkdir()
        for offset in range(0,len(snapshot),128):
            name=f'snapshot/{offset//128:03}.json';publish_slot(run/name,dict(snapshot[offset:offset+128]))
            chunks[name]=sha256(read_controller_record(run,name))
        publish_slot(run/'end.json',{'begin_sha256':sha256(read_controller_record(run,'begin.json')),
                                    'status':'SYNCHRONOUS_CALLBACK_RETURNED','snapshot_chunks':chunks})


def _drive_slots(root, call, *, attempt_id, jobs, deadline, after_slot=None):
    root = Path(root);_, plan, slots = _binding(root);contract=_plan_contract(plan);jobmap=_jobs(jobs)
    if attempt_id not in jobmap or jobmap[attempt_id].phase == "qualification":raise ValueError("SUCCESSOR_ATTEMPT")
    for slot in slots:
        sample=safe(root,f'calls/{slot.ordinal:03}')
        if list(sample.iterdir()):
            _row(root,slot,jobmap,contract)  # Validate consumed state; never call again.
            continue
        if time.monotonic() >= deadline:break
        def begin(detail):
            publish_slot(sample/'intent.json',dict(identity=asdict(slot),attempt_id=attempt_id,detail=detail))
        def record_tokens(detail):
            if not (sample/'intent.json').exists():raise ValueError('SUCCESSOR_INTENT_REQUIRED')
            _tokens(detail);publish_slot(sample/'tokens.json',detail)
        try:
            claim=safe(root,f'claims/{slot.ordinal:03}.json')
            if not claim.exists():publish_slot(claim,{'attempt_id':attempt_id,'identity':asdict(slot)})
            raw=call(slot,begin,record_tokens)
            if not (sample/'intent.json').exists() or not (sample/'tokens.json').exists():raise ValueError('SUCCESSOR_RAW_PRECONDITIONS')
            fields(raw,{'raw_text','cost'})
            payload=raw['raw_text'].encode('utf-8')
            publish_slot(sample/'raw.json',dict(raw_text=raw['raw_text'],raw_sha256=sha256(payload),tokens_sha256=sha256(read_slot_record(sample,'tokens.json')),cost=raw['cost']))
            row=_row(root,slot,jobmap,contract)
            stage,_=_replay_slot(slot,row,jobmap,contract)
            publish_slot(sample/'result.json',{'status':stage.status,'raw_sha256':stage.raw_sha256})
        except Exception as error:
            # Before-intent failure is also fenced, not silently reattempted.
            if not (sample/'intent.json').exists():begin({'pre_call_failure':True})
            if not (sample/'raw.json').exists():
                publish_slot(sample/'failure.json',{'type':type(error).__name__,'message':str(error)[:1000],'automatic_retry':False})
            else:
                _diagnostic(root,slot,attempt_id,'POST_RAW_FAILURE',error)
            raise
        if after_slot is not None:
            try:after_slot(sample)
            except OptionalTelemetryError as error:
                _diagnostic(root,slot,attempt_id,'OPTIONAL_TELEMETRY',error)
            except Exception as error:
                _diagnostic(root,slot,attempt_id,'CLEANUP_STOP',error)
                raise
    return reconstruct(root)


def _diagnostic(root,slot,attempt,kind,error):
    publish_slot(safe(root,'diagnostics/'+uuid4().hex+'.json'),dict(identity=asdict(slot),attempt_id=attempt,
        kind=kind,error_type=type(error).__name__,message=str(error)[:1000],supervisor='NOT_RUN_CPU_SYNCHRONOUS'))


def _inventory(root):
    allowed={'plan.json','binding.json','checksums.json'}
    for path in Path(root).rglob('*'):
        relative=path.relative_to(root).as_posix();safe(root,relative)
        if path.is_dir():continue
        parts=relative.split('/')
        legal=(len(parts)==3 and parts[0]=='calls' and re.fullmatch(r'(?:00[1-9]|0[1-9][0-9]|1[0-9]{2}|2[0-3][0-9]|240)',parts[1]) and (parts[2] in RECORDS or PENDING.fullmatch(parts[2])))
        legal=legal or bool(re.fullmatch(r'(jobs/[0-9]{3}|claims/[0-9]{3}|diagnostics/[a-f0-9]{32})\.json',relative))
        legal=legal or bool(re.fullmatch(r'producers/[a-f0-9]{32}/(?:begin|end)\.json',relative))
        legal=legal or bool(re.fullmatch(r'producers/[a-f0-9]{32}/snapshot/[0-9]{3}\.json',relative))
        legal=legal or bool(re.fullmatch(r'history/[a-f0-9]{64}/checksums\.json',relative))
        if relative not in allowed and not legal:
            raise ValueError('SUCCESSOR_EXPORT_MEMBERSHIP')


def export(root, archive):
    root=Path(root);_inventory(root);producer_stability(root);reconstruct(root)
    return archive_export(root,archive)


def restore(archive, *, archive_sha256, destination, plan_sha256, source_commit):
    payload=checked(read_regular(Path(archive),COMPRESSED_ARCHIVE_BYTES),archive_sha256)
    destination=Path(destination);safe(destination.parent,destination.name)
    if destination.exists():raise FileExistsError(destination)
    # Validate from the exact bounded bytes, not a path that can be replaced.
    from io import BytesIO
    buffer=BytesIO(payload)
    # Bound expanded bytes before the generic verifier decompresses any member.
    with ZipFile(buffer) as z:
        if sum(i.file_size for i in z.infolist())>EXPANDED_ARCHIVE_BYTES:raise ValueError('SUCCESSOR_ARCHIVE_BOUND')
    buffer.seek(0);verify_archive(buffer);buffer.seek(0)
    with ZipFile(buffer) as z:
        if sum(i.file_size for i in z.infolist())>EXPANDED_ARCHIVE_BYTES:raise ValueError('SUCCESSOR_ARCHIVE_BOUND')
        binding=strict_json(z.read('binding.json'))
        _validate_binding(binding)
        if binding['plan_sha256']!=plan_sha256 or binding['source_commit']!=source_commit:raise ValueError('SUCCESSOR_CONTINUATION_BINDING')
        with tempfile.TemporaryDirectory(prefix='successor-restore-',dir=destination.parent) as tmp:
            staging=Path(tmp)/'journal';staging.mkdir()
            for name in z.namelist():
                if name!='checksums.json':write_bytes(safe(staging,name),z.read(name))
            _inventory(staging);_binding(staging)
            calls=safe(staging,'calls');calls.mkdir(exist_ok=True)
            expected={f'{i:03}' for i in range(1,241)}
            if any(not p.is_dir() or p.name not in expected for p in calls.iterdir()):raise ValueError('SUCCESSOR_CALL_DIRECTORY')
            for name in expected:(calls/name).mkdir(exist_ok=True)
            producer_stability(staging);panel=reconstruct(staging)
            write_bytes(safe(staging,f'history/{archive_sha256}/checksums.json'),z.read('checksums.json'))
            # Windows rename is exclusive. Never overwrite a destination created concurrently.
            if destination.exists():raise FileExistsError(destination)
            staging.rename(destination)
            return panel


def execute(root=None, image_dir=None, backend=None, *, attempt_id=None, jobs=None, deadline=None, **kwargs):
    require_native_release()
    # Live composition is implemented but unreachable under this version's
    # NOT_GRANTED contract. It neither changes loader nor reuses Pilot48 execute.
    from safeshift.fulltrain.ct1_native import Backend
    if type(backend) is not Backend or tuple(backend.prompts)!=('A','D','F'):
        raise ValueError('SUCCESSOR_NATIVE_BACKEND_COMPOSITION')
    prompts=dict(checked_contract().prompts)
    if any(backend.prompts[a].encode('utf-8')!=p for a,p in prompts.items()):
        raise ValueError('SUCCESSOR_NATIVE_PROMPT_BINDING')
    backend.call_deadline=deadline
    if type(deadline) not in (int,float) or deadline-time.monotonic()>5400:
        raise ValueError('SUCCESSOR_NATIVE_SERIAL_WALL_CAP')
    def call(slot,begin,record_tokens):
        payload=read_sealed(safe(image_dir,slot.case_id+'.png'),slot.image_sha256,IMAGE_BYTES)
        observed={}
        def tokens(value):
            record_tokens(value);observed.update(value)
        raw=backend.generate(payload,slot.arm,begin,tokens)
        # Text/visual split is genuinely unmeasured; combined prefix was bounded
        # in _tokens. Preserve missingness instead of inventing token counts.
        if raw['new_tokens']!=len(observed['returned_ids'][0])-len(observed['input_ids']):
            raise ValueError('SUCCESSOR_DECODE_TOKEN_COUNT')
        return dict(raw_text=raw['raw_text'],cost=dict(text_tokens=None,visual_tokens=None,
            output_tokens=raw['new_tokens'],generate_ms=round(observed['seconds']*1000),
            eos=raw['eos'],at_cap=raw['at_cap']))
    def after_slot(sample):
        backend.finish_call()
        if backend.cleanup_error:raise RuntimeError('SUCCESSOR_CALL_CLEANUP_UNHEALTHY')
        try:publish_optional_memory(sample,backend.record_memory(),deadline)
        except Exception as error:
            # Optional telemetry cannot change a completed generation outcome.
            raise OptionalTelemetryError(str(error)) from error
    return _drive(root,call,attempt_id=attempt_id,jobs=jobs,deadline=deadline,after_slot=after_slot)
