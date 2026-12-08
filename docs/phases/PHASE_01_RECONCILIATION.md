# Phase 1 — Source reconciliation

Current source refresh: verified P1-21/P1-22/P1-24 batch at4ee0c06 closes23
steps/26 visible under the delegated step policy and approved Sandbox ADR-023.
[Evidence](../implementation/phase-01/reports/P1-21_22_24_BATCH.md). Source schema
0031 is verified; live application remainsP1-19/0028. No numerical denominator or
phase acceptance is inferred. P1-25 is next; Phase2 reconciliation/pack remains
PLAN-02-001 before handoff, with Phase3 provisional. Earlier dated baselines and
missing-work statements below are preserved historical reconciliation evidence.


Latest acceptance refresh2026-12-06: [P0-15 confirmed](../implementation/phase-00/P0-15_ACCEPTANCE.md),
Phase0 now16/16 scoped task acceptances with F16-01/02 retained. P1-11 is
maintainer-confirmed at4a6e311 (tested product1518d2e); eleven Phase1 steps closed,
no numerical denominator/phase acceptance inferred. Source0019 is local; runtime
remains23ea159/0018. Earlier baseline/status statements below are historical.
No provider toggle, migration, deployment or new task starts in this refresh.

Version 0.2 | P1-01 review candidate | 2026-12-05

## Current baseline and authority

Runtime/code baseline: `bfc08aef14960fd1fa505956334e09de218e3fed`;
[source fingerprints](../implementation/phase-01/reports/P1-01_BASELINE.json).
P0-16 is accepted by the maintainer and P1-01 is authorized under its
[acceptance record](../implementation/phase-00/P0-16_ACCEPTANCE.md).
P0-09/P0-14 remain accepted with research/security follow-ups. The Phase 0 accepted
count is 15/16; no P0-15 task acceptance or successful hosted browser/scan is invented.
Dependency sequencing is advisory; actual scope/access/consent requirements remain.

This audit refreshes the old `65043aa` planning matrix against actual namespace,
financial, consent, worker, API/client and demo interfaces. The new
[extension map](../architecture/PHASE_01_EXTENSION_MAP.md) is the concrete consumer
handoff. Current migration head is `p011_0011`. No runtime/schema/financial contract
is changed. All material proposals below remain proposals pending independent review.

## P1-02 Sandbox evidence update — 2026-12-05

[Report](../implementation/phase-01/reports/P1-02_REPORT.md) and
[matrix](../providers/QUILTT_SANDBOX_MATRIX.md) record actual FinGoal enrichment
on 168 owned Mock transactions, B denial/revocation and completed cleanup. Typed
client/runtime ingestion remains future work; profile insights, real-business
coverage, webhook delivery and commercial/data rights remain unverified. Current
refresh is disabled by Environment entitlement. P1-03/15 should use actual field
shape (nullable recurring, no confidence in this response type), preserve unknowns
and never substitute provider enrichment for canonical monetary facts.

## P1-03 provider portability reconciliation

Existing separate protocols/canonical facts are reused. Current registry/data
namespace coupling is not a provider migration solution. The maintainer's request
adds independent operation routes, versioned configuration and migration/cost
requirements through [ADR-016 proposal](../decisions/ADR-016-provider-composition.md).
Source acquisition, delivery/orchestration and enrichment provenance remain distinct.
The concrete future-task amendments identify source bindings, verified external
mapping, cutover/checkpoints, enrichment history and budgets; no financial history
or access boundary is silently changed in P1-03.

## Delta since the original planning baseline

P1-04 delta: P1-08 storage accepted at f7dd34e. New explicit authorization contexts,
workspace/consent snapshots, durable creation/reconciliation and one-use mediated
session leases replace no existing identity mapping. See
[Profile contract](../architecture/PROVIDER_PROFILES.md) and
[ADR-017 proposal](../decisions/ADR-017-provider-profile-sessions.md).
P1-DEC-02's mapping/token recommendation is ready for review in this metadata scope;
P1-DEC-03's finer external financial purposes/browser exposure remain P1-05/21.
No old consent purpose is extended and no financial data is queried or imported.

