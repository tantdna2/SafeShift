"""Build/check an output-free, source-commit-bound CPU preparation notebook."""

from argparse import ArgumentParser
import ast
from pathlib import Path
from pprint import pformat

from safeshift.data.saved_reports import git,json_bytes,sha256
from safeshift.evaluation.ct1_successor_contract import ROOT,IMPLEMENTATION_SHA
from safeshift.evaluation.ct1_successor_preparation import PROFILE,STATUS,preflight,source_inventory
from safeshift.evaluation.ct1_e2_preparation import CPU_IMPORT_FILES
from scripts.build_ct1_e2_notebook import PREFLIGHT_CHILD as V1_PREFLIGHT_CHILD
from scripts.build_ct1_evidence_notebooks import notebook

NAME='SafeShift_CT1_SUCCESSOR_CPU_PREPARATION.ipynb'
SUCCESSOR_CPU_IMPORT_FILES=tuple(sorted(set(CPU_IMPORT_FILES)|{
    'safeshift/evaluation/ct1_successor.py','safeshift/evaluation/ct1_successor_contract.py',
    'safeshift/evaluation/ct1_successor_scoring.py','safeshift/evaluation/ct1_successor_preparation.py'}))
# Reuse the verified stdlib sealed-source bootstrap algorithm. Change only its
# final module and namespace: no project import occurs until all files hash.
PREFLIGHT_CHILD=V1_PREFLIGHT_CHILD.replace('from safeshift.evaluation.ct1_e2_preparation import preflight',
    'from safeshift.evaluation.ct1_successor_preparation import preflight')


def source_files(repo,commit):
    """Conservative complete package closure, including lazy/dynamic native imports.

    Every safeshift Python module is sealed, not necessarily imported. CPU import
    allowlist is narrower. Project source cannot load an unsealed module later.
    """
    tree=git(repo,'ls-tree','-r','--name-only',commit).decode().splitlines()
    files={p for p in tree if p.startswith(('safeshift/','scripts/')) and p.endswith('.py')}
    files.update(p for p in tree if p.startswith('configs/ct1_e2/') and (p.endswith('.json') or p.endswith('.txt')))
    files.update({'configs/pilot/classification_c1.txt','docs/research/DECISIONS.md',
                  'configs/fulltrain/qwen3.json',
                  'docs/research/THESIS_CT1_E2_SPEC.md','docs/research/THESIS_CT1_E2_SUCCESSOR_SPEC.v2.md',
                  'scripts/build_ct1_e2_notebook.py','scripts/build_ct1_evidence_notebooks.py',
                  'scripts/build_ct1_successor_notebook.py'})
    if not set(SUCCESSOR_CPU_IMPORT_FILES)<=files:raise ValueError('SUCCESSOR_CPU_IMPORT_CLOSURE')
    # Check all statically named project imports, including imports inside functions.
    for p in tuple(files):
        if not p.endswith('.py'):continue
        for node in ast.walk(ast.parse(git(repo,'show',f'{commit}:{p}'))):
            if isinstance(node,ast.Import):names=[n.name for n in node.names]
            elif isinstance(node,ast.ImportFrom):
                if node.level:
                    package=p.removesuffix('.py').split('/')[:-1]
                    if node.level > len(package):raise ValueError('SUCCESSOR_RELATIVE_IMPORT_ABOVE_PACKAGE')
                    base='.'.join(package[:len(package)-node.level+1])
                    module='.'.join(filter(None,(base,node.module)))
                else:module=node.module or ''
                names=[module]
                # `from . import child` must bind every referenced local module.
                if not node.module:names.extend(module+'.'+a.name for a in node.names if a.name!='*')
            else:continue
            for name in names:
                if name.startswith(('safeshift.','scripts.')):
                    base=name.replace('.','/')
                    if base+'.py' not in files and base+'/__init__.py' not in files and not any(p.startswith(base+'/') for p in files):
                        raise ValueError('SUCCESSOR_PROJECT_IMPORT_CLOSURE:'+name)
    if tuple(sorted(files))!=source_inventory():raise ValueError('SUCCESSOR_CANONICAL_SOURCE_CLOSURE')
    return tuple(sorted(files))


def prepare(repo,commit):
    if len(commit)!=40 or git(repo,'rev-parse',f'{commit}^{{commit}}').decode().strip()!=commit:
        raise ValueError('SUCCESSOR_SOURCE_COMMIT')
    inventory=source_files(repo,commit)
    profile=dict(schema=PROFILE,status=STATUS,release='NOT_GRANTED',source_commit=commit,
                 arms=['A','D','F'],planned_images=80,planned_slots=240,implementation_sha256=IMPLEMENTATION_SHA,
                 source_sha256={p:sha256(git(repo,'show',f'{commit}:{p}')) for p in inventory})
    seal=sha256(json_bytes(profile));preflight(repo,profile,seal)
    return profile,seal,inventory


def render(profile,seal,inventory):
    cell='''import json, os, subprocess, sys
from pathlib import Path
repo=next((p for p in (Path.cwd(),*Path.cwd().parents) if (p/"configs/ct1_e2/successor_implementation_freeze.v1.json").is_file()),None)
if repo is None: raise ValueError("Source checkout required; preparation does not download or launch anything")
request=[str(repo), profile, profile_sha256, inventory, executable]
subprocess.run([sys.executable,"-I","-B","-c",child],input=json.dumps(request),text=True,check=True)
'''
    return notebook([
        ('intro','markdown','# SafeShift CT1 successor · Chuẩn bị CPU\nPREPARED_NOT_RUN · NOT_GRANTED. '
         'Chỉ kiểm source cục bộ, không ảnh/GT/model/download/CUDA/Kaggle. Chạy từ checkout chứa notebook; '
         'không cần sửa cell hay đường dẫn. Xem docs/research/THESIS_CT1_SUCCESSOR_CPU.md.\n'),
        ('profile','code',f'profile={pformat(profile,sort_dicts=True)}\nprofile_sha256={seal!r}\ninventory={inventory!r}\nexecutable={SUCCESSOR_CPU_IMPORT_FILES!r}\nchild={PREFLIGHT_CHILD!r}\n'),
        ('preflight','code',cell)])


def main():
    parser=ArgumentParser(description=__doc__);parser.add_argument('--commit',required=True);parser.add_argument('--check',action='store_true');args=parser.parse_args()
    blob=render(*prepare(ROOT,args.commit));target=ROOT/'notebooks'/NAME
    if args.check:
        if target.read_bytes()!=blob:raise ValueError('SUCCESSOR_NOTEBOOK_NOT_REPRODUCIBLE')
    else:
        with target.open('xb') as stream:stream.write(blob)


if __name__=='__main__':main()
