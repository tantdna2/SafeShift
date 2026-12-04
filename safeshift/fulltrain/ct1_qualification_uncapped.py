"""V3 Owner-only qualification; uncapped aggregate count is not automatic retry.

The source-pinned history snapshot is the complete observed history for this
release, not a job-count ceiling. Future observations require a new reviewed
snapshot/source/release; no caller can erase or append invented provider facts.
"""
from argparse import ArgumentParser
import math
from pathlib import Path
import re
import time

from safeshift.ct1_pilot import read_regular
from safeshift.data.saved_reports import checked, json_bytes, sha256, strict_json
from safeshift.evaluation.ct1_successor_contract import ROOT, checked_contract
from safeshift.fulltrain import ct1_development_live as live
from safeshift.fulltrain import ct1_qualification_release as old
from safeshift.fulltrain.ct1_run import publish_slot, read_controller_record

KIND='OWNER_UNCAPPED_V3'
SCHEMA='ct1-qualification-owner-uncapped-release-v3'
MARKER='ct1-qualification-owner-uncapped-release.v3.json'
HISTORY='qualification-history.v3.json'
AUDIT='qualification-audit.v3.json'
REPORT='qualification-independent-report.v3.json'
SNAPSHOT='configs/ct1_e2/qualification_history_snapshot.v3.json'
AMENDMENT='docs/research/OWNER_CT1_QUALIFICATION_UNCAPPED_20261203.md'
REF='nguynanhtn/safeshift-ct1-qualification-only-20261203'
INPUTS=['nguynanhtn/ct1-qualification-source-20261203/3',
        'nguynanhtn/ct1-development80-assets-20261203/1',
        'nguynanhtn/ct1-qwen-checkpoint/1','nguynanhtn/ct1-qwen-software/1',
        'nguynanhtn/ct1-qwen-cpu-runtime/1']
SCOPE='ONE_JOB_FIRST_IMAGE_THREE_ADF_ONLY'
WRITER_SESSION='c78b5b69-29cf-4b67-ad42-12a8e5944643'
REPAIR='docs/research/OWNER_CT1_V9_REPAIR_20261204.md'
FORMAT_REPAIR='docs/research/OWNER_CT1_F_SCHEMA_REPAIR_20261204.md'
TRUNCATION_REPAIR='docs/research/OWNER_CT1_F_TRUNCATION_REPAIR_20261204.md'
REFERENCE_REPAIR='docs/research/OWNER_CT1_F_REFERENCE_REPAIR_20261204.md'
DOMAIN_WIRE_REPAIR='docs/research/OWNER_CT1_F_DOMAIN_WIRE_REPAIR_20261204.md'


def contract_for(profile):
    rv=route(profile)['version']
    version=5 if rv==8 else 4 if rv==7 else 3 if rv==6 else 2 if rv==5 else 1
    deny(profile.get('successor_contract_version',1)==version,'CONTRACT_VERSION')
    return checked_contract(version=version)


def route(profile=None, *, version=3):
    if profile is not None:
        kind=profile.get('qualification_release_kind')
        deny(kind in ('OWNER_UNCAPPED_V3','OWNER_UNCAPPED_V4','OWNER_UNCAPPED_V5','OWNER_UNCAPPED_V6','OWNER_UNCAPPED_V7','OWNER_UNCAPPED_V8'),'ROUTE_KIND')
        version=int(kind[-1])
    deny(type(version) is int and version in (3,4,5,6,7,8),'ROUTE_VERSION')
    return dict(version=version,kind=f'OWNER_UNCAPPED_V{version}',
        schema=f'ct1-qualification-owner-uncapped-release-v{version}',
        marker=f'ct1-qualification-owner-uncapped-release.v{version}.json',
        history=f'qualification-history.v{version}.json',audit=f'qualification-audit.v{version}.json',
        report=f'qualification-independent-report.v{version}.json',
        snapshot=f'configs/ct1_e2/qualification_history_snapshot.v{version}.json',
        inputs=[INPUTS[0].rsplit('/',1)[0]+f'/{version}',*INPUTS[1:]])

def deny(condition,message):
    if not condition:raise PermissionError('QUALIFICATION_UNCAPPED_'+message)

def bounded_json(raw):
    deny(type(raw) is bytes and len(raw)<=2*2**20,'RECORD_BOUND')
    return strict_json(raw)

def pinned(repo,profile,name):
    deny(name in profile['source_sha256'],'UNSEALED_RECORD')
    return checked(read_regular(Path(repo)/name,2*2**20),profile['source_sha256'][name])

