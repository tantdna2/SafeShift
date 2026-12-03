"""Bounded opt-in admission during observed transient balloon pressure.

CPU diagnostic by default; explicit CT1 direct-smoke pre-heavy extension only.
No setup/shared native policy, memory credit, retry, cache change or driver control.
Every admission still needs actual min(host, visible cgroups) >= the old floor.
Thirty seconds is one reversible engineering budget for the entire candidate.
"""
from pathlib import Path
import math
import time

from . import environment, supervision


def sample(proc=Path("/proc/meminfo"), cgroup=Path("/sys/fs/cgroup")):
    began = time.monotonic()
    # One bounded meminfo read for all host operands; cgroup files are still
    # sequential observations, not an atomic snapshot of the whole VM.
    ram = environment.host_memory(proc, cgroup, details=True, include_ancestors=True,
                                  meminfo_fields=("Balloon",))
    balloon = ram["meminfo_bytes"]["Balloon"]
    events = {}
    for key in ram["cgroups"]:
        path = Path(key)
        if path.name != "memory.max" or path.is_absolute() or ".." in path.parts:
            raise ValueError("R5_CGROUP_V2_REQUIRED")
        group = cgroup.joinpath(*path.parts[:-1])
        with (group / "memory.events").open(encoding="ascii") as stream:
            raw = stream.read(65537)
        if len(raw) > 65536:
            raise ValueError("R5_EVENTS_BOUND")
        counters = {}
        for line in raw.splitlines():
            name, value = line.split()
            if name in counters or not value.isascii() or not value.isdecimal():
                raise ValueError("R5_EVENTS_INVALID")
            counters[name] = int(value)
        events[key] = {name: counters[name] for name in ("oom", "oom_kill")}
    return {"begin_monotonic": began, "end_monotonic": time.monotonic(),
            "memory": ram, "balloon_bytes": balloon, "oom_events": events}


class BalloonRecovery:
    TOTAL_SECONDS = 30.0
    POLL_SECONDS = 1.0
    MAX_AGE_SECONDS = 1.0
    RESERVE_SECONDS = 1.0

    def __init__(self, floor, record, *, probe=sample, clock=time.monotonic,
                 sleep=time.sleep, timer=supervision.parent_deadline, scope="CPU_DIAGNOSTIC_ONLY"):
        if scope not in ("CPU_DIAGNOSTIC_ONLY", "CT1_DIRECT_SMOKE_PRE_HEAVY_ONLY"):
            raise ValueError("R5_SCOPE")
        self.scope = scope
        self.floor, self.record, self.probe = floor, record, probe
        self.clock, self.sleep, self.timer = clock, sleep, timer
        self.spent_seconds = 0.0

    def validate(self, value):
        now = self.clock()
        began, ended = value["begin_monotonic"], value["end_monotonic"]
        if not all(type(t) in (int, float) for t in (began, ended)) or not began <= ended <= now:
            raise ValueError("INVALID_READING_CLOCK")
        if now - began > self.MAX_AGE_SECONDS:
            raise ValueError("STALE_READING")
        ram, balloon, oom = value["memory"], value["balloon_bytes"], value["oom_events"]
        host = ram["host_mem_available_bytes"]
        total = ram["meminfo_bytes"]["MemTotal"]
        if (type(total) is not int or total <= 0 or type(host) is not int or not 0 <= host <= total
                or type(balloon) is not int or not 0 <= balloon <= total
                or ram["meminfo_bytes"]["Balloon"] != balloon):
            raise ValueError("INVALID_READING")
        groups = ram["cgroups"]
        if not groups or set(groups) != set(oom):
            raise ValueError("MISSING_CGROUP_OR_EVENTS")
        remaining = []
        for key, row in groups.items():
            if set(oom[key]) != {"oom", "oom_kill"} or any(type(v) is not int or v < 0 for v in oom[key].values()):
                raise ValueError("INVALID_OOM_COUNTER")
            if any(oom[key].values()):
                raise ValueError("OOM_OBSERVED")
            if row["limit_bytes"] != "max":
                limit, usage, free = row["limit_bytes"], row["usage_bytes"], row["remaining_bytes"]
                if any(type(v) is not int or v < 0 for v in (limit, usage, free)) or not limit:
                    raise ValueError("INVALID_CGROUP_COUNTER")
                if free != max(0, limit-usage):
                    raise ValueError("INCONSISTENT_CGROUP_COUNTER")
                remaining.append(free)
        actual = min([host, *remaining])
        if type(ram["available_bytes"]) is not int or ram["available_bytes"] != actual:
            raise ValueError("INCONSISTENT_ACTUAL_AVAILABLE")
        if any(free < self.floor for free in remaining):
            raise ValueError("CGROUP_SHORTAGE")
        return actual, host, balloon

    def admit(self, deadline, event):
        began = self.clock()
        valid_deadline = type(deadline) in (float, int) and math.isfinite(deadline)
        available_budget = max(0.0, self.TOTAL_SECONDS-self.spent_seconds)
        last, reason, admitted = None, None, False
        if not valid_deadline or deadline-began <= self.RESERVE_SECONDS:
            reason = "NO_DEADLINE_RESERVE"
        elif available_budget <= self.RESERVE_SECONDS:
            reason = "TOTAL_WAIT_BUDGET_EXHAUSTED"
        final_by = min(deadline, began+available_budget) if reason is None else began+self.RESERVE_SECONDS
        ceiling = final_by-self.RESERVE_SECONDS
        try:
            while reason is None:
                if self.clock() >= ceiling:
                    reason = "TOTAL_WAIT_BUDGET_EXHAUSTED" if final_by == began+available_budget else "DEADLINE_RESERVE"
                    break
                try:
                    # Separate timer scopes: no nested alarms. Probe + evidence
                    # + sleep all consume the same absolute budget/cutoff.
                    with self.timer(ceiling, "r5_memory_sample"):
                        last = self.probe()
                    actual, host, balloon = self.validate(last)
                except (OSError, ValueError, KeyError, TypeError, TimeoutError) as failure:
                    reason = str(failure) if isinstance(failure, ValueError) else type(failure).__name__
                    break
                if actual >= self.floor:
                    admitted = True
                    break
                if host >= self.floor or balloon == 0:
                    reason = "BALLOON_NOT_POSITIVE_HOST_PRESSURE"
                    break
                with self.timer(ceiling, "r5_observation"):
                    self.record({"decision":"WAIT", "event":event, "sample":last,
                        "floor_bytes":self.floor, "wait_seconds":self.clock()-began,
                        "budget_used_before_seconds":self.spent_seconds})
                    self.sleep(min(self.POLL_SECONDS, max(0, ceiling-self.clock())))
        except TimeoutError:
            reason = "WAIT_DEADLINE_EXPIRED"
        finally:
            # Admission has a one-second cutoff reserve for this durable
            # decision. On failure the caller never issues a heavy operation.
            with self.timer(final_by, "r5_final_receipt"):
                self.record({"decision":"ADMIT" if admitted else "DENY", "event":event,
                    "reason":reason, "sample":last, "floor_bytes":self.floor,
                    "wait_seconds":self.clock()-began, "total_wait_seconds_before_record_sync":self.spent_seconds+self.clock()-began,
                    "total_budget_seconds":self.TOTAL_SECONDS,
                    "deadline":deadline if type(deadline) in (float,int) and math.isfinite(deadline) else None,
                    "scope":self.scope, "balloon_is_usable_ram":False})
            self.spent_seconds += max(0, self.clock()-began)
        if self.spent_seconds > self.TOTAL_SECONDS or valid_deadline and self.clock() >= deadline:
            return None
        return last if admitted else None
