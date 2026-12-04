"""Development80 v2 composition, prospective and closed at every public entry.

No historical pilot admission/schedule is called. Internal functions are the
auditable implementation, not authorization. Synthetic tests replace process
boundaries, never a production model predictor.
"""
from dataclasses import asdict
import os
from pathlib import Path
import sys
import time

from safeshift.data.saved_reports import checked, json_bytes, sha256
from safeshift.fulltrain import ct1_development_controller as control
from safeshift.fulltrain.ct1_run import publish_slot, read_controller_record
from safeshift.fulltrain.ct1_successor_run import admit, require_native_release
from safeshift.fulltrain.qwen_semantics import strict_json
from safeshift.pilot.artifacts import safe

ROUTE = 'CT1_DEVELOPMENT80_DIRECT_V2'


def binding(profile):
    qualification=profile.get('qualification_scope')=='ONE_JOB_FIRST_IMAGE_THREE_ADF_ONLY'
    return dict(schema='CT1_QUALIFICATION_ONLY_V1' if qualification else ROUTE, profile_sha256=sha256(json_bytes(profile)),
                source_commit=profile['source_commit'], plan_sha256=profile['plan_sha256'],
                implementation_sha256=profile['implementation_sha256'],
                envelope_sha256=profile['envelope_sha256'],
                native='QUALIFICATION_ONLY_RELEASE_PINNED' if qualification and profile.get('qualification_release_sha256') else 'NOT_GRANTED')


def initialize(root, profile, plan_raw):
    slots=admit(plan_raw,plan_sha256=profile['plan_sha256'],source_commit=profile['source_commit'])
    root=Path(root);root.mkdir(exist_ok=False)
    publish_slot(root/'binding.json',binding(profile))
    publish_slot(root/'plan.json',strict_json(plan_raw))
    for slot in slots:(root/'calls'/f'{slot.ordinal:03}').mkdir(parents=True)
    return slots


def envelope(profile, raw, slots):
    value=strict_json(checked(raw,profile['envelope_sha256']))
    rows=value.get('rows')
    if rows is None:
        rows=[dict(case_id=case,arm=arm,**r) for case,arms in value['planned_inputs'].items() for arm,r in arms.items()]
    lookup={(r['case_id'],r['arm']):r for r in rows}
    if len(rows)!=240 or len(lookup)!=240 or set(lookup)!={(s.case_id,s.arm) for s in slots}:
        raise ValueError('DEVELOPMENT_ENVELOPE_240')
    for row in rows:
        if not 0<row['total']<=4800 or type(row['grid']) is not list:
            raise ValueError('DEVELOPMENT_ENVELOPE_CAP')
    return lookup


def journal_state(root, profile):
    root=Path(root)
    if strict_json(read_controller_record(root,'binding.json'))!=binding(profile):
        raise ValueError('DEVELOPMENT_NATIVE_IDENTITY')
    raw=read_controller_record(root,'plan.json')
    slots=admit(raw,plan_sha256=profile['plan_sha256'],source_commit=profile['source_commit'])
    calls=safe(root,'calls')
    if {p.name for p in calls.iterdir()}!={f'{s.ordinal:03}' for s in slots}:
        raise ValueError('DEVELOPMENT_CALL_DIRECTORY_MEMBERSHIP')
    return slots