def history(raw,*,repo=ROOT,profile=None,version=3):
    r=route(profile,version=version)
    value=bounded_json(raw)
    anchor=bounded_json(read_regular(Path(repo)/r['snapshot'],2*2**20) if profile is None else pinned(repo,profile,r['snapshot']))
    deny(json_bytes(value)==json_bytes(anchor),'FULL_OBSERVED_HISTORY_REQUIRED')
    deny(type(value) is dict and value['schema']==f"ct1-qualification-history-snapshot-v{r['version']}"
         and value['provider_ref']==REF and type(value['kernel_id']) is int and value['kernel_id']==149294497,'HISTORY_IDENTITY')
    versions=[]
    for row in value['records']:
        deny(type(row['version']) is int and row['version']>0 and row['provider_ref']==REF
             and type(row['kernel_id']) is int and row['kernel_id']==149294497,'HISTORY_VERSION')
        deny(row['status'] in ('ERROR','COMPLETE','CANCEL_ACKNOWLEDGED') and row['refund'] is False,'HISTORY_TERMINAL')
        deny(type(row['reserved_seconds']) is int and row['reserved_seconds']==5400,'HISTORY_RESERVATION')
        versions.append(row['version'])
    deny(versions==sorted(set(versions)) and versions,'HISTORY_DUPLICATE_OR_EMPTY')
    return value

def budget(snapshot):
    # Descriptive preserved reservations, never measured allocation/billing.
    return dict(aggregate_job_count_policy='OWNER_UNCAPPED',aggregate_job_count_limit=None,
                observed_prior_records=len(snapshot['records']),new_owner_jobs=1,
                per_job_seconds=5400,automatic_retry=False,refund=False)


def finish_qualification(cfg, jobs, snapshot, result):
    """Called only AFTER supervisor closure and both evidence exports.

    Export COMPLETE describes custody, never qualification success. Preserve the
    phase cause in the status and exception; do not relabel calls or retry.
    """
    deny(len(jobs)==1 and jobs[0]['qualification']['consumed_calls']<=3,'ONE_LOCAL_JOB_CALL_CAP')
    operation=Path(cfg['journal']).parent/'operations'/cfg['attempt_id']
    phases=bounded_json(read_controller_record(operation,'phase-status.json'))
    failure=phases['failure']
    complete=jobs[0]['qualification']['measured_calls']==3 and failure is None
    verdict=None
    if snapshot.get('schema') in ('ct1-qualification-history-snapshot-v5','ct1-qualification-history-snapshot-v6','ct1-qualification-history-snapshot-v7','ct1-qualification-history-snapshot-v8'):
        verdict=output_contract_verdict(cfg)
        if not all(v=='SUCCESS' for v in verdict.values()):
            failure=failure or 'REQUIRED_OUTPUT_CONTRACT_INVALID'
            complete=False
    publish_slot(Path(cfg['journal']).parent/'qualification-status.json',dict(
        jobs=jobs,expected_calls=3,complete=complete,status='PASS' if complete else 'FAIL',
        failure=failure,**({} if verdict is None else dict(output_contract=verdict,
            transport_complete=jobs[0]['qualification']['measured_calls']==3 and phases['failure'] is None,
            semantic_visual_utility='NOT_ESTABLISHED')),
        collection='NOT_COLLECTED_REQUIRES_OPERATOR_STOP_SESSION_RECEIPT',
        development='NOT_GRANTED',provider_budget=budget(snapshot)))
    if not complete:
        raise RuntimeError('QUALIFICATION_INCOMPLETE_AFTER_EXPORT: '+
                           (failure or 'MEASURED_CALLS_'+str(jobs[0]['qualification']['measured_calls'])+'_OF_3'))
    return result


def output_contract_verdict(cfg):
    """Strict syntax/contract only, read after durable raw and both exports."""
    from safeshift.fulltrain.ct1_successor_run import read_slot_record
    from safeshift.evaluation.ct1_successor import parse_facts
    from safeshift.fulltrain.qwen_semantics import parse_classification
    profile=bounded_json(read_regular(Path(cfg['profile']),2*2**20))
    contract=contract_for(profile) if profile.get('qualification_release_kind') is not None else checked_contract(version=profile.get('successor_contract_version',1))
    slots=live.journal_state(cfg['journal'],profile)[:3]
    result={}
    for slot in slots:
        sample=Path(cfg['journal'])/'qualification'/cfg['attempt_id']/f'{slot.ordinal:03}'
        if not (sample/'raw.json').exists():result[slot.arm]='NOT_RETURNED';continue
        raw=bounded_json(read_slot_record(sample,'raw.json'))['raw_text']
        result[slot.arm]=(parse_facts(raw.encode(),version=contract.version).status if slot.arm=='F' else parse_classification(raw).status)
    deny(set(result)=={'A','D','F'},'OUTPUT_ARMS')
    return result

