"""Synthetic observer contracts; no provider, real image, checkpoint or GPU."""

from contextlib import nullcontext
from importlib.util import find_spec
import json
import signal
import sys
from threading import Thread
import time
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from safeshift import ct1_vram
from safeshift.fulltrain import ct1_native


class FakeCuda:
    def __init__(self):
        self.peaks = [100, 100]
        self.reserved_peaks = [200, 200]
        self.reset_count = 0

    def mem_get_info(self, device):
        return 1700, 2000

    def memory_allocated(self, device):
        return 100

    def memory_reserved(self, device):
        return 200

    def max_memory_allocated(self, device):
        return self.peaks[device]

    def max_memory_reserved(self, device):
        return self.reserved_peaks[device]

    def reset_peak_memory_stats(self, device):
        self.reset_count += 1
        self.peaks[device] = 100
        self.reserved_peaks[device] = 200

    def forward_peak(self, prefill):
        for device in range(2):
            self.peaks[device] = max(self.peaks[device], (700 if prefill else 400)+device)
            self.reserved_peaks[device] = max(self.reserved_peaks[device], (900 if prefill else 500)+device)


class Handle:
    def __init__(self, owner, hooks, hook):
        self.owner, self.hooks, self.hook = owner, hooks, hook

    def remove(self):
        self.hooks.remove(self.hook)


class Model:
    def __init__(self, cuda):
        self.cuda = cuda
        self.pre, self.post = [], []
        self._hf_hook = object()

    def register_forward_pre_hook(self, hook, *, with_kwargs):
        assert with_kwargs
        self.pre.append(hook)
        return Handle(self, self.pre, hook)

    def register_forward_hook(self, hook, *, with_kwargs, always_call):
        assert with_kwargs and always_call
        self.post.append(hook)
        return Handle(self, self.post, hook)

    def forward(self, length, *, fail=False):
        inputs = {"input_ids": SimpleNamespace(shape=(1, length))}
        for hook in list(self.pre):
            assert hook(self, (), inputs) is None
        output = None
        try:
            self.cuda.forward_peak(length > 1)
            if fail:
                raise RuntimeError("synthetic forward failure")
            output = object()
            return output
        finally:
            for hook in list(self.post):
                assert hook(self, (), inputs, output) is None


