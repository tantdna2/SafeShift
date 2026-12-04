"""V3 deterministic code-only packet; conditional by default, no uploads/runs."""
from argparse import ArgumentParser
from pathlib import Path
from pprint import pformat
from safeshift.data.saved_reports import git,json_bytes,sha256,strict_json
from safeshift.evaluation.ct1_successor_contract import ROOT
from safeshift.fulltrain import ct1_qualification_uncapped as q
from scripts.build_ct1_development_release import profile_for,CHILD as OLD_CHILD
from scripts.build_ct1_qualification_release import render as old_render
from scripts.build_ct1_evidence_notebooks import notebook

CHILD=OLD_CHILD.replace('from safeshift.evaluation.ct1_development_release import preflight',
                        'from safeshift.fulltrain.ct1_qualification_uncapped import preflight')
NAME='SafeShift_CT1_QualificationUncapped.ipynb'

def render(profile):
    r=q.route(profile)
    state='CONDITIONAL / BLOCKED / UNAPPROVED: release pin absent; do not run or upload.'
    source_state='Source Dataset /3 is conditional on publication; /2 and notebook v7 are historical and must not be rerun. '
    if profile['qualification_release_sha256'] is not None:
        state='BOUND ONE OWNER-RUN QUALIFICATION AUTHORIZED by the bound exact-source independent audit and release receipt. Owner runs once, then Stop Session.'
        source_state='Source Dataset /3 is required; /2 and notebook v7 are historical and must not be rerun. '
    if r['version']==4:
        source_state=('Source Dataset /4 is required' if profile['qualification_release_sha256'] is not None
                      else 'Source Dataset /4 is conditional on publication')+'; /3 and notebook v9 are historical and must not be rerun. '
    if r['version']==5:
        source_state=('Source Dataset /5 is required' if profile['qualification_release_sha256'] is not None
                      else 'Source Dataset /5 is conditional on publication')+'; /4 and notebook v11 are historical. V11 consumed/measured3; F INVALID preserved. QuickSaves1/4/8/10 are separate. StopSession/allocation/billing UNCONFIRMED. New formatting-only F contract2; strict A/D/F output verdict required after export. '
    if r['version']==6:
        source_state=('Source Dataset /6 is required' if profile['qualification_release_sha256'] is not None
                      else 'Source Dataset /6 is conditional on publication')+'; /5 and notebook v13 are historical. V11/V13 consumed/measured3 each (V13 ERROR, F768 cap/no-EOS INVALID preserved). QuickSaves1/4/8/10/12 are separate. StopSession/allocation/billing UNCONFIRMED. Versioned compact wire-v3 F contract3 lossless to canonical v2; strict A/D/F output verdict required after export. '
    if r['version']==7:
        source_state=('Source Dataset /7 is required' if profile['qualification_release_sha256'] is not None
                      else 'Source Dataset /7 is conditional on publication')+'; /6 and notebook v15 are historical. V11/V13/V15 consumed/measured3 each (V15 ERROR, F59 EOS INVALID SUBJECT_KIND_OR_REFERENCE preserved). QuickSaves1/4/8/10/12/14 are separate. StopSession/allocation/billing UNCONFIRMED. Versioned compact inline-entity wire-v4 F contract4 lossless to canonical v2; strict A/D/F output verdict required after export. '
    if r['version']==8:
        source_state=('Source Dataset /8 is required' if profile['qualification_release_sha256'] is not None
                      else 'Source Dataset /8 is conditional on publication')+'; /7 and notebook v19 are historical. V11/V13/V15/V19 consumed/measured3 each (V19 ERROR, F308 EOS INVALID WIRE_V4_DOMAIN_CUE_ARITY preserved); V17/V18 CANCEL_ACKNOWLEDGED UNKNOWN consumption preserved; QuickSaves1/4/8/10/12/14/16 are separate. StopSession/allocation/billing UNCONFIRMED. Versioned hybrid named-domain inline-entity wire-v5 F contract5 lossless to canonical v2; strict A/D/F output verdict required after export. '
    intro=(f"# CT1 qualification V{r['version']}\n"+state+'\nOWNER_UNCAPPED aggregate technical job count (limit=null); '
           'this packet binds ONE new Owner job only, <=5400s inclusive, first locked image, up to3 A/D/F calls. '
           'No automatic retry/development/continuation/TEST. Prior versions2/3/5/6/7 remain preserved, canceled calls/allocation/billing UNKNOWN. '
           +('Version9 provider COMPLETE, qualification false, zero ADF calls; QUICK_SAVE1/4/8 separate; Stop Session unconfirmed. ' if r['version']==4 else '')
           +source_state+
           'Reuse assets/checkpoint/software/cpu-runtime /1. Same-job filesystem/ABI/GPU/RAM/load gates remain unverified. '
           'Owner runs once then Stop Session; no claim of live qualification.\n')
    binding=f'import time\ncell_started=time.monotonic()\nprofile={pformat(profile)}\nseal={sha256(json_bytes(profile))!r}\n'
    discovery=''.join(strict_json(old_render(profile))['cells'][2]['source'])
    launch=f'''child={CHILD!r}
inventory=tuple(profile['source_sha256']);executable=tuple(p for p in inventory if p.endswith('.py'))
subprocess.run([sys.executable,'-I','-B','-c',child],input=json.dumps([str(repo),profile,seal,inventory,executable]),text=True,check=True,timeout=min(60,max(.001,cell_started+5400-time.monotonic())))
subprocess.run([sys.executable,'-I','-B',str(repo/'scripts/run_ct1_qualification_uncapped.py'),'--mode','qualification','--profile',str(marker),'--cell-started',str(cell_started)],check=True,timeout=max(.001,cell_started+5400-time.monotonic()))
'''
    return notebook([('scope','markdown',intro),('binding','code',binding),('discovery','code',discovery),('sealed-launch','code',launch)])

