"""Optional bounded CT1 observations; never choose a kernel or alter a forward."""

from contextlib import contextmanager
from copy import deepcopy
import json
import math
import sys
import time


class Observer:
    MAX_SAMPLES = 20
    MAX_SUMMARY_BYTES = 48 * 1024
    SAMPLE_SECONDS = .1
    TOTAL_SECONDS = 1.0
    DECODE_SAMPLES = frozenset((1, 2, 4, 8, 16, 32, 64, 128, 256, 512, 767))

    def __init__(self, torch, deadline, *, clock=time.monotonic, timer=None):
        if timer is None:
            from safeshift.fulltrain.supervision import parent_deadline
            timer = parent_deadline
        self.torch, self.deadline = torch, deadline
        self.clock, self.timer = clock, timer
        self.samples, self.errors, self.handles = [], [], []
        self.spent = 0.0
        self.enabled = True
        self.forwards = 0
        self.decode_scoped = False
        self.reset_attempted = False
        self.phase = "before"
        self.phase_peaks = {}
        self.overall = {}
        self.forward_started = None
        self.prefill_wall = None
        self.closed = False
        self.forward_failed = False
        self.hook_cleanup_complete = True
        self.prefill_completed = False

    def _error(self, stage, error):
        if len(self.errors) < 8:
            self.errors.append({"stage": stage, "type": type(error).__name__})
        self.enabled = False

    def _bounded(self, stage, action):
        if not self.enabled:
            return False
        began = self.clock()
        left = self.TOTAL_SECONDS - self.spent
        if (type(self.deadline) not in (int, float) or not math.isfinite(self.deadline)
                or left <= 0 or self.deadline <= began):
            self._error(stage, TimeoutError())
            return False
        try:
            with self.timer(min(self.deadline, began + min(left, self.SAMPLE_SECONDS)), "ct1_vram"):
                action()
            return True
        except Exception as error:
            self._error(stage, error)
            return False
        finally:
            self.spent += max(0.0, self.clock() - began)

    def _sample(self, event, *, sequence_length=None):
        if len(self.samples) >= self.MAX_SAMPLES - (event != "after-generate"):
            return False
        def measure():
            began = self.clock()
            devices = []
            for index in range(2):
                cuda = self.torch.cuda
                free, total = cuda.mem_get_info(index)
                row = {"gpu": index, "free_bytes": free, "total_bytes": total,
                       "allocated_bytes": cuda.memory_allocated(index),
                       "reserved_bytes": cuda.memory_reserved(index),
                       "peak_allocated_bytes": cuda.max_memory_allocated(index),
                       "peak_reserved_bytes": cuda.max_memory_reserved(index)}
                if any(type(v) is not int or not 0 <= v < 2**64 for v in row.values()):
                    raise ValueError("VRAM_COUNTER_INVALID")
                # Sequential counters, not an atomic global memory snapshot.
                row["non_torch_bytes_estimate"] = total - free - row["reserved_bytes"]
                devices.append(row)
            self.samples.append({"event": event, "phase": self.phase,
                                 "forward_index": self.forwards - 1,
                                 "sequence_length": sequence_length,
                                 "monotonic_before": began, "monotonic_after": self.clock(),
                                 "devices": devices})
            phase = self.phase_peaks.setdefault(self.phase, {})
            for row in devices:
                index = str(row["gpu"])
                keys = ("peak_allocated_bytes", "peak_reserved_bytes")
                for target in (phase.setdefault(index, {}), self.overall.setdefault(index, {})):
                    for key in keys:
                        target[key] = max(target.get(key, 0), row[key])
        return self._bounded(event, measure)

    @staticmethod
    def _sequence_length(args, kwargs):
        # Read shape metadata only; never retain a tensor or transfer its data.
        value = kwargs.get("input_ids")
        if value is None:
            value = kwargs.get("inputs_embeds")
        if value is None and args:
            value = args[0]
        shape = getattr(value, "shape", ())
        return int(shape[1]) if len(shape) >= 2 else None

    def _before(self, module, args, kwargs):
        self.forwards += 1
        self.forward_started = self.clock()
        self.phase = "prefill" if self.forwards == 1 else "decode"
        if self.forwards == 1 or self.forwards - 1 in self.DECODE_SAMPLES:
            try:
                length = self._sequence_length(args, kwargs)
                self._sample("forward-entry", sequence_length=length)
            except Exception as error:
                self._error("forward-entry", error)
        # A hook must return None, preserving all original inputs.

    def _after(self, module, args, kwargs, output):
        if self.forwards == 1:
            self.prefill_wall = max(0.0, self.clock() - self.forward_started)
            complete = sys.exc_info()[0] is None and output is not None
            self.prefill_completed = complete
            captured = self._sample("prefill-exit" if complete else "prefill-failed")
            if complete and captured:
                # Never reset failure/OOM evidence. Both device maxima have
                # been captured, and the optional probe alarm is disarmed.
                self.reset_attempted = True
                began = self.clock()
                try:
                    for index in range(2):
                        self.torch.cuda.reset_peak_memory_stats(index)
                    self.decode_scoped = True
                except Exception as error:
                    self._error("phase-reset", error)
                finally:
                    self.spent += max(0.0, self.clock() - began)
        elif self.forwards - 1 in self.DECODE_SAMPLES:
            self._sample("decode-exit")
        # Do not retain or replace output, including on a failed forward.

    def _remove_hooks(self):
        while self.handles:
            handle = self.handles.pop()
            try:
                handle.remove()
            except Exception as error:
                self.hook_cleanup_complete = False
                self._error("hook-removal", error)

    @contextmanager
    def capture(self, model):
        try:
            self._sample("before-generate")
            if self.enabled:
                try:
                    self.handles.append(model.register_forward_pre_hook(self._before, with_kwargs=True))
                    self.handles.append(model.register_forward_hook(self._after, with_kwargs=True, always_call=True))
                except Exception as error:
                    self._error("hook-install", error)
                    self._remove_hooks()
            try:
                yield self
            except BaseException:
                self.forward_failed = True
                raise
        finally:
            self._remove_hooks()
            self._sample("after-generate")
            self.closed = True

    def summary(self):
        value = {"schema": "ct1-vram-phases-v1", "status": "OBSERVED" if not self.errors and not self.forward_failed else "PARTIAL",
                "closed": self.closed, "hook_handles_remaining": len(self.handles),
                "hook_cleanup_complete": self.hook_cleanup_complete,
                "forward_calls": self.forwards, "prefill_calls": min(1, self.forwards),
                "decode_calls": max(0, self.forwards - 1),
                "decode_status": ("NOT_RUN" if self.forwards <= 1 else "UNSCOPED" if not self.decode_scoped
                                  else "OBSERVED" if "decode" in self.phase_peaks else "UNAVAILABLE"),
                "prefill_completed": self.prefill_completed, "forward_failed": self.forward_failed,
                "decode_peaks_reset_after_prefill": self.decode_scoped,
                "peak_reset_attempted": self.reset_attempted,
                "phase_peaks": deepcopy(self.phase_peaks), "whole_call_peaks": deepcopy(self.overall),
                "prefill_host_wall_seconds_without_cuda_sync": self.prefill_wall,
                "observer_seconds": self.spent, "observer_budget_seconds": self.TOTAL_SECONDS,
                "sample_count": len(self.samples), "samples": deepcopy(self.samples),
                "errors": deepcopy(self.errors), "backend": "NOT_PROFILED",
                "semantics": {"free_bytes": "SAMPLED_ONLY_NOT_MINIMUM_AT_PEAK",
                              "non_torch_bytes_estimate": "SEQUENTIAL_TOTAL_MINUS_FREE_MINUS_RESERVED",
                              "phase_peaks": "ALLOCATOR_COUNTERS_NO_CUDA_SYNCHRONIZE",
                              "decode_reserved": "INCLUDES_CACHED_BLOCKS_RETAINED_FROM_PREFILL",
                              "no_forward_or_generation_arguments_changed": True}}
        dropped = 0
        while len(json.dumps(value, sort_keys=True, indent=2).encode()) > self.MAX_SUMMARY_BYTES:
            # Preserve first and final samples; aggregate maxima remain intact.
            value["samples"].pop(1)
            dropped += 1
        value["dropped_sample_count"] = dropped
        return value


def merge_peaks(memory, observation):
    """Preserve legacy whole-call peaks after the observer's phase reset."""
    result = deepcopy(memory)
    for index, row in enumerate(result.get("devices", [])):
        index = str(index)
        peak = observation.get("whole_call_peaks", {}).get(index, {})
        row["peak_bytes"] = max(row.get("peak_bytes", 0), peak.get("peak_allocated_bytes", 0))
        if "peak_reserved_bytes" in peak:
            row["peak_reserved_bytes"] = max(row.get("peak_reserved_bytes", 0), peak["peak_reserved_bytes"])
    return result