def measured_jobs(root, profile):
    """Read immutable reservations and actual closed walls, never CPU producers."""
    from safeshift.fulltrain.supervision import process_group_closed
    jobs=[];previous=None
    admissions=Path(root)/'admissions'
    names=sorted(p.name for p in admissions.iterdir()) if admissions.exists() else []
    if names!=[f'{i:03}' for i in range(1,len(names)+1)] or len(names)>4:
        raise ValueError('DEVELOPMENT_BUDGET_PREFIX')
    for name in names:
        directory=safe(admissions,name)
        start=read_controller_record(directory,'reservation.json')
        end=read_controller_record(directory,'closure.json')
        row=strict_json(start);closed=strict_json(end)
        if (row['binding_sha256']!=sha256(json_bytes(binding(profile)))
                or row['previous_sha256']!=previous or closed['reservation_sha256']!=sha256(start)
                or row['mode'] not in ('qualification','development','continuation')
                or not closed['process_receipts_sha256']
                or closed['terminal_closure']!='VERIFIED' or not 0<=closed['wall_ms']<=5400000):
            raise ValueError('DEVELOPMENT_CLOSURE_BINDING')
        op=safe(Path(root).parent,'operations/'+row['attempt_id'])
        custody=Path(root)/'custody';transported=False;prior=None
        files=sorted(custody.iterdir()) if custody.exists() else []
        if [p.name for p in files]!=[f'{i:03}.json' for i in range(1,len(files)+1)] or len(files)>4:
            raise ValueError('DEVELOPMENT_CUSTODY_PREFIX')
        for file in files:
            raw=read_controller_record(custody,file.name);record=strict_json(raw)
            if record['previous_custody_sha256']!=prior:raise ValueError('DEVELOPMENT_CUSTODY_CHAIN')
            prior=sha256(raw)
            transported |= record['closures'].get(f'admissions/{name}/closure.json')==sha256(end)
        if not transported:
            for phase,digest in closed['process_receipts_sha256'].items():
                receipt=strict_json(checked(read_controller_record(op,phase+'-supervisor.json'),digest))
                if not process_group_closed(receipt):raise ValueError('DEVELOPMENT_UNKNOWN_EXIT')
        job=dict(attempt_id=row['attempt_id'],phase='qualification' if row['mode']=='qualification' else 'development',
                 wall_ms=closed['wall_ms'])
        if row['mode']=='qualification':
            calls=safe(Path(root),'qualification/'+row['attempt_id'])
            consumed=measured=ms=0
            from safeshift.fulltrain.ct1_successor_run import PENDING,read_slot_record
            if calls.exists() and {p.name for p in calls.iterdir()}-{'001','002','003'}:
                raise ValueError('DEVELOPMENT_QUALIFICATION_SLOT_MEMBERSHIP')
            for s in journal_state(root,profile)[:3]:
                sample=calls/f'{s.ordinal:03}'
                members=list(sample.iterdir()) if sample.exists() else []
                legal={'intent.json','tokens.json','raw.json','failure.json'}
                for member in members:
                    partial=PENDING.fullmatch(member.name)
                    if member.name not in legal and not (partial and partial[1] in ('intent','tokens','raw','failure')):
                        raise ValueError('DEVELOPMENT_QUALIFICATION_RECORD_MEMBERSHIP')
                    read_slot_record(sample,member.name)
                if members and not (sample/'intent.json').exists():
                    # Orphan atomic intent is consumed, but ownership must remain
                    # unambiguous in its job-specific qualification directory.
                    if any(p.name in legal for p in members):raise ValueError('DEVELOPMENT_QUALIFICATION_ORPHAN')
                if (sample/'intent.json').exists():
                    intent=strict_json(read_controller_record(sample,'intent.json'))
                    if set(intent)!={'identity','attempt_id','detail'} or intent['identity']!=asdict(s) or intent['attempt_id']!=row['attempt_id']:
                        raise ValueError('DEVELOPMENT_QUALIFICATION_IDENTITY')
                if (sample/'failure.json').exists() and (sample/'raw.json').exists():
                    raise ValueError('DEVELOPMENT_QUALIFICATION_FAILURE_WITH_RAW')
                if (sample/'failure.json').exists():
                    failure=strict_json(read_controller_record(sample,'failure.json'))
                    if failure.get('automatic_retry') is not False:raise ValueError('DEVELOPMENT_QUALIFICATION_RETRY')
                if (sample/'tokens.json').exists():
                    from safeshift.fulltrain.ct1_successor_run import _tokens
                    _tokens(strict_json(read_slot_record(sample,'tokens.json')))
                if sample.exists() and any(sample.iterdir()):consumed+=1
                if (sample/'raw.json').exists():
                    raw=strict_json(read_slot_record(sample,'raw.json'))
                    from safeshift.fulltrain.ct1_successor_run import _tokens,read_slot_record
                    tokens_raw=read_slot_record(sample,'tokens.json');tokens=strict_json(tokens_raw);_tokens(tokens)
                    intent=strict_json(read_controller_record(sample,'intent.json'))
                    if (set(raw)!={'raw_text','raw_sha256','tokens_sha256','cost'}
                            or set(raw['cost'])!={'text_tokens','visual_tokens','output_tokens','generate_ms','eos','at_cap'}
                            or type(raw['cost']['eos']) is not bool or type(raw['cost']['at_cap']) is not bool
                            or intent['identity']!=asdict(s) or intent['attempt_id']!=row['attempt_id']
                            or raw['tokens_sha256']!=sha256(tokens_raw)
                            or raw['raw_sha256']!=sha256(raw['raw_text'].encode())
                            or raw['cost']['generate_ms']!=round(tokens['seconds']*1000)
                            or raw['cost']['output_tokens']!=len(tokens['returned_ids'][0])-len(tokens['input_ids'])):
                        raise ValueError('DEVELOPMENT_QUALIFICATION_CUSTODY')
                    measured+=1;ms+=raw['cost']['generate_ms']
            job['qualification']=dict(consumed_calls=consumed,measured_calls=measured,measured_generate_ms=ms)
        jobs.append(job);previous=sha256(end)
    qualification=Path(root)/'qualification'
    if qualification.exists() and {p.name for p in qualification.iterdir()}!={j['attempt_id'] for j in jobs if j['phase']=='qualification' and (qualification/j['attempt_id']).exists()}:
        raise ValueError('DEVELOPMENT_QUALIFICATION_ATTEMPT_MEMBERSHIP')
    return jobs


