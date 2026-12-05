"""Synthetic CPU tests for the isolated SM75 attention seam."""

from contextlib import contextmanager
from hashlib import sha256
from pathlib import Path
import sys
import tempfile
from types import ModuleType, SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from safeshift.fulltrain import ct1_sdpa_sm75 as sdpa


class TextAttention:
    num_key_value_groups = 4
    is_causal = True


class VisionAttention:
    pass


class SdpaGuardTests(unittest.TestCase):
    def test_exact_registry_delegation_and_restore_on_error(self):
        original_call = Mock(return_value="native")
        original = {"sdpa": original_call, "other": object()}
        module = SimpleNamespace(ALL_ATTENTION_FUNCTIONS=original, Qwen3VLTextAttention=TextAttention,
                                 Qwen3VLVisionAttention=VisionAttention)
        layers = [SimpleNamespace(self_attn=TextAttention()) for _ in range(36)]
        model = SimpleNamespace(model=SimpleNamespace(language_model=SimpleNamespace(layers=layers)))
        prefill = SimpleNamespace(shape=(1, 32, 3, 128))
        decode = SimpleNamespace(shape=(1, 32, 1, 128))
        with patch.object(sdpa, "verify_sdpa_source", return_value=(None, SimpleNamespace(repeat_kv=object()), dict, module)):
            with patch.object(sdpa, "_prefill", return_value="efficient") as efficient:
                with self.assertRaisesRegex(RuntimeError, "synthetic"):
                    with sdpa.sm75_decoder_prefill_guard(model) as stats:
                        handler = module.ALL_ATTENTION_FUNCTIONS["sdpa"]
                        self.assertEqual(handler(layers[-1].self_attn, prefill), "efficient")
                        self.assertEqual(handler(layers[-1].self_attn, decode, token="untouched"), "native")
                        original_call.assert_called_with(layers[-1].self_attn, decode, token="untouched")
                        self.assertEqual(handler(VisionAttention(), prefill), "native")
                        self.assertEqual(handler(TextAttention(), prefill), "native")
                        self.assertEqual((stats["decode_delegated"], stats["vision_delegated"]), (1, 1))
                        efficient.assert_called_once()
                        raise RuntimeError("synthetic")
            self.assertIs(module.ALL_ATTENTION_FUNCTIONS, original)
            with self.assertRaisesRegex(ValueError, "LAYER_IDENTITY"):
                layers[-1] = layers[0]
                with sdpa.sm75_decoder_prefill_guard(model):
                    self.fail("bad model accepted")

    def test_three_source_hashes_and_callable_identity(self):
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            files = {}
            for name in sdpa.SOURCE_HASHES:
                file = root / name
                file.parent.mkdir(parents=True, exist_ok=True)
                file.write_bytes(name.encode())
                files[name] = sha256(file.read_bytes()).hexdigest()
            transform = ModuleType("transformers")
            transform.__version__ = "4.57.1"
            transform.__file__ = str(root / "__init__.py")
            integration = SimpleNamespace(sdpa_attention_forward=object())
            modeling = SimpleNamespace(ALL_ATTENTION_FUNCTIONS={"sdpa": integration.sdpa_attention_forward})
            modules = {
                "transformers": transform, "torch": SimpleNamespace(__version__="2.10.0+cu128"),
                "accelerate": SimpleNamespace(__version__="1.11.0"),
                "transformers.integrations": SimpleNamespace(sdpa_attention=integration),
                "transformers.modeling_utils": SimpleNamespace(AttentionInterface=dict),
                "transformers.models.qwen3_vl": SimpleNamespace(modeling_qwen3_vl=modeling),
            }
            with patch.dict(sys.modules, modules), patch.object(sdpa, "SOURCE_HASHES", files):
                self.assertIs(sdpa.verify_sdpa_source()[-1], modeling)
                modeling.ALL_ATTENTION_FUNCTIONS["sdpa"] = object()
                with self.assertRaisesRegex(ValueError, "REGISTRY"):
                    sdpa.verify_sdpa_source()
                modeling.ALL_ATTENTION_FUNCTIONS["sdpa"] = integration.sdpa_attention_forward
                for name in files:
                    path = root / name
                    path.write_bytes(b"tampered")
                    with self.assertRaisesRegex(ValueError, "SOURCE_HASH"):
                        sdpa.verify_sdpa_source()
                    path.write_bytes(name.encode())
                modules["torch"].__version__ = "2.6.0+cpu"
                with self.assertRaisesRegex(ValueError, "VERSIONS"):
                    sdpa.verify_sdpa_source()

    def test_gqa_math_equivalence_and_efficient_rejection(self):
        try:
            import torch
        except ImportError:
            self.skipTest("Torch CPU not installed")
        from torch.nn.attention import SDPBackend, sdpa_kernel
        from torch.nn.functional import scaled_dot_product_attention

        # No CUDA is used. The proxy only passes the adapter's device guard
        # while the recording kernel below runs the numerical oracle on CPU.
        class Tensor:
            def __init__(self, data):
                self.data = data
                self.shape = data.shape
                self.ndim = data.ndim
                self.dtype = data.dtype
                self.is_cuda = True
                self.device = SimpleNamespace(index=0)

            def stride(self, dim):
                return self.data.stride(dim)

            def __getitem__(self, index):
                return Tensor(self.data[index])

        @contextmanager
        def recording_kernel(backend):
            self.assertIs(backend, SDPBackend.EFFICIENT_ATTENTION)
            with sdpa_kernel(SDPBackend.MATH):
                yield

        def execute(q, k, v, *, attn_mask, **args):
            return scaled_dot_product_attention(q.data, k.data, v.data,
                                                attn_mask=None if attn_mask is None else attn_mask.data, **args)

        def repeat(tensor, groups):
            return Tensor(tensor.data.repeat_interleave(groups, dim=1))

        proxy = SimpleNamespace(float16=torch.float16, float32=torch.float32, bool=torch.bool,
                                nn=SimpleNamespace(attention=SimpleNamespace(sdpa_kernel=recording_kernel,
                                                                            SDPBackend=SDPBackend),
                                                   functional=SimpleNamespace(scaled_dot_product_attention=execute)))
        g = torch.Generator().manual_seed(41)
        n = 17
        q, k, v = [torch.randn((1, n, h, 128), generator=g, dtype=torch.float16).transpose(1, 2)
                   for h in (32, 8, 8)]
        self.assertFalse(q.is_contiguous())
        bool_mask = torch.ones((1, 1, n, n), dtype=torch.bool).tril()
        additive = torch.zeros(bool_mask.shape, dtype=torch.float16).masked_fill_(~bool_mask, float("-inf"))
        scale = 128 ** -0.5
        for mask in (None, bool_mask, additive):
            with self.subTest(mask=None if mask is None else mask.dtype), sdpa_kernel(SDPBackend.MATH):
                ref = scaled_dot_product_attention(q, k, v, attn_mask=mask, is_causal=mask is None,
                                                    enable_gqa=True, scale=scale)
                out, weights = sdpa._prefill(proxy, repeat, TextAttention(), Tensor(q), Tensor(k), Tensor(v),
                                              None if mask is None else Tensor(mask), scaling=scale)
                self.assertIsNone(weights)
                self.assertTrue(torch.allclose(out, ref.transpose(1, 2), rtol=2e-3, atol=2e-3))
        proxy.nn.attention.sdpa_kernel = Mock(side_effect=RuntimeError("No kernel"))
        proxy.nn.functional.scaled_dot_product_attention = Mock()
        with self.assertRaisesRegex(RuntimeError, "No kernel"):
            sdpa._prefill(proxy, repeat, TextAttention(), Tensor(q), Tensor(k), Tensor(v), None, scaling=scale)
        proxy.nn.functional.scaled_dot_product_attention.assert_not_called()
