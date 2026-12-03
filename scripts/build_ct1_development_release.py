"""Package exact tracked code and output-free notebooks, never images or GT."""
from argparse import ArgumentParser
from pathlib import Path
from pprint import pformat
import json

from safeshift.data.saved_reports import git,json_bytes,sha256
from safeshift.evaluation.ct1_successor_contract import ROOT,checked_contract
from safeshift.evaluation.ct1_development_release import SOURCE_MARKER,IMAGE_MARKER
from scripts.build_ct1_e2_notebook import PREFLIGHT_CHILD
from scripts.build_ct1_evidence_notebooks import notebook

CHILD=PREFLIGHT_CHILD.replace('from safeshift.evaluation.ct1_e2_preparation import preflight',
    'from safeshift.evaluation.ct1_development_release import preflight')

def profile_for(repo,commit,plan_sha256,envelope_sha256=None):
    import re
    if not re.fullmatch('[0-9a-f]{40}',commit) or git(repo,'rev-parse',commit).decode().strip()!=commit:
        raise ValueError('EXACT_SOURCE_COMMIT')
    paths=git(repo,'ls-tree','-r','--name-only',commit).decode().splitlines()
    old=json.loads(git(repo,'show',f'{commit}:configs/ct1_e2/successor_source_inventory.v2.json'))['files']
    inventory=sorted(set(old)|{p for p in paths if (p.startswith(('safeshift/','scripts/')) and p.endswith('.py'))
        or p.startswith('configs/') and p.endswith(('.json','.txt'))})
    profile=dict(schema='ct1-development-release-v1' if envelope_sha256 is None else 'ct1-development-release-v2',release='NOT_GRANTED',source_commit=commit,
        plan_sha256=plan_sha256,images=80,slots=240,job_cap=4,job_wall_seconds=5400,
        implementation_sha256=checked_contract().implementation_sha256,
        source_sha256={p:sha256(git(repo,'show',f'{commit}:{p}')) for p in inventory})
    if envelope_sha256 is not None:profile['envelope_sha256']=envelope_sha256
    return profile

def render(profile,mode):
    seal=sha256(json_bytes(profile));inventory=tuple(profile['source_sha256']);executable=tuple(p for p in inventory if p.endswith('.py'))
    discovery='''from pathlib import Path
import json, subprocess, sys
base=Path('/kaggle/input')
if not base.is_dir(): raise ValueError('Kaggle mounted Inputs required; no downloads')
markers=[];pending=[(base,0)];visited=0
while pending:
    p,depth=pending.pop()
    visited+=1
    if visited>4096: raise ValueError('Discovery bound')
    if p.is_symlink(): raise ValueError('Input alias')
    m=p/'ct1-development-source.v1.json'
    if m.is_file(): markers.append(m)
    if depth<4:
        children=list(p.iterdir())
        if len(children)>1024: raise ValueError('Discovery bound')
        pending.extend((c,depth+1) for c in children if c.is_dir())
if len(markers)!=1: raise ValueError('Missing/duplicate source marker')
marker=markers[0]
if marker.is_symlink() or json.loads(marker.read_bytes())!=profile: raise ValueError('Source marker mismatch')
repo=marker.parent
subprocess.run([sys.executable,'-I','-B','-c',child],input=json.dumps([str(repo),profile,seal,inventory,executable]),text=True,check=True,timeout=60)
'''
    # Run the input check and closed entry in the SAME sealed isolated child.
    entry="""
from safeshift.evaluation.ct1_development_release import input_preflight, native_entrypoint
print(json.dumps(input_preflight('/kaggle/input',profile),sort_keys=True))
"""
    if mode!='preflight':entry+='native_entrypoint('+repr(mode)+',profile,cell_started=cell_started)\n'
    return notebook([('intro','markdown',f'# CT1 Development80 · {mode}\nPREPARED_NOT_RUN · NOT_GRANTED. '
        'Gate source/Inputs riêng; live entry dừng trước load. Không có quyền chạy. '
        'GT giữ local. Source/plan không cần Owner sửa cell. Không READY_FOR_OWNER_EXECUTION; cần grant và qualification live đúng source.\n'),
        ('binding','code',f'import time\ncell_started=time.monotonic()\nprofile={pformat(profile)}\nseal={seal!r}\ninventory={inventory!r}\nexecutable={executable!r}\nchild={CHILD!r}\n'),
        ('source-preflight','code',discovery),
        ('input-preflight-and-closed-entry','code',"subprocess.run([sys.executable,'-I','-B','-c',child+('\\ncell_started='+repr(cell_started)+'\\n')+"+repr(entry)+"],input=json.dumps([str(repo),profile,seal,inventory,executable]),text=True,check=True,timeout="+('60' if mode=='preflight' else 'max(.001,cell_started+5400-time.monotonic())')+")\n")])

def main():
    p=ArgumentParser(description=__doc__);p.add_argument('--commit',required=True);p.add_argument('--plan',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    p.add_argument('--envelope',type=Path)
    a=p.parse_args();profile=profile_for(ROOT,a.commit,sha256(a.plan.read_bytes()),sha256(a.envelope.read_bytes()) if a.envelope else None);a.output.mkdir(exist_ok=False)
    source=a.output/'source';source.mkdir()
    for path,digest in profile['source_sha256'].items():
        raw=git(ROOT,'show',f'{a.commit}:{path}')
        if sha256(raw)!=digest:raise ValueError('SOURCE_CHANGED')
        dest=source/path;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(raw)
    (source/SOURCE_MARKER).write_bytes(json_bytes(profile))
    for mode in ('preflight','qualification','development','continuation'):
        (a.output/f'CT1_Development80_{mode}.ipynb').write_bytes(render(profile,mode))
    (a.output/'profile.json').write_bytes(json_bytes(profile))

if __name__=='__main__':main()