P1-08 delta: additive `p108_0012` implements separate profile/config/source
bindings, compound canonical/external refs, historical operation routes and minimal
sync/inbox/outbox/enrichment/readiness storage. See
[entity/privilege/recovery mapping](../architecture/PROVIDER_STORAGE.md) and
[executed evidence](../implementation/phase-01/reports/P1-08_REPORT.md).
Canonical stores and all applied migration history are reused. Runtime new-table
DML remains denied; existing consent is synthetic-only. Fine account/provider/
enrichment consent, lifecycle/delivery/checkpoint writers and full source cutover
remain owning-task work, not functionality inferred from these table names.

- Added authenticated six-persona catalog/current dataset, atomic Personal+Business
  onboarding, scoped Today/Accounts and exact cash summary. Reuse these APIs, not
  the old placeholder screens. Goals/interests remain visit-only.
- Cash summary groups ownership/currency, not each business/workspace; extend context
  and freshness explicitly before using it for Phase 1/2 financial decisions.
- Namespace types, registry and DB CHECK constraints are still mock/synthetic only.
  A real sandbox adapter needs coordinated allowlist/schema/config work; changing
  only a Python enum is insufficient.
- Worker execution/idempotence is real but demo-specific. A generic verified webhook
  inbox/financial outbox and sync checkpoint store still need implementation.
- Consent policy is still phase0-synthetic-v1 with workspace-purpose scope. External
  provider/profile/account scope and lifecycle must be reviewed before use.
- Current hosted CI at `fa6b8fc`: quality/integration passed, security image and
  tenant-switch browser failed. Carry the accepted follow-ups; do not declare a new pass.
- Original ADR-014/015 examples collide with accepted tenancy/collaboration decisions.
  ADR-013 remains reserved; use unused IDs for actual new decisions.

## Evidence-based reconciliation matrix

