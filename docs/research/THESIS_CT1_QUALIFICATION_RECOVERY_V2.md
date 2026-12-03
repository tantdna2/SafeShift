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
