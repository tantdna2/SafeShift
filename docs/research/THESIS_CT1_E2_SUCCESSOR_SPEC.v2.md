# CT1 E2 approved-policy successor SPEC v2.1 candidate R2

2026-12-02; baseline PR216 `479f891fe5a5b844fe9cc5246e322523ee98370f`.
Status: **SPEC_CANDIDATE_FOR_INDEPENDENT_AUDIT**, no implementation or run.
The normative machine companions are `configs/ct1_e2/successor_rules.v2.json`,
`successor_facts.schema.v2.json` and `successor_rubric_fixtures.v2.json`.
`successor_spec_freeze.v2.json` binds these bytes and unchanged v1 dependencies;
it is a candidate freeze, not an audit PASS or execution grant.

## Authority and source boundary

Decision **DEC-20261202-OWNER-CT1-POLICY-SUCCESSOR** records the direct Owner
instruction “SAFESHIFT — Chốt policy và hoàn thiện CT1 E2”, transcribed in
`data/processed/ct1-policy-successor-20261202/OWNER_AUTHORITY.md` and hashed
as non-runtime audit provenance in the candidate freeze. The tracked authority
record is this document; deployment never opens the ignored transcript.
Owner chose D01 B, cabinet literal, D02–D05 A and
Qempty blocked. These choices supersede only the corresponding PENDING
recommendations in coverage v2; historical snapshots and DECISIONS stay intact.
This document persists the approved choices for review even when the ignored
authority transcript is unavailable. Dispatch `ctx_139f6edaf447`, task
`task_e4d73d05f78f`, was SPEC only. Initial R2 dispatch `ctx_85b130def5a9` stopped at usage limit; recovery sole-writer dispatch `ctx_180616c32129`, task
`task_79feae817354`, addresses Neon M1–M7/m1–m6, all agreed and fixed without
new scientific decisions; independent exact-byte re-audit is pending.
No commit/push or executable pipeline here.

`c1_anchor_commit=99b753b02fce46a2e5cf65cbec55ab9be8452ac0` identifies the
historical C1 source, whose SHA is identical at
`successor_base_commit=479f891fe5a5b844fe9cc5246e322523ee98370f`.
The latter is the working base, not a claim that v2 is implemented there.

The source ledger is unchanged `coverage_evidence.v1.json`: C1 lines4–6,
12–14 define cells, line16 most relevant industry, line17 no-risk wording.
The exact author prompt commit d2f66e0ada2edc4dc65c25213d37b00a4039910f,
lines79–104, and arXiv 2601.21173v2 Table3 were verified in that ledger.
We reuse those receipts, without claiming new web verification. Sources supply
criteria, Owner supplies policy selection, this candidate supplies a finite
operational rubric. None proves the model's pixel assertions. No GT, images,
raw outputs, Pilot48 tuning or general method search informed this subset.

## F v2 and acceptance order

F sees only pixels and a frozen facts prompt; no A/D answer, severity table,
rule ID, GT, folder/TXT/domain metadata or image pathname. It returns v2 JSON
matching the companion schema. Existing v1 packets are never upgraded implicitly.
Bounds retain 12 entities, 12 observations, 5 domain cues and 8192 raw bytes;
these are serialization limits, not scientific size/confidence thresholds.
Overflow records incomplete coverage; parser must reject oversize rather than
silently truncate. Invalid JSON, duplicate keys, extra/missing keys, bool as int,
nonfinite numbers, invalid UTF-8/surrogates, duplicate IDs, dangling refs and
kind/part mismatches are parse INVALID. Schema is descriptive; use stdlib parser
and semantic validation, with no new package dependency.

Order: strict parse → entity/reference validation → contradictions → domain
acceptance → same-entity premise joins → selected industry cell → eligible hit
trace → fusion. Facts use `present/absent/unknown`, visibility
`clear/partial/unverifiable`, regions from the existing nine-region vocabulary
plus unknown. Present/absent assertions require clear decisive pixels and known
region; otherwise unknown. Distinct objects in the same grid cell never join.
Different cells on one entity may join only when explicit entity identity binds
them, except liquid type/state must also share the *same region*. Grid proximity
alone never proves identity. Refs point to declared entities, not free-form names.
Different states for the same entity/part/predicate/target block that premise,
including present+unknown and absent+unknown. Two different regions for this
same key block it too, even if both states are present; no region cherry-picking.
oil and water type on one liquid block its liquid rules. A contradictory entity
must not erase an unrelated clear witness. Multiple eligible hits use minimum
numeric level. Missing observations never imply absence. Unassessed/occluded
people and overflow never prove clear absence or Normal; an unrelated positive
witness may still trigger a rule.

