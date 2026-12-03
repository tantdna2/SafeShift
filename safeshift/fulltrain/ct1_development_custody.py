"""Bounded v2 journal transport, independent of old operational process trees.

Collection records are local custody evidence, not provider authentication or
cross-VM claims. Public native admission is outside this transport and closed.
"""
from pathlib import Path, PurePosixPath
from io import BytesIO
import re
import stat
import tempfile
import os
import sys
from zipfile import ZipFile, ZIP_DEFLATED

from safeshift.ct1_pilot import read_regular
from safeshift.data.saved_reports import checked,json_bytes,sha256
from safeshift.fulltrain.ct1_run import publish_slot
from safeshift.fulltrain.qwen_semantics import strict_json
from safeshift.pilot.artifacts import safe

LIMIT=128*2**20


def allowed(name):
    return name in ('binding.json','plan.json') or bool(re.fullmatch(
        r'(?:calls/[0-9]{3}/(?:(?:intent|tokens|raw|result|failure|memory)\.json|\.(?:intent|tokens|raw|result|failure|memory)\.json\.[a-f0-9]{32}\.pending)|'
        r'admissions/[0-9]{3}/(?:reservation|closure)\.json|'
        r'(?:custody|claims)/[0-9]{3}\.json|qualification/[a-zA-Z0-9_-]{1,96}/00[1-3]/'
        r'(?:(?:intent|tokens|raw|failure)\.json|\.(?:intent|tokens|raw|failure)\.json\.[a-f0-9]{32}\.pending))',name))


def _inventory(root):
    root=Path(root);result={};size=0
    for path in root.rglob('*'):
        info=path.lstat()
        if stat.S_ISLNK(info.st_mode) or getattr(info,'st_file_attributes',0)&stat.FILE_ATTRIBUTE_REPARSE_POINT:
            raise ValueError('DEVELOPMENT_TRANSPORT_ALIAS')
        if path.is_dir():continue
        name=path.relative_to(root).as_posix()
        if not allowed(name):raise ValueError('DEVELOPMENT_TRANSPORT_MEMBER')
        raw=read_regular(path,512*2**10);size+=len(raw)
        if size>LIMIT or len(result)>=4096:raise ValueError('DEVELOPMENT_TRANSPORT_BOUND')
        result[name]=raw
    return result


def export_journal(root,profile,archive):
    from safeshift.fulltrain.ct1_development_live import measured_jobs,reconstruct
    root=Path(root);measured_jobs(root,profile)  # Refuses open/live/unknown jobs.
    _,ledger=reconstruct(root,profile)
    members=_inventory(root)
    marker=dict(schema='ct1-development-journal-v2',profile_sha256=sha256(json_bytes(profile)),
        ledger_sha256=sha256(ledger),members={n:sha256(b) for n,b in members.items()})
    archive=Path(archive)
    with archive.open('xb') as out:
        with ZipFile(out,'w',compression=ZIP_DEFLATED) as z:
            for name,raw in members.items():z.writestr(name,raw)
            z.writestr('transport.json',json_bytes(marker))
    if archive.stat().st_size>LIMIT:raise ValueError('DEVELOPMENT_COMPRESSED_BOUND')
    return sha256(read_regular(archive,LIMIT))


