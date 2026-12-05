"""Pinned Efficient SDPA for CT1 text prefill in an isolated serial worker."""

from contextlib import contextmanager
from functools import partial
from hashlib import sha256
from pathlib import Path
from time import monotonic
from types import SimpleNamespace

MITIGATION_ID = "sdpa_efficient_text_prefill_sm75_v1"
SOURCE_HASHES = {
    "integrations/sdpa_attention.py": "dc5abe49a98dec3b9026739dfbf2e9a8f3e5272b2916b3c2d404727ac931a013",
    "modeling_utils.py": "bf1c6b2a43cf7c36fb79f37c981424dd6ae78eb863fcaa5d2a37e76c9828611d",
    "models/qwen3_vl/modeling_qwen3_vl.py": "dd63ed3b124232735b3dca1bfa28f9d6b0d3f7182afcb75dde8f3e724b2b22da",
}
PREFILL_LENGTHS = (4215, 4765, 4800)
DECODE_LENGTHS = (5532, 5533)
PROBE_CASES = ("prefill-4215-None", "prefill-4765-None", "prefill-4765-bool",
               "prefill-4765-additive", "prefill-4800-None", "decode-5532", "decode-5533", "vision-14400")


def verify_sdpa_source():
    import accelerate
    import torch
    import transformers

    if (transformers.__version__, torch.__version__, accelerate.__version__) != ("4.57.1", "2.10.0+cu128", "1.11.0"):
        raise ValueError("CT1_SM75_RUNTIME_VERSIONS")
    root = Path(transformers.__file__).resolve().parent
    for name, expected in SOURCE_HASHES.items():
        if sha256((root / name).read_bytes()).hexdigest() != expected:
            raise ValueError("CT1_SM75_SOURCE_HASH:" + name)
    from transformers.integrations import sdpa_attention
    from transformers.modeling_utils import AttentionInterface
    from transformers.models.qwen3_vl import modeling_qwen3_vl

    if modeling_qwen3_vl.ALL_ATTENTION_FUNCTIONS["sdpa"] is not sdpa_attention.sdpa_attention_forward:
        raise ValueError("CT1_SM75_SDPA_REGISTRY")
    return torch, sdpa_attention, AttentionInterface, modeling_qwen3_vl


def _last_contiguous(tensor):
    return tensor if tensor.stride(-1) == 1 else tensor.contiguous()


def _layout(tensor):
    return {"shape": list(tensor.shape), "stride": list(tensor.stride()),
            "offset": tensor.storage_offset(), "dtype": str(tensor.dtype)}


def _prefill(torch, repeat_kv, module, query, key, value, attention_mask, dropout=0.0,
             scaling=None, is_causal=None, *, stats=None, **kwargs):
    n = query.shape[2]
    if (
        not 1 < n <= 4800 or tuple(query.shape) != (1, 32, n, 128)
        or tuple(key.shape) != (1, 8, n, 128) or key.shape != value.shape
        or not query.is_cuda or query.device.index not in (0, 1)
        or any(t.device != query.device or t.dtype != torch.float16 for t in (query, key, value))
        or dropout != 0.0 or module.num_key_value_groups != 4
        or scaling != 128 ** -0.5 or kwargs.get("output_attentions", False)
        or kwargs.get("head_mask") is not None
    ):
        raise ValueError("CT1_SM75_TEXT_PREFILL_CONTRACT")
    if attention_mask is not None:
        if (attention_mask.ndim != 4 or attention_mask.device != query.device
                or attention_mask.dtype not in (torch.bool, torch.float16, torch.float32)
                or attention_mask.shape[0] != 1 or attention_mask.shape[1] not in (1, 32)
                or attention_mask.shape[2] not in (1, n) or attention_mask.shape[3] < n):
            raise ValueError("CT1_SM75_TEXT_PREFILL_MASK")
        attention_mask = _last_contiguous(attention_mask[:, :, :, :n])
    if is_causal is None:
        is_causal = attention_mask is None and module.is_causal
    query = _last_contiguous(query)
    key = _last_contiguous(repeat_kv(key, 4))
    value = _last_contiguous(repeat_kv(value, 4))
    if stats is not None:
        stats["prefill_intercepted"] += 1
        stats["mask_present_calls"] += int(attention_mask is not None)
        if len(stats["samples"]) < 6:
            stats["samples"].append({"device": str(query.device), "q": _layout(query),
                                     "k": _layout(key), "v": _layout(value),
                                     "mask": None if attention_mask is None else _layout(attention_mask),
                                     "is_causal": is_causal})
    with torch.nn.attention.sdpa_kernel(torch.nn.attention.SDPBackend.EFFICIENT_ATTENTION):
        result = torch.nn.functional.scaled_dot_product_attention(
            query, key, value, attn_mask=attention_mask, dropout_p=dropout,
            is_causal=is_causal, scale=scaling, enable_gqa=False,
        )
    return result.transpose(1, 2).contiguous(), None