### D01 B: industry prediction acceptance

For semantic acceptance, `domain.status=known` requires one selected industry from the five C1 industries,
at least one clear cue linked to a declared `scene` entity, nonblank pixel description
and nonblank relevance rationale. No requirement to enumerate all five domains.
`unknown` has selected=null; `conflict` has selected=null and at least two
distinct competing industries with cues. Known may retain alternatives only
with an explicit relevance rationale resolving them; an asserted unresolved
conflict must remain conflict. A cue which merely repeats an industry token,
folder text or the criterion being tested is insufficient. Domain cues describe
scene context independently: e.g. tunnel lining and roadway geometry, or a
switchyard arrangement; an open cabinet alone cannot prove power context for
its own rule. A selected token cannot create a missing PPE, liquid, object or
behavior observation. Criterion facts cannot stand in for domain cues. Cues
are finite extractor claims with references, not a certified cue taxonomy;
computational validation checks format, linkage and declared relevance, while
independent pixel audit checks truth and noncircularity. Free text cannot be
semantically certified by a local parser. The validator rejects a cue or rationale
equal to a bare domain name after Unicode NFKC, casefold, conversion of every
non-alphanumeric character to a space, and whitespace collapse. The exact
normalized names are `oil chemical`, `oil gas chemical`, `coal conveyor`,
`coal conveyor gallery`, `tunnel`, `power`, `metallurgy`; this covers C1 headers,
enum spellings and trailing punctuation such as `power.`. Rejection means
DOMAIN_NOT_ACCEPTED, not parse INVALID. Richer circular descriptions still
require pixel/rubric audit; no semantic text validator is claimed. Unknown/conflict blocks industry
rules, not the three universal01 rules. No general-column fallback is permitted
when industry is unknown, conflicted or a selected cell is unlisted.
Every recorded domain cue must occupy one of the nine known grid regions,
including partial/unverifiable cues; use no cue if it cannot be located.
`unknown` may retain structurally valid cues/relevance for review, but cannot
select an industry. Known with empty cues or blank relevance parses SUCCESS
and is semantically unresolved. Relevance has max320 Unicode characters for
all statuses, cue max160. These are serialization bounds, not confidence limits.

| Failure partition | Required effect |
| --- | --- |
| Parse INVALID: malformed UTF-8/JSON/nonfinite/duplicate keys, extra/missing keys, raw>8192 bytes, count overflow, duplicate IDs, bool IDs, dangling refs, wrong kind/part/target/detail, nonclear present/absent, unknown region for present/absent or any domain cue | Whole F unavailable; AUX failure and exactA fallback. Do not execute any F premise. |
| Parse INVALID: identical observation tuple excluding `id`, identical domain cue tuple, non-scene entity in any domain cue; known selected=null or unknown/conflict selected non-null; conflict with fewer than two DISTINCT industries | Same whole-packet failure. Duplicate tuples are not silently deduplicated. |
| SUCCESS + DOMAIN_NOT_ACCEPTED: unknown/conflict, known without clear selected-industry cue or nonblank relevance, normalized bare-name cue/relevance | Block industry rules only; unrelated clear universal01 witnesses still execute. |
| SUCCESS + OBSERVATION_CONFLICT: same subject/part/predicate/target with different states (including known+unknown) or different regions; oil+water present on same liquid | Block only implicated premises/entity. Independent clear witnesses survive. Same key/state/region but different cue wording is redundant yet permitted, with all IDs retained in trace. |

Structural validation precedes semantic acceptance. Thus a dangling or non-scene
domain ref still invalidates a packet even when its status is unknown. Blank or
bare natural-language content can never relax structural requirements. None of
these computational checks proves the scene or absence assertions true.

### Accepted scoped visual premises

Every positive premise below requires clear visibility, a nonblank visual cue,
valid subject/target identity and known decisive region. A claim token alone
is insufficient, and matching strings still do not establish pixel truth.

