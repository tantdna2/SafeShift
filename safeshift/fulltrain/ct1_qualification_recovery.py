"""Strict, one-time technical recovery scope; hashes bind evidence, not its truth."""
import re
from safeshift.data.saved_reports import checked,json_bytes,sha256,strict_json
from safeshift.fulltrain import ct1_development_live as live

KIND='RECOVERY_V2'
SCHEMA='ct1-qualification-recovery-release-v2'
MARKER='ct1-qualification-recovery-release.v2.json'
HISTORY='qualification-history.v2.json'
OLD_ATTEMPT='ct1-qualification-c4acca836ad6'
REF='nguynanhtn/safeshift-ct1-qualification-only-20261203'
INPUTS=['nguynanhtn/ct1-qualification-source-20261203/2',
        'nguynanhtn/ct1-development80-assets-20261203/1',
        'nguynanhtn/ct1-qwen-checkpoint/1','nguynanhtn/ct1-qwen-software/1',
        'nguynanhtn/ct1-qwen-cpu-runtime/1']

def deny(condition,message):
    if not condition:raise PermissionError('QUALIFICATION_RECOVERY_'+message)

def evidence(row,status=None):
    deny(type(row) is dict and set(row)=={'status','reference','receipt_sha256'},'EVIDENCE_FIELDS')
    deny(type(row['status']) is str and (status is None or row['status']==status),'EVIDENCE_STATUS')
    deny(type(row['reference']) is str and 0<len(row['reference'].strip())<=1024,'EVIDENCE_REFERENCE')
    deny(type(row['receipt_sha256']) is str and re.fullmatch('[a-f0-9]{64}',row['receipt_sha256']),'EVIDENCE_SHA')

def history(rows):
    deny(type(rows) is list and len(rows)==2,'TWO_PRIOR_JOBS_REQUIRED')
    for row,version,status,calls,trace in zip(rows,(2,3),('CANCEL_ACKNOWLEDGED','ERROR'),
            ('UNKNOWN',0),('UNKNOWN_NO_REFUND','PRE_LOAD_DISCOVERY_FAILURE_TRACE')):
        fixed=dict(provider_ref=REF,kernel_id=149294497,version=version,status=status,
                   prior_attempt_id=OLD_ATTEMPT,source_commit='72b95ef51f4cdb51a8fbb1e73806d36c84deb76c',
                   release_sha256='fd8dce2e57f0d006e396d32230ac4edfd3c810d22ef320d64fce3effe5f164e8',
                   model_calls=calls,model_call_evidence=trace,reserved_jobs=1,reserved_seconds=5400)
        deny(type(row) is dict and set(row)==set(fixed)|{'summary','metadata','log'},'HISTORY_FIELDS')
        deny(json_bytes({k:row[k] for k in fixed})==json_bytes(fixed),'HISTORY_STATUS_OR_ACCOUNTING')
        for field in ('summary','metadata','log'):evidence(row[field],'PRESERVED_TERMINAL_PROVIDER_EVIDENCE')
    return rows

def budget():
    return dict(prior_provider_jobs=2,new_provider_jobs=1,total_reserved_jobs=3,
                prior_reserved_seconds=10800,total_reserved_seconds=16200,campaign_jobs_cap=4)

def authority(profile,plan_raw,receipt_raw):
    pin=profile.get('qualification_release_sha256');history_pin=profile.get('qualification_recovery_history_sha256')
    deny(type(pin) is str and re.fullmatch('[a-f0-9]{64}',pin),'RELEASE_PIN')
    deny(type(history_pin) is str and re.fullmatch('[a-f0-9]{64}',history_pin),'HISTORY_PIN')
    deny(profile.get('qualification_release_kind')==KIND and profile.get('qualification_scope')=='ONE_JOB_FIRST_IMAGE_THREE_ADF_ONLY','PROFILE_KIND')
    deny(profile.get('qualification_dataset_sources')==INPUTS,'INPUT_VERSIONS')
    value=strict_json(checked(receipt_raw,pin))
    deny(type(value) is dict and set(value)=={'schema','attempt_id','scope','evidence','prior_attempts'},'RECEIPT_FIELDS')
    deny(value['schema']==SCHEMA,'SCHEMA')
    attempt=value['attempt_id']
    deny(type(attempt) is str and re.fullmatch(r'ct1-qualification-[a-f0-9]{12}',attempt) and attempt!=OLD_ATTEMPT,'NEW_ATTEMPT_REQUIRED')
    rows=history(value['prior_attempts'])
    deny(sha256(json_bytes(rows))==history_pin,'HISTORY_PIN_MISMATCH')
    slots=live.admit(plan_raw,plan_sha256=profile['plan_sha256'],source_commit=profile['source_commit'])
    expected=dict(source_commit=profile['source_commit'],plan_sha256=profile['plan_sha256'],
        implementation_sha256=profile['implementation_sha256'],envelope_sha256=profile['envelope_sha256'],
        image_sha256=slots[0].image_sha256,case_id=slots[0].case_id,arms=['A','D','F'],
        jobs=1,max_calls=3,job_seconds=5400,total_campaign_jobs=4,mode='qualification',no_retry=True,
        platform='PRIVATE_KAGGLE_OWNER_UI',asset_plan_sha256=profile['asset_binding']['plan_sha256'],uploaded_asset_images=80,
        history_sha256=history_pin,provider_budget=budget())
    deny(json_bytes(value['scope'])==json_bytes(expected),'EXACT_SCOPE_OR_BUDGET')
    statuses=dict(rights='OWNER_SCOPE_GRANTED_NO_CONCRETE_EXTERNAL_PROHIBITION_ESTABLISHED',exact_source_audit='PASS',
        owner_run_authority='ONE_DIAGNOSED_RECOVERY_JOB_THREE_ADF_CALLS',
        operator_history='RECONCILED_V2_V3_TERMINAL_TWO_JOBS_CHARGED_NO_REFUND')
    deny(type(value['evidence']) is dict and set(value['evidence'])==set(statuses),'EVIDENCE_SET')
    for name,status in statuses.items():evidence(value['evidence'][name],status)
    return value,slots