| Original source / disposition | Actual behavior and evidence at baseline | Gap / classification and proposed owning task | Risk, migration, compatibility and recovery | Owner / decision state |
|---|---|---|---|---|
|1.1 objectives/dependencies; retained | Phase0 accepted financial/OIDC/workspace/Mock/worker/security components, P0-16 assessment accepted with explicit follow-ups | Reuse; P0-16 accepted and P1-01 audit authorized; carry remaining follow-ups | Acceptance revisions required; code presence alone insufficient | Maintainer; current audit authorized, material proposals under review |
|1.2–1.4 provider strategy/configuration; retained as proposal | `providers/contracts.py`, `gateway.py`, `mock.py` are synthetic-only; docs/providers/{quiltt,plaid,fingoal}.md preserve experiments | Adapt/add P1-02/03/15; no actual Quiltt runtime adapter; FinGoal configuration+schema only | Explicit capabilities, scoped sandbox cleanup, no duplicate enrichment; no paid/live deployment | Provider owner; P0-09 accepted, further research tracked |
|1.5 profile/workspace mapping and1.6 session; revised by accepted CR scope | ProviderContext includes namespace+actor; mock mapping is explicitly synthetic. ADR-014 tenant and ADR-015 collaboration accepted | P1-04 must establish tenant/config/environment/profile/source authorization; no global user/profile-per-workspace assumption | Broad profile token and cross-tenant namespace risks; reviewed consent/profile extensions and migration | Maintainer/security/provider; mapping decision pending |
|1.6 flow/account assignment and1.7 lifecycle; retained | Existing BFF/shell/tenant switch and workspace/finance routes, mock connection enum only connected/disconnected/revoked | Adapt/add P1-05/06/07/20; unknown lifecycle/status and callback contracts not solved | Backend verification, least token exposure, no source grant via usage; preserve session compatibility | P1 task owners; provider enums verify first |
|1.8 sync and1.9 webhook; retained | `ProviderGateway.import_snapshot` accepts bounded snapshots, rejects non-null incremental checkpoint; DTO distinguishes continuation from checkpoint. No verified production webhook receiver | Reuse worker seams; add P1-10/11/12/18; cursor/time-range/authoritative absence contract missing | Atomic checkpoints/outbox, durable inbox, crash/lease/revoke races; no missing→removal | Provider/security; sync decision pending |
|1.10 canonical normalization; retained/adapt | `packages/financial-domain` Money/models/entities and `finance.py` provide exact facts, dates, revisions, nulls; canonical Connection provider literal currently mock | Extend P1-08/09 only after schema/sign/account-type verification | Additive reviewed migrations, preserved source history/sign semantics; no float/unknown USD fallback | Financial maintainer; external fixture evidence pending |
|1.11 lifecycle/reconciliation; retained | Existing fixed writers support source revisions and allocation invalidation; external identity/removal ordering not established by Mock import | Reuse/adapt P1-13; retain F1-013–018/038 | Explicit replacement/removal evidence, ambiguous match review, no double count; preserve nonempty recovery | Financial/provider owner; proposed extension |
|1.12 taxonomy/manual precedence and1.13 enrichment; retained with decisions explicit | Versioned classification seam exists; no production category registry or verified FinGoal result. Null confidence preserved | Adapt/add P1-15/16; classify unknown/pending/partial honestly; proposed precedence needs independent approval | User-confirmed decisions protected, profile scope not copied to workspace, rights/provenance per revision | Maintainer/provider/privacy; decisions pending |
|1.14 attribution/disclosure; retained | Exact atomic allocations and same-tenant target rules exist; allocation is not access; no automatic accountant projection inferred | Reuse/adapt P1-17/20; basic transfer candidates only | ADR-021 approves only bounded internal synthetic explicit grants; no unrelated personal counts/balance/history or tax claims; verification in P1-17 report | Maintainer decision recorded; UI/enrollment/real-data scope remains separate |
|1.15–1.16 balances/freshness; retained thresholds remain proposed | Existing balance snapshot/value model separates current/available/limit/unknown with provider provenance | Adapt P1-14 and add P1-19 readiness; verify account-specific semantics and reliable provider times | No credit-as-cash or missing-zero; configured freshness not provider SLA; rollback preserves observations | Product/financial owner; thresholds pending |
|1.17 storage/versioning; retained logical entities only | Existing names live in fincopilot_api rather than illustrative financial_copilot tree; migration head `p011_0011`; applied historical chain retained | Reuse existing canonical tables/writers; P1-08 adds only mapped missing logical entities | Fresh+legacy nonempty upgrade/recovery/RLS; no duplicate second financial store or migration rewrite | Database/security owner; detailed migration design future task |
|1.18 privacy and1.21.4 lifecycle endpoints; retained/proposed finer scope | `privacy.py`, privacy routes and consent model implement explicit source-workspace financial_data/synthetic_demo consent, exact ID/revision worker binding and revoke row locks | Reuse/adapt P1-04/21; account/provider/enrichment consent, protected export, external deletion and restore suppression missing | No default grants or broad profile purge; lock ordering and retention rights reviewed; actual stage completion only | Security/privacy/provider; periods/rights unresolved |
|1.19 quality/readiness; retained | P0-08 DTO tracks bounded history/observation; no full capability-specific analytics readiness engine | Add P1-19; propagate source currency/coverage/reconciliation/authorization to Phase2 | Unknown inputs/readiness remain unknown; no unauthorized account IDs, denominators explicit | Financial/product owner; contract proposal |
|1.20–1.21 UI/API; retained endpoint names illustrative | Existing finance/privacy routes, OpenAPI/generated client and web shell provide compatible extension seams | Adapt P1-20; no speculative endpoint/table rewrite; early task-specific routes with their owner | Bounded server filtering/order/revisions; large exact Money and tenant generation; browser negatives | API/UI owner; implementation not started |
|1.22 events and1.23 processing/costs; retained | Existing durable worker store/contracts/app and telemetry, no complete Phase1 financial event catalog/usage budgets | Adapt/add P1-18/22; reuse real broker harness | Minimal scoped events, at-least-once idempotency, no stale resurrection; no assumed pricing/paid requests | Worker/operator/provider; event/cost decisions pending |
|1.24–1.25 observability/security; retained | Accepted P0-11/12/13 reports describe actual DB/worker/security/telemetry evidence; compact VM and shared Rabbit healthcheck availability gate recorded | Extend P1-22/25; each task includes early negatives, no late security backedge | Approved isolated load capacity; no high-cardinality financial labels or live self-hosted PR runner | Security/operator; test environment approval if needed |
|1.26 optional manual/CSV; retained optional, not implemented | No adapter inferred from directory examples | P1-23 pending, explicit selection, excluded proposed mandatory closure dependencies | Bounded untrusted file/preview/provenance/formula safety/temp purge; optionality approved with pack | Maintainer; scope not selected |
|1.27 structure/docs; adapt paths, retain deliverable duties | Actual monorepo paths/ADRs/security/provider/runbooks already exist | Pack maps to actual fincopilot_api/domain paths; no empty implementation modules | Existing documentation lifecycle triggers mandatory updates, no duplicated domain/store | Documentation owners; planning draft |
|1.28 tests; retained full mandatory catalog | Existing contract/PG/worker/browser harnesses and P0-10 deterministic generator reusable, not proof of Phase1 coverage | P1-24 adds15 scenarios; P1-25 covers F1-001–040 and load/recovery; task tests start with code | Distinguish real sandbox from mock and load targets from measurements; no financial/security waiver | Independent reviewer; no Phase1 tests run |
|1.29 ADR list; revised numbering proposal | Accepted ADR-014 is tenancy,015 project collaboration;013 reserved provider selection | Preserve accepted files; allocate unused ADR IDs only when drafting actual decisions; reject old example collisions | Never silently supersede accepted boundary; approved CR amendment already governs tenant scope | Maintainer; numbering amendment proposed |
|1.30 task graph/effort; retain IDs, graph amendments proposed |26 original tasks; no prior implementation pack at baseline | Draft26 specs/manifest, explicit dependencies per README; estimates remain hypotheses, no deadline claim | P1-25 preliminary test planning only when assigned; dependency references retained as recommended ordering | Maintainer; pack review pending |
|1.31 DoD and1.32 handoff; retained | Phase0 acceptance/proposed Phase1 assets do not meet Phase1 DoD | P1-25/26 verify every checklist item and sandbox evidence at actual source; no optional task denominator ambiguity | Sandbox Ready≠Production Ready; provider gaps remain open even if mock analytics can progress under separate approval | Independent maintainer; phase gate open |
|1.33 official references; retained as verification work | Existing dated provider docs already distinguish documented/demonstrated/unknown | Reuse notes; current schema/terms/signature verified at P1-02/03/10 before code | No new provider facts inferred or docs crawler run in planning | Provider owner; verification pending |
|1.34 outcome/boundaries and CR amendment; retained | Read-only, synthetic/sandbox-only, no live banking/money movement/LLM processing; explicit tenant invariant accepted | All tasks preserve scope; no Phase2/4 algorithms or commercial white-label launch | Provider rights separately unknown/unsupported; no tenant admin financial bypass | Maintainer; independent execution gate |

