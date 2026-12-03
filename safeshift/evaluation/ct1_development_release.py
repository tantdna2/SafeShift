"""Versioned Development80 packaging seam. Native authority remains closed."""
from pathlib import Path
import json

from safeshift.data.saved_reports import checked, json_bytes, sha256
from safeshift.evaluation.ct1_successor_contract import checked_contract
from safeshift.fulltrain.ct1_successor_run import admit, require_native_release

SOURCE_MARKER='ct1-development-source.v1.json'
IMAGE_MARKER='ct1-development-images.v1.json'

def unique_marker(base, name, *, sibling=None):
    """Bounded Kaggle flat/nested layout discovery. Never follow aliases."""
    base=Path(base);found=[];pending=[(base,0)];visited=0
    while pending:
        path,depth=pending.pop()
        visited+=1
        if visited>4096:raise ValueError('INPUT_DISCOVERY_BOUND')
        if path.is_symlink():raise ValueError('INPUT_ALIAS')
        marker=path/name
        if marker.is_file() and (sibling is None or (path/sibling).is_file()):
            if marker.is_symlink() or marker.stat().st_nlink!=1:raise ValueError('INPUT_ALIAS')
            found.append(marker)
        if depth<4:
            children=list(path.iterdir())
            if len(children)>1024:raise ValueError('INPUT_DISCOVERY_BOUND')
            pending.extend((p,depth+1) for p in children if p.is_dir())
    if len(found)!=1:raise ValueError('MISSING_OR_DUPLICATE_INPUT_MARKER:'+name)
    return found[0]

def preflight(repo,profile,profile_sha256):
    checked(json_bytes(profile),profile_sha256)
    if (profile['schema'] not in ('ct1-development-release-v1','ct1-development-release-v2') or profile['release']!='NOT_GRANTED'
            or profile['images']!=80 or profile['slots']!=240
            or profile['job_cap']!=4 or profile['job_wall_seconds']!=5400):
        raise ValueError('DEVELOPMENT_RELEASE_PROFILE')
    for path,digest in profile['source_sha256'].items():checked((Path(repo)/path).read_bytes(),digest)
    if profile['implementation_sha256']!=checked_contract().implementation_sha256:raise ValueError('IMPLEMENTATION_BINDING')
    return dict(status='PREPARED_NOT_RUN',release='NOT_GRANTED',model_calls=0,weights_loaded=False,
                source_commit=profile['source_commit'],source_files=len(profile['source_sha256']))

def input_preflight(input_root,profile):
    marker=unique_marker(input_root,IMAGE_MARKER)
    value=json.loads(marker.read_bytes())
    if value!={'schema':IMAGE_MARKER,'plan_sha256':profile['plan_sha256'],'images':80}:raise ValueError('IMAGE_MARKER_BINDING')
    root=marker.parent
    plan_raw=checked((root/'plan.json').read_bytes(),profile['plan_sha256'])
    slots=admit(plan_raw,plan_sha256=profile['plan_sha256'],source_commit=profile['source_commit'])
    expected={'plan.json',IMAGE_MARKER}|{'images/'+s.case_id+'.png' for s in slots}
    if profile.get('schema')=='ct1-development-release-v2':
        checked((root/'offline-envelope.json').read_bytes(),profile['envelope_sha256'])
        expected.add('offline-envelope.json')
    actual={p.relative_to(root).as_posix() for p in root.rglob('*') if p.is_file()}
    if expected!=actual:raise ValueError('OPAQUE_INPUT_ALLOWLIST_NO_GT')
    for path in root.rglob('*'):
        if path.is_symlink() or path.stat().st_nlink!=1:raise ValueError('INPUT_ALIAS')
    for s in slots[::3]:checked((root/'images'/f'{s.case_id}.png').read_bytes(),s.image_sha256)
    return dict(status='INPUT_HASH_PASS',images=80,slots=240,model_calls=0,plan_sha256=sha256(plan_raw))

def native_entrypoint(mode,profile,**future_inputs):
    """Closed adapter to v2 composition; legacy/caller-made grants cannot open it."""
    if mode not in ('qualification','development','continuation'):raise ValueError('RELEASE_MODE')
    require_native_release()
    from safeshift.fulltrain.ct1_development_live import main
    return main(['--mode',mode,'--profile',str(unique_marker('/kaggle/input',SOURCE_MARKER)),
                 '--cell-started',str(future_inputs['cell_started'])])