class ObserverTests(unittest.TestCase):
    def observer(self, cuda=None, **kw):
        cuda = cuda or FakeCuda()
        return ct1_vram.Observer(SimpleNamespace(cuda=cuda), time.monotonic()+10,
                                 timer=lambda *_: nullcontext(), **kw), cuda

    def test_phase_peaks_whole_call_merge_and_hook_lifecycle(self):
        observer, cuda = self.observer()
        model = Model(cuda)
        accelerate_hook = model._hf_hook
        with observer.capture(model):
            a = model.forward(4496)
            b = model.forward(1)
        self.assertIsNot(a, b)
        self.assertIs(model._hf_hook, accelerate_hook)
        self.assertEqual((model.pre, model.post), ([], []))
        value = observer.summary()
        self.assertEqual(value["status"], "OBSERVED")
        self.assertEqual(value["phase_peaks"]["prefill"]["0"]["peak_allocated_bytes"], 700)
        self.assertEqual(value["phase_peaks"]["decode"]["0"]["peak_allocated_bytes"], 400)
        self.assertTrue(value["decode_peaks_reset_after_prefill"])
        self.assertEqual(value["whole_call_peaks"]["0"]["peak_reserved_bytes"], 900)
        old = {"devices": [{"peak_bytes": 400}, {"peak_bytes": 401}]}
        merged = ct1_vram.merge_peaks(old, value)
        self.assertEqual(merged["devices"][0]["peak_bytes"], 700)
        self.assertEqual(merged["devices"][1]["peak_bytes"], 701)
        self.assertEqual(old["devices"][0]["peak_bytes"], 400)
        self.assertEqual(value["decode_calls"], 1)
        self.assertEqual(value["backend"], "NOT_PROFILED")

    def test_failed_prefill_preserves_error_and_native_peak_counters(self):
        observer, cuda = self.observer()
        model = Model(cuda)
        with self.assertRaisesRegex(RuntimeError, "synthetic forward"):
            with observer.capture(model):
                model.forward(4496, fail=True)
        value = observer.summary()
        self.assertEqual(cuda.reset_count, 0)
        self.assertEqual(cuda.peaks, [700, 701])
        self.assertFalse(value["peak_reset_attempted"])
        self.assertTrue(value["forward_failed"])
        self.assertFalse(value["prefill_completed"])
        self.assertEqual(value["status"], "PARTIAL")
        self.assertEqual((model.pre, model.post), ([], []))

    def test_single_forward_has_no_decode_phase(self):
        observer, cuda = self.observer()
        model = Model(cuda)
        with observer.capture(model):
            model.forward(7)
        value = observer.summary()
        self.assertEqual(value["decode_calls"], 0)
        self.assertEqual(value["decode_status"], "NOT_RUN")

    def test_failed_hook_install_removes_partial_registration(self):
        observer, cuda = self.observer()
        model = Model(cuda)
        with patch.object(model, "register_forward_hook", side_effect=RuntimeError("synthetic install")):
            with observer.capture(model):
                model.forward(5)
        self.assertFalse(model.pre)
        self.assertEqual(observer.summary()["status"], "PARTIAL")

    def test_query_error_is_optional_and_does_not_change_forward(self):
        observer, cuda = self.observer()
        model = Model(cuda)
        with patch.object(cuda, "mem_get_info", side_effect=RuntimeError("synthetic probe")):
            with observer.capture(model):
                result = model.forward(5)
        self.assertIsNotNone(result)
        self.assertEqual(observer.summary()["sample_count"], 0)
        self.assertFalse(model.pre or model.post)

    def test_failed_hook_removal_is_explicit_not_a_false_cleanup_pass(self):
        observer, cuda = self.observer()
        model = Model(cuda)
        with patch.object(Handle, "remove", side_effect=RuntimeError("synthetic removal failure")):
            with observer.capture(model):
                model.forward(5)
        row = observer.summary()
        self.assertFalse(row["hook_cleanup_complete"])
        self.assertEqual(row["status"], "PARTIAL")

    @unittest.skipUnless(sys.platform == "linux", "Linux optional timers")
    def test_phase_reset_is_outside_the_probe_alarm(self):
        cuda = FakeCuda()
        observer = ct1_vram.Observer(SimpleNamespace(cuda=cuda), time.monotonic()+5)
        model = Model(cuda)
        original = cuda.reset_peak_memory_stats
        def reset(device):
            self.assertEqual(signal.getitimer(signal.ITIMER_REAL), (0, 0))
            original(device)
        with patch.object(cuda, "reset_peak_memory_stats", side_effect=reset):
            with observer.capture(model):
                model.forward(5)
        self.assertTrue(observer.decode_scoped)

    def test_shared_observation_budget_stops_queries_but_not_forwards(self):
        class Clock:
            now = 0.0
            def __call__(self):
                return self.now
        clock = Clock()
        cuda = FakeCuda()
        original = cuda.mem_get_info
        def spend(device):
            clock.now += .04
            return original(device)
        cuda.mem_get_info = spend
        observer = ct1_vram.Observer(SimpleNamespace(cuda=cuda), 100,
            clock=clock, timer=lambda *_: nullcontext())
        model = Model(cuda)
        with observer.capture(model):
            model.forward(4496)
            for _ in range(767):
                model.forward(1)
        self.assertEqual(observer.forwards, 768)
        self.assertLess(observer.spent, 1.1)
        self.assertEqual(observer.summary()["status"], "PARTIAL")

    def test_partial_reset_is_reported_unscoped_and_preserves_saved_maxima(self):
        observer, cuda = self.observer()
        reset = cuda.reset_peak_memory_stats
        def fail(device):
            if device == 1:
                raise RuntimeError("synthetic reset failure")
            reset(device)
        model = Model(cuda)
        with patch.object(cuda, "reset_peak_memory_stats", side_effect=fail):
            with observer.capture(model):
                model.forward(4496)
                model.forward(1)
        value = observer.summary()
        self.assertEqual(value["decode_status"], "UNSCOPED")
        self.assertEqual(value["whole_call_peaks"]["0"]["peak_allocated_bytes"], 700)

    def test_free_bytes_are_sampled_and_non_torch_is_sequential_estimate(self):
        observer, cuda = self.observer()
        with observer.capture(Model(cuda)):
            pass
        value = observer.summary()
        row = value["samples"][0]["devices"][0]
        self.assertEqual(row["non_torch_bytes_estimate"], 100)
        self.assertEqual(value["semantics"]["free_bytes"], "SAMPLED_ONLY_NOT_MINIMUM_AT_PEAK")

    def test_bounded_samples_and_serialized_record_fit(self):
        observer, cuda = self.observer()
        model = Model(cuda)
        with observer.capture(model):
            model.forward(4496)
            for _ in range(767):
                model.forward(1)
        value = observer.summary()
        self.assertEqual(value["forward_calls"], 768)
        self.assertLessEqual(value["sample_count"], observer.MAX_SAMPLES)
        self.assertEqual(value["samples"][-1]["event"], "after-generate")
        memory = {"devices": [{"peak_bytes": 400}, {"peak_bytes": 401}], "vram_telemetry": value}
        self.assertLess(len(json.dumps(memory, indent=2).encode()), 65536)

    def test_summary_is_frozen_copy_and_has_no_tensor_references(self):
        observer, cuda = self.observer()
        model = Model(cuda)
        with observer.capture(model):
            model.forward(4)
        a = observer.summary()
        a["samples"].clear()
        b = observer.summary()
        self.assertTrue(b["samples"])
        self.assertEqual(json.loads(json.dumps(b))["sample_count"], b["sample_count"])

    @unittest.skipUnless(sys.platform == "linux", "Linux bounded optional observer")
    def test_stalled_probe_has_timer_and_remains_optional(self):
        cuda = FakeCuda()
        observer = ct1_vram.Observer(SimpleNamespace(cuda=cuda), time.monotonic()+5)
        model = Model(cuda)
        began = time.monotonic()
        with patch.object(cuda, "mem_get_info", side_effect=lambda *_: time.sleep(5)):
            with observer.capture(model):
                result = model.forward(5)
        self.assertIsNotNone(result)
        self.assertLess(time.monotonic()-began, .5)
        self.assertEqual(observer.summary()["errors"][0]["type"], "TimeoutError")
        self.assertEqual(signal.getitimer(signal.ITIMER_REAL), (0, 0))

    @unittest.skipUnless(sys.platform == "linux", "Linux nested timer preservation")
    def test_existing_timer_is_not_replaced_or_cancelled(self):
        cuda = FakeCuda()
        observer = ct1_vram.Observer(SimpleNamespace(cuda=cuda), time.monotonic()+5)
        signal.setitimer(signal.ITIMER_REAL, 4)
        try:
            with observer.capture(Model(cuda)):
                pass
            self.assertGreater(signal.getitimer(signal.ITIMER_REAL)[0], 0)
            self.assertEqual(observer.summary()["status"], "PARTIAL")
        finally:
            signal.setitimer(signal.ITIMER_REAL, 0)

    def test_record_memory_merges_prefill_peak_after_cleanup(self):
        backend = ct1_native.Backend.__new__(ct1_native.Backend)
        backend.direct_route = True
        backend.cleanup_error = None
        backend.call_vram = {"whole_call_peaks": {"0": {"peak_allocated_bytes": 700, "peak_reserved_bytes": 900}}}
        backend.failure_memory = lambda: {"devices": [{"peak_bytes": 400, "peak_reserved_bytes": 500}]}
        row = backend.record_memory()
        self.assertEqual(row["devices"][0]["peak_bytes"], 700)
        self.assertEqual(row["devices"][0]["peak_reserved_bytes"], 900)

    def test_stale_call_summary_cleared_before_preparation_failure(self):
        backend = ct1_native.Backend.__new__(ct1_native.Backend)
        backend.torch = SimpleNamespace()
        backend.model = SimpleNamespace()
        backend.cleanup_error = None
        backend.call_vram = {"old_call": True}
        with patch.object(ct1_native.qwen, "loaded_state", side_effect=ValueError("synthetic early stop")):
            with self.assertRaisesRegex(ValueError, "early stop"):
                backend.generate(b"", "A", None, None)
        self.assertIsNone(backend.call_vram)