| Path | Required facts and binding | Negative/unknown boundary |
| --- | --- | --- |
| Flame, smoke, collapse | Existing open_flame / smoke / person_collapsed observation; exact kind/part | Steam or unresolved posture unknown; visibly working prone is not collapse. |
| Liquids | liquid_is_oil or liquid_is_water AND liquid_leaking or liquid_pooled, present on the same liquid and region | Type/state on different entities or regions never join; wet-looking floor with unresolved liquid type unknown. |
| Hard hat | hard_hat_worn absent on person/head | Head must be clear and uncovered; hat held by another person irrelevant. |
| Gloves | gloves_worn absent on person/left_hand or right_hand | A clearly bare visible hand establishes missing glove for that hand. A hidden hand cannot establish missing glove. Gloves on someone else never fill the absence. |
| Protective mask | mask_worn absent on person/face with protective-mask meaning in C1 | Covered/mosaic decisive face unknown; decorative/medical type ambiguity unknown rather than expanding PPE. |
| Phone | phone_identified present on device; phone_interaction present on person/hand, target=device | Scoped positive is finger touching visible phone screen or phone held to ear. Mere holding, nearby phone or unidentified handheld device does not qualify. No temporal proof required. |
| Smoking | cigarette_identified present on object; smoking_contact present on person/mouth, target=object | Scoped positive is cigarette visibly in mouth or contacting lips. Object merely near mouth, smoke cloud alone, or indistinct small object does not establish smoking. |
| Wood/metal in tunnel | material observation AND object_is_loose present AND structure_member absent on same object | Loose means separate, not attached to or functioning as structure; rail/support/frame excluded. No fast-lane condition is attached to wood/metal. |
| Listed foreign objects | listed type AND object_is_loose present AND structure_member absent AND foreign_placement present on same object | Scope foreign_placement to lying discarded on walking/traffic floor or on conveyor material path, with an explicit target surface. Object displayed/stored on shelf or used in machinery excluded; placement unresolved unknown. |
| Cabinet | cabinet_door_open present on cabinet/door, selected tunnel or power | Literal C1: no maintenance/person-working exemption. Closed absent; obscured opening unknown. Cabinet is not itself domain proof. |
| Fast lane | bicycle_identified present; fast_lane_signed present on lane supported by explicit fast-lane sign/marking; vehicle_in_lane present on same bicycle targeting that lane | Finite subset is bicycles with explicit fast-lane designation and placement. Motor lane, perceived speed, road width or a car nearby do not establish fast lane. Other nonmotorized vehicle types/layout-only cues remain outside this subset. |

Foreign context is required for metal in coal_conveyor/power/metallurgy and for
plastic_bag/bottle/foam/paper in those columns. Tunnel foam/plastic_bag/plastic
bottle are direct listed cells: loose and nonstructural are required, but do not
import a foreign-placement or fast-lane requirement. Tunnel bottle must also have
bottle_is_plastic present on the same object. Paper in tunnel is unlisted.
Oil_chemical's generic foreign-object cell remains blocked; do not expand the
listed examples into a new taxonomy. General `required PPE` and `small` have no
finite approved mapping/cutoff and remain blocked. These are scope limits, not
new approval requirements for already approved D01–D05 paths.

Parent/child precedence: evaluate the specific enabled child only; do not also
emit FOREIGN_OBJECT or REQUIRED_PPE_MISSING for the same evidence. Unknown type
does not fall back to generic parent. No small-object predicate or area threshold
is accepted. Multiple different specific children may independently hit; dedup
the same rule/entity/cell trace. The original 22-ID table, including blocked and
unlisted cells, stays exactly represented in successor registry.

Machine premises have `subject_var`, `kind`, OR-list `parts`, `predicate`,
`state`, `target_var`, `target_kind`, `allowed_relation_details`. One variable
binds one entity across all base and selected `column_premises`. Gloves allow
left_hand OR right_hand; do not require both hands to be visible. Liquid rules
declare `same_region_required=true`. Column premises explicitly encode foreign
placement for the three foreign columns and bottle_is_plastic for tunnel; these
conditions cannot be implemented as undocumented hardcoded supplements.

`relation_detail` has six positive subtypes: phone `finger_touching_screen` /
`held_to_ear`, smoking `in_mouth` / `touching_lips`, foreign placement
`discarded_on_walking_or_traffic_floor` / `on_conveyor_material_path`.
For these three predicates, present requires a permitted subtype and correct-kind
target; absent requires correct-kind target and detail=null; unknown allows
target=null or a correct-kind reference and requires detail=null. For
vehicle_in_lane, present/absent require lane target, unknown allows null or lane,
and detail is always null. Every other predicate has target=null and detail=null.
This permits honest 'holding but not using', 'near lips but not touching',
'stored on shelf' and occluded/unknown relations. Schema restricts predicate
parts/state/target-nullability/detail; parser additionally validates reference
kinds against the declared entity table.

