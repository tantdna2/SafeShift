"""Local TRAIN-only development preparation. Never reads model outcomes or TEST.

Real outputs must be placed in ignored storage. The prior RGB/EXIF PNG recipe
is reused; source and inference bytes have distinct hashes, never byte parity.
"""
from collections import Counter
from itertools import permutations
from pathlib import Path
import argparse
import json
import secrets

from safeshift.data.saved_reports import checked, confined, git, json_bytes, sha256
from safeshift.pilot.manifest import validate_master
from scripts.prepare_ct1_native_pilot import clean_png, opaque, PREFIX
from scripts.build_qwen3_composite import CONFIG, MASTER
from safeshift.evaluation.ct1_pilot import EXCLUSIONS_SHA256

SEED = 'ct1-development80-owner-20261203-v1'
RULE = dict(version='development80-selection-v1', seed=SEED,
    minimum={'Level01':20,'Level02':20,'Level04':20},
    remaining='20 smallest seeded hashes in all remaining eligible TRAIN, including03',
    strata='minimum classes only; no domain balancing or outcome inputs',
    exclusions=['Pilot48 IDs and original/PNG SHA aliases','Audit16 original/PNG SHA aliases',
                'all nonunique original TRAIN SHA','invalid source SHA or image envelope/decoding',
                'duplicate prepared PNG SHA'],
    png_recipe='unchanged prepare_ct1_native_pilot.clean_png; EXIF transpose/RGB/metadata removal; no resize',
    authority='Owner direct task 20261203; coordinator msg_9a20425c137a adopts minimum20 each by reference, not retroactive SPEC-v1 allocation',
    exposure='TRAIN previously exposed; source/site independence UNKNOWN; no confirmation',
    source='original folder labels only; no annotation/text/prediction reads')

def rank(row, purpose='select'):
    return sha256((SEED+'/'+purpose+'/'+row['sample_id']).encode()), row['sample_id']

def select(rows):
    """Pure metadata selection on already eligible rows. No correctness accepted."""
    if len({r['sample_id'] for r in rows}) != len(rows):
        raise ValueError('DUPLICATE_SAMPLE_ID')
    ordered=sorted(rows,key=rank); chosen=[]
    for level,n in RULE['minimum'].items():
        pool=[r for r in ordered if r['level']==level]
        if len(pool)<n:raise ValueError('INSUFFICIENT_SUPPORT:'+level)
        chosen.extend(pool[:n])
    used={r['sample_id'] for r in chosen}
    chosen.extend([r for r in ordered if r['sample_id'] not in used][:20])
    if len(chosen)!=80:raise ValueError('INSUFFICIENT_80')
    return chosen

def write(path,value):
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('xb') as stream:stream.write(json_bytes(value))

def verify_prior(train,pilot,audit_exclusions,master_rows):
    from PIL import Image,ImageOps
    from io import BytesIO
    plan_raw=checked((pilot/'pilot-input/plan.json').read_bytes(),'a4e1ec60eb966133748b4ee9c145cff7e6ab1d2aaae929d796af8c0d6dbfa4a5')
    audit_raw=checked(audit_exclusions.read_bytes(),EXCLUSIONS_SHA256)
    custody_raw=(pilot/'private-scoring/custody.json').read_bytes()
    custody=json.loads(custody_raw)['samples'];plan=json.loads(plan_raw)['cases']
    byid={r['sample_id']:r for r in master_rows};bycase={r['case_id']:r for r in plan}
    if len(custody)!=48 or len(bycase)!=48 or {r['case_id'] for r in custody}!=set(bycase):raise ValueError('PRIOR_48_IDENTITY')
    for row in custody:
        original=byid[row['sample_id']]
        if row['image_sha256']!=original['image_sha256'] or row['image_locator']!=original['image_locator']:raise ValueError('PRIOR_SOURCE_MAPPING')
        raw=checked(confined(train,original['image_locator'],PREFIX).read_bytes(),original['image_sha256'])
        png=checked((pilot/'pilot-input/images'/f"{row['case_id']}.png").read_bytes(),bycase[row['case_id']]['image_sha256'])
        with Image.open(BytesIO(raw)) as original,Image.open(BytesIO(png)) as blinded:
            rgb=ImageOps.exif_transpose(original).convert('RGB')
            if rgb.size!=blinded.size or rgb.tobytes()!=blinded.convert('RGB').tobytes():raise ValueError('PRIOR_PIXEL_MAPPING')
    return dict(pilot_plan_sha256=sha256(plan_raw),pilot_custody_sha256=sha256(custody_raw),audit_exclusions_sha256=sha256(audit_raw),verified_original_to_png_pixels=48,
                byte_identity=False,note='PNG compressor bytes can differ across Pillow/zlib versions; original and sealed PNG SHA are separately verified')