@unittest.skipUnless(sys.platform == "linux" and all(find_spec(n) for n in ("torch", "transformers", "accelerate")),
                     "pinned Linux tiny HF model")
class PinnedObserverTests(unittest.TestCase):
    def test_actual_hf_greedy_parity_and_accelerate_hook_preservation(self):
        import torch
        from accelerate import dispatch_model
        from transformers import Qwen3VLConfig, Qwen3VLForConditionalGeneration
        torch.manual_seed(19)
        cfg = Qwen3VLConfig(
            text_config={"vocab_size": 64, "hidden_size": 32, "intermediate_size": 64,
                         "num_hidden_layers": 1, "num_attention_heads": 4, "num_key_value_heads": 2,
                         "head_dim": 8, "bos_token_id": 1, "eos_token_id": 2, "pad_token_id": 0,
                         "rope_scaling": {"rope_type": "default", "mrope_section": [2, 1, 1]}},
            vision_config={"depth": 1, "hidden_size": 16, "intermediate_size": 32,
                           "out_hidden_size": 32, "num_heads": 2, "patch_size": 2,
                           "deepstack_visual_indexes": []})
        model = dispatch_model(Qwen3VLForConditionalGeneration(cfg).eval(), {"": "cpu"}, force_hooks=True)
        hook = model._hf_hook
        ids = torch.tensor([[1, 4, 5, 6]])
        with torch.inference_mode():
            expected = model.generate(ids, do_sample=False, max_new_tokens=4)
            observer = ct1_vram.Observer(SimpleNamespace(cuda=FakeCuda()), time.monotonic()+10)
            with observer.capture(model):
                actual = model.generate(ids, do_sample=False, max_new_tokens=4)
        self.assertTrue(torch.equal(expected, actual))
        self.assertIs(model._hf_hook, hook)
        self.assertFalse(model._forward_pre_hooks or model._forward_hooks)
        self.assertTrue(observer.summary()["hook_cleanup_complete"])
        self.assertGreater(observer.forwards, 0)
        self.assertFalse(torch.cuda.is_initialized())


if __name__ == "__main__":
    unittest.main()
