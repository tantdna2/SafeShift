"""Prospective Development80 controls, independent of the frozen CPU journal.

The public native boundary is closed. These controls do not authenticate an
Owner release and cannot turn a local approval flag into permission to run.
They are CPU-testable building blocks for the separately audited live adapter.
"""
from dataclasses import asdict
import math
from pathlib import Path
import time

from safeshift.data.saved_reports import json_bytes, sha256
from safeshift.fulltrain.ct1_run import publish_slot, read_controller_record
from safeshift.fulltrain.ct1_successor_run import require_native_release
from safeshift.fulltrain.qwen_semantics import strict_json
from safeshift.pilot.artifacts import safe

MAX_JOBS = 4
JOB_SECONDS = 5400
EXPORT_SECONDS = 125
CALL_SECONDS = 600


def native_entrypoint(*args, **kwargs):
    """No grant format is accepted until exact-source authority is implemented."""
    require_native_release()


def deadlines(cell_started, now):
    """Deduct notebook/source preflight time from the same inclusive job cap."""
    if (type(cell_started) not in (int, float) or type(now) not in (int, float)
            or not math.isfinite(cell_started) or not math.isfinite(now)
            or not 0 <= cell_started <= now < cell_started + JOB_SECONDS - EXPORT_SECONDS):
        raise ValueError('DEVELOPMENT_INCLUSIVE_DEADLINE')
    return dict(job=cell_started+JOB_SECONDS,
                worker=cell_started+JOB_SECONDS-EXPORT_SECONDS,
                setup=min(now+600,cell_started+JOB_SECONDS-EXPORT_SECONDS),
                readiness=min(now+900,cell_started+JOB_SECONDS-EXPORT_SECONDS))


def reserve_job(root, *, attempt_id, mode, binding_sha256, cell_started, now):
    """Create-only local serial reservation; not a distributed VM permission.

    Unknown/unclosed prior reservations permanently block further admission.
    All modes, including failed qualification, consume a job. No refunds.
    """
    if mode not in ('qualification','development','continuation'):
        raise ValueError('DEVELOPMENT_JOB_MODE')
    if (type(attempt_id) is not str or not attempt_id or len(attempt_id)>96
            or any(c not in 'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_' for c in attempt_id)):
        raise ValueError('DEVELOPMENT_ATTEMPT_ID')
    if type(binding_sha256) is not str or len(binding_sha256)!=64 or any(c not in '0123456789abcdef' for c in binding_sha256):
        raise ValueError('DEVELOPMENT_BINDING_SHA')
    root=Path(root);jobs=safe(root,'admissions');jobs.mkdir(parents=True,exist_ok=True)
    names=sorted(p.name for p in jobs.iterdir())
    if names!=[f'{i:03}' for i in range(1,len(names)+1)] or len(names)>=MAX_JOBS:
        raise ValueError('DEVELOPMENT_JOB_CAP_OR_PREFIX')
    previous=None;seen=set()
    for name in names:
        directory=safe(jobs,name)
        if {p.name for p in directory.iterdir()}!={'reservation.json','closure.json'}:
            raise ValueError('DEVELOPMENT_PRIOR_JOB_UNCLOSED')
        raw=read_controller_record(directory,'reservation.json');value=strict_json(raw)
        end=strict_json(read_controller_record(directory,'closure.json'))
        if (value['binding_sha256']!=binding_sha256 or value['previous_sha256']!=previous
                or end['reservation_sha256']!=sha256(raw) or end['terminal_closure']!='VERIFIED'
                or not 0<=end['wall_ms']<=JOB_SECONDS*1000):
            raise ValueError('DEVELOPMENT_PRIOR_JOB_BINDING')
        if value['attempt_id'] in seen:raise ValueError('DEVELOPMENT_DUPLICATE_ATTEMPT')
        seen.add(value['attempt_id']);previous=sha256(read_controller_record(directory,'closure.json'))
    if attempt_id in seen:raise ValueError('DEVELOPMENT_DUPLICATE_ATTEMPT')
    cutoffs=deadlines(cell_started,now)
    directory=safe(jobs,f'{len(names)+1:03}');directory.mkdir(exist_ok=False)
    publish_slot(directory/'reservation.json',dict(attempt_id=attempt_id,mode=mode,
        binding_sha256=binding_sha256,previous_sha256=previous,cell_started=cell_started,
        job_deadline=cutoffs['job'],reserved_wall_ms=JOB_SECONDS*1000))
    return directory,cutoffs


