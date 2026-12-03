"""Canonical metrics and exact development arithmetic for locked CPU predictions."""

from collections import Counter
from fractions import Fraction
import operator

from safeshift.data.schema import SampleRecord
from safeshift.evaluation.ct1_e2 import ACQUIRE, METHODS, PARSE, LockedPanel, cost_summary
from safeshift.evaluation.ct1_e2_contract import ARMS, COVERAGE, DEVELOPMENT_N
from safeshift.evaluation.full_train_benchmark import label_summary
from safeshift.evaluation.qwen_composite import ratio
from safeshift.fulltrain.qwen_semantics import LEVELS


def _truth(panel, panel_sha256, samples):
    if type(panel) is not LockedPanel:
        raise ValueError("CT1_E2_LOCKED_PANEL_REQUIRED")
    if panel.seal() != panel_sha256:
        raise ValueError("CT1_E2_PREDICTION_SEAL_MISMATCH")
    truth = {}
    for sample in samples:
        if type(sample) is not SampleRecord or sample.sample_id in truth:
            raise ValueError("CT1_E2_UNIQUE_CUSTODIAN_TRUTH_REQUIRED")
        truth[sample.sample_id] = sample.true_safety_level
    if set(truth) != {case.case_id for case in panel.cases}:
        raise ValueError("CT1_E2_EXACT_PLANNED_TRUTH_REQUIRED")
    return truth


def _method_rows(method, panel, truth):
    rows = []
    for case in panel.cases:
        result = getattr(case, method.lower())
        if result.status == "SUCCESS" and result.level not in LEVELS:
            raise ValueError("CT1_E2_LABEL_CONTRACT")
        if result.status != "SUCCESS" and result.level is not None:
            raise ValueError("CT1_E2_UNAVAILABLE_LABEL_CONTRACT")
        rows.append({"sample_id": case.case_id, "true_level": truth[case.case_id],
                     "generated_label": result.level or "INVALID", "status": result.status})
    return rows


def _summary(rows):
    result = label_summary(rows)
    matrix, support, binary = result["confusion_4x5"], result["support"], result["binary"]
    result["level02_to01"] = ratio(matrix["Level02"]["Level01"], support["Level02"])
    result["hazard_FNR_upper_if_unavailable_missed"] = ratio(binary["FN"] + binary["U_A"],
                                                            binary["hazard_support"])
    result["hazard_FPR_upper_if_unavailable_alarm"] = ratio(binary["FP"] + binary["U_N"],
                                                           binary["normal_support"])
    return result


def score_method(method, panel, *, panel_sha256, samples):
    """Refuse partial Q at method level before reading or joining any truth."""
    if method not in METHODS:
        raise ValueError("CT1_E2_METHOD_NO_COMPLETE_CANONICAL_CONTRACT")
    truth = _truth(panel, panel_sha256, samples)
    return _summary(_method_rows(method, panel, truth))


def _fraction(record):
    return Fraction(record["numerator"], record["denominator"]) if record["denominator"] else None


def _delta(left, right):
    left, right = _fraction(left), _fraction(right)
    return None if left is None or right is None else left - right


def _gate(value, bound, test):
    return {"status": "INCONCLUSIVE" if value is None else "PASS" if test(value, bound) else "FAIL",
            "value": str(value) if value is not None else None, "bound": str(bound)}


def _aux(panel, arm):
    aux = [getattr(case, arm.lower()) for case in panel.cases if case.a.status == "SUCCESS"]
    n = sum(stage.status == "SUCCESS" for stage in aux)
    return {"aux_failure_per_valid_a": ratio(len(aux) - n, len(aux)),
            "full_stage_per_planned": ratio(n, len(panel.cases))}


def _stage_status(panel):
    output = {}
    for arm in ARMS:
        stages = [getattr(case, arm.lower()) for case in panel.cases]
        acquire = Counter(stage.acquisition for stage in stages)
        parsed = Counter(stage.status for stage in stages if stage.acquisition == "RETURNED")
        output[arm] = {"planned": len(stages), "acquisition": {k: acquire[k] for k in ACQUIRE},
                       "parse_within_returned": {k: parsed[k] for k in PARSE}}
    return output


def _recall_pairs(rows, reference, *, valid_anchor_only=False):
    count = Counter()
    for x, y in zip(rows, reference, strict=True):
        if x["sample_id"] != y["sample_id"]:
            raise ValueError("CT1_E2_PAIR_IDENTITY")
        if x["true_level"] == "Level01" and (not valid_anchor_only or y["status"] == "SUCCESS"):
            count[x["generated_label"] == "Level01", y["generated_label"] == "Level01"] += 1
    n = sum(count.values())
    gain, loss = count[True, False], count[False, True]
    return {"support": n, "gain": gain, "loss": loss, "unchanged": n-gain-loss,
            "q": ratio(gain + loss, n), "delta": ratio(gain - loss, n)}


def _assert_anchor(panel):
    for case in panel.cases:
        for outcome in (case.p, case.r01, case.af):
            if (outcome.anchor_raw_sha256 != case.a.raw_sha256 or outcome.status != case.a.status
                    or (case.a.status == "SUCCESS" and
                        (outcome.level not in LEVELS or outcome.level > case.a.level))
                    or (case.a.status != "SUCCESS" and outcome.level is not None)):
                raise ValueError("CT1_E2_EXACT_ANCHOR_INVARIANT")


