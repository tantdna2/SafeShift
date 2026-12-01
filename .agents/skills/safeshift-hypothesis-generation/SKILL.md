---
name: safeshift-hypothesis-generation
description: Evidence-bounded method proposals, rival explanations and falsifiable predictions after a SafeShift baseline error analysis.
license: MIT
metadata:
  version: "1.0.0"
---

# SafeShift hypothesis-generation

## SafeShift scope

This is a SafeShift-adapted, guidance-only derivative, version 1.0.0; upstream details and SHA256 are in docs/research/research_skills.lock.json. Read AGENTS.md and the current task authority first. Skills supplement Benchmark First, E1–E5 and Orca; they do not select methods, change protocol/metric/split/GT/model revision, grant experiments or replace review/audit/release. No GPU, Kaggle, inference, TEST access, private-data upload, new MCP/API or dependency installation follows from loading this skill. Use public or synthetic examples unless the exact task authorizes other inputs. Outputs are proposals until the proper decision. Keep derived files and process scratch/cache on D under project policy. Do not browse private research files merely to enrich an answer.

## Workflow and deliverable

Start from a frozen baseline observation with source, cohort, denominator, uncertainty and exposure history. Separate observation, question, hypothesis, mechanism, prediction and evidence. Identify whether the intended claim is descriptive, associational, predictive or causal.

Generate plausible rivals: measurement/parser artifact, selection, class/domain imbalance, confounding, random variation and competing mechanism. Do not automatically rank/select a hypothesis. Novelty remains unresolved until documented literature checking and expert review.

For each candidate state assumptions, boundary conditions, discriminating prediction, observable, comparator, falsifier and indeterminate outcome. Specify what evidence would distinguish it from a rival. A proxy is not the target construct; predictive accuracy does not establish mechanism or causality.

Deliver an observation-to-rivals-to-tests matrix and a PROPOSED methods memo with feasibility, limitations and E1–E5 coverage. Timestamp prior exposure and proposed analyses; retrospective registration cannot make exposed TRAIN prospective. Route method selection to Research Lead/Owner; do not implement scientific changes from this skill.
