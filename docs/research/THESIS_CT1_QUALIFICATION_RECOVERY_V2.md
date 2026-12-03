# Qualification technical recovery V2 — conditional preparation

This is a versioned technical recovery authority after Owner v3's checkpoint
discovery failure. It does not change the frozen method or general development
release (`NOT_GRANTED`). First-release v1 checks/receipts remain historical and
unchanged; they cannot authorize this new attempt.

`ct1-qualification-recovery-release-v2` requires `RECOVERY_V2` in the outer
notebook profile, a new receipt SHA pin and a separate canonical history SHA pin.
The approved receipt must bind source/plan/implementation/envelope/first image,
new attempt ID, three A/D/F calls, one job <=5400 inclusive seconds, no automatic
retry, and the five exact Input versions. Source Dataset `/2` is planned only
after audit and Root binding; `/1` remains immutable historical source. The old
83-file opaque assets and three heavy Inputs are reused without copies/upgrades.

The strict history has exactly the existing provider versions2 and3 for kernel
149294497. Both retain the old receipt/source/attempt identities. V2 remains
CANCEL_ACKNOWLEDGED, calls UNKNOWN; V3 remains ERROR with zero model calls supported
only by the pre-load discovery trace. Each row binds preserved summary, metadata
and log references/SHA256. Both reserve one5400-second provider job, with no refund.
Two prior plus one new = **3 reserved jobs /16200 seconds**, within the unchanged
four-job ceiling. A third prior attempt, active/unknown status, reset, bool/float
substituted for an integer, source/plan/cap mismatch, old first-release history
status, missing evidence or a mismatching history pin fails closed. Hashes do not
authenticate external facts: Root must reconcile real evidence and exact audit
before binding; synthetic CPU receipts never count as approval. No global
provider-history search or distributed exactly-once guarantee is claimed.

The local journal contains the one new job only. Provider historical charges are
kept separately in the release scope/admission/status; no fake old reservations,
COLLECTED events, zero-call measurement or refunds are inserted. Failure in the
new job still consumes/reserves it conservatively, with no automatic continuation.
Owner runs once without concurrent duplicate and stops the session before later
collection. A future failure does not authorize another use of this recovery.

The same launcher and supervised setup/probe/worker path retain the repaired
revision-only checkpoint discovery and `VerifiedCheckpoint` full shard hashing.
Filesystem proof remains in this same job, before weights/calls; `/tmp` isolation,
driver pin, raw-before-parse, deadlines5385/5400 and scientific fences are unchanged.
If discovery fails, a bounded create-only failure receipt in `/kaggle/working`
records the error hash, pre-supervision zero model calls and **unverified journal
admission**, never a provider refund. This is best effort when the filesystem is
missing/full; it cannot guarantee custody after ENOSPC/hard kill.

Builder `build_ct1_qualification_release --recovery-history <canonical rows>`
emits `SafeShift_CT1_QualificationRecovery.ipynb` and `qualification-history.v2.json`.
Without a real Root-verified receipt it has a null pin, no release marker and
truthful BLOCKED text. After exact-source independent audit, Root can pass
`--root-verified-release-receipt` against the same fixed source and history to
produce a bound recovery notebook without executable edits or a self-SHA cycle.
Tracked recovery notebook/binding are separate from historical v1 artifacts.
Phase1 does not upload, save or run anything; final usable release still requires
independent audit, genuine binding, exact source Dataset upgrade and no-run save.

## Owner v7: prospective CPU receipt repair, no new release

Preserved v7 evidence shows setup EXITED0 with a closed process group, followed
by `DEVELOPMENT_PROCESS_RECEIPT_PARITY` and a replay SHA mismatch before probe or
worker. The shared supervisor returns only status/returncode; its full receipt
is a compact JSON file. The adapter now reads that bounded on-disk record and
checks the return summary against it with strict types. Closure checks the
supplied full record against the persisted record and hashes the exact file
bytes. Replay retains exact-byte verification, including rejection of
whitespace-only tampering. Neither the historical receipt nor its incorrect
closure digest is rewritten.

Full-route CPU inspection also found a latent Linux timer collision in
`ct1_development_live._phase('worker')`: wrapping `Backend(..., verified_load=ct1_smoke.verified)`
in `supervision.parent_deadline` conflicted with inner `parent_deadline` scopes
used by `ct1_smoke.verified`, `ct1_direct` and `ct1_balloon` (`ITIMER_REAL`
rejects nested timers). Removing that redundant outer wrapper matches the
reviewed `ct1_pilot`/`run_ct1_native_pilot` pattern while preserving parent
hard-readiness enforcement and explicit `loaded_by` checks around readiness
signaling.

Orchestration/reconstruction failures now reach a best-effort operational ZIP
export under the existing inclusive deadline without creating an empty
operations directory if orchestration failed before creating it. An unverified
journal is never exported as verified; diagnostic export and timing failures
preserve the primary error. Deadline, unsafe paths, ENOSPC or hard kill may
still prevent an archive. An operational ZIP alone proves neither closure nor
model success.

CPU regression uses the real compact serializer/summary contract and, on an
existing Linux runtime, hard-supervised tiny stdlib children through the actual
parent orchestration/closure/replay/export path plus real Linux `parent_deadline`
worker-load composition. On WSL2 `/mnt/d` (9p), `renameat2(..., RENAME_NOREPLACE)`
fails closed with `EINVAL` as expected; atomic no-replace publication remains a
same-job target-VM preflight gate and is never weakened. These are synthetic
process tests, not a native loader, model, VM-fit or scientific qualification
result.

The v2/v3/v5/v6/v7 provider history no longer fits this document's original
two-prior-plus-one release accounting. Canceled jobs with unknown calls are not
refunded. This CPU fix changes no authority/history/packet and authorizes no
further job. Independent exact-source audit and separate history/budget
reconciliation remain required before any future release or execution.