@contextmanager
def sm75_decoder_prefill_guard(model):
    torch, integration, interface, modeling = verify_sdpa_source()
    original = modeling.ALL_ATTENTION_FUNCTIONS
    original_sdpa = original["sdpa"]
    modules = tuple(layer.self_attn for layer in model.model.language_model.layers)
    identities = {id(module) for module in modules}
    if len(modules) != 36 or len(identities) != 36 or any(type(m) is not modeling.Qwen3VLTextAttention for m in modules):
        raise ValueError("CT1_SM75_TEXT_LAYER_IDENTITY")
    stats = dict(prefill_intercepted=0, decode_delegated=0, vision_delegated=0, mask_present_calls=0, samples=[])

    def dispatch(module, query, *args, **kwargs):
        if id(module) in identities:
            if query.shape[2] > 1:
                return _prefill(torch, integration.repeat_kv, module, query, *args, stats=stats, **kwargs)
            stats["decode_delegated"] += 1
        elif type(module) is modeling.Qwen3VLVisionAttention:
            stats["vision_delegated"] += 1
        return original_sdpa(module, query, *args, **kwargs)

    local = interface()
    for key in original:
        local[key] = original[key]
    local["sdpa"] = dispatch
    modeling.ALL_ATTENTION_FUNCTIONS = local
    try:
        yield stats
    finally:
        modeling.ALL_ATTENTION_FUNCTIONS = original


def _text_inputs(torch, modeling, device, q_len, kv_len):
    from transformers.cache_utils import DynamicCache

    def project(n, h):
        return torch.zeros((1, n, h * 128), device=device, dtype=torch.float16).view(1, n, h, 128).transpose(1, 2)

    cache = DynamicCache()
    if q_len != kv_len:
        cache.update(project(kv_len - 1, 8), project(kv_len - 1, 8), 0)
    cos = torch.ones((1, q_len, 128), device=device, dtype=torch.float16)
    q, k = modeling.apply_rotary_pos_emb(project(q_len, 32), project(q_len, 8), cos, torch.zeros_like(cos))
    k, v = cache.update(k, project(q_len, 8), 0)
    return q, k, v


def _vision_inputs(torch, modeling, device):
    n = 14400
    qkv = torch.zeros((n, 3 * 16 * 72), device=device, dtype=torch.float16)
    q, k, v = qkv.reshape(n, 3, 16, 72).permute(1, 0, 2, 3).unbind(0)
    cos = torch.ones((n, 72), device=device, dtype=torch.float32)
    q, k = modeling.apply_rotary_pos_emb_vision(q, k, cos, torch.zeros_like(cos))
    return tuple(t.transpose(0, 1).unsqueeze(0) for t in (q, k, v))


def _causal_mask(torch, k_len, device, kind):
    positions = torch.arange(k_len, device=device)
    keep = (positions[None, :] <= positions[:, None])[None, None]
    if kind == "bool":
        return keep
    return torch.zeros(keep.shape, device=device, dtype=torch.float16).masked_fill_(~keep, float("-inf"))