def reconstruct(root, profile):
    """Public immutable replay sees native records only after measured closure."""
    from safeshift.fulltrain.ct1_successor_run import _row, _plan_contract
    from safeshift.evaluation.ct1_e2 import _jobs
    from safeshift.evaluation.ct1_successor import lock_panel
    root=Path(root);slots=journal_state(root,profile)
    plan_raw=read_controller_record(root,'plan.json')
    contract=_plan_contract(plan_raw)
    if profile.get('successor_contract_version',1)!=contract.version:
        raise ValueError('DEVELOPMENT_CONTRACT_VERSION_MISMATCH')
    rows=measured_jobs(root,profile);jobs=_jobs(rows)
    claims=root/'claims'
    if claims.exists():
        from safeshift.fulltrain.ct1_successor_run import PENDING
        expected={f'{s.ordinal:03}.json':s for s in slots}
        for claim in claims.iterdir():
            if claim.name not in expected:raise ValueError('DEVELOPMENT_CLAIM_MEMBERSHIP')
            slot=expected[claim.name];sample=safe(root,f'calls/{slot.ordinal:03}')
            value=strict_json(read_controller_record(claims,claim.name))
            if (set(value)!={'identity','attempt_id'} or value['identity']!=asdict(slot)
                    or value['attempt_id'] not in jobs or jobs[value['attempt_id']].phase=='qualification'
                    or (sample/'intent.json').exists() or not any(PENDING.fullmatch(p.name) for p in sample.iterdir())):
                raise ValueError('DEVELOPMENT_ORPHAN_CLAIM_BINDING')
    records=[r for s in slots if (r:=_row(root,s,jobs,contract)) is not None]
    ledger=json_bytes(dict(plan_sha256=profile['plan_sha256'],jobs=rows,records=records))
    panel=lock_panel(plan_raw,ledger,
        plan_sha256=profile['plan_sha256'],ledger_sha256=sha256(ledger),source_commit=profile['source_commit'])
    return panel,ledger


