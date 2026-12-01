---
name: safeshift-scientific-visualization
description: Reproducible scientific tables, confusion matrices, ablation plots and uncertainty figures for SafeShift.
license: MIT
metadata:
  version: "1.0.0"
---

# SafeShift scientific-visualization

## SafeShift scope

This is a SafeShift-adapted, guidance-only derivative, version 1.0.0; upstream details and SHA256 are in docs/research/research_skills.lock.json. Read AGENTS.md and the current task authority first. Skills supplement Benchmark First, E1–E5 and Orca; they do not select methods, change protocol/metric/split/GT/model revision, grant experiments or replace review/audit/release. No GPU, Kaggle, inference, TEST access, private-data upload, new MCP/API or dependency installation follows from loading this skill. Use public or synthetic examples unless the exact task authorizes other inputs. Outputs are proposals until the proper decision. Keep derived files and process scratch/cache on D under project policy. Do not browse private research files merely to enrich an answer.

## Workflow and deliverable

Begin with approved source table/provenance and the question the visual answers. Preserve source data and transformation code. Never invent plotted values, use generated imagery for numerical evidence or transmit private data to an image service.

Choose a table for exact comparisons, dot/interval plots for effects, lines for ordered budgets, heatmaps for confusion matrices with units/normalization explicit. Show n/support and missing/INVALID categories. Label exploratory exposed-TRAIN and provisional sources; keep strict C1 sensitivity distinct.

Define what every error bar means (SD, SE, CI, percentile or Monte Carlo error), the unit, pairing and method. Use honest axes/baselines, comparable scales, readable final-size type and redundant color/marker encoding. Check grayscale, contrast and colorblind accessibility. Avoid 3D or decorative encodings that distort magnitude.

For tables include metric direction/units, denominators, cohort, model revision, uncertainty and footnotes for failures; reserve bolding for a declared comparison rule. Do not label a highest point as significant without the corresponding analysis.

Use existing deterministic plotting tools only when authorized; no dependency installation by default. Export a standalone vector figure where appropriate plus preview, inspect clipping/labels/fonts/legends at target size and record exact source hash/command. Deliver the figure/table, caption, accessible description and limitations; a successful export is not scientific certification.