## Decisions required before affected implementation

| ID | Decision / recommended proposal | Evidence / blocker and timing | Owner |
|---|---|---|---|
|P1-DEC-01| Approve Quiltt-first + FinGoal-through-Quiltt sandbox baseline only after P0-09 evidence; direct Plaid remains optional | FinGoal enabled/schema, actual enrichment/business/rights incomplete; resolve before P1-02 final review and P1-15 | Maintainer/provider |
|P1-DEC-02| Define tenant/config/environment/profile/source mapping and exactly which party can receive Connector token | Mock context is not live authority; cannot safely expose a broad profile session to subset member; before P1-04 | Security/provider/maintainer |
|P1-DEC-03| Bounded Sandbox lifecycle accepted in [ADR-023](../decisions/ADR-023-sandbox-privacy-lifecycle.md): current Owner workspace or existing eight-field recipient export, fresh action-bound OIDC, encrypted export ≤1h and independent restore suppression | Maintainer explicitly confirmed the proposal. Existing consent purposes remain; fine account/provider purposes, production retention and external deletion rights remain separate future decisions. Implementation/testing is P1-21, not established by this decision | Privacy/security/provider; accepted synthetic slice, production decisions open |
|P1-DEC-04| Review classification conflict/precedence and limited business disclosure design | Category precedence resolved by maintainer in ADR-020. Bounded internal synthetic-only disclosure approved in ADR-021: separate explicit Owner grant, existing same-tenant Accountant, minimal business portion, independent revocation; no source sharing or new role administration. Real-data/UI/enrollment remain separate | Product/financial/security |
|P1-DEC-05| Approve graph amendments and P1-23 optional exclusion, then phase pack revision and explicit execution | P0-16 assessment accepted; audit authorized; full-pack denominator/material proposals remain under review | Maintainer |
|P1-DEC-06| Assign unused ADR numbers and preserve accepted014/015; provider decision retains reserved013 | Source1.29 examples collide; no accepted decision can be overwritten | Maintainer/architecture |
|P1-DEC-07| Establish isolated load hardware/budget and approve capacity when measurements show needed | Original1M/100connections/50clients targets not proven on compact4GiB20GiB guest; no infrastructure changes now | Operator/maintainer |
|P1-DEC-08| Review Phase2 deterministic baseline Safe to Spend/recurring versus Phase4 prediction boundary | Phase2§2.0.3 conflict explicitly open; Phase1 exports contracts without approving analytics | Product/maintainer |