def prepare(train,pilot,audit_exclusions,output):
    from PIL import Image
    from io import BytesIO
    # Create-only freeze precedes reading even the original GT-bearing master.
    output.mkdir(exist_ok=False)
    write(output/'selection-rule.json',RULE)
    cfg=json.loads((Path(__file__).resolve().parents[1]/CONFIG).read_bytes())
    root=Path(__file__).resolve().parents[1]
    master=checked(git(root,'show',f"{cfg['history_commit']}:{MASTER}"),cfg['historical_files_sha256'][MASTER])
    rows=validate_master(json.loads(master))
    write(output/'private/prior-input-locks.json',verify_prior(train,pilot,audit_exclusions,rows))
    prior=json.loads((pilot/'private-scoring/custody.json').read_bytes())
    prior_plan=json.loads((pilot/'pilot-input/plan.json').read_bytes())
    excluded=set(json.loads(audit_exclusions.read_bytes()))
    excluded.update(r['image_sha256'] for r in prior['samples'])
    excluded.update(r['image_sha256'] for r in prior_plan['cases'])
    ids={r['sample_id'] for r in prior['samples']}
    counts=Counter(r['image_sha256'] for r in rows)
    eligible=[]; rejects=[]; inventory=[]; png_seen=set()
    # Only allowlisted TRAIN locators; never walk a dataset directory.
    ordered=sorted(rows,key=rank)
    for index,row in enumerate(ordered):
        reason=[]; sid=row['sample_id']; digest=row['image_sha256']
        if sid in ids:reason.append('PILOT48_ID')
        if digest in excluded:reason.append('PRIOR_SHA_ALIAS')
        if counts[digest]!=1:reason.append('NONUNIQUE_TRAIN_SHA')
        if reason:
            rejects.append(dict(sample_id=sid,image_sha256=digest,reasons=reason));continue
        path=confined(train,row['image_locator'],PREFIX)
        raw=checked(path.read_bytes(),digest,row['image_size_bytes'])
        try:
            with Image.open(BytesIO(raw)) as image:
                image.load(); geometry=dict(stored_size=list(image.size),orientation=image.getexif().get(274,1),format=image.format,mode=image.mode)
            result=clean_png(raw)
        except (OSError,ValueError) as error:
            rejects.append(dict(sample_id=sid,image_sha256=digest,reasons=['DECODE_OR_ENVELOPE'],error=type(error).__name__));continue
        if result is None:
            rejects.append(dict(sample_id=sid,image_sha256=digest,reasons=['IMAGE_ENVELOPE']));continue
        png,_=result; pd=sha256(png)
        if pd in excluded or pd in png_seen:
            rejects.append(dict(sample_id=sid,image_sha256=digest,png_sha256=pd,reasons=['PREPARED_SHA_ALIAS']));continue
        png_seen.add(pd)
        eligible.append(row)
        inventory.append(dict(sample_id=sid,source_sha256=digest,png_sha256=pd,**geometry))
        support=Counter(r['level'] for r in eligible)
        if len(eligible)>=80 and all(support[level]>=n for level,n in RULE['minimum'].items()):
            # Every later row has a larger selection hash. Once the minimum
            # strata and80 eligible rows exist, no later candidate can enter
            # either the minimum sets or the20 smallest remaining rows.
            # This is exactly select(full_eligible), without unnecessary reads.
            rejects.extend(dict(sample_id=r['sample_id'],image_sha256=r['image_sha256'],reasons=['FIXED_HASH_CUTOFF_NOT_DECODED']) for r in ordered[index+1:])
            break
    chosen=select(eligible); salt=secrets.token_bytes(32)
    write(output/'private/salt.json',dict(salt_hex=salt.hex(),not_for_inference=True))
    byid={r['sample_id']:r for r in inventory}; custody=[]
    # Aliases and execution order are separate from strata and sample locators.
    chosen.sort(key=lambda r:rank(r,'order'))
    orders=list(permutations(('A','D','F')))
    for i,row in enumerate(chosen):
        key=opaque(salt,row['sample_id'])
        raw=checked(confined(train,row['image_locator'],PREFIX).read_bytes(),row['image_sha256'])
        png,_=clean_png(raw)
        if sha256(png)!=byid[row['sample_id']]['png_sha256']:raise ValueError('PNG_RECIPE_CHANGED')
        target=output/'local-input/images'/f'{key}.png'; target.parent.mkdir(parents=True,exist_ok=True)
        with target.open('xb') as stream:stream.write(png)
        custody.append({**row,**byid[row['sample_id']], 'case_id':key,'order':list(orders[i%6])})
    support=dict(Counter(r['level'] for r in chosen))
    write(output/'private/custody.json',dict(master_sha256=sha256(master),selection_sha256=sha256(json_bytes(RULE)),samples=custody,source_independence='UNKNOWN',cloud_rights='UNRESOLVED'))
    write(output/'private/truth.json',dict(cases=[dict(case_id=r['case_id'],true_level=r['level']) for r in custody],not_for_inference=True))
    write(output/'private/support.json',dict(support=support,minimum=RULE['minimum'],natural_prevalence=False))
    write(output/'private/exclusions.json',rejects)
    write(output/'private/train-eligibility.json',inventory)
    write(output/'selection-result.json',dict(images=80,slots=240,support=support,eligible=len(eligible),eligibility_scope='FIXED_HASH_PREFIX_ONLY',excluded=len(rejects),test_reads=0,annotation_reads=0,model_calls=0,cloud_upload='BLOCKED_RIGHTS',source_master_sha256=sha256(master)))