def close_job(directory, *, now, process_receipts):
    """Append measured closure only after every native process group is closed.

    The reservation remains immutable. An absent/ambiguous closure is not an
    abort, refund, retry permission or provider terminal-status certificate.
    """
    from safeshift.fulltrain.supervision import process_group_closed
    directory=Path(directory);raw=read_controller_record(directory,'reservation.json')
    reservation=strict_json(raw)
    if (type(now) not in (int,float) or not math.isfinite(now)
            or not reservation['cell_started']<=now<=reservation['job_deadline']
            or type(process_receipts) is not dict or not process_receipts):
        raise ValueError('DEVELOPMENT_JOB_CLOSURE')
    receipts={}
    operation=safe(directory.parent.parent.parent,'operations/'+reservation['attempt_id'])
    for name,receipt in process_receipts.items():
        if type(name) is not str or not name or '/' in name:
            raise ValueError('DEVELOPMENT_JOB_CLOSURE')
        if not process_group_closed(receipt):raise ValueError('DEVELOPMENT_LIVE_OR_UNKNOWN_PRODUCER')
        raw_receipt=read_controller_record(operation,name+'-supervisor.json')
        parsed_receipt=strict_json(raw_receipt)
        if parsed_receipt!=receipt or json_bytes(parsed_receipt)!=json_bytes(receipt):
            raise ValueError('DEVELOPMENT_PROCESS_RECEIPT_PARITY')
        # The supervisor's compact bytes are the evidence, not a serialization
        # through the report writer. Replay checks exactly this persisted file.
        receipts[name]=sha256(raw_receipt)
    publish_slot(directory/'closure.json',dict(reservation_sha256=sha256(raw),
        wall_ms=math.ceil((now-reservation['cell_started'])*1000),terminal_closure='VERIFIED',
        process_receipts_sha256=receipts))


def pending_slots(slots, calls):
    """Any bytes in a slot directory consume it, including orphan pending files."""
    slots=tuple(slots)
    if tuple(s.ordinal for s in slots)!=tuple(range(1,len(slots)+1)):
        raise ValueError('DEVELOPMENT_ONE_BASED_SCHEDULE')
    root=Path(calls);result=[]
    for slot in slots:
        sample=safe(root,f'{slot.ordinal:03}')
        if not sample.exists() or not any(sample.iterdir()):result.append(slot)
    return tuple(result)


def reserve_slot(calls,slot,attempt_id,*,now,worker_deadline):
    """Conservative intent precedes processor/image/model work and watchdog."""
    if (not math.isfinite(now) or not math.isfinite(worker_deadline)
            or now+CALL_SECONDS>worker_deadline):
        return None
    sample=safe(calls,f'{slot.ordinal:03}');sample.mkdir(parents=True,exist_ok=True)
    if any(sample.iterdir()):raise ValueError('DEVELOPMENT_CONSUMED_SLOT_NO_RETRY')
    publish_slot(sample/'intent.json',dict(identity=asdict(slot),attempt_id=attempt_id,
        detail=dict(reserved_before_prepare=True,watchdog_seconds=CALL_SECONDS)))
    return sample


