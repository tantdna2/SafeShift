# CT1 V4 operational successor — conditional, no run

V9 (attempt `ct1-qualification-bbd899991ab3`, source `6c540127673a49079a4b7315decad14c5f91b5ec`)
is provider COMPLETE with export COMPLETE, qualification false and0 model calls.
The immutable evidence remains under `owner-version9-results/`. Its worker failed
at readonly FD cleanup, before readiness; setup/probe passed. The900s readiness
limit did not expire. No OOM is evidenced: minimum admitted RAM18.55GiB exceeded
the16GiB floor. Full4 shard SHA and750 tensor events were observed, but no
successful inference, full model GPU fit, F cost or final qualification follows.

`VerifiedCheckpoint` now gives retained shard descriptors the stable positive
absolute lifetime deadline, while verification/materialization retain separate
360s limits and every read retains30s. No mutable deadline or shared memory API
change is needed. Verification checks before resetting the phase; exit checks
the active materialization deadline, including HF/device work between reads and
normal close. Cleanup consumes the same phase/absolute budget; timeout is still
denied after all FDs/buffer/handles close. Exception exits always unwind the stack
with the original error; secondary cleanup errors are recorded as exception notes
and cannot replace the original error. No new nested timers are introduced.
Parent900s readiness and5400s job hard supervision remain unchanged. File
identity/alias, O_DIRECT, full SHA, no mmap weights/no buffered fallback, same-FD
custody, RAM and boundary freshness remain enforced.

The qualification parent reuses the existing supervisor and journal/operations
exports. After successful export it publishes truthful counters plus PASS/FAIL,
complete and the preserved phase failure. Incomplete/failed qualification raises
`QUALIFICATION_INCOMPLETE_AFTER_EXPORT` only after status publication. Successful
three-call qualification returns normally. Export failures continue to raise
their existing original error; they cannot be called qualification success.
Phase logs retain the actual traceback (a parent child-failure string cannot
reconstruct a Python exception across a process boundary). INVALID semantics and
scientific metrics are unchanged; no forced SUCCESS or retry is introduced.

V4 uses the same launcher/builder with `--version 4`; V3 is still the default
historical route. Route-specific marker, snapshot, report and receipt names
prevent a V3 grant from authorizing V4. Old V1/V2/V3 packets/receipts/bindings are
available at their exact Git SHAs and existing artifact paths. Snapshot V3 bytes
stay unchanged; V4 preserves all its records and appends version9, with
QUICK_SAVE1/4/8 separate. Canceled2/5/6 calls remain UNKNOWN, no refund or billing
claim. No new Stop Session receipt exists. Before publication, repeat bounded
official SDK read-only reconciliation; any new/active/unrecognized Owner state
stops changes. OWNER_UNCAPPED/null does not waive this duplication gate.

Source Input target is `/4`; the other four Inputs remain `/1`. Source `/3`,
notebook v8/v9 and their old audits are historical. Builder inventory is derived
from the tracked source/config imports, plus exact amendment and repair directive;
count is measured in the preparation receipt. Build from the immutable source
commit, then commit the conditional notebook/binding separately. The historical
V3 binding blob copied by inventory is not the new V4 binding. No SHA cycles.

V4 pins its actual writer UUID in the source snapshot/profile and rejects that
UUID as auditor, as well as the historical V3 writer. Root must verify real
auditor provenance externally; synthetic schema tests confer no authority.
The auditor must review the changed loader at the exact new source, produce
`ct1-qualification-independent-audit-report-v4` and a separate Root binding
`ct1-qualification-independent-audit-binding-v4`, same fields/verdict as V3.
The release receipt is `ct1-qualification-owner-uncapped-release-v4`, exact new
attempt/source/profile/plan/full history/amendment/report hash. No unsigned
approval flags. Conditional packet has null release pin, no release marker,
empty notebook outputs and no runnable authorization. Root serially completes
audit, real binding, final audit and source4/no-run QuickSave before Owner handoff.

CPU synthetic tests prove software behavior, including real readonly FD lifetime
and supported-filesystem O_DIRECT. Existing WSL is Python3.14.4, not pinned3.12.13.
9p atomic no-replace remains fail-closed where unsupported. V9's actual VM
observations are historical evidence only; the repaired full-model load and
inference remain unmeasured. This phase starts no job and changes no frozen
C1/GT/policy19/schema/prompt/caps/model/metric/cohort/split.
