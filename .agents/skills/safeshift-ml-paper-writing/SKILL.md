---
name: safeshift-ml-paper-writing
description: Write evidence-bounded AI/ML thesis sections and papers, methods, related work, limitations and reproducibility reports.
license: MIT
metadata:
  version: "1.0.0"
---

# SafeShift ml-paper-writing

## SafeShift scope

This is a SafeShift-adapted, guidance-only derivative, version 1.0.0; upstream details and SHA256 are in docs/research/research_skills.lock.json. Read AGENTS.md and the current task authority first. Skills supplement Benchmark First, E1–E5 and Orca; they do not select methods, change protocol/metric/split/GT/model revision, grant experiments or replace review/audit/release. No GPU, Kaggle, inference, TEST access, private-data upload, new MCP/API or dependency installation follows from loading this skill. Use public or synthetic examples unless the exact task authorizes other inputs. Outputs are proposals until the proper decision. Keep derived files and process scratch/cache on D under project policy. Do not browse private research files merely to enrich an answer.

## Workflow and deliverable

Read the authorized research question, decisions and available evidence before drafting. Use the Owner-approved framing; do not select a new method or contribution from attractive results. Separate planned, observed, verified and unverified statements.

Organize a coherent contribution: problem and why it matters → gap supported by primary sources → precise method → evidence aligned to each claim → limits and scope. Draft abstract, introduction, related work, methods, experiments, discussion, limitations and reproducibility appendix as needed. A draft does not certify publishability.

Methods must identify data/split/exposure, four canonical labels and INVALID treatment, model/revision/prompt, budgets M/K, generation/selection details, baselines/controls, estimands, metrics, uncertainty and failure handling. Experiments must map claims to E1–E5 with exact sources and denominators. Keep provisional and retrospective results visibly qualified; do not turn them into validation/generalization claims.

Verify metadata AND claim support before adding citations; never invent BibTeX or use an unverified numeric claim from a writing guide as evidence. Leave explicit placeholders and a verification ledger when needed.

Use the project research checklist in docs/research/RESEARCH_SKILLS_SETUP.md. Complete each item with Yes/No/NA, source location and justification; No/unknown must remain visible. Venue formats and policies are year-specific and require checking when actually submitting. Do not copy old venue templates or install MCP/LaTeX tooling from this skill.

Deliver a complete reviewable draft within the requested scope, a claim-evidence matrix and unresolved-evidence list. Preserve negative results, costs, ethics/licensing, data availability restrictions and AI-use disclosure. Never fill missing experiments with plausible prose.