def _probe_case(torch, device, name, inputs, run, *, mask_kind=None, causal):
    cuda = torch.cuda
    cuda.synchronize(device)
    start = monotonic()
    free, total = cuda.mem_get_info(device)
    base_allocated, base_reserved = cuda.memory_allocated(device), cuda.memory_reserved(device)
    cuda.reset_peak_memory_stats(device)
    q, k, v = inputs()
    if name.startswith("vision") and v.storage_offset() != 2304:
        raise ValueError("CT1_SM75_PROBE_VISION_LAYOUT")
    mask = None if mask_kind is None else _causal_mask(torch, k.shape[2], device, mask_kind)
    stats = dict(prefill_intercepted=0, mask_present_calls=0, samples=[])
    prefill = name.startswith("prefill")
    out, weights = run(q, k, v, mask, **({"stats": stats} if prefill else {}))
    finite = all(bool(torch.isfinite(t).all().item()) for t in (q, k, v, out))
    cuda.synchronize(device)
    if (not finite or weights is not None or tuple(out.shape) != (1, q.shape[2], q.shape[1], q.shape[3])
            or not out.is_contiguous() or out.dtype != torch.float16):
        raise ValueError("CT1_SM75_PROBE_RESULT:" + name)
    end_free, _ = cuda.mem_get_info(device)
    return {
        "case": name, "q": _layout(q), "k": _layout(k), "v": _layout(v), "output": _layout(out),
        "mask": None if mask is None else _layout(mask), "is_causal": causal, "finite": finite,
        "backend": "EFFICIENT_ATTENTION" if prefill else "DEFAULT_NOT_PROFILED",
        "effective_prefill_inputs": stats["samples"],
        "memory_bytes": dict(baseline_allocated=base_allocated, baseline_reserved=base_reserved,
                             baseline_driver_free=free, driver_free_after=end_free, total=total,
                             peak_allocated=cuda.max_memory_allocated(device), peak_reserved=cuda.max_memory_reserved(device)),
        "wall_ms": round((monotonic() - start) * 1000),
    }


def _probe_oracle(torch, device, run):
    n = 33
    q = torch.zeros((1, n, 32, 128), device=device, dtype=torch.float16).transpose(1, 2)
    k = torch.zeros((1, n, 8, 128), device=device, dtype=torch.float16).transpose(1, 2)
    v = torch.arange(n, device=device, dtype=torch.float16)[None, :, None, None].repeat(1, 1, 8, 128).transpose(1, 2)
    expected = (torch.arange(n, device=device, dtype=torch.float16) / 2)[None, :, None, None]
    for kind in (None, "bool", "additive"):
        mask = None if kind is None else _causal_mask(torch, n, device, kind)
        output, _ = run(q, k, v, mask)
        if not torch.allclose(output, expected.expand_as(output), rtol=2e-3, atol=2e-3):
            raise ValueError("CT1_SM75_PROBE_CAUSAL_ORACLE")


def probe_sm75_sdpa_envelope():
    """Check dispatch and allocation on the real VM with no model weights."""
    torch, integration, _, modeling = verify_sdpa_source()
    if torch.cuda.device_count() != 2:
        raise ValueError("CT1_SM75_PROBE_DEVICE_COUNT")
    text = SimpleNamespace(num_key_value_groups=4, is_causal=True)
    vision = SimpleNamespace(num_key_value_groups=1, is_causal=False)
    efficient = partial(_prefill, torch, integration.repeat_kv, text, scaling=128 ** -0.5)
    original = integration.sdpa_attention_forward
    decode = partial(original, text, scaling=128 ** -0.5, is_causal=False)
    visual = partial(original, vision, scaling=72 ** -0.5, is_causal=False)
    devices = []
    for index in range(2):
        device = torch.device(f"cuda:{index}")
        capability = torch.cuda.get_device_capability(device)
        if capability != (7, 5):
            raise ValueError("CT1_SM75_PROBE_CAPABILITY")
        with torch.cuda.device(device), torch.inference_mode():
            cases = []
            for n in PREFILL_LENGTHS:
                inputs = partial(_text_inputs, torch, modeling, device, n, n)
                for kind in ((None, "bool", "additive") if n == 4765 else (None,)):
                    cases.append(_probe_case(torch, device, f"prefill-{n}-{kind}", inputs, efficient,
                                             mask_kind=kind, causal=kind is None))
                    torch.cuda.empty_cache()
            for n in DECODE_LENGTHS:
                inputs = partial(_text_inputs, torch, modeling, device, 1, n)
                cases.append(_probe_case(torch, device, f"decode-{n}", inputs, decode, causal=False))
                torch.cuda.empty_cache()
            cases.append(_probe_case(torch, device, "vision-14400", partial(_vision_inputs, torch, modeling, device),
                                     visual, causal=False))
            torch.cuda.empty_cache()
            _probe_oracle(torch, device, efficient)
            torch.cuda.empty_cache()
        devices.append({"device": index, "capability": list(capability), "cases": cases, "causal_oracle": "PASS"})
    return {"status": "PASS", "runtime_vram_mitigation": MITIGATION_ID, "source_sha256": SOURCE_HASHES,
            "weights_loaded": False, "slot_intents": 0, "devices": devices}
