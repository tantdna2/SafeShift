"""Exploratory CT1 paired analysis over immutable parser results.

No I/O, image/model access or GT-driven repair. The original CT1 scorer owns
the planned denominators and evidence join; this adds paired accounting and
descriptive cost/AI-review agreement without changing that contract.
"""
from collections import Counter
import math
import statistics

from .ct1_contract import ARMS, LEVELS
from .ct1_pilot import VERDICTS, DIMENSIONS, score


def require(ok, message):
    if not ok:
        raise ValueError(message)


def ratio(numerator, denominator):
    return {"numerator": numerator, "denominator": denominator,
            "value": numerator / denominator if denominator else None}


def _value(value):
    return value["value"] if isinstance(value, dict) else value


def _endpoints(arm):
    m = arm["labels"]
    binary = m["binary"]
    return {
        "accuracy": m["accuracy"], "macro_f1": m["macro_f1"],
        "balanced_accuracy": m["balanced_accuracy"],
        "recall_Level01": m["per_class"]["Level01"]["recall"],
        "precision_Level01": m["per_class"]["Level01"]["precision"],
        "hazard_FNR_explicit_Normal": binary["false_safe"],
        "hazard_FNR_upper_if_unavailable_missed": m["hazard_missed_or_unavailable"],
        "hazard_FPR_explicit_Hazard": binary["false_alarm"],
        "hazard_FPR_upper_if_unavailable_alarm": ratio(binary["FP"] + binary["U_N"], binary["normal_support"]),
        "severe_miss_Level01_to04": m["severe_false_safe"],
        "Level01_to02": m["level01_to02"], "Level02_to01": m["level02_to01"],
        "overseverity_GT_Level02_04": m["overseverity"],
        "valid_label_rate": m["valid_label_rate"],
    }


def evaluate(plan, decoded, truth, plan_sha256, *, reviews=None, packet=None, token_to_case=None):
    """All contrasts use the same planned IDs; unavailable predictions are wrong.

    GT must be loaded by a caller only after its review/adjudication locks.
    This pure function cannot attest a real-world blinding process.
    """
    require(plan["arms"] == list(ARMS), "all three locked CT1 arms required")
    ids = [r["case_id"] for r in plan["cases"]]
    require(len(ids) == len(set(ids)) and set(decoded) == {(i, a) for i in ids for a in ARMS},
            "exact planned decoded ID/arm set required")
    result = score(plan, decoded, truth, plan_sha256, reviews=reviews,
                   packet=packet, token_to_case=token_to_case)
    gold = {r["case_id"]: r["true_level"] for r in truth["cases"]}
    detailed, endpoints = {}, {a: _endpoints(result["arms"][a]) for a in ARMS}
    for proposed, baseline in (("E", "A"), ("E", "S"), ("S", "A")):
        improved, degraded, both_correct, both_wrong = [], [], [], []
        primary_improved, primary_degraded = [], []
        for case in ids:
            left, right = decoded[case, baseline], decoded[case, proposed]
            a = left["status"] == "SUCCESS" and left["level"] == gold[case]
            b = right["status"] == "SUCCESS" and right["level"] == gold[case]
            (both_correct if a and b else degraded if a else improved if b else both_wrong).append(case)
            if gold[case] == "Level01":
                if b and not a:
                    primary_improved.append(case)
                if a and not b:
                    primary_degraded.append(case)
        differences = {}
        for name in endpoints[baseline]:
            a, b = _value(endpoints[baseline][name]), _value(endpoints[proposed][name])
            delta = None if a is None or b is None else b - a
            differences[name] = {"baseline": a, "proposed": b, "delta": delta,
                                 "delta_percentage_points": None if delta is None else 100 * delta}
        detailed[proposed + "-" + baseline] = {
            "planned_n": len(ids), "baseline": baseline, "proposed": proposed,
            "improved_n": len(improved), "degraded_n": len(degraded),
            "both_correct_n": len(both_correct), "both_wrong_n": len(both_wrong),
            "improved_ids": sorted(improved), "degraded_ids": sorted(degraded),
            "both_wrong_ids": sorted(both_wrong),
            "delta_correct_fraction": ratio(len(improved) - len(degraded), len(ids)),
            "Level01_improved_n": len(primary_improved), "Level01_degraded_n": len(primary_degraded),
            "Level01_improved_ids": sorted(primary_improved), "Level01_degraded_ids": sorted(primary_degraded),
            "endpoint_differences": differences,
        }
    result["paired_full_planned"] = detailed
    result["endpoint_values"] = endpoints
    result["interpretation"] = {
        "status": "EXPLORATORY_EXPOSED_TRAIN_NOT_CONFIRMATION",
        "primary": "paired E-A recall Level01 over full planned GT support",
        "INVALID": "retained in support and planned denominator; no repair or normalization",
        "macro_classes": "GT-supported classes only; report unsupported classes separately",
        "FNR_bounds": "explicit Hazard-to-Normal lower; add unavailable Hazard for conservative upper",
        "severe_miss": "explicit Level01-to-Level04; Level01-to02 separately retained",
        "significance": "NOT_CLAIMED; no p-value or independent-source sample-size claim",
        "evidence": "AI-review only when supplied; label metrics never changed by review verdict",
    }
    return result


