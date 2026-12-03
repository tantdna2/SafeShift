"""Versioned qualification-only release. No development, retry or old grants.

The exact audited notebook's embedded profile is the outer integrity anchor.
A Root-verified receipt must be byte-pinned there after actual rights review;
hashes authenticate bytes, not legal truth. Current packages carry no such pin.
Synthetic receipts exercise format/scope only and are never release evidence.
"""
from argparse import ArgumentParser
import json
from pathlib import Path
import re
import time

from safeshift.ct1_pilot import read_regular
from safeshift.data.saved_reports import checked,json_bytes,sha256
from safeshift.fulltrain.ct1_run import publish_slot
from safeshift.fulltrain import ct1_development_live as live
from safeshift.pilot.artifacts import safe

RELEASE_MARKER='ct1-qualification-release.v1.json'
DISCOVERY_EVIDENCE_ROOT=Path('/kaggle/working')


def authority(profile,plan_raw,receipt_raw):
    if profile.get('qualification_release_kind') is not None:
        from safeshift.fulltrain import ct1_qualification_recovery as recovery
        if profile['qualification_release_kind']!=recovery.KIND:raise PermissionError('QUALIFICATION_RELEASE_KIND')
        return recovery.authority(profile,plan_raw,receipt_raw)
    pin=profile.get('qualification_release_sha256')
    if (type(pin) is not str or not re.fullmatch('[a-f0-9]{64}',pin)
            or profile.get('qualification_scope')!='ONE_JOB_FIRST_IMAGE_THREE_ADF_ONLY'):
        raise PermissionError('QUALIFICATION_BLOCKED_NO_VERIFIED_RELEASE_PIN')
    value=json.loads(checked(receipt_raw,pin))
    slots=live.admit(plan_raw,plan_sha256=profile['plan_sha256'],source_commit=profile['source_commit'])
    scope=dict(source_commit=profile['source_commit'],plan_sha256=profile['plan_sha256'],
        implementation_sha256=profile['implementation_sha256'],envelope_sha256=profile['envelope_sha256'],
        image_sha256=slots[0].image_sha256,case_id=slots[0].case_id,arms=['A','D','F'],
        jobs=1,max_calls=3,job_seconds=5400,total_campaign_jobs=4,mode='qualification',no_retry=True,
        platform='PRIVATE_KAGGLE_OWNER_UI',asset_plan_sha256=profile['asset_binding']['plan_sha256'],uploaded_asset_images=80)
    if (set(value)!={'schema','attempt_id','scope','evidence','prior_attempts'}
            or value['schema']!='ct1-qualification-release-v1' or value['scope']!=scope
            or not re.fullmatch(r'ct1-qualification-[a-f0-9]{12}',value['attempt_id'])
            or value['prior_attempts']!=[]):
        raise PermissionError('QUALIFICATION_SCOPE_OR_CONSUMED_HISTORY')
    evidence=value['evidence']
    if set(evidence)!={'rights','exact_source_audit','owner_run_authority','operator_history'}:
        raise PermissionError('QUALIFICATION_EVIDENCE_SET')
    for name,status in dict(rights='OWNER_SCOPE_GRANTED_NO_CONCRETE_EXTERNAL_PROHIBITION_ESTABLISHED',exact_source_audit='PASS',
                            owner_run_authority='ONE_JOB_THREE_ADF_CALLS',operator_history='LOCAL_NEW_RELEASE_NO_PRIOR_CONSUMED_PROVIDER_UNQUERIED').items():
        row=evidence[name]
        if (set(row)!={'status','reference','receipt_sha256'} or row['status']!=status
                or type(row['reference']) is not str or not row['reference'].strip()
                or not re.fullmatch('[a-f0-9]{64}',row['receipt_sha256'])):
            raise PermissionError('QUALIFICATION_MISSING_EVIDENCE:'+name)
    return value,slots


