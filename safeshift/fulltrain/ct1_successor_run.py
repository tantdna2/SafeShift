"""80/240 ADF durable journal. Native entry remains closed; rehearsal is synthetic.

No historical48 admission/execution helpers or grants are used. The journal is
job-owned, single-writer, and must be quiescent before reconstruction/export.
"""

from dataclasses import asdict
from pathlib import Path
import time
from zipfile import ZipFile

from safeshift.data.saved_reports import checked, json_bytes, sha256
from safeshift.evaluation.ct1_successor import _plan_slots, _replay_slot, lock_panel
from safeshift.evaluation.ct1_successor_contract import checked_contract
from safeshift.evaluation.ct1_e2 import _jobs
from safeshift.fulltrain.ct1_run import publish_slot, publish_optional_memory, read_controller_record, read_sealed, stability
from safeshift.fulltrain.qwen_semantics import strict_json, fields
from safeshift.pilot.artifacts import safe, write_bytes, export as archive_export, verify_archive, import_archive

RECORDS = {"intent.json", "tokens.json", "raw.json", "result.json", "failure.json", "memory.json"}


def require_native_release():
    # No boolean, environment variable, legacy grant or caller-supplied approval opens it.
    raise PermissionError("SUCCESSOR_NOT_GRANTED_NATIVE_NOT_RUN")


def admit(plan_raw, *, plan_sha256, source_commit):
    plan = strict_json(checked(plan_raw, plan_sha256).decode("utf-8"))
    if plan["source_commit"] != source_commit:raise ValueError("SUCCESSOR_SOURCE_LOCK")
    return _plan_slots(plan, plan_sha256, checked_contract())


def schedule(plan_raw, *, plan_sha256, source_commit):
    return admit(plan_raw, plan_sha256=plan_sha256, source_commit=source_commit)


def initialize(root, plan_raw, *, plan_sha256, source_commit):
    slots = admit(plan_raw, plan_sha256=plan_sha256, source_commit=source_commit)
    root = Path(root);safe(root.parent, root.name);root.mkdir(parents=False, exist_ok=False)
    write_bytes(root / "plan.json", plan_raw)
    publish_slot(root / "binding.json", {"schema": "ct1-successor-80-adf-v1", "source_commit": source_commit,
                 "plan_sha256": plan_sha256, "implementation_sha256": checked_contract().implementation_sha256,
                 "route": "SYNTHETIC_CPU_REHEARSAL", "native": "NOT_GRANTED"})
    for slot in slots:(root / "calls" / f"{slot.ordinal:03}").mkdir(parents=True)


def _binding(root):
    value = strict_json(read_controller_record(root, "binding.json"))
    fields(value, {"schema", "source_commit", "plan_sha256", "implementation_sha256", "route", "native"})
    if (value["schema"] != "ct1-successor-80-adf-v1" or value["implementation_sha256"] != checked_contract().implementation_sha256
            or value["route"] != "SYNTHETIC_CPU_REHEARSAL" or value["native"] != "NOT_GRANTED"):
        raise ValueError("SUCCESSOR_JOURNAL_BINDING")
    plan = read_sealed(safe(root, "plan.json"), value["plan_sha256"], 65536)
    return value, plan, admit(plan, plan_sha256=value["plan_sha256"], source_commit=value["source_commit"])


def _tokens(tokens):
    fields(tokens, {"input_ids", "returned_ids", "seconds"})
    prefix, returned = tokens["input_ids"], tokens["returned_ids"]
    if (type(prefix) is not list or not 0 < len(prefix) <= 4800 or type(returned) is not list
            or len(returned) != 1 or type(returned[0]) is not list or returned[0][:len(prefix)] != prefix
            or not 0 < len(returned[0])-len(prefix) <= 768
            or any(type(i) is not int or i < 0 for i in prefix+returned[0])
            or type(tokens["seconds"]) not in (int, float) or not 0 <= tokens["seconds"] <= 5400):
        raise ValueError("SUCCESSOR_TOKEN_CUSTODY")


