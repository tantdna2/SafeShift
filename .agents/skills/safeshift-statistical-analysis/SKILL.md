---
name: safeshift-statistical-analysis
description: Plan or review statistical comparisons, confidence intervals, effect sizes and multiplicity for SafeShift research.
license: MIT
metadata:
  version: "1.0.0"
---

# SafeShift statistical-analysis

## SafeShift scope

This is a SafeShift-adapted, guidance-only derivative, version 1.0.0; upstream details and SHA256 are in docs/research/research_skills.lock.json. Read AGENTS.md and the current task authority first. Skills supplement Benchmark First, E1–E5 and Orca; they do not select methods, change protocol/metric/split/GT/model revision, grant experiments or replace review/audit/release. No GPU, Kaggle, inference, TEST access, private-data upload, new MCP/API or dependency installation follows from loading this skill. Use public or synthetic examples unless the exact task authorizes other inputs. Outputs are proposals until the proper decision. Keep derived files and process scratch/cache on D under project policy. Do not browse private research files merely to enrich an answer.

## Workflow and deliverable

Define the estimand, sampling unit, paired/clustered dependence, contrasts and multiplicity family before selecting a test. Identify what was prespecified and what was outcome-driven exploration.

Inspect approved summaries for support, missingness, class/domain imbalance and invalid predictions. Keep error/INVALID/not-attempted categories and the approved denominators; complete-case analysis changes the target and must be explicit. Repeated seeds do not multiply the number of independent images.

Match analysis to design: paired binary contrasts need discordant-pair information, not an independent-proportions test. Bootstrap/permutation must preserve pairing and any justified source clusters; no default resampling procedure is authorized here. Continuous mean tests do not directly test F1/AUROC/recall. Sparse class estimates need honest uncertainty.

Report effect magnitude/direction, interval method and level, n/unit, assumptions, exact p where used, correction family and sensitivity analyses. A diagnostic p-value must not automatically choose the analysis. Nonsignificance does not prove equivalence, noninferiority or safety; those require justified margins and matching analyses.

Deliver an analysis specification or evidence-linked statistical critique. Execute only already-authorized local analyses with existing tools; record commands, versions, seeds, failures and outputs. Missing software is a limitation, not permission to install a stack.