def _orchestrate(root, profile, *, attempt_id, mode, cell_started, launch, clock=time.monotonic):
    """One serial job. launch is a process boundary, not a prediction callback.

    Production supplies hard supervision; tests supply explicit CPU receipts.
    A missing receipt keeps the reservation open and blocks every later job.
    """
    root=Path(root);journal_state(root,profile)
    directory,cutoffs=control.reserve_job(root,attempt_id=attempt_id,mode=mode,
        binding_sha256=sha256(json_bytes(binding(profile))),cell_started=cell_started,now=clock())
    op=safe(root.parent,'operations/'+attempt_id);op.mkdir(parents=True,exist_ok=False)
    receipts={};failure=None
    for phase in ('setup','probe','worker'):
        cutoff=min(cutoffs['worker'],clock()+{'setup':600,'probe':240,'worker':5400}[phase])
        if clock()>=cutoff:
            failure='DEADLINE_BEFORE_'+phase;break
        try:
            receipt=launch(phase,cutoff,min(cutoffs['worker'],clock()+900),op)
            # Persisted process evidence, not a return value alone, is authoritative.
            persisted=strict_json(read_controller_record(op,phase+'-supervisor.json'))
            if persisted!=receipt:raise ValueError('DEVELOPMENT_PROCESS_RECEIPT_PARITY')
            from safeshift.fulltrain.supervision import process_group_closed
            if not process_group_closed(receipt):raise RuntimeError('DEVELOPMENT_UNKNOWN_EXIT')
            receipts[phase]=receipt
            if receipt['status']!='EXITED' or receipt['returncode']!=0:
                failure='PHASE_FAILED_'+phase;break
        except BaseException as error:
            # Even failed hard-supervised children may have a closed receipt.
            path=op/(phase+'-supervisor.json')
            if path.exists():
                receipt=strict_json(read_controller_record(op,path.name))
                from safeshift.fulltrain.supervision import process_group_closed
                if process_group_closed(receipt):receipts[phase]=receipt
                else:raise RuntimeError('DEVELOPMENT_UNKNOWN_EXIT') from error
            else:raise  # No closure manufactured for an unknown process.
            failure=type(error).__name__+':'+str(error)[:500];break
    publish_slot(op/'phase-status.json',dict(failure=failure,phases=list(receipts),automatic_retry=False))
    # Freeze orphan atomic-intent ownership before a later job can be appended.
    # It remains consumed even when the intended publication never completed.
    from safeshift.fulltrain.ct1_successor_run import PENDING
    for slot in journal_state(root,profile):
        sample=safe(root,f'calls/{slot.ordinal:03}')
        if not (sample/'intent.json').exists() and any(PENDING.fullmatch(p.name) for p in sample.iterdir()):
            claim=safe(root,f'claims/{slot.ordinal:03}.json')
            if not claim.exists():
                claim.parent.mkdir(exist_ok=True)
                publish_slot(claim,dict(identity=asdict(slot),attempt_id=attempt_id))
    control.close_job(directory,now=clock(),process_receipts=receipts)
    return reconstruct(root,profile)


def _probe(cfg, profile, slots, lookup, deadline):
    """One locked first image, all ADF prompts; never full 240 CPU reprocessing."""
    from safeshift.fulltrain import ct1_native, environment, gpu_driver, memory, preflight, qwen
    from safeshift.evaluation.ct1_successor_contract import checked_contract
    from safeshift.fulltrain.ct1_run import read_sealed, IMAGE_BYTES
    root=Path(cfg['operation']);root.mkdir(parents=True,exist_ok=True)
    scratch=Path(cfg['scratch']);repo=Path(cfg['repo']);checkpoint=Path(cfg['checkpoint'])
    limits=ct1_native.release_budgets(cfg['drivers'])
    with __import__('safeshift.fulltrain.supervision',fromlist=['parent_deadline']).parent_deadline(deadline,'development_probe'):
        resources=environment.resources('qwen3',limits,scratch,root,memory_receipt=root/'ram-gate.json',include_ancestors=True)
        storage=preflight.storage_probe(scratch,root,scratch_bytes=16*2**20,output_bytes=8*2**20)
        driver=gpu_driver.bind(root);hardware=gpu_driver.hardware('qwen3',limits,driver,root,'probe')
        software=environment.software('qwen3',repo,cfg['lock']);cuda=environment.cuda('qwen3',limits)
        metadata=qwen.verify_snapshot(checkpoint,repo=repo,weights=False,permit_unread_weights=True)
        processor,_,_=qwen.native_setup(checkpoint,repo)
        first=slots[0];payload=read_sealed(safe(cfg['images'],first.case_id+'.png'),first.image_sha256,IMAGE_BYTES)
        counts={}
        with ct1_native.image_from_bytes(payload) as image:
            for arm,text in checked_contract(version=profile.get('successor_contract_version',1)).prompts:
                wrapper=control.CheckedProcessor(processor,lookup[first.case_id,arm])
                counts[arm]=int(ct1_native.prepare(wrapper,image,text.decode())['input_ids'].shape[1])
        publish_slot(root/'runtime-probe.json',dict(resources=resources,storage=storage,hardware=hardware,
            software=software,cuda=cuda,checkpoint=metadata,counts=counts,images=1,model_calls=0,weights_loaded=False))