def _row(root, slot, jobs):
    sample = safe(root, f"calls/{slot.ordinal:03}")
    names = {p.name for p in sample.iterdir()}
    # Orphan .pending names remain forensic evidence and permanently consume this slot.
    if any(name not in RECORDS and not (name.startswith('.') and name.endswith('.pending')) for name in names):
        raise ValueError("SUCCESSOR_SLOT_MEMBERSHIP")
    if not names:return None
    if "intent.json" not in names:
        raise ValueError("SUCCESSOR_ORPHAN_PENDING_UNCERTAIN_NO_RETRY")
    intent = strict_json(read_controller_record(sample, "intent.json"))
    fields(intent, {"identity", "attempt_id", "detail"})
    if json_bytes(intent["identity"]) != json_bytes(asdict(slot)) or intent["attempt_id"] not in jobs:
        raise ValueError("SUCCESSOR_INTENT_IDENTITY")
    row = dict(identity=asdict(slot), attempt_id=intent["attempt_id"], acquisition="TECHNICAL_ERROR",
               intent=True, consumed=True, raw_text=None, raw_sha256=None, error="CONSUMED_PARTIAL_UNVERIFIED", cost=None)
    tokens = None
    if "tokens.json" in names:
        tokens = strict_json(read_controller_record(sample, "tokens.json"));_tokens(tokens)
    if "raw.json" in names:
        raw = strict_json(read_controller_record(sample, "raw.json"))
        fields(raw, {"raw_text", "raw_sha256", "tokens_sha256", "cost"})
        if tokens is None or sha256(read_controller_record(sample, "tokens.json")) != raw["tokens_sha256"]:
            raise ValueError("SUCCESSOR_RAW_TOKEN_BINDING")
        checked(raw["raw_text"].encode("utf-8"), raw["raw_sha256"])
        row.update(acquisition="RETURNED",raw_text=raw["raw_text"],raw_sha256=raw["raw_sha256"],cost=raw["cost"],error=None)
        cost = raw["cost"]
        if cost["output_tokens"] != len(tokens["returned_ids"][0])-len(tokens["input_ids"]) or cost["generate_ms"] != round(tokens["seconds"]*1000):
            raise ValueError("SUCCESSOR_MEASURED_TOKEN_COST_BINDING")
    if "failure.json" in names:
        failure = strict_json(read_controller_record(sample, "failure.json"))
        if failure.get("automatic_retry") is not False:raise ValueError("SUCCESSOR_RETRY_FORBIDDEN")
    stage, _ = _replay_slot(slot, row, jobs, checked_contract())
    if "result.json" in names:
        result = strict_json(read_controller_record(sample, "result.json"))
        if result != {"status": stage.status, "raw_sha256": stage.raw_sha256}:
            raise ValueError("SUCCESSOR_PARSE_RECONSTRUCTION_MISMATCH")
    return row


def reconstruct(root):
    root = Path(root);binding, plan, slots = _binding(root)
    rows = strict_json(read_controller_record(root, "jobs.json"));jobs = _jobs(rows)
    expected = {f"{s.ordinal:03}" for s in slots}
    if {p.name for p in safe(root, 'calls').iterdir()} != expected:raise ValueError("SUCCESSOR_240_SLOT_DIRECTORIES")
    records = [r for s in slots if (r := _row(root,s,jobs)) is not None]
    ledger = json_bytes({"plan_sha256": binding["plan_sha256"], "jobs": rows, "records": records})
    return lock_panel(plan, ledger, plan_sha256=binding["plan_sha256"], ledger_sha256=sha256(ledger), source_commit=binding["source_commit"])


def rehearse(root, synthetic_call, *, attempt_id, jobs, deadline):
    """Explicit CPU test callback: (identity, begin, record_tokens) -> raw descriptor.

    This interface supplies no image or production backend. Only HANDWRITTEN
    synthetic packets belong here. Existing native entry cannot reach it.
    """
    return _drive(root, synthetic_call, attempt_id=attempt_id, jobs=jobs, deadline=deadline)


