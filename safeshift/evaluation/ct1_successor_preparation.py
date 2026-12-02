"""Read-only source-bound preparation; no acquisition inputs or live launcher."""

from pathlib import Path

from safeshift.ct1_pilot import read_regular
from safeshift.data.saved_reports import checked,json_bytes,sha256
from safeshift.evaluation.ct1_successor_contract import checked_contract
from safeshift.evaluation.full_train_benchmark import is_sha256

PROFILE='safeshift-ct1-successor-development80-preparation-v1'
STATUS='PREPARED_NOT_RUN'


def preflight(repo, profile, profile_sha256):
    checked(json_bytes(profile),profile_sha256)
    if (profile.get('schema')!=PROFILE or profile.get('status')!=STATUS
            or profile.get('release')!='NOT_GRANTED' or len(profile.get('source_commit',''))!=40
            or profile.get('planned_slots')!=240 or profile.get('arms')!=['A','D','F']):
        raise ValueError('SUCCESSOR_PREPARATION_PROFILE')
    repo=Path(repo).resolve()
    for relative,digest in profile['source_sha256'].items():
        if not is_sha256(digest) or relative.startswith('data/') or '..' in Path(relative).parts or Path(relative).is_absolute():
            raise ValueError('SUCCESSOR_PREPARATION_PATH')
        checked(read_regular(repo/relative,2**20),digest)
    contract=checked_contract()
    if profile['implementation_sha256']!=contract.implementation_sha256:
        raise ValueError('SUCCESSOR_PREPARATION_CONTRACT')
    return dict(status=STATUS,release='NOT_GRANTED',source_commit=profile['source_commit'],
                planned_images=80,planned_slots=240,model_calls=0,weights_loaded=False,
                coverage='SCOPED_CPU_IMPLEMENTATION_REAL_IMAGE_EFFICACY_UNVERIFIED',
                implementation_sha256=contract.implementation_sha256,source_files=len(profile['source_sha256']))


def native_entrypoint(*args, **kwargs):
    raise PermissionError('SUCCESSOR_NOT_GRANTED_NATIVE_NOT_RUN')