def _phase(phase,cfg,profile,deadline,loaded_fd=None,loaded_by=None):
    """Real setup/probe/worker implementation, reachable only after future grant."""
    from safeshift.fulltrain import ct1_native, ct1_smoke, environment, gpu_driver, memory, qwen, supervision
    from safeshift.fulltrain.ct1_successor_native import _compose_instance
    from safeshift.evaluation.ct1_successor_contract import checked_contract
    root=Path(cfg['journal']);repo=Path(cfg['repo']);op=Path(cfg['operation']);scratch=Path(cfg['scratch'])
    slots=journal_state(root,profile)
    lookup=envelope(profile,Path(cfg['envelope']).read_bytes(),slots)  # Before intent or H2D.
    limits=ct1_native.release_budgets(cfg['drivers'])
    if phase=='setup':
        environment.resources('qwen3',limits,scratch,op,memory_receipt=op/'setup-ram.json',include_ancestors=True)
        driver,_=gpu_driver.locate();gpu_driver.hardware('qwen3',limits,driver,op,'setup')
        ct1_smoke.setup(Path(cfg['runtime']),Path(cfg['software']),cfg['software_sha256'],cfg['lock'],repo,scratch,op/'setup',deadline)
        return
    from scripts import run_ct1_native_pilot as common
    common.require_closed_phase(op,'setup')
    if phase=='probe':
        common.reclaim_setup(op,scratch,deadline,source_archives=False)
        ct1_native.advise_locked_files(Path(cfg['software'])/'wheels',
            {r['file']:r['size'] for r in cfg['lock']['wheels']},op/'wheel-cache-advice.json',deadline)
        return _probe(cfg,profile,slots,lookup,deadline)
    if phase!='worker':raise ValueError('DEVELOPMENT_PHASE')
    common.require_closed_phase(op,'probe')
    if type(loaded_fd) is not int or loaded_fd<3 or loaded_by is None or not time.monotonic()<loaded_by<=deadline:
        raise ValueError('DEVELOPMENT_READY_PIPE')
    checkpoint=Path(cfg['checkpoint']);driver=gpu_driver.bind(op/'worker-driver')
    def before_load():
        common.admit_model_load(op,scratch,loaded_by,limits,driver,source_archives=False)
        memory.check_deadline(loaded_by)
    # Do not wrap Backend/verified_load in parent_deadline: ct1_smoke.verified,
    # ct1_direct and ct1_balloon use non-nested parent_deadline scopes while the
    # parent supervisor enforces loaded_by via the readiness pipe.
    backend=ct1_native.Backend(checkpoint,repo,before_load=before_load,
        verified_load=lambda:ct1_smoke.verified(checkpoint,repo,op,loaded_by))
    version=profile.get('successor_contract_version',1)
    _compose_instance(backend,checked_contract(version=version),version=version);ct1_smoke.validate_load(op);backend.input_device()
    memory.check_deadline(loaded_by)
    publish_slot(op/'model-loaded.json',dict(device_map=qwen.DEVICE_MAP,generation=backend.config.to_dict(),
        memory=backend.record_memory(),monotonic=time.monotonic()))
    try:
        memory.check_deadline(loaded_by)
        if os.write(loaded_fd,b'1')!=1:raise RuntimeError('DEVELOPMENT_READY_WRITE')
        memory.check_deadline(loaded_by)
    finally:
        os.close(loaded_fd)
    calls=root/'calls'
    selected=slots
    if cfg['mode']=='qualification':
        calls=root/'qualification'/cfg['attempt_id'];calls.mkdir(parents=True,exist_ok=False)
        selected=slots[:3]  # Fixed first manifest image, ADF, no GT-based choice.
    for slot in control.pending_slots(selected,calls):
        if not control._capture_slot(backend,calls,slot,cfg['attempt_id'],image_dir=cfg['images'],
                worker_deadline=deadline,expected_input=lookup[slot.case_id,slot.arm],request_root=op/'requests',
                contract_version=version):break