def profile_binding(profile):
    # Root adds only the receipt pin after independent audit: no source SHA cycle.
    return sha256(json_bytes({k:v for k,v in profile.items() if k!='qualification_release_sha256'}))

def preflight(repo,profile,profile_sha256):
    r=route(profile)
    checked(json_bytes(profile),profile_sha256)
    deny(profile.get('schema')=='ct1-development-release-v2' and profile.get('release')=='NOT_GRANTED'
         and profile.get('qualification_release_kind')==r['kind'] and profile.get('qualification_scope')==SCOPE,'PROFILE_KIND')
    deny(profile.get('job_cap') is None and profile.get('aggregate_job_count_policy')=='OWNER_UNCAPPED'
         and type(profile.get('job_wall_seconds')) is int and profile['job_wall_seconds']==5400
         and type(profile.get('images')) is int and profile['images']==80
         and type(profile.get('slots')) is int and profile['slots']==240,'PROFILE_CAPS')
    deny(profile.get('qualification_dataset_sources')==r['inputs'],'INPUT_VERSIONS')
    deny(type(profile.get('source_commit')) is str and re.fullmatch('[a-f0-9]{40}',profile['source_commit']),'SOURCE_COMMIT')
    for name in profile['source_sha256']:pinned(repo,profile,name)
    deny(profile['implementation_sha256']==contract_for(profile).implementation_sha256,'IMPLEMENTATION')
    snapshot=history(pinned(repo,profile,r['snapshot']),repo=repo,profile=profile)
    deny(sha256(pinned(repo,profile,AMENDMENT))==snapshot['amendment_sha256']==profile.get('qualification_owner_amendment_sha256'),'AMENDMENT')
    deny(profile.get('qualification_history_sha256')==sha256(json_bytes(snapshot)),'HISTORY_PIN')
    if r['version']>=4:
        deny(profile.get('qualification_writer_session')==snapshot['writer_session']
             and re.fullmatch('[a-f0-9-]{36}',snapshot['writer_session']) is not None,'WRITER_IDENTITY')
        repair_doc=DOMAIN_WIRE_REPAIR if r['version']==8 else REFERENCE_REPAIR if r['version']==7 else TRUNCATION_REPAIR if r['version']==6 else FORMAT_REPAIR if r['version']==5 else REPAIR
        deny(sha256(pinned(repo,profile,repair_doc))==snapshot['repair_instruction_sha256'],'REPAIR_INSTRUCTION')
    if r['version'] in (5,6,7,8):
        v=r['version'];c=contract_for(profile)
        raw=checked(read_regular(Path(repo)/f'qualification-envelope.v{v}.json',2*2**20),profile['envelope_sha256'])
        deny(sha256(raw)==profile.get('qualification_envelope_sha256'),'ENVELOPE_BINDING')
        receipt=checked(read_regular(Path(repo)/f'qualification-tokenizer-evidence.v{v}.json',2*2**20),profile['qualification_tokenizer_evidence_sha256'])
        cpu=bounded_json(receipt)
        deny(bounded_json(raw)['source_receipt_sha256']==sha256(receipt)
             and cpu['prompt_sha256']==c.runtime()['prompt_sha256']
             and cpu['model_calls']==0 and cpu['weights_loaded'] is False
             and (v<6 or cpu.get('facts_parser')==c.facts_parser),'TOKENIZER_EVIDENCE')
    return dict(status='CONDITIONAL_CPU_SOURCE_VERIFIED_NOT_AUTHORITY',model_calls=0,source_commit=profile['source_commit'],source_files=len(profile['source_sha256']))

