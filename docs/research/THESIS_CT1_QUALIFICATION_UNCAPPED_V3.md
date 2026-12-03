# CT1 Owner qualification V3 — aggregate count uncapped, one bound job

Owner amendment dated03/12/2026 is preserved verbatim in
[OWNER_CT1_QUALIFICATION_UNCAPPED_20261203.md](OWNER_CT1_QUALIFICATION_UNCAPPED_20261203.md).
It supersedes only the aggregate numerical count ceiling for current technical
qualification/recovery. It grants no development80/continuation/TEST/scientific
method change or automatic retry. Owner starts any actually released job; phase1
preparation does not upload, QuickSave or Run.

New entry: `scripts/run_ct1_qualification_uncapped.py`; contract:
`fulltrain/ct1_qualification_uncapped.py`; builder:
`scripts/build_ct1_qualification_uncapped.py`. Old v1/v2 validators, receipts,
notebooks and v7 raw evidence remain immutable historical records. Neither old
receipt can authorize V3. The audited `bf11161` supervisor/loader/processor/raw/
closure/export code is reused byte-identically. V3 delegates phase work to the
existing qualification `_phase` and parent work to existing `_supervise` with
the new launcher, so filesystem/readiness/deadline/hard-kill checks remain.

## Explicit policy and full terminal history

`aggregate_job_count_policy="OWNER_UNCAPPED"` and
`aggregate_job_count_limit=null` express the operational amendment. No large
integer simulates uncapped. Each release still authorizes exactly one fresh
Owner qualification attempt, <=5400s inclusive, first locked image, up to3 A/D/F
calls, no retry/development/continuation/TEST. Input/output token caps4800/768,
model/revision/generation, policy19/C1/GT/cohort/schema/prompts/metrics stay frozen.

The canonical versioned snapshot
`configs/ct1_e2/qualification_history_snapshot.v3.json` pins actual versions
2/3/5/6/7 for kernel149294497/ref
`nguynanhtn/safeshift-ct1-qualification-only-20261203`. Every record preserves
its attempt, release/source identities and original metadata/summary/log/notebook
byte hashes/sizes/references. Original CRLF/LF bytes are not re-normalized.
Version2/5/6 CANCEL_ACKNOWLEDGED calls remain UNKNOWN. Version3 discovery trace
and version7 setup-only/no-probe/no-worker trace support0 model calls. Allocation
and billing UNKNOWN remain distinct from5400s prior conservative reservations.
No refund/reset; versions1/4 QUICK_SAVE no-run are listed separately.

The snapshot is a source-pinned observation, not a ceiling of5 jobs. V3 rejects
truncation, duplicates, invented/active/unknown/contradictory terminal history
and hash changes against that snapshot. New real records require an append-only
successor snapshot with preserved old records, updated evidence and fresh source
review/release. Aggregate count itself never blocks that preparation. The2MiB
record bound is a parser resource bound, not an aggregate job budget.

Residual literal4 in old qualification/recovery authority, development scorer,
old profile preflight or local journal remains historical/scientific/local scope.
V3 profile uses `job_cap=null` and its own preflight. A local V3 VM permits only
admission001 and stops after this job, so shared local journal MAX_JOBS4 does not
allow4 V3 jobs and does not reintroduce an aggregate ceiling. We do not change
frozen development80 cost thresholds to implement this operational amendment.

## Preparation, audit and final binding without SHA cycles

Builder defaults to `qualification_release_sha256=null`, `release=NOT_GRANTED`.
It creates a deterministic output-free notebook and exact immutable source copy,
new qualification plan whose only asset-plan change is source_commit, and
`qualification-history.v3.json`. No PNG/GT/heavy Input is copied. Dataset target:
source `/3` and assets/checkpoint/software/cpu-runtime `/1`; source `/2` and
notebook v7 are historical. Read-only provider inspection must confirm latest
state before publication; unrecognized/active/unknown Owner work stops changes.

After source commit, notebook/binding are committed separately. Runtime inventory
includes all tracked package/scripts/config imports and the exact amendment.
No source SHA points to its own commit or a profile that contains its own hash.
`profile_binding_sha256` hashes all profile fields except the release receipt pin.
Thus post-audit Root binding changes only the pin, marker, audit/report artifacts
and notebook/profile bytes; it does not change executable source or its SHA.

Independent auditor must be a different session from writer
`c78b5b69-29cf-4b67-ad42-12a8e5944643`. In addition to a narrative report, its
small structured report follows `ct1-qualification-independent-audit-report-v3`:
exact source_commit/profile_binding_sha256/plan_sha256/history_sha256/attempt_id,
auditor_session, verdict `CPU_PREPARATION_PASS_NOT_RELEASED`, blocking_findings=[]
and release_granted=false. Root verifies real provenance and findings externally;
local schema/hash checks cannot authenticate people or make synthetic evidence
true. Pending/missing audit, caller approval flags or hashes alone are insufficient.

Root creates a separate `ct1-qualification-independent-audit-binding-v3` record
with the same identity fields, verdict
`PASS_FOR_ONE_OWNER_QUALIFICATION_PREPARATION`, auditor_session, bounded relative
report_reference=`qualification-independent-report.v3.json` and exact report_sha256. The full structured report is included
and checked. `qualification-audit.v3.json` stores that binding. Root's actual
release `ct1-qualification-owner-uncapped-release-v3` pins it by audit_sha256 plus
new attempt, exact `scope(...)`, history and amendment hashes. There are no
boolean `approved` shortcuts. Root also verifies the narrative audit before
asserting that binding; an empty list alone is not independent review.

Rebuild with `--root-verified-release`, `--independent-audit-binding` and
`--independent-audit-report`; builder strictly validates every identity. The report
relative path cannot overwrite source/plan/profile because publication is
create-only. Re-run actual capsule CHILD and source-sealed public blocked/bound
entry checks as appropriate, verify only expected binding artifacts changed,
then obtain final independent binding verification before serial source3 update
and no-run notebook QuickSave. Phase1 stops before those external actions.

Public unapproved entry stops before Input/config/discovery/job/weight/GPU work.
Approved entry requires current full history, actual source/version/profile,
amendment and independent report binding, then reuses opaque asset allowlist,
same-job FS/driver/ABI/RAM/processor-envelope/O_DIRECT/fullhash/load-readiness,
raw-before-parse/tokens/memory and journal+operations export/restore contracts.
Per-phase config must match release attempt, paths and single open admission;
phase-entry markers are create-only, no replay. Outer hard supervisor and inner
timer guards remain intact. A VM error remains preserved/consumed, not refunded.

CPU tests are software evidence only. Existing WSL Python3.14.4 is not pinned
CPython3.12.13/torch/CUDA proof; /mnt/d9p RENAME_NOREPLACE EINVAL remains fail-closed.
Target ABI/FS/driver/T4x2/RAM/O_DIRECT/model/latency/export retention remain
unverified until a separately released Owner run. No promise of zero Kaggle errors.