def _supervise(cfg,profile,cell_started,*,launcher='scripts/run_ct1_development.py',export_deadline=None):
    from safeshift.fulltrain import provision, supervision
    repo=Path(cfg['repo']);scratch=Path(cfg['scratch'])
    if scratch.exists():
        info=scratch.stat()
        if (scratch.is_symlink() or any(scratch.iterdir()) or cfg.get('scratch_identity')!=[info.st_dev,info.st_ino]):
            raise ValueError('DEVELOPMENT_SCRATCH_OWNERSHIP')
    else:
        scratch.mkdir(exist_ok=False)  # Explicit synthetic fixture path only.
    env=provision.clean_env(repo,scratch)
    env.update(TEMP=str(scratch),TMP=str(scratch),CUDA_VISIBLE_DEVICES='0,1',OMP_NUM_THREADS='2',MKL_NUM_THREADS='2',
               PYTORCH_ALLOC_CONF='expandable_segments:True')
    def launch(phase,cutoff,ready_by,op):
        if phase=='setup':
            info=scratch.stat();publish_slot(op/'scratch-ownership.json',dict(device=info.st_dev,inode=info.st_ino))
        current={**cfg,'operation':str(op)};config=op/(phase+'-config.json');publish_slot(config,current)
        python=sys.executable if phase=='setup' else str(scratch/'qwen-software/venv/bin/python')
        if phase!='setup':env.update(SAFESHIFT_WORKER_PYTHON=python,SAFESHIFT_RUNTIME_ROOT=str(Path(python).parent.parent))
        command=[python,'-I','-B',str(repo/launcher),'--mode',phase,'--config',str(config),
                 '--profile',cfg['profile'],'--deadline',str(cutoff)]
        r=w=None;watch={}
        try:
            if phase=='worker':
                r,w=os.pipe();os.set_blocking(r,False)
                command+=['--loaded-fd',str(w),'--loaded-by',str(ready_by)]
                watch=dict(pass_fds=(w,),readiness=(r,ready_by))
            summary=supervision.run(command,cwd=repo,env=env,deadline=cutoff,log=op/(phase+'.log'),
                receipt=op/(phase+'-supervisor.json'),max_log_bytes=8*2**20,**watch)
            return control.phase_receipt(op,phase,summary)
        finally:
            for fd in (r,w):
                if fd is not None:os.close(fd)
    result=None;root_error=None;export_errors=[]
    try:
        result=_orchestrate(cfg['journal'],profile,attempt_id=cfg['attempt_id'],mode=cfg['mode'],
                            cell_started=cell_started,launch=launch)
    except BaseException as error:
        root_error=error
    from safeshift.fulltrain.ct1_development_custody import export_journal
    from safeshift.pilot.artifacts import export,verify_archive
    export_started=time.monotonic()
    cutoff=cell_started+5400 if export_deadline is None else min(export_deadline,cell_started+5400)
    export_status='PARTIAL_OR_FAILED'
    def note(error):
        return type(error).__name__+':'+str(error)[:500]
    try:
        if root_error is None:
            try:
                with supervision.parent_deadline(cutoff,'development_export'):
                    archive=safe(Path(cfg['journal']).parent,cfg['attempt_id']+'-journal.zip')
                    digest=export_journal(cfg['journal'],profile,archive)
                    publish_slot(Path(cfg['journal']).parent/'ct1-development-parent.v2.json',
                        dict(schema='ct1-development-parent-v2',archive=archive.name,archive_sha256=digest,
                             profile_sha256=sha256(json_bytes(profile)),collection='REQUIRES_OPERATOR_TERMINAL_RECONCILIATION'))
            except BaseException as error:
                root_error=error;export_errors.append(note(error))
        # Diagnostics are exportable even when the journal cannot be verified.
        # This capsule establishes no process closure, admission or model result.
        with supervision.parent_deadline(cutoff,'development_operational_export'):
            operation=safe(Path(cfg['journal']).parent,'operations/'+cfg['attempt_id'])
            if not operation.is_dir():raise FileNotFoundError('DEVELOPMENT_OPERATIONAL_MISSING')
            files=[];total=0
            for path in operation.rglob('*'):
                safe(operation,path.relative_to(operation).as_posix())
                if not path.is_file() and not path.is_dir():
                    raise ValueError('DEVELOPMENT_OPERATIONAL_NONREGULAR')
                files.append(path);total+=path.stat().st_size if path.is_file() else 0
                if len(files)>2048 or total>128*2**20:
                    raise ValueError('DEVELOPMENT_OPERATIONAL_BOUND')
            capsule=safe(Path(cfg['journal']).parent,cfg['attempt_id']+'-operations.zip')
            export(operation,capsule);verify_archive(capsule)
            if root_error is None:export_status='COMPLETE'
    except BaseException as error:
        export_errors.append(note(error))
        if root_error is None:root_error=error
    finally:
        try:
            with supervision.parent_deadline(min(cell_started+5400,time.monotonic()+1),'development_export_receipt'):
                publish_slot(safe(Path(cfg['journal']).parent,cfg['attempt_id']+'-export-timing.json'),dict(
                    status=export_status,export_ms=round((time.monotonic()-export_started)*1000),cutoff=cutoff,
                    inclusive_cell_wall_ms=round((time.monotonic()-cell_started)*1000),
                    root_error=note(root_error) if root_error is not None else None,export_errors=export_errors))
        except BaseException:
            if root_error is None:raise
            # Deadline/ENOSPC may also prevent this receipt; retain the first error.
    if root_error is not None:raise root_error
    return result