def scope(profile,slots,snapshot):
    return dict(source_commit=profile['source_commit'],plan_sha256=profile['plan_sha256'],
        implementation_sha256=profile['implementation_sha256'],envelope_sha256=profile['envelope_sha256'],
        image_sha256=slots[0].image_sha256,case_id=slots[0].case_id,arms=['A','D','F'],jobs=1,
        max_calls=3,job_seconds=5400,mode='qualification',no_retry=True,development=False,continuation=False,test=False,
        platform='PRIVATE_KAGGLE_OWNER_UI',asset_plan_sha256=profile['asset_binding']['plan_sha256'],uploaded_asset_images=80,
        history_sha256=profile['qualification_history_sha256'],owner_amendment_sha256=snapshot['amendment_sha256'],
        provider_budget=budget(snapshot),dataset_sources=route(profile)['inputs'],profile_binding_sha256=profile_binding(profile))

def authority(profile,plan_raw,receipt_raw,history_raw,audit_raw,*,repo=ROOT):
    r=route(profile);version=r['version']
    pin=profile.get('qualification_release_sha256')
    deny(type(pin) is str and re.fullmatch('[a-f0-9]{64}',pin),'NO_VERIFIED_RELEASE_PIN')
    preflight(repo,profile,sha256(json_bytes(profile)))
    snapshot=history(checked(history_raw,profile['qualification_history_sha256']),repo=repo,profile=profile)
    value=bounded_json(checked(receipt_raw,pin))
    deny(type(value) is dict and set(value)=={'schema','attempt_id','scope','audit_sha256','prior_history_sha256','owner_amendment_sha256'},'RECEIPT_FIELDS')
    deny(value['schema']==r['schema'],'RECEIPT_SCHEMA')
    attempt=value['attempt_id']
    deny(type(attempt) is str and re.fullmatch('ct1-qualification-[a-f0-9]{12}',attempt)
         and attempt not in {r['attempt_id'] for r in snapshot['records']},'NEW_ATTEMPT')
    slots=live.admit(plan_raw,plan_sha256=profile['plan_sha256'],source_commit=profile['source_commit'])
    deny(json_bytes(value['scope'])==json_bytes(scope(profile,slots,snapshot)),'EXACT_SCOPE')
    deny(value['prior_history_sha256']==profile['qualification_history_sha256']
         and value['owner_amendment_sha256']==snapshot['amendment_sha256'],'RECEIPT_HISTORY_AMENDMENT')
    audit=bounded_json(checked(audit_raw,value['audit_sha256']))
    expected=dict(schema=f'ct1-qualification-independent-audit-binding-v{version}',verdict='PASS_FOR_ONE_OWNER_QUALIFICATION_PREPARATION',
        source_commit=profile['source_commit'],profile_binding_sha256=profile_binding(profile),
        plan_sha256=profile['plan_sha256'],history_sha256=profile['qualification_history_sha256'],attempt_id=attempt)
    deny(type(audit) is dict and set(audit)==set(expected)|{'auditor_session','report_reference','report_sha256'},'AUDIT_FIELDS')
    deny(json_bytes({k:audit[k] for k in expected})==json_bytes(expected),'AUDIT_BINDING')
    deny(type(audit['auditor_session']) is str and re.fullmatch('[a-f0-9-]{36}',audit['auditor_session'])
         and audit['auditor_session'] not in {WRITER_SESSION,profile.get('qualification_writer_session')},'INDEPENDENT_AUDITOR')
    deny(audit['report_reference']==r['report']
         and type(audit['report_sha256']) is str and re.fullmatch('[a-f0-9]{64}',audit['report_sha256']),'AUDIT_REPORT')
    # The hash-bound independent report itself must be present, not just an approval flag.
    from safeshift.pilot.artifacts import safe
    report=bounded_json(checked(read_regular(safe(repo,audit['report_reference']),2*2**20),audit['report_sha256']))
    report_expected={**expected,'schema':f'ct1-qualification-independent-audit-report-v{version}',
                     'verdict':'CPU_PREPARATION_PASS_NOT_RELEASED','auditor_session':audit['auditor_session'],
                     'blocking_findings':[],'release_granted':False}
    deny(type(report) is dict and set(report)==set(report_expected)
         and json_bytes(report)==json_bytes(report_expected),'AUDIT_REPORT_CONTENT')
    # Provenance/identity are established by Root outside this local validator.
    # A synthetic report can test this schema, but can never grant publication.
    return value,slots