No additional credential is needed for documentation review. Future authorized sandbox tests should use the existing protected local credential where available and a verified Connector ID/config when its UI is required; never paste production/provider secrets or bank credentials into chat. Optional Transactions Refresh beta needs Quiltt Environment enablement via its owner/support; basic sandbox sync must advertise its actual available capabilities.

## Validation, migration and final reconciliation gate

This change creates documents only. Schema1 structural/link/cycle/traceability checks are recorded in the planning report. Financial/provider/migration/browser/load tests were not run as Phase1 implementation evidence. Existing accepted Phase0 reports remain their historical results. No migration/DB/service/config/provider policy is changed, so document rollback is a normal reviewed Git revert preserving historical evidence.

At accepted Phase0 closure pin full source+reports+runtime-independent contract digests, compare migration/API/provider/consent/worker deltas, resolve material decisions and update this matrix/spec/pack together. Rerun affected non-bypass PG, worker, money/null/authorization and sandbox contracts on isolated resources. Independent review must approve the actual final document revisions before explicit Phase1 implementation authorization. Scope/material drift requires targeted re-reconciliation.

## N+2 assessment

Phase2 has a substantial draft, not an approved pack. PLAN-02-001 remains open: verify currency grouping, source revisions/removal semantics, stable identities, coverage/freshness/quality and authorized repositories/events after Phase1 changes. The Phase2/4 deterministic-versus-predictive boundary and readiness/obligations requirements need product review; do not infer unknown obligations as zero or duplicate provider access. Phase3 draft remains provisional and is not edited by this bounded run.


## P1-05 implementation reconciliation

Accepted runtime is e6686e1/p104_0013 after the recorded P1-04 rollout. P1-05
reuses current shell/CSRF/tenant generation, source Owner/consent, Profile contexts,
fixed SQL privilege boundaries and typed API generation. Missing: a Connector
attempt/staging/UI and browser callback verification. Compatible candidate adds
these for Mock only, without financial import. Material Quiltt client-token,
new-purpose and encrypted cleanup policy is separated as proposed ADR-018 and
requires the existing P1-DEC-02/03 review before affected implementation. The
independent Mock work is not blocked by task ordering and does not close the
required real-provider path. P1-06 must map staged source identities explicitly;
P1-21 covers new descendants. Phase2/3 contracts and the unapproved mandatory
pack denominator remain unchanged; no new milestone percentage is asserted.


## P1-05 ADR-018 decision and bounded extension

Maintainer option1 accepts Mock + Quiltt Sandbox client-token/purpose/temporary
revocation escrow design at169071b. P1-DEC-02/03 are resolved only for this bounded
fresh exclusive synthetic Profile flow; broader retention, processing, commercial
rights and real-customer policy remain open. Candidate reuses P1-04/ProfileRegistry,
BFF/consent and versioned read client; appends p105_0015 and protected opt-in control,
pinned SDK, scoped source verification and cleanup. No unreviewed deployment or
financial import. See P1-05 report/runbook/SDK audit for tested-source evidence and
unverified new live E2E. Phase2/3/mandatory denominator are unchanged.


## Current acceptance and governance amendment

Maintainer accepted P1-05 at009fec3 with its published limits, including still
unverified new live vendor-hosted E2E before enablement. Phase1 accepted steps:6.
STEP_ACCEPTANCE_POLICY replaces independent review at every ordinary step with
verified implementer completion within the approved plan when no questions or
deviations remain; phase completion and its P1-26 carrier keep independent review/
acceptance. Tests, actual financial/consent/provider rights, approved exceptions,
new-phase authorization, denominator approval and deployment remain unchanged.
No P1-06 implementation or runtime publication in this documentation-only update.