def checkpoint_input(input_root,repo):
    """Find one pinned snapshot in flat/account-qualified Inputs, without a local sidecar.

    A historical receipt is checked if present, but is never manufactured or used
    as proof of current shard bytes. Full weight hashing stays at native load.
    """
    from safeshift.candidates.train_inputs import mounts
    from safeshift.candidates.source import snapshot_stat
    from safeshift.fulltrain import qwen
    from safeshift.ct1_pilot import read_regular
    base=Path(input_root).absolute();pin=qwen.reference(repo)
    candidates=[];markers=[]
    # Reuse existing bounded mount enumeration with the older direct reader's
    # layout: input/<slug> or input/datasets/<account>/<slug>.
    for parent in (base,*base.parents):snapshot_stat(parent,directory=True)
    for folder in (base,*mounts(base)):
        for parent in (folder,*folder.parents):snapshot_stat(parent,directory=True)
        snapshot=safe(folder,pin['model']['revision'])
        if snapshot.exists():candidates.append(snapshot)
        marker=safe(folder,'checkpoint-receipt.json')
        if marker.exists():markers.append(marker)
    if len(markers)>1:raise ValueError('DUPLICATE_CHECKPOINT_RECEIPT')
    if markers:
        marker=markers[0];receipt=strict_json(read_regular(marker,16384))
        expected={r['path']:r.get('sha256',r['expected_hash']) for r in pin['snapshot_files']}
        if receipt!={'deserialized_weights':False,'files':expected,'model':pin['model'],'weight_bytes_verified':True}:
            raise ValueError('DEVELOPMENT_CHECKPOINT_RECEIPT')
        if not (marker.parent/pin['model']['revision']).is_dir():
            raise ValueError('DEVELOPMENT_CHECKPOINT_DIRECTORY')
    if len(candidates)!=1:raise ValueError('MISSING_OR_DUPLICATE_CHECKPOINT_SNAPSHOT')
    snapshot=candidates[0]
    if markers and snapshot.parent!=markers[0].parent:raise ValueError('DEVELOPMENT_CHECKPOINT_RECEIPT')
    qwen.verify_snapshot(snapshot,repo=repo,weights=False,permit_unread_weights=True)
    return snapshot


