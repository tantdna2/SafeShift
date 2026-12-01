---
name: safeshift-citation-management
description: Verify bibliography metadata and claim support for AI/ML and CV literature; track unresolved citations.
license: MIT
metadata:
  version: "1.0.0"
---

# SafeShift citation-management

## SafeShift scope

This is a SafeShift-adapted, guidance-only derivative, version 1.0.0; upstream details and SHA256 are in docs/research/research_skills.lock.json. Read AGENTS.md and the current task authority first. Skills supplement Benchmark First, E1–E5 and Orca; they do not select methods, change protocol/metric/split/GT/model revision, grant experiments or replace review/audit/release. No GPU, Kaggle, inference, TEST access, private-data upload, new MCP/API or dependency installation follows from loading this skill. Use public or synthetic examples unless the exact task authorizes other inputs. Outputs are proposals until the proper decision. Keep derived files and process scratch/cache on D under project policy. Do not browse private research files merely to enrich an answer.

## Workflow and deliverable

Use only public titles, DOI/arXiv identifiers and public bibliographic metadata in external queries. Do not upload private manuscripts, local bibliographies with unpublished titles, results, images or GT. Use existing browsing tools; install no citation service or API client.

Resolve the publisher/DOI record or versioned arXiv/CVF/proceedings record. Check title, author order, year, venue, DOI, preprint-to-publication mapping, corrections/retractions and version. Retrieve metadata rather than generating BibTeX from memory. Keep source URL and verification date.

Separately inspect the primary text for the precise supported claim, population, method, result and limitation; record page/section/table. DOI resolution proves registration, not claim support or paper quality. Preserve conflicting metadata and access failures as unresolved rather than silently repairing them.

Deliver a citation ledger: key, identifier, version, metadata source/date, supported claim/location and status VERIFIED_METADATA / VERIFIED_SUPPORT / UNRESOLVED. Deduplicate versions deliberately. Mark CITATION NEEDED when unresolved; never fabricate a reference. Do not auto-add upstream promotional citations or silently replace an exact historical citation with latest.