def _drive(root, call, *, attempt_id, jobs, deadline, after_slot=None):
    root = Path(root);_, _, slots = _binding(root);jobmap=_jobs(jobs)
    if attempt_id not in jobmap or jobmap[attempt_id].phase == "qualification":raise ValueError("SUCCESSOR_ATTEMPT")
    jobs_raw=json_bytes(jobs)
    if (root/'jobs.json').exists():
        checked(read_controller_record(root,'jobs.json'),sha256(jobs_raw))
    else:publish_slot(root/'jobs.json',jobs)
    for slot in slots:
        sample=safe(root,f'calls/{slot.ordinal:03}')
        if list(sample.iterdir()):
            _row(root,slot,jobmap)  # Validate consumed state; never call again.
            continue
        if time.monotonic() >= deadline:break
        def begin(detail):
            publish_slot(sample/'intent.json',dict(identity=asdict(slot),attempt_id=attempt_id,detail=detail))
        def record_tokens(detail):
            if not (sample/'intent.json').exists():raise ValueError('SUCCESSOR_INTENT_REQUIRED')
            _tokens(detail);publish_slot(sample/'tokens.json',detail)
        try:
            raw=call(slot,begin,record_tokens)
            if not (sample/'intent.json').exists() or not (sample/'tokens.json').exists():raise ValueError('SUCCESSOR_RAW_PRECONDITIONS')
            fields(raw,{'raw_text','cost'})
            payload=raw['raw_text'].encode('utf-8')
            publish_slot(sample/'raw.json',dict(raw_text=raw['raw_text'],raw_sha256=sha256(payload),tokens_sha256=sha256(read_controller_record(sample,'tokens.json')),cost=raw['cost']))
            row=_row(root,slot,jobmap)
            stage,_=_replay_slot(slot,row,jobmap,checked_contract())
            publish_slot(sample/'result.json',{'status':stage.status,'raw_sha256':stage.raw_sha256})
            if after_slot is not None:after_slot(sample)
        except Exception as error:
            # Before-intent failure is also fenced, not silently reattempted.
            if not (sample/'intent.json').exists():begin({'pre_call_failure':True})
            publish_slot(sample/'failure.json',{'type':type(error).__name__,'message':str(error)[:1000],'automatic_retry':False})
            raise
    return reconstruct(root)


def _inventory(root):
    allowed={'plan.json','binding.json','jobs.json','checksums.json'}
    for path in Path(root).rglob('*'):
        relative=path.relative_to(root).as_posix();safe(root,relative)
        if path.is_dir():continue
        parts=relative.split('/')
        if relative not in allowed and not (len(parts)==3 and parts[0]=='calls' and parts[1].isdigit() and 1<=int(parts[1])<=240 and (parts[2] in RECORDS or parts[2].startswith('.') and parts[2].endswith('.pending'))):
            raise ValueError('SUCCESSOR_EXPORT_MEMBERSHIP')


def export(root, archive):
    _inventory(root);reconstruct(root)
    return archive_export(root,archive)


def restore(archive, *, archive_sha256, destination, plan_sha256, source_commit):
    checked(Path(archive).read_bytes(),archive_sha256);verify_archive(archive)
    with ZipFile(archive) as z:
        binding=strict_json(z.read('binding.json'))
        if binding['plan_sha256']!=plan_sha256 or binding['source_commit']!=source_commit:raise ValueError('SUCCESSOR_CONTINUATION_BINDING')
    # import_archive is exclusive; source archive retained on any admission failure.
    import_archive(archive,destination);_inventory(destination)
    return reconstruct(destination)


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
        payload=read_sealed(safe(image_dir,slot.case_id+'.png'),slot.image_sha256,64*2**20)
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
        publish_optional_memory(sample,backend.record_memory(),deadline)
        if backend.cleanup_error:raise RuntimeError('SUCCESSOR_CALL_CLEANUP_UNHEALTHY')
    return _drive(root,call,attempt_id=attempt_id,jobs=jobs,deadline=deadline,after_slot=after_slot)