def discovery_failure(error,attempt,profile):
    """Best-effort bounded pre-native custody; never invent a journal admission."""
    import hashlib
    if not DISCOVERY_EVIDENCE_ROOT.is_dir():raise ValueError('QUALIFICATION_DISCOVERY_EVIDENCE_ROOT_MISSING')
    target=safe(DISCOVERY_EVIDENCE_ROOT,'qualification-discovery-failure-'+attempt+'.json')
    publish_slot(target,dict(schema='ct1-qualification-discovery-failure-v1',attempt_id=attempt,
        source_commit=profile['source_commit'],release_sha256=profile['qualification_release_sha256'],
        phase='DISCOVERY_BEFORE_SUPERVISION',error_type=type(error).__name__,errno=getattr(error,'errno',None),
        message_sha256=hashlib.sha256(str(error).encode()).hexdigest(),model_calls=0,
        journal_admission='UNVERIFIED_DISCOVERY_DID_NOT_RETURN_CONFIG',provider_job_refund=False))


def filesystem_preflight(working,scratch,operation):
    """Same-job pre-load atomic no-replace proof on actual target filesystems."""
    import tempfile
    from safeshift.fulltrain.ct1_development_custody import publish_directory
    proofs=[]
    for base in (Path(working),Path(scratch)):
        try:
            with tempfile.TemporaryDirectory(prefix='qualification-fs-',dir=base) as name:
                root=Path(name);source=root/'source';source.mkdir()
                with (source/'proof').open('wb') as stream:
                    stream.write(b'fsync-proof');stream.flush();__import__('os').fsync(stream.fileno())
                target=root/'target';target.mkdir()
                try:publish_directory(source,target)
                except FileExistsError:pass
                else:raise ValueError('QUALIFICATION_ATOMIC_OVERWRITE')
                target.rmdir();publish_directory(source,target)
                if (target/'proof').read_bytes()!=b'fsync-proof':raise ValueError('QUALIFICATION_ATOMIC_READBACK')
                proofs.append(dict(filesystem_device=base.stat().st_dev,atomic_noreplace='PASS'))
        except Exception as error:
            publish_slot(Path(operation)/'qualification-filesystem-failure.json',dict(
                completed_proofs=proofs,status='FAILED_PRE_MODEL',error_type=type(error).__name__,
                errno=getattr(error,'errno',None),message=str(error)[:500],model_calls=0))
            raise
    publish_slot(Path(operation)/'qualification-filesystem.json',dict(proofs=proofs,model_calls=0))


def _phase(mode,cfg,profile,deadline,loaded_fd=None,loaded_by=None):
    if cfg['mode']!='qualification':raise PermissionError('QUALIFICATION_ONLY')
    if mode=='probe':filesystem_preflight(Path(cfg['journal']).parent,Path(cfg['scratch']),Path(cfg['operation']))
    if mode=='worker':
        from scripts.run_ct1_native_pilot import require_closed_phase
        require_closed_phase(Path(cfg['operation']),'probe')
        proof=json.loads(read_regular(Path(cfg['operation'])/'qualification-filesystem.json',65536))
        if (proof.get('model_calls')!=0 or len(proof.get('proofs',[]))!=2
                or any(p.get('atomic_noreplace')!='PASS' for p in proof['proofs'])):
            raise ValueError('QUALIFICATION_FILESYSTEM_PROOF_REQUIRED')
    return live._phase(mode,cfg,profile,deadline,loaded_fd,loaded_by)