def build(commit,asset_profile,plan_raw,history_raw,output,*,release_raw=None,audit_raw=None,report_raw=None,version=3,envelope_raw=None,tokenizer_evidence_raw=None):
    r=q.route(version=version)
    snapshot=q.history(history_raw,version=version)
    plan=strict_json(plan_raw);plan['source_commit']=commit;new_plan=json_bytes(plan)
    if version in (5,6,7,8):
        if envelope_raw is None or tokenizer_evidence_raw is None:raise ValueError('NEW_ENVELOPE_AND_TOKENIZER_EVIDENCE_REQUIRED')
        c_ver=5 if version==8 else 4 if version==7 else 3 if version==6 else 2
        plan.update(successor_contract_version=c_ver,runtime_sha256=sha256(json_bytes(q.checked_contract(version=c_ver).runtime())))
        new_plan=json_bytes(plan)
    profile=profile_for(ROOT,commit,sha256(new_plan),asset_profile['envelope_sha256'])
    profile['source_sha256'][q.AMENDMENT]=sha256(git(ROOT,'show',f'{commit}:{q.AMENDMENT}'))
    if version>=4:
        repair=q.DOMAIN_WIRE_REPAIR if version==8 else q.REFERENCE_REPAIR if version==7 else q.TRUNCATION_REPAIR if version==6 else q.FORMAT_REPAIR if version==5 else q.REPAIR
        profile['source_sha256'][repair]=sha256(git(ROOT,'show',f'{commit}:{repair}'))
        if version>=6:
            profile['source_sha256'][q.FORMAT_REPAIR]=sha256(git(ROOT,'show',f'{commit}:{q.FORMAT_REPAIR}'))
        if version>=7:
            profile['source_sha256'][q.TRUNCATION_REPAIR]=sha256(git(ROOT,'show',f'{commit}:{q.TRUNCATION_REPAIR}'))
        if version>=8:
            profile['source_sha256'][q.REFERENCE_REPAIR]=sha256(git(ROOT,'show',f'{commit}:{q.REFERENCE_REPAIR}'))
        profile['qualification_writer_session']=snapshot['writer_session']
    if version in (5,6,7,8):
        c_ver=5 if version==8 else 4 if version==7 else 3 if version==6 else 2
        profile.update(successor_contract_version=c_ver,implementation_sha256=q.checked_contract(version=c_ver).implementation_sha256,
            envelope_sha256=sha256(envelope_raw),qualification_envelope_sha256=sha256(envelope_raw),
            qualification_tokenizer_evidence_sha256=sha256(tokenizer_evidence_raw))
    profile.update(job_cap=None,aggregate_job_count_policy='OWNER_UNCAPPED',
        qualification_release_kind=r['kind'],qualification_release_sha256=None,qualification_scope=q.SCOPE,
        qualification_dataset_sources=r['inputs'],qualification_history_sha256=sha256(history_raw),
        qualification_owner_amendment_sha256=snapshot['amendment_sha256'],
        asset_binding={k:asset_profile[k] for k in ('schema','source_commit','plan_sha256','envelope_sha256')})
    output=Path(output);output.mkdir(exist_ok=False);source=output/'source';source.mkdir()
    for name,digest in profile['source_sha256'].items():
        raw=git(ROOT,'show',f'{commit}:{name}')
        if sha256(raw)!=digest:raise ValueError('UNCAPPED_SOURCE_SHA')
        dest=source/name;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(raw)
    (source/'qualification-plan.json').write_bytes(new_plan)
    (source/r['history']).write_bytes(history_raw)
    if version in (5,6,7,8):
        (source/f'qualification-envelope.v{version}.json').write_bytes(envelope_raw)
        (source/f'qualification-tokenizer-evidence.v{version}.json').write_bytes(tokenizer_evidence_raw)
        slots=q.live.admit(new_plan,plan_sha256=profile['plan_sha256'],source_commit=commit)
        q.live.envelope(profile,envelope_raw,slots)
    if release_raw is not None:
        if audit_raw is None or report_raw is None:raise ValueError('INDEPENDENT_AUDIT_ARTIFACTS_REQUIRED')
        audit=q.bounded_json(audit_raw)
        q.deny(audit.get('report_reference')==r['report'],'AUDIT_REPORT_PATH')
        from safeshift.pilot.artifacts import safe
        target=safe(source,audit['report_reference'])
        target.parent.mkdir(parents=True,exist_ok=True)
        with target.open('xb') as f:f.write(report_raw)
        profile['qualification_release_sha256']=sha256(release_raw)
        q.authority(profile,new_plan,release_raw,history_raw,audit_raw,repo=source)
        (source/r['marker']).write_bytes(release_raw);(source/r['audit']).write_bytes(audit_raw)
    elif audit_raw is not None or report_raw is not None:raise ValueError('UNBOUND_AUDIT_ARTIFACTS')
    q.preflight(source,profile,sha256(json_bytes(profile)))
    (source/'ct1-development-source.v1.json').write_bytes(json_bytes(profile))
    (output/'profile.json').write_bytes(json_bytes(profile));(output/NAME).write_bytes(render(profile))
    return profile

def main():
    p=ArgumentParser(description=__doc__);p.add_argument('--commit',required=True)
    p.add_argument('--version',type=int,choices=(3,4,5,6,7,8),default=3)
    p.add_argument('--envelope',type=Path)
    p.add_argument('--tokenizer-evidence',type=Path)
    for name in ('asset-profile','asset-plan','history','output'):p.add_argument('--'+name,type=Path,required=True)
    for name in ('root-verified-release','independent-audit-binding','independent-audit-report'):p.add_argument('--'+name,type=Path)
    a=p.parse_args()
    build(a.commit,strict_json(a.asset_profile.read_bytes()),a.asset_plan.read_bytes(),a.history.read_bytes(),a.output,
          release_raw=a.root_verified_release.read_bytes() if a.root_verified_release else None,
          audit_raw=a.independent_audit_binding.read_bytes() if a.independent_audit_binding else None,
          report_raw=a.independent_audit_report.read_bytes() if a.independent_audit_report else None,version=a.version,
          envelope_raw=a.envelope.read_bytes() if a.envelope else None,
          tokenizer_evidence_raw=a.tokenizer_evidence.read_bytes() if a.tokenizer_evidence else None)

if __name__=='__main__':main()