## Reachability and public replay contract

Registry reports three separate axes per22 IDs: source-supported, Owner policy
approved, and planned integrated subset. Planned 19/22 paths span01/02/03; actual
v1 remains3/22 at01. All19 require independent SPEC audit and implementation;
there is no claim of actual v2 execution or measured real-image coverage.
PPE and behavior are primary useful scope, not merely liquid/tariff examples:
clear missing hard hat in oil_chemical/coal/metallurgy and observed smoking in
oil_chemical/coal/power provide prospective01 opportunities, without estimating
their frequency or gain. Generic PPE/foreign/small are three blocked IDs; listed
children and scoped lane/material types have explicit narrower coverage.

The proposed *public* module `safeshift.evaluation.ct1_successor` must expose
`parse_facts(raw)`, `evaluate_facts(raw, contract)` and `lock_panel(plan_raw,
ledger_raw, *, plan_sha256, ledger_sha256, source_commit, root=ROOT)`; a CLI replay command must call this
same lock_panel, not a helper lookup. `source_commit` is mandatory and must
equal the plan source as well as its independently supplied source lock.
No public domain override/callback is allowed.
Every F result carries raw/schema/policy hashes, accepted domain/cue IDs, witness
and relation IDs, selected cell, blocked/unknown reasons and eligible hits.
Synthetic fixtures below are public evaluator/replay test obligations, not
model outputs. Full replay fixtures must construct A/D/F slot identity and
raw-hash custody, not inject a hit into fusion.

| Synthetic full replay, exact A04 and D03 unless stated | Eligible result | P / R01 / AF |
| --- | --- | --- |
| clear universal flame with domain unknown | 01 | 01 / 01 / 03 |
| accepted power context + water pooling same liquid/region | 02 | 02 / 04 / 03 |
| accepted tunnel context + oil pooling same liquid/region | 03 | 03 / 04 / 03 |
| oil_chemical + same-person clear bare head | 01 | 01 / 01 / 03 |
| phone held without interaction, or conflict industry, no universal hit | no eligible hit | 04 / 04 / 03 |
| A02 with valid03 hit | 03 | 02 / 02 / 02 |
| valid A with F/D technical error | unavailable AUX | exact A / exact A / exact A |
| unavailable A with valid F/D | anchor unavailable | preserve A status, no fabricated label |

`P=min(exactA, all eligible rule levels)`, `R01` uses only01 hits and exactA,
`AF=min(exactA,D)`. Missing/invalid F or D falls back to exactA on the respective
arm, with AUX-failure status. Anchor identity includes source, image, slot,
attempt and raw SHA; same label from a different attempt is not an exact anchor.
For Q, hit can be traced as an operator result; empty stays BLOCKED_SPEC with
no prediction. Full Q must be refused before canonical scoring, even if a
particular observed panel happens to contain only hits. No fifth label, fake
INVALID, abstain-as-label or04 from empty/unknown. Full-N A/D/F reporting remains.

## Minimal implementation reuse, next phase only

All 29 sealed v1 files, their SOURCE_FILES/CPU_IMPORT_FILES and the v1 notebook
remain byte-exact. Inspection confirms ct1_run N_IMAGES=48/N_CALLS=144,
ct1_contract.ARMS=A/E/S, ct1_pilot ROUTE/PLAN/CORE_COMMIT and ordinal bounds,
Backend.__init__ default A/E/S prompts, and probe_runtime A/E/S iteration.
They are not generic admission/execution APIs for this successor.