class CheckedProcessor:
    """Match live CPU preprocessing to the sealed offline envelope, no truncation."""
    def __init__(self,processor,expected):
        self.processor=processor;self.expected=expected

    def apply_chat_template(self,*args,**kwargs):
        if (kwargs.get('truncation') is not False or kwargs.get('tokenize') is not True
                or kwargs.get('return_tensors')!='pt' or kwargs.get('add_generation_prompt') is not True):
            raise ValueError('DEVELOPMENT_PROCESSOR_ARGUMENTS')
        value=self.processor.apply_chat_template(*args,**kwargs)
        actual=int(value['input_ids'].shape[1])
        if (not 0<actual<=4800 or actual!=self.expected['total']
                or value['image_grid_thw'].tolist()!=self.expected['grid']
                or any(v.device.type!='cpu' for v in value.values())):
            raise ValueError('DEVELOPMENT_PROCESSOR_OFFLINE_PARITY')
        return value


def phase_receipt(output,phase,summary):
    """Join the supervisor's small return contract to its bounded disk record."""
    if type(phase) is not str or not phase or '/' in phase:
        raise ValueError('DEVELOPMENT_PROCESS_RECEIPT_PARITY')
    receipt=strict_json(read_controller_record(output,phase+'-supervisor.json'))
    if (type(summary) is not dict or type(receipt) is not dict
            or set(summary)!={'status','returncode'}
            or type(summary['status']) is not str or type(receipt.get('status')) is not str
            or type(summary['returncode']) is not int or type(receipt.get('returncode')) is not int
            or summary['status']!=receipt['status'] or summary['returncode']!=receipt['returncode']):
        raise ValueError('DEVELOPMENT_PROCESS_RECEIPT_PARITY')
    return receipt


def supervised_phase(command,*,repo,env,cutoff,output,phase,readiness=None,pass_fds=()):
    """Use the existing hard process-group supervisor; never a subprocess retry."""
    from safeshift.fulltrain import supervision
    root=Path(output)
    summary=supervision.run(command,cwd=repo,env=env,deadline=cutoff,
        log=safe(root,phase+'.log'),receipt=safe(root,phase+'-supervisor.json'),
        max_log_bytes=8*2**20,readiness=readiness,pass_fds=pass_fds)
    report=phase_receipt(root,phase,summary)
    if not supervision.process_group_closed(report):
        raise RuntimeError('DEVELOPMENT_UNCLOSED_PROCESS_GROUP')
    if report['status']!='EXITED' or report['returncode']!=0:
        raise RuntimeError('DEVELOPMENT_PHASE_FAILED:'+phase)
    return report