def main(argv=None):
    p=ArgumentParser(description=__doc__)
    p.add_argument('--mode',required=True,choices=('qualification','setup','probe','worker'))
    p.add_argument('--profile',required=True);p.add_argument('--config')
    p.add_argument('--cell-started',type=float);p.add_argument('--deadline',type=float)
    p.add_argument('--loaded-fd',type=int);p.add_argument('--loaded-by',type=float)
    a=p.parse_args(argv);profile_path=Path(a.profile)
    profile=json.loads(read_regular(profile_path,2*2**20))
    # Stop before private Inputs or config/scratch/jobs when no actual release.
    if profile.get('qualification_release_sha256') is None:
        raise PermissionError('QUALIFICATION_BLOCKED_NO_VERIFIED_RELEASE_PIN')
    from safeshift.evaluation.ct1_development_release import unique_marker,IMAGE_MARKER
    image_marker=unique_marker('/kaggle/input',IMAGE_MARKER)
    from safeshift.fulltrain import ct1_qualification_recovery as recovery
    recovering=profile.get('qualification_release_kind')==recovery.KIND
    release_marker=unique_marker('/kaggle/input',recovery.MARKER if recovering else RELEASE_MARKER)
    plan_raw=checked(read_regular(profile_path.parent/'qualification-plan.json',65536),profile['plan_sha256'])
    asset_raw=checked(read_regular(image_marker.parent/'plan.json',65536),profile['asset_binding']['plan_sha256'])
    old=json.loads(asset_raw);new=json.loads(plan_raw)
    if {k:v for k,v in old.items() if k!='source_commit'}!={k:v for k,v in new.items() if k!='source_commit'}:
        raise ValueError('QUALIFICATION_UNCHANGED_COHORT_REQUIRED')
    release,slots=authority(profile,plan_raw,read_regular(release_marker,65536))
    if recovering:
        history_raw=read_regular(profile_path.parent/recovery.HISTORY,65536)
        checked(history_raw,profile['qualification_recovery_history_sha256'])
        if json_bytes(release['prior_attempts'])!=history_raw:raise PermissionError('QUALIFICATION_RECOVERY_HISTORY_FILE')
    if a.mode=='qualification':
        live.control.deadlines(a.cell_started,time.monotonic())
        try:
            cfg=live._discover_config(profile,a.profile,'qualification',attempt_id=release['attempt_id'],
                                     input_binding=profile['asset_binding'],plan_raw=plan_raw)
        except Exception as error:
            try:discovery_failure(error,release['attempt_id'],profile)
            except Exception:pass  # Missing/full target FS must not mask the original discovery failure.
            raise
        publish_slot(Path(cfg['journal']).parent/'qualification-admission.json',
            dict(release_sha256=profile['qualification_release_sha256'],attempt_id=release['attempt_id'],
                 required_stop_session=True,collection_status='PENDING_OPERATOR_TERMINAL_AND_STOP_SESSION',
                 provider_budget=recovery.budget() if recovering else None))
        result=live._supervise(cfg,profile,a.cell_started,launcher='scripts/run_ct1_qualification.py',export_deadline=a.cell_started+5385)
        jobs=live.measured_jobs(cfg['journal'],profile)
        if len(jobs)!=1 or jobs[0]['qualification']['consumed_calls']>3:raise ValueError('QUALIFICATION_CALL_OR_JOB_CAP')
        publish_slot(Path(cfg['journal']).parent/'qualification-status.json',
            dict(jobs=jobs,expected_calls=3,complete=jobs[0]['qualification']['measured_calls']==3,
                 collection='NOT_COLLECTED_REQUIRES_OPERATOR_STOP_SESSION_RECEIPT',development='NOT_GRANTED',
                 provider_budget=recovery.budget() if recovering else None))
        return result
    cfg=json.loads(read_regular(Path(a.config),65536))
    if cfg.get('attempt_id')!=release['attempt_id']:raise PermissionError('QUALIFICATION_PHASE_IDENTITY')
    journal=Path(cfg['journal']);rows=sorted((journal/'admissions').iterdir())
    operation=journal.parent/'operations'/release['attempt_id']
    if (Path(cfg['operation']).absolute()!=operation.absolute() or Path(cfg['repo']).absolute()!=profile_path.parent.absolute()
            or Path(cfg['images']).absolute()!=(image_marker.parent/'images').absolute()
            or cfg.get('mode')!='qualification'):
        raise PermissionError('QUALIFICATION_PHASE_PATH_BINDING')
    if len(rows)!=1 or rows[0].name!='001' or (rows[0]/'closure.json').exists():
        raise PermissionError('QUALIFICATION_PHASE_JOB_RESERVATION')
    reservation=json.loads(read_regular(rows[0]/'reservation.json',65536))
    if (reservation['attempt_id']!=release['attempt_id'] or reservation['mode']!='qualification'
            or reservation['binding_sha256']!=sha256(json_bytes(live.binding(profile)))):
        raise PermissionError('QUALIFICATION_PHASE_RESERVATION_IDENTITY')
    import math
    if (type(a.deadline) not in (int,float) or not math.isfinite(a.deadline)
            or not time.monotonic()<a.deadline<=reservation['job_deadline']-125):
        raise PermissionError('QUALIFICATION_PHASE_DEADLINE')
    live.journal_state(journal,profile)
    # A failed or unknown phase entry is never retried, even with zero calls.
    publish_slot(operation/('qualification-'+a.mode+'-entry.json'),dict(
        attempt_id=release['attempt_id'],release_sha256=profile['qualification_release_sha256'],mode=a.mode,
        automatic_retry=False))
    return _phase(a.mode,cfg,profile,a.deadline,a.loaded_fd,a.loaded_by)