## P1-06 verified implementation checkpoint

P1-06 is implementer_verified completed at a75df39 under the approved step policy;
see its source-bound report and acceptance log. Seven Phase 1 steps are closed.
Account metadata consumes verified bounded source inventories and preserves
Profile/configuration/connection/account refs. Independent designation history
adds no access grant or source ownership/workspace change. Native migration and
protected historical restore preserve old facts/IDs/currencies/history/ACL/RLS.

Phase 2 must consume canonical provenance and versioned designation independently
of original source usage. No analytics/tax semantics, new financial purpose,
provider query or commercial/data right is introduced. Existing vendor live-E2E
limits and P1-07/11/14/17/20/21 work remain assigned. Mandatory denominator is still
not approved; no planning milestone/next-phase baseline is newly authorized.
Runtime publication and independent phase acceptance remain separate.
## P1-07 design reconciliation

Existing P1-04/05/06 interfaces are reused for durable source lifecycle, scoped
repair and acquisition gates. Maintainer explicitly approved bounded populated
Sandbox Profile repair in ADR-019; the accepted fresh empty-Profile ADR-018 path
is preserved. Exact current whole-Profile inventory and source/consent generations
are mandatory. Replaced IDs remain unconfirmed; no provider migration is inferred.
Independent authorization/connectivity/history/enrichment and local disconnect
versus upstream revocation/deletion are implemented separately. Actual verification
and step closure belong in the P1-07 report; no vendor-hosted repair, production
rights, runtime activation or deployment is claimed by this design decision.
Downstream sync/coverage/enrichment/privacy consumers must retain these boundaries.
The mandatory denominator and whole-phase acceptance remain separate decisions.
## P1-07 verified implementation checkpoint

P1-07 is implementer_verified completed at7b9b2c4 under the approved step policy
and accepted bounded ADR-019. Eight Phase1 steps are closed; no denominator,
milestone, phase acceptance or runtime publication is inferred. Native380 units,
228 PG (+20 permitted broker skips), clean/recovery/restore and96 UI/12 browser
checks are recorded in the source-bound report. Earlier failed checks remain there.
Independent source control, connectivity, authorization, coverage and enrichment
replace any implicit readiness inference. Fixed acquisition gates serialize local
disconnect; revocation, original source IDs and financial facts remain authoritative.
P1-09/11/12/14/15/16/19/20/21 consumers retain the documented handoff and vendor E2E
limit. Phase2/3 draft specs still require reconciliation/approval; no new phase pack,
implementation baseline or automatic phase promotion is introduced.
## P1-09 verified normalization checkpoint

P1-09 is implementer_verified completed at582f818 under the approved step policy.
Nine Phase1 steps are closed; no approved denominator, numerical milestone, phase
acceptance or runtime publication is inferred. Existing USD/EUR exact money/sign,
SourceFacts, original identities, classifications and authorization are reused.
New pure values preserve date-only versus actual UTC timestamps and schema/rule
provenance; invalid inputs yield minimal quarantine decisions and coverage gaps,
never complete history or inferred economics. No migration or currency/rounding
policy change.443 units and236 actual PG checks (+20 permitted broker skips),
clean/recovery/restore and API parity pass; see the source-bound report.

P1-11/12/13 must implement authorized atomic facts plus metadata/issues/coverage/
checkpoint persistence; this step enables no facts-only live Quiltt importer.
P1-15/16 own enrichment/interpretation and P1-21 durable issue privacy. Phase2/3
draft consumers retain date/currency/source/readiness reconciliation; no new
phase pack/implementation authorization. P1-26 independent phase gate remains.


## P1-10 verified inbox checkpoint

P1-10 closes implementer_verified at `f4bc688af4b66d95c9950163f5f9c7072aac3be6` under the step policy.
Exact documented raw-byte verification and tenant/config/Environment/Profile/source
resolution precede minimized atomic receipt. Lease-fenced recoverable notification
handoff rechecks current Owner/consent/generations; a ready wakeup never updates
facts, source status, completeness, identity or a cursor. No vendor subscription,
public receiver or live import is activated. The additive0018 query optimization
keeps all original initial-Profile conditions and SQL/task limits;17 predecessors
are unchanged.483 units,274 real PG/broker cases with zero omissions and fresh/
protected restore/DB-loss checks pass; see [report](../implementation/phase-01/reports/P1-10_REPORT.md).