def _capture_slot(backend,calls,slot,attempt_id,*,image_dir,worker_deadline,expected_input,request_root,contract_version=1,
                  failure_memory=False):
    """Durable raw before parse, per-call watchdog, unchanged native Backend.

    This is an internal future-adapter hook. Callers must already be in the
    hard-supervised worker; the public entry above never admits such a worker.
    Timeout kills that worker, leaving the pre-call intent consumed forever.
    """
    import os
    from threading import Timer
    from safeshift.fulltrain.ct1_successor_run import _tokens, read_slot_record
    from safeshift.fulltrain.ct1_native import Backend
    if type(backend) is not Backend or tuple(backend.prompts)!=('A','D','F'):
        raise ValueError('DEVELOPMENT_UNCHANGED_ADF_BACKEND')
    calls=Path(calls).absolute();request_root=Path(request_root).absolute()
    safe(request_root.parent,request_root.name)
    journal=calls.parent.parent if calls.parent.name=='qualification' else calls.parent
    if request_root.resolve().is_relative_to(journal.resolve()):
        raise ValueError('DEVELOPMENT_OPERATIONAL_REQUEST_OUTSIDE_JOURNAL')
    operational=safe(request_root,f'{slot.ordinal:03}');operational.mkdir(parents=True,exist_ok=False)
    sample=reserve_slot(calls,slot,attempt_id,now=time.monotonic(),worker_deadline=worker_deadline)
    if sample is None:return False
    from safeshift.evaluation.ct1_successor_contract import checked_contract
    pinned=checked_contract(version=contract_version)
    if ({a:t.encode() for a,t in backend.prompts.items()}!=dict(pinned.prompts)
            or slot.prompt_sha256!=sha256(dict(pinned.prompts)[slot.arm])):
        raise ValueError('DEVELOPMENT_PROMPT_PARITY')
    original=backend.processor
    backend.processor=CheckedProcessor(original,expected_input)
    backend.call_deadline=min(worker_deadline,time.monotonic()+CALL_SECONDS)
    timer=Timer(max(.001,backend.call_deadline-time.monotonic()),lambda:os._exit(124))
    timer.daemon=True;timer.start()
    generating = False
    try:
        from safeshift.fulltrain.ct1_run import read_sealed,IMAGE_BYTES
        payload=read_sealed(safe(image_dir,slot.case_id+'.png'),slot.image_sha256,IMAGE_BYTES)
        def begin(detail):
            publish_slot(operational/'native-request.json',detail)
        def record_tokens(detail):
            _tokens(detail);publish_slot(sample/'tokens.json',detail)
        if failure_memory:
            backend.call_vram = None
        generating = True
        raw=backend.generate(payload,slot.arm,begin,record_tokens)
        tokens=strict_json(read_slot_record(sample,'tokens.json'))
        if raw['new_tokens']!=len(tokens['returned_ids'][0])-len(tokens['input_ids']):
            raise ValueError('DEVELOPMENT_OUTPUT_TOKEN_PARITY')
        publish_slot(sample/'raw.json',dict(raw_text=raw['raw_text'],raw_sha256=sha256(raw['raw_text'].encode()),
            tokens_sha256=sha256(read_slot_record(sample,'tokens.json')),
            cost=dict(text_tokens=None,visual_tokens=None,output_tokens=raw['new_tokens'],
                      generate_ms=round(tokens['seconds']*1000),eos=raw['eos'],at_cap=raw['at_cap'])))
        # No parser can be called until raw fsync above has returned.
        try:
            backend.finish_call()
        except Exception as error:
            publish_slot(operational/'cleanup-error.json',dict(type=type(error).__name__,message=str(error)[:1000]))
            raise
        finally:
            try:
                from safeshift.fulltrain.ct1_run import publish_optional_memory
                telemetry=backend.record_memory()
                if len(json_bytes(telemetry))>65536:raise ValueError('DEVELOPMENT_TELEMETRY_BOUND')
                publish_optional_memory(operational,telemetry,min(worker_deadline,time.monotonic()+1))
            except Exception as error:
                publish_slot(operational/'telemetry-error.json',dict(type=type(error).__name__,message=str(error)[:1000]))
        if backend.cleanup_error:
            publish_slot(operational/'cleanup-error.json',backend.cleanup_error)
            raise RuntimeError('DEVELOPMENT_CALL_CLEANUP_UNHEALTHY')
        return True
    except Exception as error:
        if not (sample/'raw.json').exists():
            publish_slot(sample/'failure.json',dict(type=type(error).__name__,message=str(error)[:1000],automatic_retry=False))
            if failure_memory:
                try:
                    from safeshift.fulltrain.supervision import parent_deadline
                    now = time.monotonic()
                    cutoff = min(backend.call_deadline, worker_deadline, now + 1.0)
                    if cutoff > now:
                        with parent_deadline(cutoff, "development_failure_memory"):
                            snapshot = getattr(backend, "call_vram", None) if generating else None
                            value = {"status": "AVAILABLE" if snapshot is not None else "UNAVAILABLE",
                                     "vram_telemetry": snapshot}
                            if len(json_bytes(value)) <= 65536:
                                publish_slot(operational / "memory-failure.json", value)
                except Exception:
                    pass  # The durable failure and original exception take precedence.
        raise
    finally:
        timer.cancel();backend.processor=original