def _summary(values):
    return {"n": len(values), "sum": sum(values), "mean": statistics.mean(values) if values else None,
            "median": statistics.median(values) if values else None,
            "min": min(values) if values else None, "max": max(values) if values else None}


def cost_summary(plan, rows):
    """Observed per-call token and wall-time costs, never account-wide billing."""
    expected = {(r["case_id"], a) for r in plan["cases"] for a in ARMS}
    keyed = {}
    counts = ("input_tokens", "output_tokens")
    times = ("generate_seconds", "prepare_seconds", "transfer_seconds")
    for row in rows:
        key = (row["case_id"], row["arm"])
        require(key in expected and key not in keyed, "duplicate or unexpected cost ID/arm")
        require(all(type(row[k]) is int and row[k] > 0 for k in counts)
                and row["input_tokens"] <= 4800 and row["output_tokens"] <= 768, "invalid token cost")
        require(all(type(row[k]) in (int, float) and math.isfinite(row[k]) and row[k] >= 0 for k in times),
                "invalid wall-time cost")
        keyed[key] = row
    require(set(keyed) == expected, "costs must cover all planned ID/arm pairs")
    by_arm = {a: {k: _summary([r[k] for (c, arm), r in keyed.items() if arm == a])
                  for k in (*counts, *times)} for a in ARMS}
    paired = {}
    for proposed, baseline in (("E", "A"), ("E", "S"), ("S", "A")):
        paired[proposed + "-" + baseline] = {k: _summary([
            keyed[r["case_id"], proposed][k] - keyed[r["case_id"], baseline][k]
            for r in plan["cases"]]) for k in (*counts, *times)}
    return {"by_arm": by_arm, "paired_differences": paired,
            "limitations": ["observed wall times, not CUDA-event kernel timings or causal compute attribution",
                            "queue, setup, load, export, cancelled/unknown attempts excluded from call times",
                            "not total account GPU use, refund or calibrated economic cost"]}


def review_agreement(left, right, packet):
    """Descriptive agreement of two locked AI forms, without GT or adjudication."""
    expected = {r["review_id"]: len(r["evidence"]) for r in packet["cases"]}
    require(len(expected) == len(packet["cases"]), "duplicate packet review IDs")
    indices = []
    for form in (left, right):
        index = {}
        for row in form["cases"]:
            token = row["review_id"]
            require(token in expected and token not in index and row["basis"] in VERDICTS
                    and row["visual_level"] in (*LEVELS, None)
                    and len(row["evidence"]) == expected[token], "invalid AI review case")
            require(all(set(cue) == set(DIMENSIONS) and all(v in VERDICTS for v in cue.values())
                        for cue in row["evidence"]), "invalid AI claim verdict")
            index[token] = row
        require(set(index) == set(expected), "both AI reviews must cover the full prespecified packet")
        indices.append(index)
    a, b = indices
    tables = {d: {x: {y: 0 for y in VERDICTS} for x in VERDICTS} for d in ("basis", *DIMENSIONS)}
    visual, disputed = Counter(), []
    for token in expected:
        x, y = a[token], b[token]
        tables["basis"][x["basis"]][y["basis"]] += 1
        differs = x["basis"] != y["basis"] or x["visual_level"] != y["visual_level"]
        visual["BOTH_NULL" if x["visual_level"] is None and y["visual_level"] is None else
               "ONE_NULL" if None in (x["visual_level"], y["visual_level"]) else
               "SAME" if x["visual_level"] == y["visual_level"] else "DIFFERENT"] += 1
        for u, v in zip(x["evidence"], y["evidence"], strict=True):
            for dimension in DIMENSIONS:
                tables[dimension][u[dimension]][v[dimension]] += 1
                differs = differs or u[dimension] != v[dimension]
        if differs:
            disputed.append(token)
    return {"AI_NOT_HUMAN_EXPERT": True, "reviewed_packet_cases": len(expected),
            "agreement": {d: ratio(sum(t[x][x] for x in VERDICTS),
                                    sum(t[x][y] for x in VERDICTS for y in VERDICTS))
                          for d, t in tables.items()},
            "contingency": tables, "visual_level_counts": dict(visual),
            "disputed_review_ids": sorted(disputed),
            "interpretation": "descriptive paired judgments; no expert-gold or independent-source inference"}
