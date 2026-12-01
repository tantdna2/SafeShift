---
name: safeshift-literature-review
description: Literature searches, evidence maps and related work for SafeShift AI/ML and CV research.
license: MIT
metadata:
  version: "1.0.0"
---

# SafeShift literature-review

## SafeShift scope

This is a SafeShift-adapted, guidance-only derivative, version 1.0.0; upstream details and SHA256 are in docs/research/research_skills.lock.json. Read AGENTS.md and the current task authority first. Skills supplement Benchmark First, E1–E5 and Orca; they do not select methods, change protocol/metric/split/GT/model revision, grant experiments or replace review/audit/release. No GPU, Kaggle, inference, TEST access, private-data upload, new MCP/API or dependency installation follows from loading this skill. Use public or synthetic examples unless the exact task authorizes other inputs. Outputs are proposals until the proper decision. Keep derived files and process scratch/cache on D under project policy. Do not browse private research files merely to enrich an answer.

## Workflow and deliverable

Define the review question and review type (narrative/scoping/systematic), cutoff, languages, inclusion/exclusion criteria before screening. Use public keywords only. Prefer primary CVF proceedings, NeurIPS proceedings, arXiv with version recorded, and publisher papers; use complementary bibliographic sources and backward/forward citation chains. Ranked web results do not establish exhaustive coverage.

Record database, exact query, date, filters, retrieved count, access failures and export location. Deduplicate DOI/arXiv versions without conflating reports with independent studies. Keep exclusion reasons and unretrieved full texts; do not claim a systematic review from an undocumented search.

Extract question, task/domain, dataset/split, exposure, model revision, baseline, metric definition, uncertainty, compute, failure handling and limitations. Synthesize disagreements and comparable settings before claiming a gap. Absence in the searched boundary is not proof of novelty.

Deliver a search log, screening ledger and evidence matrix with claim IDs and source locations. Verify citation metadata AND whether the full text supports each claim. Mark unverified claims explicitly. Use PRISMA counts only when the review warrants it; never invent counts.
