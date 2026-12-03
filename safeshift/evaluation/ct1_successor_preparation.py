"""Read-only source-bound preparation; no acquisition inputs or live launcher."""

from pathlib import Path
import re
import stat

from safeshift.ct1_pilot import read_regular
from safeshift.data.saved_reports import checked,json_bytes,sha256
from safeshift.evaluation.ct1_successor_contract import checked_contract
from safeshift.evaluation.full_train_benchmark import is_sha256
from safeshift.fulltrain.qwen_semantics import fields,strict_json
from safeshift.evaluation.ct1_successor_contract import ROOT

PROFILE='safeshift-ct1-successor-development80-preparation-v1'
STATUS='PREPARED_NOT_RUN'
SOURCE_INVENTORY='configs/ct1_e2/successor_source_inventory.v2.json'


def source_inventory():
    checked_contract()  # Includes the pinned inventory digest in implementation freeze.
    value=strict_json(read_regular(ROOT/SOURCE_INVENTORY,2**20))
    fields(value,{'schema','files'})
    if value['schema']!='ct1-successor-source-paths-v2' or type(value['files']) is not list or value['files']!=sorted(set(value['files'])):
        raise ValueError('SUCCESSOR_CANONICAL_SOURCE_INVENTORY')
    return tuple(value['files'])


def source_path(repo,relative):
    if '..' in Path(repo).parts:raise ValueError('SUCCESSOR_PREPARATION_PATH')
    if (type(relative) is not str or not relative or '\\' in relative or ':' in relative
            or relative.startswith('/') or any(p in ('','.','..') for p in relative.split('/'))):
        raise ValueError('SUCCESSOR_PREPARATION_PATH')
    path=Path(repo).absolute()
    for part in (*reversed(path.parents),path):
        info=part.lstat()
        if stat.S_ISLNK(info.st_mode) or getattr(info,'st_file_attributes',0)&stat.FILE_ATTRIBUTE_REPARSE_POINT:
            raise ValueError('SUCCESSOR_SOURCE_ALIAS')
    for component in relative.split('/'):
        path=path/component;info=path.lstat()
        if stat.S_ISLNK(info.st_mode) or getattr(info,'st_file_attributes',0)&stat.FILE_ATTRIBUTE_REPARSE_POINT:
            raise ValueError('SUCCESSOR_SOURCE_ALIAS')
    return path


def preflight(repo, profile, profile_sha256):
    fields(profile,{'schema','status','release','source_commit','arms','planned_images','planned_slots','implementation_sha256','source_sha256'})
    checked(json_bytes(profile),profile_sha256)
    if (profile.get('schema')!=PROFILE or profile.get('status')!=STATUS
            or profile.get('release')!='NOT_GRANTED' or type(profile['source_commit']) is not str
            or not re.fullmatch('[a-f0-9]{40}',profile['source_commit'])
            or type(profile['planned_images']) is not int or profile['planned_images']!=80
            or type(profile['planned_slots']) is not int or profile['planned_slots']!=240 or profile.get('arms')!=['A','D','F']):
        raise ValueError('SUCCESSOR_PREPARATION_PROFILE')
    repo=Path(repo).absolute()
    if type(profile['source_sha256']) is not dict or set(profile['source_sha256'])!=set(source_inventory()):
        raise ValueError('SUCCESSOR_CANONICAL_SOURCE_CLOSURE')
    for relative,digest in profile['source_sha256'].items():
        if not is_sha256(digest) or relative.startswith('data/'):
            raise ValueError('SUCCESSOR_PREPARATION_PATH')
        checked(read_regular(source_path(repo,relative),2**21),digest)
    contract=checked_contract()
    if profile['implementation_sha256']!=contract.implementation_sha256:
        raise ValueError('SUCCESSOR_PREPARATION_CONTRACT')
    return dict(status=STATUS,release='NOT_GRANTED',source_commit=profile['source_commit'],
                planned_images=80,planned_slots=240,model_calls=0,weights_loaded=False,
                coverage='SCOPED_CPU_IMPLEMENTATION_REAL_IMAGE_EFFICACY_UNVERIFIED',
                implementation_sha256=contract.implementation_sha256,source_files=len(profile['source_sha256']))


def native_entrypoint(*args, **kwargs):
    raise PermissionError('SUCCESSOR_NOT_GRANTED_NATIVE_NOT_RUN')