def restore_journal(archive,archive_sha256,destination,profile,collection,collection_sha256):
    """No operational receipts restored, no overwrite, no implicit job restart.

    The exact collected archive must have terminal/stopped custody. This does
    not authenticate Kaggle status; the future Operator must establish that
    separately before creating this hash-bound local collection record.
    """
    from safeshift.fulltrain.ct1_development_live import binding
    collected=strict_json(checked(collection,collection_sha256))
    if (set(collected)!={'schema','archive_sha256','profile_sha256','terminal_status','old_session_stopped'}
            or collected['schema']!='ct1-development-collection-v2'
            or collected['archive_sha256']!=archive_sha256
            or collected['profile_sha256']!=sha256(json_bytes(profile))
            or collected['terminal_status'] not in ('COMPLETE','ERROR','CANCELLED')
            or collected['old_session_stopped'] is not True):
        raise ValueError('DEVELOPMENT_PARENT_TERMINAL_CUSTODY')
    archive=Path(archive);sealed=checked(read_regular(archive,LIMIT),archive_sha256)
    payload={};total=0
    with ZipFile(BytesIO(sealed)) as z:
        infos=z.infolist()
        if len(infos)>4097:raise ValueError('DEVELOPMENT_ARCHIVE_COUNT')
        for info in infos:
            name=info.filename;p=PurePosixPath(name)
            if (name in payload or p.is_absolute() or '..' in p.parts or p.as_posix()!=name
                    or ':' in name or '\\' in name or info.is_dir()
                    or stat.S_IFMT(info.external_attr>>16) not in (0,stat.S_IFREG)
                    or not (allowed(name) or name=='transport.json') or info.file_size>512*2**10):
                raise ValueError('DEVELOPMENT_ARCHIVE_MEMBER')
            total+=info.file_size
            if total>LIMIT:raise ValueError('DEVELOPMENT_EXPANDED_BOUND')
            payload[name]=z.read(info)  # ZipFile enforces CRC.
    marker=strict_json(payload.pop('transport.json'))
    if (marker['schema']!='ct1-development-journal-v2'
            or marker['profile_sha256']!=sha256(json_bytes(profile))
            or marker['members']!={n:sha256(b) for n,b in payload.items()}
            or strict_json(payload['binding.json'])!=binding(profile)):
        raise ValueError('DEVELOPMENT_ARCHIVE_BINDING')
    destination=Path(destination);safe(destination.parent,destination.name)
    if destination.exists():raise FileExistsError(destination)
    # Full semantic replay completes in an owned temporary tree before publication.
    with tempfile.TemporaryDirectory(prefix='ct1-restore-',dir=destination.parent) as temporary:
        staging=Path(temporary)/'journal'
        _restore_payload(payload,marker,profile,collection_sha256,staging)
        publish_directory(staging,destination)
    return destination


def publish_directory(staging,destination):
    """Atomic no-replace publication, including an empty-directory race."""
    if sys.platform=='linux':
        import ctypes
        libc=ctypes.CDLL(None,use_errno=True)
        rename=libc.renameat2
        rename.argtypes=[ctypes.c_int,ctypes.c_char_p,ctypes.c_int,ctypes.c_char_p,ctypes.c_uint]
        rename.restype=ctypes.c_int
        if rename(-100,os.fsencode(staging),-100,os.fsencode(destination),1)!=0:
            error=ctypes.get_errno();raise OSError(error,os.strerror(error),str(destination))
    elif os.name=='nt':
        os.rename(staging,destination)  # Windows refuses any existing target.
    else:raise RuntimeError('DEVELOPMENT_ATOMIC_NOREPLACE_UNSUPPORTED')


def _restore_payload(payload,marker,profile,collection_sha256,destination):
    destination.mkdir(exist_ok=False)
    for name,raw in payload.items():
        path=safe(destination,name);path.parent.mkdir(parents=True,exist_ok=True)
        with path.open('xb') as stream:stream.write(raw)
    closures={n:sha256(b) for n,b in payload.items() if re.fullmatch(r'admissions/[0-9]{3}/closure.json',n)}
    custody=destination/'custody';custody.mkdir(exist_ok=True)
    prior=sorted(custody.iterdir())
    if [p.name for p in prior]!=[f'{i:03}.json' for i in range(1,len(prior)+1)] or len(prior)>=4:
        raise ValueError('DEVELOPMENT_CUSTODY_PREFIX')
    publish_slot(custody/f'{len(prior)+1:03}.json',dict(collection_sha256=collection_sha256,closures=closures,
        previous_custody_sha256=sha256(prior[-1].read_bytes()) if prior else None))
    from safeshift.fulltrain.ct1_development_live import reconstruct,admit
    for slot in admit(payload['plan.json'],plan_sha256=profile['plan_sha256'],source_commit=profile['source_commit']):
        safe(destination,f'calls/{slot.ordinal:03}').mkdir(parents=True,exist_ok=True)
    _,ledger=reconstruct(destination,profile)
    if sha256(ledger)!=marker['ledger_sha256']:raise ValueError('DEVELOPMENT_REPLAY_MISMATCH')
