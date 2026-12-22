# Phase 02 — Core Dashboard and Financial Analytics

Current public evidence — 2026-12-22: 51 of 52 listed steps completed,
P2-52 in review, source 17874afc. The maintainer accepted [P2-30](../review-environment/reports/ROADMAP_AUDIT_2026-12-22.md#scoped-acceptance-and-phase-review-boundary)
for observed read-only synthetic MX/Finicity acquisition, replay and managed
cleanup. Its unconfirmed capabilities transfer to the [Phase 3 handoff](../review-environment/reports/ROADMAP_AUDIT_2026-12-22.md#scoped-acceptance-and-phase-review-boundary),
with original outcomes preserved. The exit handoff also retains direct Plaid
and performance/capacity evidence for Phase 3 reconciliation.

The [daily audit](../review-environment/reports/ROADMAP_AUDIT_2026-12-22.md)
preserves the existing correct projection. This main manifest retains 50
closures, P2-30 in_progress and P2-52 pending; newer acceptance and [review](../review-environment/reports/ROADMAP_AUDIT_2026-12-22.md#scoped-acceptance-and-phase-review-boundary)
stay on the separate branch. Phase 2 remains unaccepted; Phase 3 is not started.
Mandatory denominator/percentage remain unset. Runtime stays healthy
3da163c8/schema p229_0070 with 48 closures at release. No app rollout occurs.

[P2-37](reports/P2-37_REPORT.md) and [P2-49](reports/P2-49_REPORT.md) were accepted. [P2-50](reports/P2-50_REPORT.md) was accepted for the isolated scope. [P2-32](reports/P2-32_REPORT.md), [P2-33](reports/P2-33_REPORT.md) and [P2-34](reports/P2-34_REPORT.md) were accepted. [Historical P2-51 metadata receipt](../review-environment/P2-51_PUBLICATION.md) records 45 completed steps at that earlier publication. [P2-51](reports/P2-51_REPORT.md) was accepted for the isolated scope. [P2-28](reports/P2-28_REPORT.md) was accepted. [P2-29](reports/P2-29_REPORT.md) was accepted for isolated ingestion. [P2-30](reports/P2-30_REPORT.md) still has in_progress status in main; its newer scoped acceptance is on the separate review branch. Both Sandbox routes have free extended history enabled. MX Enrichment is off during testing. Both hosted MX reads resumed at page 21 and completed 36 pages. Replay matched all 900 transactions and their revisions without duplicates. Finicity imported 107 transactions and added none on replay. Observed dates span 90 calendar days for MX and 180 for Finicity, inclusive. Extended coverage and fallback remain unverified. [P2-23](reports/P2-23_REPORT.md) was accepted with performance measurements deferred. [P2-24](reports/P2-24_REPORT.md) closed for synthetic integration. All 36 Owner selections passed keyboard, native zoom and Orca checks on Review and Understand. Unverified hosted capabilities retain their recorded outcomes and move to Phase 3 under the newer accepted handoff. The mandatory denominator is unconfirmed, so the public phase percentage stays unset.

For planning, the conservative 52-item count crosses the 39-item preparation threshold. Propose PLAN-03-001 reconciliation and a draft pack covering the approved early access stage, business context, allocation, evidence and tax readiness. Preserve separate manual enrollment until OPS-UI-01. PLAN-04-001 still needs an initial specification under ADR-024. Broader authoring remains deferred under the sequencing decision. No new phase work is authorized.

The [prior progress audit](../review-environment/reports/ROADMAP_AUDIT_2026-12-17.md) records 40 verified items at 80b67760 alongside the earlier [38-step runtime](../review-environment/P2-48_PUBLICATION.md). Deployment status is recorded separately.

[P2-35](reports/P2-35_REPORT.md) covers technical health and protected synthetic statistics. [P2-36](reports/P2-36_REPORT.md) covers incident handling, private reminders and verified resolution.

[P2-48](reports/P2-48_REPORT.md) was verified on the isolated development stack. See the [registry runbook](../../operations/PLATFORM_REGISTRY.md) for recovery and first administrator rules.

[P2-44](reports/P2-44_REPORT.md) is maintainer-accepted on the isolated broker.
[Google, Apple and Facebook integration preparation](SOCIAL_INTEGRATION_PREPARATION.md) covers P2-45–47. [Google](reports/P2-45_REPORT.md) and [Facebook](reports/P2-47_REPORT.md) passed isolated L0/L1 verification. The maintainer accepted both isolated results. Hosted login remains disabled. [P2-46](reports/P2-46_REPORT.md) was accepted after internal Apple verification under ADR-035. [Apple adapter review](../../architecture/APPLE_ADAPTER_COMPATIBILITY.md) recommends keeping Apple disabled.
P2-43 is maintainer-accepted under the approved [phone verifier and recovery contract](../../decisions/ADR-032-sandbox-phone-verification.md).
[Verification](reports/P2-43_REPORT.md) covers signup, challenge limits, key rotation, contact replacement and session revocation on the isolated issuer.
The maintainer accepted **P2-42** on the isolated synthetic issuer. [Recovery, revocation and expiry evidence](reports/P2-42_REPORT.md)
covers aa52421 and df5837d. Main's manifest has 50 completed, 1 pending and 1 in progress out of 52 listed steps.
The maintainer accepted [P2-25](reports/P2-25_REPORT.md) for Plaid through Quiltt. [PLD-DIRECT-01](PLD-DIRECT-01.md) tracks deferred direct integration outside the 52 steps.
Load testing remains deferred. [Review publication](../review-environment/P2-51_PUBLICATION.md) covers main through P2-51. Operator features remain isolated. Phase 2 stays open.

Prior verified step P2-41: **completed, implementer_verified**, approved
internal L0/L1 customer enrollment/agreement scope. Current v2 SQL/API, actual
Refuse/Accept/withdrawal UI,46entry cases, all12native admission fields and
protected0058 dump/restore/revocation replay pass at the recorded `f6be3e3` /
`70d2988` sources; current P2-41 runtime equivalence was checked. See the
[required12-ID evidence and closure map](reports/P2-41_REPORT.md). Phase2 now has
29completed/21pending/2in_progress of52 listed; P2-25 actual banking and P2-42
full recovery remain in progress. CI67 retains its original security/aggregate
failure; the classified historical invented-JWT finding subsequently passes the
exact-fingerprint history recheck, not a fresh image audit. Mandatory percentage,
load deferral, independent phase acceptance and deployment gates are unchanged.

The older implementation checkpoints below retain their historical source scope.

The [December 16 audit](../review-environment/reports/ROADMAP_AUDIT_2026-12-16.md) preceded the [verified review deployment](../review-environment/reports/ROADMAP_PUBLICATION_EB45D5B.md) of `eb45d5bc`. Access was restored and the published checkpoint reached P2-44.

Historical published working-branch checkpoint — 2026-12-15: actual healthy runtime
`review-p225-progress-d1e522d`, source `d1e522dc3110efcb4ecf69f88bdae3f70d8c195c`,
recorded schema `p225_0059`, Phase2/P2-41 at29of52 listed closures.
See [publication evidence](../review-environment/P2-25_P2-42_PROGRESS_D1E522D.md)
and the [read-only audit](../review-environment/reports/ROADMAP_AUDIT_2026-12-15.md).

Historical published review — 2026-12-14: `review-p225-progress-6fe9385`, source
`6fe93859637fe62d3754878f75714205868a6651`, schema `p225_0055`; see the
[actual receipt](../review-environment/P2-25_PROGRESS_PUBLICATION.md).
The published main checkpoint includes accepted P2-39 and default-off P2-25 progress,
not P2-25 acceptance or successful hosted provider integration. Percentage/phase
acceptance and load remain separate.
Its listed27closed/23pending/2in_progress counts describe that published source.
Historical checkpoints below retain their original source/results and publication
state. Native release validation is mixed-source; CI/image-audit follow-ups stay open.

Published review/synthetic — 2026-12-12: `review-p238-e485daa`, main source `e485daa`, schema `p238_0053`. Six services, actual private/public browser, preserved data/security and Phase2/P2-38 26 of52 pass. [Publication evidence](../review-environment/P2-38_PUBLICATION.md). Shared capture remains disabled; separate owned fixtures are not public activation. Load remains deferred.

Historical implementation checkpoint — P2-25, 2026-12-13: ADR-030 accepted for Sandbox.
Default-off transport, volatile complete-update staging, private credential
kernel and shared exact bank normalization are implemented and tested locally.
Current native R3 passes2274 backend units, but actual new-client transaction parsing
remains failed/unverified. One diagnostic attempt has unknown Item outcome/cleanup;
new creation is held until exact Dashboard verification. Browser initialization
is unavailable. [Current report/receipts](reports/P2-25_REPORT.md) preserve failures
and separate deterministic checks from provider proof. SQL/import/UI and
Quiltt-Plaid/same-key evidence remain incomplete.27closed/23pending/2in_progress;
mandatory percentage remains null. Load remains deferred; no publication.

Historical capability checkpoint — P2-25, 2026-12-12: supplied Sandbox credentials work;
current direct disposable Item returns14 accounts/48 additions and is removed with
ITEM_NOT_FOUND on repeat read.27 focused tests pass.
[Report and capability receipt](reports/P2-25_REPORT.md) distinguish this from
unimplemented persistent/import/UI and unverified Quiltt-Plaid/same-key routes.
ADR-030 is proposed for long-lived Item custody; hosted browser access is currently
unavailable.27closed/23pending/2in_progress of52 listed, no new acceptance.
Load remains deferred; no deployment/activation.

Current accepted checkpoint — 2026-12-12: P2-39 and narrow
[ADR-029](../../decisions/ADR-029-sandbox-email-verification-semantics.md) are
maintainer-accepted. Frozen `36c8077` passes2079 Python/zero skips,20 Node
contracts, actual protected capture/issuer, all20 transport/fault/config guards
and unchanged full OIDC/financial/privacy browser baseline. Secret checks and
owned cleanup pass. [Report/evidence](reports/P2-39_REPORT.md) preserves failures
and scope.27closed/24pending/1preliminary in_progress of52 listed; mandatory
percentage remains null. Load, L2 delivery, P2-42 full password signup and
independent Phase2 acceptance remain separate. No P2-39 push/deployment.

Latest closed checkpoint before P2-39 — 2026-12-12: P2-38 completed implementer_verified on `ae840d6`. Identity/enrollment contracts and separate manual management authority pass current 1818 Python / 531 frontend / 485 PG-broker, actual issuer/browser and protected full restore. 26 of 52 listed steps closed, 25 pending, 1 partial; mandatory percentage remains null. [Evidence](reports/P2-38_REPORT.md). Current shared runtime is the accepted P2-38 publication; load and external delivery/provider readiness remain separate.

Previous verified checkpoint — 2026-12-12: P2-31 completed implementer_verified
on `9e2e8f5`. Selected-tenant participant management has confirmed role/status
changes, current administrator/session/version checks and atomic last-admin
protection. Actual 1,770 Python/531 frontend/476 PG-RabbitMQ scenarios, real
OIDC/browser, clean/upgrade/recovery/protected restore and static/API checks pass.
25 of 52 listed Phase 2 steps closed, 25 pending and 2 partial; mandatory progress
remains null. See [P2-31 evidence](reports/P2-31_REPORT.md).
Load remains deferred. No push, merge, Actions, deployment or phase acceptance.
Earlier checkpoints below preserve their historical source/result scopes.

Previous verified checkpoint — 2026-12-11: P2-22 is completed
implementer_verified on `b563599`. Customer Data and access reuses actual
staff authority/document/audit and confirmed withdrawal; mixed derivative export,
scoped erasure and grown-inventory withdrawal are verified. Current 1,741 Python,
509 frontend/467 restricted PostgreSQL-RabbitMQ cases, types/style/contracts,
migrations/protected restore and actual OIDC/frontend browser checks pass.
24 of 52 listed steps completed, 25 pending/3 partial; mandatory percentage stays null.
See [P2-22](reports/P2-22_REPORT.md) for source-bound evidence and future producer obligations.
Load/1M remains deferred. No push, merge, Actions, deployment or phase acceptance.

Previous verified checkpoint — 2026-12-11: P2-21 is completed
implementer_verified on `43f2199` under accepted ADR-028, with coordinated
contract, authority and test agents. Actual current-source verification passes:
1741Python units,464real PostgreSQL/RabbitMQ cases, static/repository checks,
clean/upgrade/recovery/protected restore and actual OIDC/browser scenarios.
Event invalidation and bounded separately authorized Sandbox service jobs reuse
the canonical calculators, preserve source/manual facts and recheck current
rights before publication.23of52 listed steps are completed;26pending and3partial
remain. Mandatory denominator/percentage remains null. See the
[P2-21 report](reports/P2-21_REPORT.md) for exact source-bound receipts and visible follow-ups.
Load/1M remains deferred; future P2-49 publishers and phase acceptance remain
separate. No push, merge, Actions, shared activation or deployment was performed.

Previous verified checkpoint — 2026-12-11: P2-19 Review is completed implementer_verified
at `4aaf45a`; P2-18/P2-20 maintainer acceptance is recorded.22 of52 listed Phase2
steps closed,27pending and3partial; mandatory denominator/percentage remains null.
Current source:1647 Python units,494 frontend,390 actual PostgreSQL/RabbitMQ task
cases and57 Chromium scenarios pass, plus exact contribution diagnostics, actual
OIDC/Unified, clean/legacy upgrade/protected restore, contracts/build/secret checks.
Shared CLASSIC/MODERN Review preserves protected decisions, source facts and
current authority; candidates and confirmed commitments remain distinct.
See [P2-19 evidence](reports/P2-19_REPORT.md). P2-21 is the next ordinary continuation candidate;
revalidate its actual event/privacy contracts before execution. Source completion
is separate from push/main merge/hosted activation/deployment and phase acceptance.
Load/1M and broad Phase3 authoring retain their approved deferrals.
Older checkpoints below preserve their original source/result scopes.

Previous verified checkpoint — 2026-12-10: P2-18 Understand and P2-20 Future are completed
implementer_verified on `4f8919f` after the authorized parallel batch.
21 of52 listed Phase2 steps closed;28pending and3partial; mandatory percentage
remains null. P2-17/P2-27 maintainer acceptance is recorded. Current-source tests:
1615 Python units, 389 frontend, 265 actual PostgreSQL and 50 Chromium scenarios,
plus actual OIDC and source/secret/contract checks. See [P2-18](reports/P2-18_REPORT.md)
and [P2-20](reports/P2-20_REPORT.md). No push, main merge, hosted activation,
deployment, load test or phase acceptance. P2-19 is the next ordinary UI candidate.
Earlier checkpoints below retain their historical source/result scopes.

Previous verified checkpoint — 2026-12-10: P2-17 Business/Unified and P2-27 first Modern
Present/Past completed implementer_verified within the approved parallel batch.
19 of 52 listed steps closed; 30 pending and 3 partial in_progress; mandatory percentage
remains null. Main/hosted accepted recovery is unchanged until separate publication.
No load test or Phase 2 acceptance is implied. Older checkpoints below retain their
source-bound historical evidence.

Earlier checkpoint: Phase 2; P2-16 completed `implementer_verified` at
`1516fb54fb31893b7da23a4500af6ae1df1ea6b3` under STEP_ACCEPTANCE_POLICY.
17 of 52 listed steps closed,32pending and3partial in_progress. Mandatory progress
remains unapproved/null. CLASSIC Personal/Household Today consumes actual P2-15
analytics and saved-plan liquidity; P2-26 preferences and all sealed predecessors
are preserved. Actual1581units/182web/368PG-broker,20browser, real Keycloak and
clean/legacy upgrade/protected restore pass. See the [P2-16 report](reports/P2-16_REPORT.md).
Operational policy/calendar configuration, MODERN, deployment and independent
Phase2 acceptance remain separate. The following checkpoint counts are historical.


Historical integration checkpoint: P2-15 from main8e4c7a7 is integrated with the verified
P2-26 foundation. P2-16 is in_progress under explicit maintainer assignment;
16of52 listed steps are completed,32pending and4in_progress. There is still no
approved mandatory percentage. Current integration verification and preservation
of both sealed schema branches are recorded in [P2-16](reports/P2-16_REPORT.md).
The checkpoint counts and next-task wording below are historical source receipts.

Parallel dashboard foundation: P2-26 is completed implementer_verified atdde832c;
see [report](reports/P2-26_REPORT.md) and [shared contract](../../architecture/PRESENTATION_CONTRACT.md).
1390units/299realPG-broker/147web and actual migration/restore/Keycloak/13browser
scenarios pass.13of52listed steps close on this branch, no mandatory percentage
or phase acceptance. This adds principal presentation metadata and shared switching contracts, with
MODERN unavailable until its real P2-27 consumer. P2-12/14 producer ownership,
existing completion evidence and deployment remain unchanged by this work.

Date: 2026-12-08. **Current-source reconciled task pack; execution is task-scoped.**

Historical P2-15 checkpoint: implementer_verified at `0c3dbc0525680d873a1645d0922c45b90f703cd2`.
15 of 52 listed steps closed, 34 pending, 3 partial steps in_progress.
Owner/recipient/lifecycle API, exact typed client and separate Sandbox staff reads
are verified: 1,566 units, 361 restricted PG/RabbitMQ cases, clean/0006upgrade/
protected restore, types/style/OpenAPI/scanner controls. See [P2-15](reports/P2-15_REPORT.md).
At this historical checkpoint, the approved minimum P2-31/P2-38/P2-41 slices
were partial and P2-16 was eligible next. Current full P2-31/P2-38 closure is
recorded above; P2-41 remains partial. This historical checkpoint asserts no
rollout; load/1M deferrals and independent phase acceptance remain separate.
The following P2-12/P2-14 checkpoint retains its actual verified source and results.
P2-12 baseline liquidity and all ten P2-14 insight families are implementer_verified
at `28d4aa2bee910cdac6ed80ffc4d79d10da3e054d`. Actual 1,410 unit cases, 315 PostgreSQL/broker cases and 24 focused cases, clean/real0006upgrade/
protected privacyrestore, types/style/OpenAPI/scanner controls pass. Exact evidence,
failed attempts and receipt custody are in [P2-12](reports/P2-12_REPORT.md)
and [P2-14](reports/P2-14_REPORT.md).

[Baseline liquidity](../../architecture/BASELINE_LIQUIDITY.md) uses eligible available
cash and explicit confirmed planning, with its own per-metric freshness policy.
Primary excludes every future inflow; conditional stays separate. Missing critical
proof withholds; only qualified Mock/synthetic semantics are currently supported.
[Insights](../../architecture/DETERMINISTIC_INSIGHTS.md) consume that actual producer
with typed current evidence and protected suppression/feedback. These are internal
services with the current P2-15 API; P2-19 owns review UI.

Independent phase acceptance and an approved mandatory percentage remain separate;
load / 1M and broader Phase 3 authoring retain their recorded deferrals. Application
publication is tracked separately in [deployment receipts](../review-environment/P2-11_PUBLICATION.md).
This source completion does not assert a new runtime rollout. Earlier checkpoints
below preserve their actual evidence.

Earlier checkpoint: Phase1/P1-26 accepted at26c49d2; main integrationccbeb12.
P2-01/02/03 are maintainer-confirmed. The next explicitly authorized parallel
P2-04/P2-13 batch is implementer_verified atbdec9b2341760f84042e44539f5b4e3af4e0eb72:
5 of52 listed steps closed,47pending, no mandatory percentage. Actual187 scoped
PG/broker cases,978units and migration/recovery passed; reports preserve exact
source and limits. Runtime remainsb055940/0032 review/synthetic.
The existing independent Phase2 completion gate and current-source continuation
rules remain. This bounded pair does not authorize another task chain, load,
provider activation, push/main merge or app deployment. Broader Phase3 planning
remains deferred; Phase4 is a proposal, not implementation permission.

[Manifest](implementation.yaml) · [Phase specification](../../phases/PHASE_02_FINANCIAL_ANALYTICS.md)
· [Provisional reconciliation](../../phases/PHASE_02_RECONCILIATION.md)
· [Planning/validation report](reports/PHASE_02_PLANNING_REPORT.md)
· [Registration/management integration and latest publication](reports/REGISTRATION_MANAGEMENT_INTEGRATION.md)
· [Review decisions and repeated validation](reports/REVIEW_DECISIONS_AND_REVALIDATION.md)
· [Checklist publication receipt](reports/ROADMAP_PUBLICATION_RECEIPT.md)
· [Historical Plaid/numbering publication](reports/PLAID_NUMBERING_AMENDMENT.md)
· [Accepted overview mockups](../../design/mockups/README.md)

## Registration and tenant management amendment

[ADR-026](../../decisions/ADR-026-phase-02-registration-and-tenant-management.md)
records the explicit decision: Phase01 is not expanded. New P2-38–51 provide
registration/management L0/L1; former closure P2-38 becomes P2-52. The English
[registration](TENANT_REGISTRATION_PLAN.md), [capture](REGISTRATION_MOCK_DELIVERY_PLAN.md),
[platform management](TENANT_MANAGEMENT_PLAN.md) and
[integration report](reports/REGISTRATION_MANAGEMENT_INTEGRATION.md) reconcile the
older local proposals without changing their original worktree or accepted history.

P2-38–51 are14 reviewable steps: authority/verifier contracts, protected capture,
published brand entry, explicit customer enrollment, email/phone recovery,
common social linking and three distinct internal provider paths, platform tenant
lifecycle/bootstrap, atomic brand/capability publication, safe presets and integrated
readiness. Required scope is real internal L1, not external delivery/hosted provider
readiness. Actual per-method L2 and production L3 obligations are named in the
test matrix/future register; no missing proof is reported passed.

## Maintainer review decisions and concrete acceptance

The [ADR-025 decision record](../../decisions/ADR-025-phase-02-review-decisions.md)
records all ten answers. The [test assignment matrix](TEST_ACCEPTANCE_MATRIX.md)
maps concrete F2/provider/role/presentation and decision cases to all52 steps.
Case assignments are obligations, not executed results; P2-01 DOC-01/02/03
verification is recorded separately.
The [future delivery register](../FUTURE_ACCESS_AND_OPERATIONS_DELIVERY.md) places
MAIL-01, HH-01 and OPS-UI-01 in the early Phase03 access/operations stage after
P3-02; AI assistance is Phase05, production mail-domain transition Phase07,
advanced household restrictions and organization overrides Phase08.

Scope decisions are recorded and P2-01 refreshes the execution baseline against
accepted Phase1. Its report records actual reconciliation/checks; all later steps
remain pending. Only the explicitly assigned step runs; this does not self-accept
Phase2 or authorize a bulk execution.

## Current baseline and explicit decisions

Original planning baseline1120246 recorded23/26 visible source completions.
During this integration, main advanced to b055940 after maintainer acceptance of
P1-23/P1-25 at1ac0cfa with further load testing deferred. Current source has
P1-01–25 completed,25/26 visible at that historical snapshot. The current
maintainer decision additionally accepts P1-26/Phase1 at26c49d2; all26 are closed.
The deferral is not a passing load test or a hardware-only root-cause conclusion.

Rebased the52-step pack onto that main without changing Phase01 scope, manifest,
acceptance or the new manual-import implementation. Actual runtime markers now report healthy review-20261208-p12325-b055940,
observed during the separate concurrent publication and preserved by our
[metadata receipt](reports/REGISTRATION_MANAGEMENT_INTEGRATION.md). Accepted
source, metadata and runtime deployment remain separate; this planning update
changes no privacy/provider/worker activation.

- [ADR-024](../../decisions/ADR-024-phase-02-04-planning-boundary.md): baseline
  conservative Safe to Spend in Phase 02; predictive forecasts/scenarios in Phase04.
- UI-DEFAULT-2026-12-08: new users default to MODERN after readiness; existing
  users keep CLASSIC unless they explicitly switch. Exact cutover/persistence is P2-26.
- MODERN runs alongside CLASSIC on one domain/API/component foundation; first
  Present/Past follows the first verified Classic slice, not all Classic screens.
- MX/Finicity through Quiltt move to Phase 02 P2-28–30; earlier P1 acceptance is
  preserved, with no silent expansion of the current P1-23/25 assignment.
- Comprehensive Phase03 authoring stays later during Phase02 development. The
  newer review answers authorize the bounded early-stage MAIL-01/HH-01/OPS-UI-01
  placement now; no Phase03 pack is created. Normal phase-transition gates remain.

## Checklist and task mapping

The schema-1 manifest contains **52 task IDs**, P2-01–52. Current execution
is P2-01; all later steps remain pending. Historical all-pending snapshots below
are preserved as planning history.
P2-01–37 retain their identifiers, including P2-25 Plaid. P2-38–51 are new.
The closure originally moved from P2-25 to P2-38 and now moves to P2-52 under
ADR-026; historical reports keep the original37/38-step source-bound evidence.
P2-52 is the single independent phase closure carrier, listed last.
Historical planning/publication reports preserve their original 37-task evidence.
No task is completed by preparing its specification.
Public task visibility is approved by this request; mandatory denominator and
percentage remain unapproved/null. Current development is explicitly assigned
Phase2/P2-01 after accepted Phase1; publication and task closure remain source-bound.

| Tasks | Deliverable |
|---|---|
| P2-01–03 | Current-source reconciliation, authorized scope/evidence and exact metric catalogue |
| P2-04–06 | Economic relationships, transfer/card settlement, refund/financing policies |
| P2-07–14 | Spending/income/cash-flow comparisons, recurrence, commitments, baseline liquidity, quality and rule-based insights |
| P2-15–20 | Shared analytics API and Personal/Household/Business/Unified, Understand/Review/Future UI |
| P2-21–24 | Events/rebuild, derived-data privacy, performance/regression and full synthetic integration |
| P2-25 | [Plaid Sandbox integration](P2-25_PLAID_SANDBOX_INTEGRATION.md) via Quiltt accepted. [Direct route](PLD-DIRECT-01.md) deferred. |
| P2-26–27 | Shared presentation/preference contracts and MODERN Present/Past desktop/mobile |
| P2-28–30 | Quiltt MX/Finicity capability contracts, protected connect/ingestion and per-upstream hosted Sandbox proof |
| P2-31–34 | Tenant participants/roles, invitations, safe settings/activity and admin dashboard |
| P2-35–37 | Operations grants/technical projections, sanitized incidents and system console |
| P2-38–41 | Registration/management contracts, protected mock delivery, public brand and explicit enrollment |
| P2-42–47 | Email/phone captured verification/recovery, common social linking and distinct Google/Apple/Facebook internal slices |
| P2-48–50 | Platform tenant lifecycle/bootstrap, brand/capability publication and safe dashboard presets |
| P2-51 | Real internal registration/management integration and staged readiness ledger |
| P2-52 | Independent phase completion review and handoff after the complete reconciled scope |

Each manifest entry links its own requirements, prerequisites, negative/race tests,
acceptance route and report destination. Reports may be absent until execution.
Dependencies recommend sequencing; verify real interfaces and scopes under the
maintainer advisory policy. They do not grant a task or remove financial/access gates.

## Track references and retained source IDs

- [End-user EUSR mapping](../END_USER_ACCESS_PLAN.md) -> existing P2-01/02/03/07/08/
  13/15–24/38. Exact business recipient projection and separate ADR-023 privacy export
  remain independent from full-source access.
- [MODERN plan](../../design/modern/IMPLEMENTATION_PLAN.md) -> P2-26/27 and shared
  P2-15–20; all44 supplied story IDs map to reuse, Phase02 or explicit later scope.
- [Plaid plan](P2-25_PLAID_SANDBOX_INTEGRATION.md) -> P2-25; direct and mediated evidence stay separate, with the QMF-01–18 parity matrix.
- [Quiltt plan](QUILTT_MX_FINICITY_SANDBOX_PLAN.md) -> six original stages A–F and
  QMF-01–18 in P2-28–30; actual upstream proof remains distinct from fixtures/config.
- [Tenant TADM plan](../TENANT_ADMINISTRATION_PLAN.md): TADM-01/02 -> P2-31,
  TADM-03 -> P2-32, TADM-04 -> P2-33, TADM-05/06 -> P2-34 plus P2-23/24.
- [System SADM plan](../SYSTEM_ADMINISTRATION_PLAN.md): SADM-01/02 -> P2-35,
  SADM-03 -> P2-36, SADM-05/06 -> P2-37 plus P2-23/24. SADM-04 recovery gateway
  remains conditional/deferred until a separate approved action catalogue exists;
  no empty recovery task or approval is invented to fill the checklist.

## Pre-execution decisions and gates

P2-01 has refreshed reconciliation against accepted P1-26, validated DOC-01/02/03
and corrected actual documentation/projection drift. The recorded maintainer
assignment authorized this entry step; no repeat predecessor acceptance is needed.
The maintainer must review the intended spec/pack source and explicitly authorize
Phase02 execution; a visible checklist or ordinary Continue invocation does not
approve the next phase. P2-52 requires independent phase review/acceptance.

The ten product decisions in ADR-025 are resolved, including existing-authority
Household, granted-only recipient totals, deterministic source-link confirmation,
primary no-future-income/strict available cash, global preference, capture-only
invitations, deactivation-only membership, manual operations enrollment and the
specific PLD-03 outcome. Do not request these decisions again.

Before affected coding pin routine technical contracts: metric/date/status
versions and exact freshness ages, trusted coverage acquisition, deduplication
proofs, preference cutover and privacy, per-upstream rights/caps, grant/incident
projections, invitation expiry/identity binding and minimal audit/retention. Use
existing policy for compatible implementation details; actual material departures
still require a decision. Preserve accepted ADR-020/021/022/023/024/025.

Use synthetic/authorized Sandbox only. Preserve exact Money, immutable facts,
source/target/grant/consent checks, non-bypass RLS and known privacy/restore limits.
No source access follows from attribution, a context, tenant/operations role or
presentation choice. No unreviewed new external/paid service, public ingress,
production data, tax determination, LLM processing or money movement.

## Validation and handoff

Run the actual task checks and relevant real PostgreSQL/broker/OIDC/browser and
financial/security regressions at the intended revision. Fixtures never replace
mandatory owned hosted-provider proof. Record unsupported/missing evidence and
actual migration/recovery/performance conditions rather than green placeholders.
Update API/client/contracts, privacy/retention, runbooks, report and manifest with
each verified step. Stop after one assigned task; do not chain tasks or self-accept
a phase. Detailed planning checks and hosted checklist publication are in the
planning report; neither is a product implementation test.

## Early delivery and completion boundaries

P2-02/03 pin scope/definitions; P2-13 now follows them to establish trusted history
coverage/readiness before comparative analytics consumes it. Its final integrated
consumer checks repeat in P2-23/24. Source-specific capability proof is reused
only where actually available, not assumed from an enum or a generated fixture.

Prepare one useful Personal spending/cash API and CLASSIC screen before expanding
the full catalogue; begin MODERN after that first verified slice. Advisory
dependencies permit independent interface work, not fabricated completion of
P2-15/16/27. Each task closes only with its entire assigned evidence. Contracts,
privacy and invalidation accompany their first consumer; P2-21/22 are the final
integration checks, not permission to delay those controls. Normal one-task
execution/phase authorization remain unchanged.

## P2-02/03 integrated handoff

[Scope/evidence](../../architecture/ANALYTICS_SCOPE_AND_EVIDENCE.md) and
[metric catalogue](../../architecture/FINANCIAL_METRIC_CATALOG.md) are delivered
internal foundations. Actual35-case restricted PostgreSQL/concurrency/rollback,
clean/upgrade/privacy-restore and889unit checks are source-bound in the two reports.
No HTTP/UI calculator or active cache is implied. P2-04 consumes economic evidence;
P2-13 can independently extend trusted coverage before comparative analytics.
The bounded authorized batch ends here; no further step is dispatched implicitly.


## P2-04/P2-13 integrated handoff

[Economic relationships](../../architecture/ECONOMIC_RELATIONSHIPS.md) and
[metric readiness](../../architecture/ANALYTICS_READINESS.md) now accompany the
current scope/catalogue. Source-bound actual evidence and limitations are in
[coordination](reports/P2-04_13_PARALLEL_COORDINATION.md), [P2-04](reports/P2-04_REPORT.md)
and [P2-13](reports/P2-13_REPORT.md). Matching/interpretation and later calculators
consume these contracts; they never treat a saved readiness result as authority.


## P2-05 integrated handoff

[Transfer matching](../../architecture/TRANSFER_MATCHING.md) adds indexed current
Owner candidates and exact per-leg settlement effects to the established lifecycle.
[P2-05 source-bound evidence](reports/P2-05_REPORT.md) includes optional-worker clean
bootstrap, actual ACL/DDL roundtrip and financial/privacy regressions. No broader
calculator, new access, app deployment or next-task execution is implied.

## User-story reconciliation — 2026-12-09

The [current story/criterion map](USER_STORY_TASK_MAP.md) binds accepted USR-01–20 (60 criteria)
and OPD-17–25 (36 criteria) to existing pending Phase2 steps. TAD/TAN detailed
stories keep their recorded draft status; administrator all-eligible-account AND
transaction access, specialist role direction and the role sidebar are approved
product decisions under [ADR-027](../../decisions/ADR-027-tenant-staff-analysis-access.md). This supersedes the absolute future
metadata-only tenant-admin exclusion, with customer agreement/source/purpose,
RLS and cross-tenant boundaries preserved. Existing Owner runtime is not declared
staff-ready by this documentation.

P2-15/16–20 own financial API/UI consumers, P2-26/27 presentation; P2-31/38/41
role/analysis agreement, P2-34/50 admin/specialist sidebar/workspaces;
P2-35/36/48 protected statistics, issue workflow and platform-operator overview.
P2-21/22 privacy duties apply from each first read; P2-24/51 collect integrated
proof. P2-37 remains the separate technical operations console. Registration L2/L3
handoffs and ADR-025 global presentation preference remain unchanged.

Closed tasks and P2-11/P2-14 specs/reports are untouched. Their actual outputs are
reused, not retroactively assigned new acceptance. This reconciliation changes no
manifest status, dependency, task count, runtime publication or phase acceptance.
Read current reports for progress; the source snapshot/provenance and checks are
in the [reconciliation report](reports/USER_STORY_RECONCILIATION_REPORT.md).
