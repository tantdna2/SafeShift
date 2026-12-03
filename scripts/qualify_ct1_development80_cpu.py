"""Offline, CPU-only processor qualification; no model class is constructed.

Use the existing pinned environment and checkpoint metadata. No install/download.
Counts are engineering evidence, never behavior/EOS/VRAM qualification.
"""
import argparse
import importlib.metadata
import inspect
import json
import os
from pathlib import Path
import platform
import sys
import time

from safeshift.data.saved_reports import checked, json_bytes, sha256
from safeshift.evaluation.ct1_successor_contract import checked_contract, REVISION, ROOT

def qualify(snapshot, input_root):
    if snapshot.name!=REVISION:raise ValueError('EXACT_REVISION_REQUIRED')
    if os.environ.get('HF_HUB_OFFLINE')!='1':raise ValueError('OFFLINE_REQUIRED')
    import torch
    import transformers
    from PIL import Image, features
    from safeshift.fulltrain import qwen
    # Tripwires are local to this diagnostic process and prohibit model/CUDA calls.
    def forbidden(*args,**kwargs):raise AssertionError('NO_MODEL_OR_CUDA_CALL_ALLOWED')
    transformers.Qwen3VLForConditionalGeneration.from_pretrained=forbidden
    for name in ('init','is_available','device_count','current_device','set_device','synchronize'):
        setattr(torch.cuda,name,forbidden)
    torch.set_num_threads(2)
    checkpoint_receipt=qwen.verify_snapshot(snapshot,repo=ROOT,weights=False,permit_unread_weights=True)
    processor,tokenizer,t1=qwen.native_setup(snapshot,ROOT)
    contract=checked_contract(); prompts={a:b.decode() for a,b in contract.prompts}
    plan_raw=(input_root/'plan.json').read_bytes();plan=json.loads(plan_raw)
    from safeshift.fulltrain.ct1_successor_run import admit
    slots=admit(plan_raw,plan_sha256=sha256(plan_raw),source_commit=plan['source_commit'])
    expected={s.case_id:s.image_sha256 for s in slots}
    counts={}; started=time.monotonic()
    def count(image):
        result={}
        for arm,text in prompts.items():
            value=processor.apply_chat_template([{'role':'user','content':[{'type':'image','image':image},{'type':'text','text':text}]}],
                tokenize=True,add_generation_prompt=True,return_dict=True,return_tensors='pt',truncation=False)
            if not all(v.device.type=='cpu' for v in value.values()):raise ValueError('CPU_ONLY')
            result[arm]=dict(total=int(value['input_ids'].shape[1]),visual=int((value['input_ids']==tokenizer.convert_tokens_to_ids('<|image_pad|>')).sum()),
                grid=value['image_grid_thw'].tolist(),tensor_shapes={k:list(v.shape) for k,v in value.items()},
                tensor_dtypes={k:str(v.dtype) for k,v in value.items()},attention_mask_sum=int(value['attention_mask'].sum()))
        return result
    for case,digest in expected.items():
        from safeshift.fulltrain.ct1_native import image_from_bytes
        payload=checked((input_root/'images'/f'{case}.png').read_bytes(),digest)
        with image_from_bytes(payload) as image:counts[case]=count(image)
    synthetic={}
    for width,height in ((1,1),(448,448),(2560,1440),(1440,2560)):
        with Image.new('RGB',(width,height)) as image:synthetic[f'{width}x{height}']=count(image)
    fixtures=json.loads((ROOT/'configs/ct1_e2/successor_rubric_fixtures.v2.json').read_bytes())['cases']
    from safeshift.evaluation.ct1_successor import parse_facts
    examples=[]
    for row in fixtures:
        raw=json_bytes(row['facts'])
        if parse_facts(raw).status!='SUCCESS':continue
        examples.append(dict(id=row['id'],bytes=len(raw),tokens=len(tokenizer.encode(raw.decode(),add_special_tokens=False))))
    synthetic_large=dict(schema_version=2,
        entities=[dict(id=i,kind='person') for i in range(1,13)],
        observations=[dict(id=i,subject=i,part='body',predicate='person_collapsed',state='unknown',
            visibility='partial',region='unknown',target=None,cue=('Synthetic occluded person '+str(i)+' x y z '*30)[:160],relation_detail=None) for i in range(1,13)],
        domain=dict(status='unknown',selected=None,cues=[],relevance=''),
        assessment=dict(unassessed_people=True,unassessed_scene=True,overflow=True))
    compact=json.dumps(synthetic_large,separators=(',',':')).encode()
    if parse_facts(compact).status!='SUCCESS':raise ValueError('SYNTHETIC_CAPACITY_EXAMPLE_INVALID')
    examples.append(dict(id='SYNTHETIC_12_OCCLUDED_PEOPLE_NOT_MODEL_OUTPUT',bytes=len(compact),tokens=len(tokenizer.encode(compact.decode(),add_special_tokens=False))))
    metadata={p.name:sha256(p.read_bytes()) for p in snapshot.iterdir() if p.is_file() and p.suffix in ('.json','.txt') and p.name!='model.safetensors.index.json'}
    files={}
    for module in (transformers,inspect.getmodule(type(processor)),inspect.getmodule(type(tokenizer))):
        path=Path(module.__file__);files[str(path)]=sha256(path.read_bytes())
    config=json.loads((snapshot/'config.json').read_bytes())
    all_rows=[r for cases in (counts,synthetic) for row in cases.values() for r in row.values()]
    return dict(status='MEASURED_CPU_OFFLINE',model_calls=0,weights_loaded=False,cuda_calls=0,
        plan_sha256=sha256(plan_raw),source_commit=plan['source_commit'],images=len(expected),slots=len(slots),
        interpreter=sys.executable,interpreter_sha256=sha256(Path(sys.executable).read_bytes()),python=sys.version,platform=platform.platform(),
        versions={n:importlib.metadata.version(n) for n in ('torch','torchvision','transformers','tokenizers','pillow','accelerate','safetensors')},
        pillow_codec=dict(jpeg=features.check('jpg'),zlib=features.check('zlib')),torch_compiled_cuda=torch.version.cuda,
        checkpoint_receipt=checkpoint_receipt,checkpoint_metadata_sha256=metadata,implementation_files_sha256=files,t1=t1,
        prompt_tokens={a:len(tokenizer.encode(t,add_special_tokens=False)) for a,t in prompts.items()},
        prompts_sha256={a:sha256(t.encode()) for a,t in prompts.items()},
        config_max_position_embeddings=config.get('text_config',{}).get('max_position_embeddings'),
        tokenizer_model_max_length=tokenizer.model_max_length,runtime_generation=contract.runtime()['generation'],
        checkpoint_generation_config=json.loads((snapshot/'generation_config.json').read_bytes()),
        schema_serialization=dict(bytes=len(contract.schema),tokens=len(tokenizer.encode(contract.schema.decode(),add_special_tokens=False)),not_prompt=True),
        synthetic_valid_F_examples=examples,output_cap=768,raw_byte_cap=8192,
        planned_inputs=counts,synthetic_inputs=synthetic,max_input=max(r['total'] for r in all_rows),
        input_cap=4800,input_cap_pass=all(r['total']<=4800 for r in all_rows),
        seconds=time.monotonic()-started,limitations=['no behavior/EOS/latency/GPU fit proof','8192-byte accepted schema capacity does not promise all valid packets fit768 tokens'])

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--snapshot',required=True,type=Path);p.add_argument('--input',required=True,type=Path);p.add_argument('--output',required=True,type=Path)
    a=p.parse_args();result=qualify(a.snapshot,a.input)
    with a.output.open('xb') as stream:stream.write(json_bytes(result))

if __name__=='__main__':main()