def bind_plan(output,source_commit):
    from safeshift.evaluation.ct1_successor_contract import checked_contract
    from safeshift.fulltrain.ct1_successor_run import admit
    from safeshift.evaluation.ct1_development_release import IMAGE_MARKER
    root=Path(__file__).resolve().parents[1]
    if git(root,'rev-parse',source_commit).decode().strip()!=source_commit or len(source_commit)!=40:raise ValueError('EXACT_SOURCE_COMMIT')
    custody=json.loads((output/'private/custody.json').read_bytes())
    runtime=checked_contract().runtime()
    plan=dict(source_commit=source_commit,runtime_sha256=sha256(json_bytes(runtime)),
        model_id=runtime['model_id'],revision=runtime['revision'],series_id='ct1-development80-20261203-v1',generation=runtime['generation'],
        cases=[dict(case_id=r['case_id'],image_sha256=r['png_sha256'],order=r['order']) for r in custody['samples']])
    raw=json_bytes(plan);digest=sha256(raw)
    slots=admit(raw,plan_sha256=digest,source_commit=source_commit)
    if len(slots)!=240:raise ValueError('EXACT_240')
    write(output/'local-input/plan.json',plan)
    write(output/'local-input'/IMAGE_MARKER,dict(schema=IMAGE_MARKER,images=80,plan_sha256=digest))
    write(output/'private/plan-binding.json',dict(source_commit=source_commit,plan_sha256=digest,runtime_sha256=plan['runtime_sha256'],
        truth_sha256=sha256((output/'private/truth.json').read_bytes()),custody_sha256=sha256((output/'private/custody.json').read_bytes()),
        support_sha256=sha256((output/'private/support.json').read_bytes()),not_for_inference=True))
    return digest

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output',type=Path,required=True);p.add_argument('--bind-source')
    for name in ('train','pilot','audit-exclusions'):p.add_argument('--'+name,type=Path)
    a=p.parse_args()
    if a.bind_source:bind_plan(a.output,a.bind_source)
    else:
        if any(v is None for v in (a.train,a.pilot,a.audit_exclusions)):p.error('TRAIN, Pilot48 and audit exclusions required')
        prepare(a.train,a.pilot,a.audit_exclusions,a.output)

if __name__=='__main__':main()