| Existing symbol | Exact successor use / boundary |
| --- | --- |
| qwen_semantics.strict_json, fields, parse_classification; saved_reports.checked/json_bytes/sha256 | Reuse strict syntax, byte locks and A/D classification parsing. New ct1_successor.parse_facts/evaluate_facts implements the v2 contract, with no v1 packet conversion. |
| ct1_run.publish_slot, read_controller_record, read_sealed, stability | Reuse count/arm-independent durable publication and bounded readers/process-exit receipts. Caller supplies successor-bound paths/receipts; read_sealed alone is not alias admission. New controller validates path confinement and identities first. Do not call ct1_run.admit/schedule/identity/restore/slot_state/_parsed/reconstruct/execute/checkpoint_results or ct1_pilot.config/validate_slots/verify_parent/execute/reconstruct for 80/240. |
| ct1_checkpoint.stage, verified_stage; pilot.artifacts.export/verify_archive | Reuse checkpoint staging/hash custody and generic archive primitives. Their imports require ct1_run, memory, qwen, candidates.source, pilot.contract and transitive closure in the successor native source inventory. Archive verification alone does not admit a continuation. |
| ct1_native.Backend.__init__, generate, decode, reset, finish_call | New ct1_successor_native.compose_backend first validates all A/D/F prompt bytes/hashes, then initializes the unchanged Backend(checkpoint, repo, before_load=..., verified_load=...). Initialization reads default A/E/S prompts but performs no generation. Before any call, composition replaces instance prompts with exactly hash-verified A/D/F text (A byte-identical original C1) and asserts keys/hashes. No global monkeypatch, fake legacy arm mapping, loader or weight/generation changes. Preserve begin/record_tokens and cleanup hooks. |
| ct1_native.probe_runtime | Do not call directly: it iterates A/E/S. New ct1_successor_native.probe_runtime_adf retains the resource/ABI/checkpoint/token-envelope gates, uses frozen A/D/F prompts and 80 planned cases, validates all token limits and records zero model calls. Probe/weights/native operations remain closed in this phase. |
| ct1_e2.SlotIdentity/CallCost/Stage/Outcome/QOperatorRecord/Case/Job/QualificationCost/LockedPanel | Construct immutable records after successor replay validation; preserve full identity, cost, raw and exactA anchoring. No call to v1 lock_panel/_replay_slot/_derive with v2 facts. Wrapper retains v2 evidence separately, then builds a genuine exact-type ct1_e2.LockedPanel (not subclass/duck type). Stage.facts=None and QOperatorRecord.evaluation=None in this arithmetic-only projection; no fabricated v1 Facts/Evaluation. Full immutable v2 trace stays in the successor envelope hash-bound to the projection seal, with Q hit_level/status retained. Scoring reads outcomes/stages/costs, not F facts. |
| ct1_e2_scoring.score_method/score_development; ct1_e2.cost_summary | Call unchanged arithmetic on the exact-type projection and its seal. Q refused before iterating truth. v1 output metadata contains constant BLOCKED_SCIENTIFIC_COVERAGE; keep it only under explicitly named legacy_arithmetic_metadata, never present it as successor coverage. Successor scoring/cost wrappers own top-level coverage/release metadata, binding projection seal, v2 evidence seal, schema/rules/spec/fixture/prompt/source hashes and reachability receipt. All numeric scores, gates, status, failed/undefined gates, AF conditions and costs pass through unchanged. |
| ct1_e2_preparation.preflight/native_entrypoint and build_ct1_e2_notebook.prepare/render | Leave v1 intact; new ct1_successor_preparation.preflight/native_entrypoint and build_ct1_successor_notebook prepare/render own successor profile and import allowlist. No direct v1 admission call or inherited grant. PREPARED_NOT_RUN. |

New ct1_successor_run.admit/schedule/identity/restore/slot_state/reconstruct/execute
must genuinely enforce 80 distinct planned cases, 240 unique A/D/F slots,
the plan's explicit per-case permutation/order and source_commit/runtime/prompt
locks. New continuation validates parent archive, immutable raw prefix,
intent/call/cost conservation and process closure; uncertain intent is never
retried. New export validates successor inventory and all raw hashes before
generic export. F branch: durable intent → generation tokens → exact raw bytes
and hash → parse_facts/evaluate_facts → result. Decode/parse failures and partial
raw remain preserved; F never passes to historical classification _parsed.

SUCCESSOR_CPU_IMPORT_FILES is the sorted union of unchanged v1
CPU_IMPORT_FILES and new evaluation/ct1_successor.py, ct1_successor_contract.py,
ct1_successor_scoring.py and ct1_successor_preparation.py, with all package
initializers and any further local transitive imports explicitly inventoried.
CPU preparation does not import native modules. SUCCESSOR_SOURCE_FILES adds
the five successor spec/config files, new D/F prompt files, successor profile,
new fulltrain/ct1_successor_run.py and ct1_successor_native.py, new builder,
unchanged 29 SOURCE_FILES and the full local native import closure. In particular
ct1_run.py, ct1_checkpoint.py and pilot/artifacts.py are extra v2 dependencies,
not members retroactively added to the sealed 29. The freeze's planned closure
inventory includes current static imports; next-phase verifier must close both
static and lazy/dynamic local imports and reject missing hashes before import.
New paths have no invented hash now: implementation freeze must add their actual
bytes and verified complete closure before deployment. Unknown dynamic imports
fail closed; no broad unsealed import path. Runtime never opens data/processed.

