"""Tokenizer-only representability diagnostic; no image/model/GT operations."""
import argparse
from copy import deepcopy
import json
import os
from pathlib import Path
import sys
from safeshift.data.saved_reports import json_bytes,sha256
from safeshift.evaluation.ct1_successor import parse_facts
from safeshift.evaluation.ct1_successor_contract import checked_contract,ROOT,REVISION


def examples():
    cases=json.loads((ROOT/'configs/ct1_e2/successor_rubric_fixtures.v2.json').read_bytes())['cases']
    lookup={c['id']:c['facts'] for c in cases}
    minimum=dict(schema_version=2,entities=[],observations=[],domain=dict(status='unknown',selected=None,cues=[],relevance=''),
                 assessment=dict(unassessed_people=True,unassessed_scene=True,overflow=False))
    rows=[('minimum_unknown',minimum)]
    for label,key in [('typical','OPEN_FLAME_positive'),('multiple_witnesses','MULTI_HIT_02_AND03'),
                      ('unknown','OPEN_FLAME_unknown'),('domain_conflict','DOMAIN_conflict')]:rows.append((label,lookup[key]))
    for n in (6,12):
        large=dict(schema_version=2,entities=[dict(id=i,kind='person') for i in range(1,n+1)],
            observations=[dict(id=i,subject=i,part='body',predicate='person_collapsed',state='unknown',visibility='partial',
                region='unknown',target=None,cue=('Synthetic occluded person '+str(i)+' x y z '*30)[:160],relation_detail=None) for i in range(1,n+1)],
            domain=dict(status='unknown',selected=None,cues=[],relevance=''),
            assessment=dict(unassessed_people=True,unassessed_scene=True,overflow=True))
        rows.append((f'entity_heavy_{n}_people_near_field_bounds',large))
    return rows


def measure(snapshot):
    if os.environ.get('HF_HUB_OFFLINE')!='1' or snapshot.name!=REVISION:raise ValueError('F768_OFFLINE_EXACT_REVISION')
    import torch,transformers
    def forbidden(*a,**k):raise AssertionError('F768_NO_WEIGHTS_CUDA_OR_GENERATION')
    transformers.Qwen3VLForConditionalGeneration.from_pretrained=forbidden
    transformers.PreTrainedModel.from_pretrained=forbidden
    for name in ('init','is_available','device_count','current_device','set_device','synchronize','mem_get_info'):
        setattr(torch.cuda,name,forbidden)
    from safeshift.fulltrain.qwen import verify_transformers
    verify_transformers(transformers,ROOT)
    tokenizer=transformers.AutoTokenizer.from_pretrained(str(snapshot),local_files_only=True,trust_remote_code=False)
    contract=checked_contract();rows=[]
    for label,obj in examples():
        # Production preserves tokenizer.decode's exact raw string; no serializer
        # normalizes it. Both explicit styles below are separate possible strings.
        for style,raw in [('compact',json.dumps(obj,ensure_ascii=False,separators=(',',':')).encode()),('pretty_fixture',json_bytes(obj))]:
            parsed=parse_facts(raw);valid=parsed.status=='SUCCESS'
            tokens=len(tokenizer.encode(raw.decode(),add_special_tokens=False))
            rows.append(dict(id=label,serialization=style,raw_sha256=sha256(raw),bytes=len(raw),tokens=tokens,
                parser_status=parsed.status,error=getattr(parsed,'error',None),within_output_cap=tokens<=768,
                within_raw_cap=len(raw)<=8192,synthetic=True,model_output=False))
    return dict(status='MEASURED_TOKENIZER_CPU_ONLY',revision=REVISION,interpreter=sys.executable,
        tokenizer_files={n:sha256((snapshot/n).read_bytes()) for n in ('tokenizer.json','tokenizer_config.json','vocab.json','merges.txt')},
        transformers=transformers.__version__,torch=torch.__version__,python=sys.version,
        prompts={a:dict(sha256=sha256(raw),tokens=len(tokenizer.encode(raw.decode(),add_special_tokens=False))) for a,raw in contract.prompts},
        schema=dict(bytes=len(contract.schema),tokens=len(tokenizer.encode(contract.schema.decode(),add_special_tokens=False)),included_in_prompt=False),
        production_serialization='Exact decoded model string; no output JSON serializer; compact and pretty strings counted separately',
        output_cap=768,raw_cap=8192,examples=rows,weights_loaded=False,model_calls=0,cuda_calls=0,images_read=0,gt_read=0,
        conclusion='Some parser-valid packets exceed768; representability risk, not measured model truncation/coverage/EOS. No prompt/schema/cap changes.')


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--snapshot',required=True,type=Path);p.add_argument('--output',required=True,type=Path)
    a=p.parse_args();value=measure(a.snapshot)
    with a.output.open('xb') as out:out.write(json_bytes(value))
    print(json.dumps(dict(status=value['status'],examples=len(value['examples']),valid=sum(r['parser_status']=='SUCCESS' for r in value['examples']),max_tokens=max(r['tokens'] for r in value['examples']))))


if __name__=='__main__':main()