def _guardrails(summary, baseline, aux):
    recall = lambda s: s["per_class"]["Level01"]["recall"]
    precision = lambda s: s["per_class"]["Level01"]["precision"]
    return {
        "recall01_gain": _gate(_delta(recall(summary), recall(baseline)), Fraction(1, 10), operator.ge),
        "fpr_increase": _gate(_delta(summary["binary"]["fpr"], baseline["binary"]["fpr"]),
                              Fraction(1, 20), operator.le),
        "02_to01_increase": _gate(_delta(summary["level02_to01"], baseline["level02_to01"]),
                                  Fraction(1, 20), operator.le),
        "precision01_change": _gate(_delta(precision(summary), precision(baseline)),
                                    Fraction(-1, 20), operator.ge),
        "operational_valid": _gate(_fraction(summary["valid_label_rate"]), Fraction(49, 50), operator.ge),
        "aux_failure": _gate(_fraction(aux["aux_failure_per_valid_a"]), Fraction(1, 20), operator.le),
    }


def _support_ready(summary, support_minima):
    keys = {"Level01", "Level02", "Level04"}
    if support_minima is None:
        return False
    if (type(support_minima) is not dict or support_minima.keys() != keys
            or any(type(n) is not int or n <= 0 for n in support_minima.values())):
        raise ValueError("CT1_E2_CUSTODIAN_SUPPORT_PRECONDITION")
    return all(summary["support"][key] >= n for key, n in support_minima.items())


def score_development(panel, *, panel_sha256, samples, support_minima=None):
    """Evaluate descriptive planned-cohort gates, never authorize a campaign."""
    truth = _truth(panel, panel_sha256, samples)
    if len(truth) != DEVELOPMENT_N:
        raise ValueError("CT1_E2_EXACT_DEVELOPMENT_N_REQUIRED")
    _assert_anchor(panel)
    rows = {method: _method_rows(method, panel, truth) for method in METHODS}
    scores = {method: _summary(values) for method, values in rows.items()}
    aux = {method: _aux(panel, arm) for method, arm in (("P", "F"), ("R01", "F"), ("AF", "D"))}
    gates = _guardrails(scores["P"], scores["A"], aux["P"])
    af_gates = _guardrails(scores["AF"], scores["A"], aux["AF"])
    del af_gates["recall01_gain"]
    supported = _support_ready(scores["A"], support_minima)
    failed = [name for name, gate in gates.items() if gate["status"] == "FAIL"]
    undefined = [name for name, gate in gates.items() if gate["status"] == "INCONCLUSIVE"]
    if not supported:
        primary = "INCONCLUSIVE"
    elif failed:
        primary = "FAIL"
    else:
        primary = "INCONCLUSIVE" if undefined else "PASS"
    cost = cost_summary(panel)
    stage_status = _stage_status(panel)
    comparator_missing = stage_status["D"]["acquisition"]["NOT_ATTEMPTED"]
    comparator_gates = [name for name, gate in af_gates.items() if gate["status"] != "PASS"]
    secondary = {"status": "NOT_EVALUATED_PRIMARY_GATE", "recorded_job_cost": cost["panel_cost_status"]}
    if primary == "PASS":
        reasons = []
        if comparator_missing:
            reasons.append("D_NOT_ATTEMPTED_ON_PLANNED_SLOT")
        if comparator_gates:
            reasons.append("AF_GUARDRAILS_NOT_MET")
        if cost["panel_cost_status"] != "WITHIN_CAP":
            reasons.append("PANEL_COST_UNVERIFIED")
        if reasons:
            secondary.update(status="INCONCLUSIVE", reasons=reasons, af_open_guardrails=comparator_gates)
        else:
            delta = _delta(scores["P"]["per_class"]["Level01"]["recall"],
                           scores["AF"]["per_class"]["Level01"]["recall"])
            added_value = _gate(delta, Fraction(0), operator.gt)
            secondary.update(status=added_value["status"], recall01_gain=added_value)
    return {
        "scope": "DEVELOPMENT_NOT_CONFIRMATORY", "scientific_coverage": COVERAGE,
        "campaign_authorization": "BLOCKED_SCIENTIFIC_COVERAGE_NOT_AUTHORIZED",
        "gate_interpretation": "DESCRIPTIVE_SYNTHETIC_OR_DEV_ARITHMETIC_ONLY",
        "scores": scores, "stage_status": stage_status, "aux": aux,
        "q_operator_status": dict(Counter(case.q.status for case in panel.cases)),
        "primary": {"status": primary, "custodian_support_met": supported, "gates": gates,
                    "failed_gates": failed, "undefined_gates": undefined},
        "af_guardrails_vs_a": af_gates,
        "secondary": secondary, "cost": cost,
        "paired_recall01": {
            "P-A": _recall_pairs(rows["P"], rows["A"]),
            "P-A_valid_anchor": _recall_pairs(rows["P"], rows["A"], valid_anchor_only=True),
            "P-AF": _recall_pairs(rows["P"], rows["AF"]),
            "P-R01": _recall_pairs(rows["P"], rows["R01"]),
        },
    }