The successor coverage record says PLANNED_19_RULES_NOT_IMPLEMENTED until public
replay produces a hash-bound rule×cell reachability receipt; CPU implementation
may then say SYNTHETIC_REACHABILITY_VERIFIED, never real-image coverage or run
authorization. Old constant BLOCKED belongs only to unchanged v1 metadata.

Selective baseline plan: successor parser/executor/replay tests plus existing
test_ct1_e2 and test_ct1_coverage; if shared native/journal/export seams change,
select affected test_ct1_native, test_ct1_pilot_collection, test_ct1_pilot_owner,
test_ct1_direct and test_ct1_review_gate cases on baseline479f891 and candidate.
For source-manifest ripple, compare the exact selected test IDs in Neon
SELECTED_BASELINE_RESULTS.json; retain seven stale-pin and two Windows TEMP
geometry diagnoses. Do not rerun all1701 or prior diagnostic for management.
46/55 historical affected tests remain individually unverified; do not claim
whole-suite health. This SPEC changes no code, so no suite rerun is warranted.

## Fixed experiment and evidence limits

Unchanged N80 and 240 full A/D/F slots; same Qwen3 revision
0c351dd01ed87e9c1b53cbc748cba10e6187ff3b, greedy natural EOS, FP16/SDPA,
max_input4800, max_new768 and max_pixels2560×1440. Same four canonical labels,
classification parser, INVALID/unavailable and support semantics. Keep exactA,
P−A recall01 ≥+10pp, FPR and02→01 increases ≤+5pp, precision01 drop≤5pp,
valid≥98%, AUXfail≤5%; only after these assess P−AF recall01>0 within cost.
Use exact fractions and unchanged v1 gate precedence. If custodian support
minima for Level01/02/04 are met, any FAIL among recall01_gain, fpr_increase,
02_to01_increase, precision01_change, operational_valid or aux_failure forces
primary FAIL even when precision01_change is undefined (INCONCLUSIVE).
With missing/insufficient support minima, primary is INCONCLUSIVE but retains
every failed_gates and undefined_gates entry; never invent support minima.
Only primary PASS opens P−AF: require zero D NOT_ATTEMPTED slots, all AF
guardrails PASS and panel_cost_status WITHIN_CAP, otherwise INCONCLUSIVE.
All qualification/retry/technical-error consumed calls must be accounted;
jobs are serial, at most four, each wall_ms≤5,400,000 and measured generation
cannot exceed job wall time. Missing cost evidence cannot become zero cost.
Denominator0 stays reported undefined; no cohort repair/tuning.
Maximum4 jobs×90min includes qualification/retries; a preparation cap is not a
grant. P/R01 share A/F, AF shares A/D, zero extra calls for replay. Preserve full
N status tables and planned denominators. TEST1250 closed, TRAIN exposure
retrospective, no new split, roster, GT, threshold, confirmation inference or
model revision. Real data rights, blind image audit/custody and exact-source
G0–G6 release remain separate; never infer grant from SPEC/CPU/audit PASS.

E1 paired image P−A is the estimand on the authorized development cohort;
E2 P−R01 tests02/03 contribution and P−AF compares packages, not pure executor
causality; E3 unknown/occlusion/compound cases are synthetic stress obligations;
E4 later blind pixel review separates perception/binding/domain/policy error;
E5 raw-first hashes and reproducible public replay. No samples allocated here.
Shared model A/F domain errors are a rival explanation, not independent votes.

Applied skills: experimental-design preserved pairing/contrasts/budgets;
critical-thinking separated source/authority/reachability/pixel truth and rival
correlated errors; citation-management reused exact primary ledger and its
absence-of-exemption limit; peer-review supplied swapped-person, domain-cycle,
parent/child and unknown counterexamples; ml-paper-writing keeps all gain and
real-image claims prospective. Runtime-listed pinned skills were read directly,
not newly discovered or updated. Research checklist: methods/source/scope and
missingness documented Yes at SPEC level; empirical validation, joint precision,
expert study/ethics and deployment readiness No/NA for this phase. Independent
Neon audit remains pending; self-review cannot grant it.
