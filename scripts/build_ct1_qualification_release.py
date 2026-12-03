"""Qualification-only packet; reuses existing opaque assets without image copy."""
from argparse import ArgumentParser
import json
import re
from pathlib import Path
from pprint import pformat
from safeshift.data.saved_reports import json_bytes,sha256,git
from safeshift.evaluation.ct1_successor_contract import ROOT
from scripts.build_ct1_development_release import profile_for,CHILD
from scripts.build_ct1_evidence_notebooks import notebook


def render(profile):
    recovering=profile.get('qualification_release_kind')=='RECOVERY_V2'
    # Hash-only source checking uses the existing import-closed isolated child.
    binding=f"import time\ncell_started=time.monotonic()\nprofile={pformat(profile)}\nseal={sha256(json_bytes(profile))!r}\n"
    discovery="""from pathlib import Path
import json,subprocess,sys
base=Path('/kaggle/input');pending=[(base,0)];markers=[];visited=0
while pending:
    folder,depth=pending.pop();visited+=1
    if visited>4096 or folder.is_symlink():raise ValueError('QUALIFICATION_INPUT_BOUND_ALIAS')
    marker=folder/'ct1-development-source.v1.json'
    if marker.is_file():markers.append(marker)
    children=list(folder.iterdir()) if depth<4 else []
    if len(children)>1024:raise ValueError('QUALIFICATION_INPUT_BOUND')
    pending.extend((p,depth+1) for p in children if p.is_dir())
if len(markers)!=1:raise ValueError('QUALIFICATION_SOURCE_MISSING_DUPLICATE')
marker=markers[0]
if marker.is_symlink() or json.loads(marker.read_bytes())!=profile:raise ValueError('QUALIFICATION_PROFILE_BINDING')
repo=marker.parent
"""
    run=f"""child={CHILD!r}
inventory=tuple(profile['source_sha256']);executable=tuple(p for p in inventory if p.endswith('.py'))
subprocess.run([sys.executable,'-I','-B','-c',child],input=json.dumps([str(repo),profile,seal,inventory,executable]),text=True,check=True,timeout=min(60,max(.001,cell_started+5400-time.monotonic())))
# Same qualification job: setup/probe (ABI/CUDA/resources/FS) precede load.
subprocess.run([sys.executable,'-I','-B',str(repo/'scripts/run_ct1_qualification.py'),'--mode','qualification','--profile',str(marker),'--cell-started',str(cell_started)],check=True,timeout=max(.001,cell_started+5400-time.monotonic()))
"""
    pin=profile.get('qualification_release_sha256')
    if pin is None:
        scope='PREPARED_CONDITIONAL / BLOCKED. Current release pin absent: do not run/upload.'
    else:
        if type(pin) is not str or not re.fullmatch('[a-f0-9]{64}',pin):raise ValueError('QUALIFICATION_RELEASE_PIN')
        state='BOUND_QUALIFICATION_RECOVERY_RELEASE' if recovering else 'BOUND_QUALIFICATION_ONLY_RELEASE'
        scope=f'{state} · pin {pin[:16]}. Owner-run qualification-only authorized under the bound exact-source audit and release receipt; verify this exact notebook/source binding before use. Owner runs once, then Stop Session before collection.'
    scope+=" One job≤5400s inclusive, first locked image, exactly3 A/D/F calls if gates pass. No development/retry/continuation/TEST authority. Same-job VM gates are pending and fail-closed before weights/calls. GT never attached.\n"
    if recovering:
        source_state='Source Dataset /2 is required; /1 remains historical code.' if pin is not None else 'Source Dataset /2 is planned after exact audit/Root binding; current /1 contains historical code.'
        scope+='Recovery V2: V2 cancelled/calls UNKNOWN and V3 pre-load error remain charged 2×5400s; one new job makes 3 of 4 reserved jobs (16200s), no refund or automatic retry. '+source_state+'\n'
    return notebook([('scope','markdown','# CT1 · Qualification only\n'+scope),
                     ('binding','code',binding),('discovery','code',discovery),('sealed-launch','code',run)])


def build(commit,asset_profile,plan_raw,output,release_raw=None,recovery_history_raw=None):
    output=Path(output);output.mkdir(exist_ok=False)
    asset=json.loads(plan_raw);asset['source_commit']=commit;new_plan=json_bytes(asset)
    profile=profile_for(ROOT,commit,sha256(new_plan),asset_profile['envelope_sha256'])
    profile.update(qualification_release_sha256=None,qualification_scope='ONE_JOB_FIRST_IMAGE_THREE_ADF_ONLY',
                   asset_binding={k:asset_profile[k] for k in ('schema','source_commit','plan_sha256','envelope_sha256')})
    from safeshift.fulltrain import ct1_qualification_recovery as recovery
    if recovery_history_raw is not None:
        history=recovery.history(json.loads(recovery_history_raw));recovery_history_raw=json_bytes(history)
        profile.update(qualification_release_kind=recovery.KIND,
                       qualification_recovery_history_sha256=sha256(recovery_history_raw),
                       qualification_dataset_sources=recovery.INPUTS)
    if release_raw is not None:
        from safeshift.fulltrain.ct1_qualification_release import authority
        profile['qualification_release_sha256']=sha256(release_raw)
        authority(profile,new_plan,release_raw)  # Scope validation, not legal authentication.
    source=output/'source';source.mkdir()
    for name,digest in profile['source_sha256'].items():
        raw=git(ROOT,'show',f'{commit}:{name}')
        if sha256(raw)!=digest:raise ValueError('QUALIFICATION_SOURCE_SHA')
        dest=source/name;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(raw)
    (source/'qualification-plan.json').write_bytes(new_plan)
    (source/'ct1-development-source.v1.json').write_bytes(json_bytes(profile))
    if recovery_history_raw is not None:(source/recovery.HISTORY).write_bytes(recovery_history_raw)
    if release_raw is not None:(source/(recovery.MARKER if recovery_history_raw is not None else 'ct1-qualification-release.v1.json')).write_bytes(release_raw)
    (output/'profile.json').write_bytes(json_bytes(profile))
    name='SafeShift_CT1_QualificationRecovery.ipynb' if recovery_history_raw is not None else 'SafeShift_CT1_QualificationOnly.ipynb'
    (output/name).write_bytes(render(profile))
    return profile


def main():
    p=ArgumentParser(description=__doc__);p.add_argument('--commit',required=True);p.add_argument('--asset-profile',type=Path,required=True)
    p.add_argument('--asset-plan',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    p.add_argument('--root-verified-release-receipt',type=Path)
    p.add_argument('--recovery-history',type=Path)
    a=p.parse_args();build(a.commit,json.loads(a.asset_profile.read_bytes()),a.asset_plan.read_bytes(),a.output,
        a.root_verified_release_receipt.read_bytes() if a.root_verified_release_receipt else None,
        a.recovery_history.read_bytes() if a.recovery_history else None)


if __name__=='__main__':main()
