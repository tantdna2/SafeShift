"""ADF composition of the unchanged native loader; every live entry is closed."""

from pathlib import Path

from safeshift.evaluation.ct1_successor_contract import ROOT, checked_contract
from safeshift.fulltrain.ct1_successor_run import require_native_release, admit


def _compose_instance(backend, contract, *, version=1):
    """Instance-only prompt replacement; no model or generation access here."""
    from safeshift.fulltrain.ct1_native import Backend
    if type(backend) is not Backend:
        raise ValueError("SUCCESSOR_UNCHANGED_BACKEND_REQUIRED")
    pinned = checked_contract(contract, version=version)
    backend.prompts = {a: text.decode('utf-8') for a, text in pinned.prompts}
    if tuple(backend.prompts) != ('A','D','F'):
        raise ValueError('SUCCESSOR_ADF_PROMPTS')
    return backend


def compose_backend(checkpoint, repo=ROOT, *, before_load, verified_load):
    contract = checked_contract()
    if Path(repo).resolve()!=ROOT:raise ValueError('SUCCESSOR_NATIVE_REPO')
    require_native_release()  # Before checkpoint access, Torch imports or constructor.
    from safeshift.fulltrain.ct1_native import Backend
    backend=Backend(checkpoint,repo,before_load=before_load,verified_load=verified_load)
    return _compose_instance(backend,contract)


def probe_runtime_adf(snapshot, repo, lock, drivers, scratch, output, data, plan_raw, *, plan_sha256, source_commit):
    contract=checked_contract()
    slots=admit(plan_raw,plan_sha256=plan_sha256,source_commit=source_commit)
    if Path(repo).resolve()!=ROOT:raise ValueError('SUCCESSOR_NATIVE_REPO')
    require_native_release()  # No ABI/CUDA/processor/image operation under NOT_GRANTED.
    return _probe_adf(snapshot,repo,lock,drivers,scratch,output,data,slots,contract)


def _probe_adf(snapshot,repo,lock,drivers,scratch,output,data,slots,contract):
    """Preserved technical gates with successor prompts/schedule, never AES probe."""
    require_native_release()
    import os
    from safeshift.fulltrain import ct1_native, environment, gpu_driver, memory, preflight, qwen
    from safeshift.fulltrain.ct1_run import read_sealed, IMAGE_BYTES
    from safeshift.pilot.artifacts import safe,write
    from PIL import Image
    limits=ct1_native.release_budgets(drivers)
    if not Path(os.environ['SAFESHIFT_RUNTIME_ROOT']).is_relative_to(scratch):
        raise ValueError('SUCCESSOR_RUNTIME_OUTSIDE_SCRATCH')
    evidence=output/'evidence'/'runtime-probe'
    memory.observe(evidence,'before-gate')
    resources=environment.resources('qwen3',limits,scratch,output,memory_receipt=evidence/'ram-gate.json',include_ancestors=True)
    storage=preflight.storage_probe(scratch,output,scratch_bytes=limits['scratch_probe_bytes'],output_bytes=limits['output_probe_bytes'])
    driver=gpu_driver.bind(evidence);physical=gpu_driver.hardware('qwen3',limits,driver,evidence,'probe')
    software=environment.software('qwen3',repo,lock);write(evidence/'software.json',software)
    cuda=environment.cuda('qwen3',limits);write(evidence/'cuda.json',cuda)
    metadata=qwen.verify_snapshot(snapshot,repo=repo,weights=False,permit_unread_weights=True)
    processor,tokenizer,_=qwen.native_setup(snapshot,repo)
    prompts={a:text.decode('utf-8') for a,text in contract.prompts}
    with Image.new('RGB',(448,448)) as image:
        sample={a:ct1_native.prepare(processor,image,text)['input_ids'].shape[1] for a,text in prompts.items()}
    text_tokens={a:len(tokenizer.encode(text,add_special_tokens=False)) for a,text in prompts.items()}
    counts={}
    for slot in slots:
        if slot.case_id in counts:continue
        payload=read_sealed(safe(data,'images/'+slot.case_id+'.png'),slot.image_sha256,IMAGE_BYTES)
        with ct1_native.image_from_bytes(payload) as image:
            counts[slot.case_id]={a:ct1_native.prepare(processor,image,text)['input_ids'].shape[1] for a,text in prompts.items()}
    if any(n>4800 for row in (sample,*counts.values()) for n in row.values()):raise ValueError('SUCCESSOR_INPUT_TOKEN_CAP')
    return dict(resources=resources,storage=storage,software=software,physical=physical,cuda=cuda,
                checkpoint_metadata=metadata,fixture_prompt_tokens=sample,text_tokens=text_tokens,
                planned_input_tokens=counts,model_calls=0,weights_loaded=False)


def stage_checkpoint(*args, **kwargs):
    require_native_release()
    from safeshift.fulltrain.ct1_checkpoint import stage
    return stage(*args,**kwargs)


def verified_stage(*args, **kwargs):
    require_native_release()
    from safeshift.fulltrain.ct1_checkpoint import verified_stage as checked_stage
    return checked_stage(*args,**kwargs)
