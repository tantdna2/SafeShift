---
name: safeshift-experimental-design
description: Plan baselines, ablations, controls, replication and stress tests within approved SafeShift E1–E5 scope.
license: MIT
metadata:
  version: "1.0.0"
---

# SafeShift experimental-design

## SafeShift scope

This is a SafeShift-adapted, guidance-only derivative, version 1.0.0; upstream details and SHA256 are in docs/research/research_skills.lock.json. Read AGENTS.md and the current task authority first. Skills supplement Benchmark First, E1–E5 and Orca; they do not select methods, change protocol/metric/split/GT/model revision, grant experiments or replace review/audit/release. No GPU, Kaggle, inference, TEST access, private-data upload, new MCP/API or dependency installation follows from loading this skill. Use public or synthetic examples unless the exact task authorizes other inputs. Outputs are proposals until the proper decision. Keep derived files and process scratch/cache on D under project policy. Do not browse private research files merely to enrich an answer.

## Workflow and deliverable

Read the data protocol and decisions before proposing any allocation or overlap check. State the estimand, independent sampling/experimental unit, exposure history, approved factors and fixed model revisions. Treat every design here as PROPOSED until authorized.

Map E1 same protocol, E2 ablation, E3 stress test, E4 error analysis and E5 reproducibility. Specify matched inputs/cohorts, controlled generation budgets, baselines, neutral controls, confounders and interactions. Change one factor for an interpretable ablation; if interactions matter propose factorial contrasts with cost and aliasing limits.

Distinguish paired measurements on the same image, clustered sources/reviewers, independent replication and repeated seeds. Randomization/blocking/blinding should match the real unit and cannot cure prior exposure. Plan missingness, INVALID, exclusions, stopping, multiplicity, uncertainty and sample-size rationale before outcomes.

Deliver a design table (question, contrast, fixed/varied factors, units, planned analysis, falsifier, compute, authority) and threat/mitigation ledger. Do not generate real allocations, create new splits, select thresholds or schedule experiments through this skill.