def _discover_config(profile,profile_path,mode,input_root='/kaggle/input',working='/kaggle/working',scratch_root='/tmp',attempt_id=None,input_binding=None,plan_raw=None):
    from uuid import uuid4
    from safeshift.evaluation.ct1_development_release import unique_marker,input_preflight,IMAGE_MARKER
    from safeshift.fulltrain import qwen
    from safeshift import ct1_prebuilt
    repo=Path(profile_path).parent
    input_preflight(input_root,profile if input_binding is None else input_binding)
    data=unique_marker(input_root,IMAGE_MARKER).parent
    software=unique_marker(input_root,'fresh_qwen_software.json')
    # Historical wheelhouse exact identity, not an invented current mount/version.
    software_sha='f5af28b0d7b77b30a88732d2416b9216435bd1328e7d1aa336b753d3817820cc'
    lock=strict_json(checked(software.read_bytes(),software_sha))['runtime_lock']
    runtime=unique_marker(input_root,'ct1_cpu_runtime.json',sibling=ct1_prebuilt.TRANSPORT).parent
    ct1_prebuilt.read_input(runtime,repo)
    checkpoint=checkpoint_input(input_root,repo)
    attempt='ct1-dev80-'+uuid4().hex[:12] if attempt_id is None else attempt_id
    if not __import__('re').fullmatch(r'ct1-qualification-[a-f0-9]{12}|ct1-dev80-[a-f0-9]{12}',attempt):
        raise ValueError('DEVELOPMENT_ATTEMPT_ID')
    job=Path(working)/attempt;job.mkdir(exist_ok=False)
    journal=job/'journal'
    if mode in ('development','continuation'):
        # Discovery alone never certifies a terminal parent or grants another job.
        parent=unique_marker(input_root,'ct1-development-parent.v2.json')
        collection=unique_marker(input_root,'ct1-development-collection.v2.json')
        parent_value=strict_json(parent.read_bytes())
        if (parent_value['schema']!='ct1-development-parent-v2'
                or parent_value['profile_sha256']!=sha256(json_bytes(profile))):
            raise ValueError('DEVELOPMENT_PARENT_MARKER')
        from safeshift.fulltrain.ct1_development_custody import restore_journal
        restore_journal(safe(parent.parent,parent_value['archive']),parent_value['archive_sha256'],journal,profile,
                        collection.read_bytes(),sha256(collection.read_bytes()))
        if mode=='development':
            jobs=measured_jobs(journal,profile)
            if len(jobs)!=1 or jobs[0]['phase']!='qualification' or jobs[0]['qualification']['measured_calls']!=3:
                raise ValueError('DEVELOPMENT_REQUIRES_COLLECTED_QUALIFICATION')
        from safeshift.fulltrain.ct1_development_budget import admit_budget
        from safeshift.fulltrain.ct1_successor_run import read_slot_record
        from safeshift.ct1_pilot import read_regular
        jobs=measured_jobs(journal,profile)
        if not jobs or jobs[0]['phase']!='qualification':raise ValueError('DEVELOPMENT_QUALIFICATION_BUDGET_REQUIRED')
        measured={s.arm:strict_json(read_slot_record(journal/'qualification'/jobs[0]['attempt_id']/f'{s.ordinal:03}','raw.json'))['cost']['generate_ms']
                  for s in journal_state(journal,profile)[:3]}
        budget_marker=unique_marker(input_root,'ct1-development-budget.v1.json')
        remaining={a:0 for a in ('A','D','F')}
        for slot in control.pending_slots(journal_state(journal,profile),journal/'calls'):remaining[slot.arm]+=1
        admit_budget(strict_json(read_regular(budget_marker,65536)),jobs,measured,
            collection_sha256=sha256(collection.read_bytes()),profile_sha256=sha256(json_bytes(profile)),remaining_slots=remaining)
    else:initialize(journal,profile,(data/'plan.json').read_bytes() if plan_raw is None else plan_raw)
    import tempfile
    scratch_root=Path(scratch_root).absolute();safe(scratch_root.parent,scratch_root.name)
    if scratch_root.is_relative_to(Path(working).absolute()) or Path(working).absolute().is_relative_to(scratch_root):
        raise ValueError('DEVELOPMENT_SCRATCH_OUTPUT_SEPARATION')
    scratch=Path(tempfile.mkdtemp(prefix=attempt+'-',dir=scratch_root));info=scratch.stat()
    kind=profile.get('qualification_release_kind')
    envelope_path=(repo/'qualification-envelope.v8.json' if kind=='OWNER_UNCAPPED_V8'
                   else repo/'qualification-envelope.v7.json' if kind=='OWNER_UNCAPPED_V7'
                   else repo/'qualification-envelope.v6.json' if kind=='OWNER_UNCAPPED_V6'
                   else repo/'qualification-envelope.v5.json' if kind=='OWNER_UNCAPPED_V5'
                   else data/'offline-envelope.json')
    return dict(repo=str(repo),journal=str(journal),scratch=str(scratch),scratch_identity=[info.st_dev,info.st_ino],images=str(data/'images'),
        envelope=str(envelope_path),runtime=str(runtime),software=str(software.parent),
        software_sha256=software_sha,checkpoint=str(checkpoint),lock=lock,drivers=['580.178.04'],
        mode=mode,attempt_id=attempt,profile=str(profile_path))


def main(argv=None):
    from argparse import ArgumentParser
    p=ArgumentParser(description=__doc__)
    p.add_argument('--mode',required=True,choices=('qualification','development','continuation','setup','probe','worker','finalize'))
    p.add_argument('--config');p.add_argument('--profile',required=True)
    p.add_argument('--deadline',type=float);p.add_argument('--cell-started',type=float)
    p.add_argument('--loaded-fd',type=int);p.add_argument('--loaded-by',type=float)
    args=p.parse_args(argv)
    require_native_release()  # Before reading config, creating jobs, importing Torch or any native effect.
    profile=strict_json(Path(args.profile).read_bytes())
    cfg=strict_json(Path(args.config).read_bytes()) if args.config else _discover_config(profile,args.profile,args.mode)
    if args.mode in ('setup','probe','worker'):
        return _phase(args.mode,cfg,profile,args.deadline,args.loaded_fd,args.loaded_by)
    if args.mode=='finalize':return reconstruct(cfg['journal'],profile)
    return _supervise(cfg,profile,args.cell_started)


if __name__=='__main__':main()
