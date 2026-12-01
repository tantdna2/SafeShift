---
name: safeshift-scientific-critical-thinking
description: Critique scientific claims, confounding, leakage, evidence strength and inference limits in SafeShift.
license: MIT
metadata:
  version: "1.0.0"
---

# SafeShift scientific-critical-thinking

## SafeShift scope

This is a SafeShift-adapted, guidance-only derivative, version 1.0.0; upstream details and SHA256 are in docs/research/research_skills.lock.json. Read AGENTS.md and the current task authority first. Skills supplement Benchmark First, E1–E5 and Orca; they do not select methods, change protocol/metric/split/GT/model revision, grant experiments or replace review/audit/release. No GPU, Kaggle, inference, TEST access, private-data upload, new MCP/API or dependency installation follows from loading this skill. Use public or synthetic examples unless the exact task authorizes other inputs. Outputs are proposals until the proper decision. Keep derived files and process scratch/cache on D under project policy. Do not browse private research files merely to enrich an answer.

## Workflow and deliverable

Fix the question, target population, comparison, outcome, sampling unit and claim type. Extract evidence before judging: source location, estimate, uncertainty, denominator, protocol and missing material. Distinguish not reported from not performed.

Check selection, measurement, attrition, multiplicity, dependence, exposure and alternative explanations. Repeated seeds on the same images are not independent samples. Folder domains do not establish source independence. High AUROC does not establish calibration or deployment safety.

Separate reporting completeness, bias and evidence certainty. Do not convert checklist counts into quality scores or import clinical GRADE/RoB hierarchies as automatic ML rankings. Evaluate generalization against actual target evidence.

Deliver strengths and severity-ordered concerns: location → observation → implication for claim → uncertainty → feasible remedy. Preserve failures and inconvenient results. State what remains supported and what additional evidence, under separate authority, would resolve the concern.