def main(argv=None):
    p=ArgumentParser(description=__doc__)
    p.add_argument('--mode',required=True,choices=('qualification','setup','probe','worker'))
    p.add_argument('--profile',required=True);p.add_argument('--config')
    p.add_argument('--cell-started',type=float);p.add_argument('--deadline',type=float)
    p.add_argument('--loaded-fd',type=int);p.add_argument('--loaded-by',type=float)
    a=p.parse_args(argv);profile_path=Path(a.profile);repo=profile_path.parent
    profile=bounded_json(read_regular(profile_path,2*2**20))
    deny(profile.get('qualification_release_sha256') is not None,'NO_VERIFIED_RELEASE_PIN')
    r=route(profile)
    # Unapproved packets stop above before input discovery/config/slots/native effects.
    preflight(repo,profile,sha256(json_bytes(profile)))
    from safeshift.evaluation.ct1_development_release import unique_marker,IMAGE_MARKER
    image=unique_marker('/kaggle/input',IMAGE_MARKER)
    release_marker=unique_marker('/kaggle/input',r['marker'])
    deny(release_marker.parent.absolute()==repo.absolute(),'RELEASE_SOURCE_PATH')
    plan_raw=checked(read_regular(repo/'qualification-plan.json',65536),profile['plan_sha256'])
    asset_raw=checked(read_regular(image.parent/'plan.json',65536),profile['asset_binding']['plan_sha256'])
    original=bounded_json(asset_raw);new=bounded_json(plan_raw)
    omitted={'source_commit'} if r['version']<5 else {'source_commit','successor_contract_version','runtime_sha256'}
    deny(json_bytes({k:v for k,v in original.items() if k not in omitted})==json_bytes({k:v for k,v in new.items() if k not in omitted}),'UNCHANGED_COHORT')
    if r['version'] in (5,6,7,8):
        c=contract_for(profile)
        deny(new.get('successor_contract_version')==c.version and new['runtime_sha256']==sha256(json_bytes(c.runtime())),'PLAN_CONTRACT')
    release,_=authority(profile,plan_raw,read_regular(release_marker,2*2**20),read_regular(repo/r['history'],2*2**20),read_regular(repo/r['audit'],2*2**20),repo=repo)
    snapshot=history(read_regular(repo/r['history'],2*2**20),repo=repo,profile=profile)
    if a.mode=='qualification':
        live.control.deadlines(a.cell_started,time.monotonic())
        try:cfg=live._discover_config(profile,a.profile,'qualification',attempt_id=release['attempt_id'],input_binding=profile['asset_binding'],plan_raw=plan_raw)
        except Exception as error:
            try:old.discovery_failure(error,release['attempt_id'],profile)
            except Exception:pass
            raise
        publish_slot(Path(cfg['journal']).parent/'qualification-admission.json',dict(release_sha256=profile['qualification_release_sha256'],attempt_id=release['attempt_id'],required_stop_session=True,collection_status='PENDING_OPERATOR_TERMINAL_AND_STOP_SESSION',provider_budget=budget(snapshot)))
        result=live._supervise(cfg,profile,a.cell_started,launcher='scripts/run_ct1_qualification_uncapped.py',export_deadline=a.cell_started+5385)
        jobs=live.measured_jobs(cfg['journal'],profile)
        return finish_qualification(cfg,jobs,snapshot,result)
    cfg=bounded_json(read_regular(Path(a.config),65536));journal=Path(cfg['journal'])
    rows=sorted((journal/'admissions').iterdir());operation=journal.parent/'operations'/release['attempt_id']
    deny(cfg.get('attempt_id')==release['attempt_id'] and cfg.get('mode')=='qualification'
         and Path(cfg['operation']).absolute()==operation.absolute() and Path(cfg['repo']).absolute()==repo.absolute()
         and Path(cfg['images']).absolute()==(image.parent/'images').absolute(),'PHASE_PATH_IDENTITY')
    deny(len(rows)==1 and rows[0].name=='001' and not (rows[0]/'closure.json').exists(),'ONE_LOCAL_RESERVATION')
    reservation=bounded_json(read_controller_record(rows[0],'reservation.json'))
    deny(reservation['attempt_id']==release['attempt_id'] and reservation['mode']=='qualification'
         and reservation['binding_sha256']==sha256(json_bytes(live.binding(profile))),'RESERVATION_IDENTITY')
    deny(type(a.deadline) in (int,float) and math.isfinite(a.deadline) and time.monotonic()<a.deadline<=reservation['job_deadline']-125,'PHASE_DEADLINE')
    live.journal_state(journal,profile)
    publish_slot(operation/('qualification-'+a.mode+'-entry.json'),dict(attempt_id=release['attempt_id'],release_sha256=profile['qualification_release_sha256'],mode=a.mode,automatic_retry=False))
    return old._phase(a.mode,cfg,profile,a.deadline,a.loaded_fd,a.loaded_by)

if __name__=='__main__':main()