Ten steps closed, no approved numerical denominator/milestone or phase acceptance.
P1-11/12/13/18/21/22 keep authoritative retrieval, atomic persistence, ordering,
privacy/restore and operations handoff. Four existing synthetic/public-hash history
scanner alerts require targeted disposition; no new secret finding or rule change.
Phase2/3 draft contracts still consume canonical facts/readiness, not notifications;
no new specification/pack/phase authority. P1-26 independent phase gate remains.

## PLAN-P1-HISTORY-001 — proposed planning delta, 2026-12-07

Fresh baseline: committed P1-15 closureea26035, tested sourceb106f1b;15 closed
steps. Deployed financial runtime remains P1-14/schema0022 with checklist8e9ca1c.
The prior ten-step checkpoint above remains historical evidence. This delta
incorporates the [source plan](../implementation/phase-01/HISTORY_STORAGE_SYNC_IMPROVEMENT_PLAN.md),
not new implementation or material policy approval.

| Area | Verified reuse / remaining gap | Proposed owner / next action |
|---|---|---|
| History reads | Existing finance repository queries PostgreSQL without provider SDK; P1-20 must preserve zero-call reads and scoped/stale states | HIST-03; P1-19/20 API/UI owner, verify outage and negative-access scenarios |
| Sync | Current bank-only query first:25; per-page inventory/authority and existing atomic checkpoints retained; no proven changed-range feed/removal semantics | HIST-01/02; provider/sync owners, establish selected-version contract before bounded run/cursor/reconciliation changes |
| Enrichment | P1-15 immutable observations/effective results accepted atb106f1b; rights/causal freshness/upstream billing remain qualified | HIST-04; enrichment owner, version-bound reuse and once-only effect checks without claiming free upstream work |
| Storage/privacy | Existing scoped authorization/recovery is reusable; full storage/key evidence, per-class retention/export/erasure and restore suppression remain decisions/work | HIST-05/06; security/privacy owners via P1-21/25, no invented encryption, RPO/RTO, retention or client-data rights |
| Operations | Existing cooldown/coalescing/backoff remain; full ancillary-call/cost baseline is missing | HIST-07; P1-22 owner, measure identical synthetic scenarios and distinguish counts/estimates/invoices before budgets/cadence |

Task addenda and traceability map all seven sections to existing P1 IDs, preserving
closed reports/criteria and the26-task graph. New policy/provider/retention or
infrastructure decisions constrain affected uses; independent synthetic work is
not blocked by unrelated open sections. Phase2/3 reuse qualified local history,
versions/readiness and authorized events under PLAN-02-001/03-001. No mandatory
denominator, numerical milestone or next-phase approval is added.

## Final Phase1 review reconciliation - P1-26, 2026-12-08

Baseline b055940/schema0032 is accepted and actually published review/synthetic;
P1-23/P1-25 acceptance is1ac0cfa with further load testing deferred. All25 source
step manifests/reports/acceptance revisions agree and resolve to real commits.
The [43-item source DoD audit](../implementation/phase-01/PHASE_01_COMPLETION_AUDIT.md)
and [canonical consumer handoff](../implementation/phase-01/PHASE_01_HANDOFF.md)
reconcile reusable facts/identities, exact money, balances, interpretation,
readiness, events, authority, provider capabilities and privacy without changing
their accepted contracts. External hosted delivery/connector evidence, rights,
actual business coverage, repeated-erasure recovery, review privacy activation,
security/CI and performance limits remain explicit. P1-26 is review; no phase
self-acceptance or full end-to-end Sandbox/production readiness is claimed.

Latest next-phase planning is now52 tasks under accepted ADR-025/026 decisions,
not the earlier absent/38-task pack. All remain pending. Preserve public checklist
visibility while reconciling the future execution baseline to this financial
implementation. Independent Phase1 acceptance, pack/current-source review and
explicit next-phase execution remain separate; no Phase2 code runs here.
