# Financial Copilot — Development Roadmap

Current public evidence — 2026-12-22: 51 of 52 listed steps completed,
P2-52 in review, source 17874afc. The maintainer accepted [P2-30](docs/implementation/review-environment/reports/ROADMAP_AUDIT_2026-12-22.md#scoped-acceptance-and-phase-review-boundary)
for observed read-only synthetic MX/Finicity selection, acquisition, replay and
managed cleanup. All remaining provider evidence retains its individual outcome
and transfers to the [Phase 3 handoff](docs/implementation/review-environment/reports/ROADMAP_AUDIT_2026-12-22.md#scoped-acceptance-and-phase-review-boundary).
This is a scoped closure, not complete history, fallback or production readiness.

The [daily audit](docs/implementation/review-environment/reports/ROADMAP_AUDIT_2026-12-22.md)
preserves the already-correct projection. Main retains 50 closures, P2-30
in_progress and P2-52 pending; the [phase review](docs/implementation/review-environment/reports/ROADMAP_AUDIT_2026-12-22.md#scoped-acceptance-and-phase-review-boundary)
and newer acceptance remain on a separate branch. Phase 2 is not accepted;
mandatory denominators/percentages remain unset. Runtime stays healthy
3da163c8/schema p229_0070 with 48 closures at release. No app rollout occurs.

[P2-37](docs/implementation/phase-02/reports/P2-37_REPORT.md) and [P2-49](docs/implementation/phase-02/reports/P2-49_REPORT.md) were accepted. [P2-50](docs/implementation/phase-02/reports/P2-50_REPORT.md) was accepted for the isolated scope. [P2-32](docs/implementation/phase-02/reports/P2-32_REPORT.md), [P2-33](docs/implementation/phase-02/reports/P2-33_REPORT.md) and [P2-34](docs/implementation/phase-02/reports/P2-34_REPORT.md) were accepted. [Historical P2-51 metadata receipt](docs/implementation/phase-02/../review-environment/P2-51_PUBLICATION.md) records 45 completed steps at that earlier publication. [P2-51](docs/implementation/phase-02/reports/P2-51_REPORT.md) was accepted for the isolated scope. [P2-28](docs/implementation/phase-02/reports/P2-28_REPORT.md) was accepted. [P2-29](docs/implementation/phase-02/reports/P2-29_REPORT.md) was accepted for isolated ingestion. [P2-30](docs/implementation/phase-02/reports/P2-30_REPORT.md) still has in_progress status in main; its newer scoped acceptance is on the separate review branch. Both Sandbox routes have free extended history enabled. MX Enrichment is off during testing. Both hosted MX reads resumed at page 21 and completed 36 pages. Replay matched all 900 transactions and their revisions without duplicates. Finicity imported 107 transactions and added none on replay. Observed dates span 90 calendar days for MX and 180 for Finicity, inclusive. Extended coverage and fallback remain unverified. [P2-23](docs/implementation/phase-02/reports/P2-23_REPORT.md) was accepted with performance measurements deferred. [P2-24](docs/implementation/phase-02/reports/P2-24_REPORT.md) closed for synthetic integration. All 36 Owner selections passed keyboard, native zoom and Orca checks on Review and Understand. Unverified hosted capabilities retain their recorded outcomes and move to Phase 3 under the newer accepted handoff. The mandatory denominator is unconfirmed, so the public phase percentage stays unset.

For planning, the conservative 52-item count crosses the 39-item preparation threshold. Propose PLAN-03-001 reconciliation and a draft pack covering the approved early access stage, business context, allocation, evidence and tax readiness. Preserve separate manual enrollment until OPS-UI-01. PLAN-04-001 still needs an initial specification under ADR-024. Broader authoring remains deferred under the sequencing decision. No new phase work is authorized.

The accepted review branch's [exit-scope decision](docs/implementation/review-environment/reports/ROADMAP_AUDIT_2026-12-22.md#scoped-acceptance-and-phase-review-boundary)
requires Phase 3 reconciliation to retain PLD-DIRECT-01, PERF-01 including
outstanding Phase 1 capacity evidence, and the remaining Quiltt checks. Transfers
preserve original failed/not_run results. This handoff does not authorize Phase 3
execution, provider access or a load run.

The [prior progress audit](docs/implementation/review-environment/reports/ROADMAP_AUDIT_2026-12-17.md) records 40 verified items at 80b67760 alongside the earlier [38-step runtime](docs/implementation/review-environment/P2-48_PUBLICATION.md). Deployment status is recorded separately.

[Phase 2 organization management](docs/implementation/phase-02/reports/P2-48_REPORT.md) was verified on the isolated stack. P2-46 was accepted for internal Apple tests only. [P2-35](docs/implementation/phase-02/reports/P2-35_REPORT.md) covers technical health and separately protected statistics. [P2-36](docs/implementation/phase-02/reports/P2-36_REPORT.md) covers controlled assignment and verified resolution.

Earlier milestone: [P2-44](docs/implementation/phase-02/reports/P2-44_REPORT.md) is maintainer-accepted for the isolated broker. The maintainer also accepted P2-42 and P2-43.
[Integration preparation for P2-45–47](docs/implementation/phase-02/SOCIAL_INTEGRATION_PREPARATION.md) now includes verified internal [Google](docs/implementation/phase-02/reports/P2-45_REPORT.md) and [Facebook](docs/implementation/phase-02/reports/P2-47_REPORT.md) flows. [Apple compatibility review](docs/architecture/APPLE_ADAPTER_COMPATIBILITY.md) ruled out the unmodified third-party adapter. [Apple protocol and browser checks](docs/implementation/phase-02/reports/P2-46_REPORT.md) passed with the isolated first-party adapter.
[P2-43](docs/implementation/phase-02/reports/P2-43_REPORT.md) passed isolated phone signup, recovery, key rotation and session revocation checks.
[Native recovery and session revocation](docs/implementation/phase-02/reports/P2-42_REPORT.md)
passed on the isolated issuer. Main's manifest has 50 completed, 1 pending and 1 in progress out of 52 listed steps.
The maintainer accepted [P2-25](docs/implementation/phase-02/reports/P2-25_REPORT.md) for the managed Plaid read and replay through Quiltt. [PLD-DIRECT-01](docs/implementation/phase-02/PLD-DIRECT-01.md) tracks deferred direct integration outside the 52 steps.
Mandatory completion percentage remains unset. Load testing, external mail,
phase acceptance and publication are separate.

The [December 16 audit](docs/implementation/review-environment/reports/ROADMAP_AUDIT_2026-12-16.md) preceded the [verified review deployment](docs/implementation/review-environment/reports/ROADMAP_PUBLICATION_EB45D5B.md) of `eb45d5bc`. Access was restored and the published checkpoint reached P2-44.

Historical published review — 2026-12-15: `review-p225-progress-d1e522d`, source
`d1e522dc3110efcb4ecf69f88bdae3f70d8c195c`, recorded schema `p225_0059`.
The [working-branch receipt](docs/implementation/review-environment/P2-25_P2-42_PROGRESS_D1E522D.md)
and [audit](docs/implementation/review-environment/reports/ROADMAP_AUDIT_2026-12-15.md)
confirm Phase2/P2-41,29closed/21pending/2in_progress of52. P2-40/P2-41 have recorded
closures on that source; P2-25/P2-42 do not.

Historical published review — 2026-12-14: `review-p225-progress-6fe9385`, source
`6fe93859637fe62d3754878f75714205868a6651`, schema `p225_0055`. Main now includes
accepted P2-39 and default-off P2-25 progress. [Actual publication evidence](docs/implementation/review-environment/P2-25_PROGRESS_PUBLICATION.md)
preserves the mixed-source validation and remaining CI/image-audit/provider limits.
Phase2/P2-39 stays27closed/23pending/2in_progress of52; P2-25 remains incomplete,
Phase2 unaccepted and mandatory percentage null. The [daily audit](docs/implementation/review-environment/reports/ROADMAP_AUDIT_2026-12-14.md)
retains the current valid source projection; it performs no new rollout or closure.

Historical metadata-only roadmap evidence — 2026-12-13: Phase2/P2-39,27 of52 listed steps closed,
23pending/2in_progress. Local source `3df92e41e6814066418e201f791e4745ec2d91a1`
records maintainer-accepted P2-39 and ongoing P2-25, not new P2-25 acceptance.
This [guarded metadata refresh](docs/implementation/review-environment/reports/ROADMAP_AUDIT_2026-12-13.md)
did not merge/deploy local development. Main/runtime then retained the accepted P2-38
integration below. Phase acceptance and mandatory denominator/percentage stay separate.

Published review/synthetic — 2026-12-12: `review-p238-e485daa`, main source `e485daa`, schema `p238_0053`. Six services, actual private/public browser, preserved data/security and Phase2/P2-38 26 of52 pass. [Publication evidence](docs/implementation/review-environment/P2-38_PUBLICATION.md). P2-39 capture is not activated; load remains deferred.

Historical verified checkpoint — 2026-12-12: P2-38 completed implementer_verified on `ae840d6`. Identity/enrollment contracts and separate manual management authority pass current 1818 Python / 531 frontend / 485 PG-broker, actual issuer/browser and protected full restore. 26 of 52 listed steps closed, 25 pending, 1 partial; mandatory percentage remains null. [Evidence](docs/implementation/phase-02/reports/P2-38_REPORT.md). The shared runtime at that checkpoint was the accepted P2-38 publication; load and external delivery/provider readiness remain separate.

Previous verified checkpoint — 2026-12-12: P2-31 completed implementer_verified
on `9e2e8f5`. Selected-tenant participant management has confirmed role/status
changes, current administrator/session/version checks and atomic last-admin
protection. Actual 1,770 Python/531 frontend/476 PG-RabbitMQ scenarios, real
OIDC/browser, clean/upgrade/recovery/protected restore and static/API checks pass.
25 of 52 listed Phase 2 steps closed, 25 pending and 2 partial; mandatory progress
remains null. See [P2-31 evidence](docs/implementation/phase-02/reports/P2-31_REPORT.md).
Load remains deferred. No push, merge, Actions, deployment or phase acceptance.
Earlier checkpoints below preserve their historical source/result scopes.

Previous verified checkpoint — 2026-12-11: P2-22 is completed
implementer_verified on `b563599`. Customer Data and access reuses actual
staff authority/document/audit and confirmed withdrawal; mixed derivative export,
scoped erasure and grown-inventory withdrawal are verified. Current 1,741 Python,
509 frontend/467 restricted PostgreSQL-RabbitMQ cases, types/style/contracts,
migrations/protected restore and actual OIDC/frontend browser checks pass.
24 of 52 listed steps completed, 25 pending/3 partial; mandatory percentage stays null.
See [P2-22](docs/implementation/phase-02/reports/P2-22_REPORT.md) for source-bound evidence and future producer obligations.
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
[P2-21 report](docs/implementation/phase-02/reports/P2-21_REPORT.md) for exact source-bound receipts and visible follow-ups.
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
See [P2-19 evidence](docs/implementation/phase-02/reports/P2-19_REPORT.md). P2-21 is the next ordinary continuation candidate;
revalidate its actual event/privacy contracts before execution. Source completion
is separate from push/main merge/hosted activation/deployment and phase acceptance.
Load/1M and broad Phase3 authoring retain their approved deferrals.
Older checkpoints below preserve their original source/result scopes.

Previous verified checkpoint — 2026-12-10: P2-18 Understand and P2-20 Future are completed
implementer_verified on `4f8919f` after the authorized parallel batch.
21 of52 listed Phase2 steps closed;28pending and3partial; mandatory percentage
remains null. P2-17/P2-27 maintainer acceptance is recorded. Current-source tests:
1615 Python units, 389 frontend, 265 actual PostgreSQL and 50 Chromium scenarios,
plus actual OIDC and source/secret/contract checks. See [P2-18](docs/implementation/phase-02/reports/P2-18_REPORT.md)
and [P2-20](docs/implementation/phase-02/reports/P2-20_REPORT.md). No push, main merge, hosted activation,
deployment, load test or phase acceptance. P2-19 is the next ordinary UI candidate.
Earlier checkpoints below retain their historical source/result scopes.

Previous verified checkpoint — 2026-12-10: P2-17 Business/Unified and P2-27 first Modern
Present/Past completed implementer_verified within the approved parallel batch.
19 of 52 listed steps closed; 30 pending and 3 partial in_progress; mandatory percentage
remains null. Main/hosted accepted recovery is unchanged until separate publication.
No load test or Phase 2 acceptance is implied. Older checkpoints below retain their
source-bound historical evidence.


Historical main audit snapshot (superseded by the current checkpoint above):

Historical metadata-only roadmap evidence,2026-12-12: Phase2/P2-22,24 of52 listed steps
closed,25pending/3partial in_progress, mandatory denominator/percentage null.
Source `606405a4d831f27cddfed68a9a216bc23c7ac59e` is the verified local
`codex/p2-22-privacy-lifecycle` branch. Those later implementations remain outside
main and the deployed runtime; this audit publishes metadata only. See the
[publication/evidence record](docs/implementation/review-environment/reports/ROADMAP_AUDIT_2026-12-12.md).
Runtime remains `review-demo-recovery-679ec09`; source679ec09/schema `p216_0043`.


Earlier checkpoint: Phase 2; P2-16 completed `implementer_verified` at
`1516fb54fb31893b7da23a4500af6ae1df1ea6b3` under STEP_ACCEPTANCE_POLICY.
17 of 52 listed steps closed,32pending and3partial in_progress. Mandatory progress
remains unapproved/null. CLASSIC Personal/Household Today consumes actual P2-15
analytics and saved-plan liquidity; P2-26 preferences and all sealed predecessors
are preserved. Actual1581units/182web/368PG-broker,20browser, real Keycloak and
clean/legacy upgrade/protected restore pass. See the [P2-16 report](docs/implementation/phase-02/reports/P2-16_REPORT.md).
Operational policy/calendar configuration, MODERN, deployment and independent
Phase2 acceptance remain separate. The following checkpoint counts are historical.


Historical separate-branch checkpoint: P2-26 dashboard foundation is implementer_verified atdde832c on its separate
branch alongside P2-12/14:1390units,299realPG/broker,147web cases, migration/restore,
actual Keycloak and13browser scenarios pass. [Task evidence](docs/implementation/phase-02/reports/P2-26_REPORT.md)
distinguishes shared presentation metadata from P2-27 MODERN delivery and release.
13of52listed steps closed on this branch; mandatory percentage/phase acceptance
remain unapproved. No application publication or MODERN activation.

Interactive architecture and task evidence: [Platform Observer](docs/operations/PLATFORM_OBSERVER.md).
Route `/observer` is a separate application feature; see its report for actual
validation/publication state. It was published in the agreed P2-10 release;
the [handoff](docs/implementation/review-environment/OBSERVER_PUBLICATION_HANDOFF.md)
links the actual hosted evidence. Current healthy review runtime is
`review-demo-recovery-679ec09`, source679ec09/schema `p216_0043`, as recorded in
the [latest publication receipt](docs/implementation/review-environment/DEMO_WORKSPACE_RECOVERY_PUBLICATION.md).
The2026-12-11 daily check confirms the current17/52 checklist and leaves the
valid published projection unchanged; no phase or percentage approval is implied.


Historical P2-15 checkpoint: implementer_verified at `0c3dbc0525680d873a1645d0922c45b90f703cd2`.
15 of 52 listed steps closed, 34 pending, 3 partial steps in_progress.
Owner/recipient/lifecycle API, exact typed client and separate Sandbox staff reads
are verified: 1,566 units, 361 restricted PG/RabbitMQ cases, clean/0006upgrade/
protected restore, types/style/OpenAPI/scanner controls. See [P2-15](docs/implementation/phase-02/reports/P2-15_REPORT.md).
At this historical checkpoint, the approved minimum P2-31/P2-38/P2-41 slices
were partial and P2-16 was eligible next. Current full P2-31/P2-38 closure is
recorded above; P2-41 remains partial. This historical checkpoint asserts no
rollout; load/1M deferrals and independent phase acceptance remain separate.
The following P2-12/P2-14 checkpoint retains its actual verified source and results.
P2-12 baseline liquidity and all ten P2-14 insight families are implementer_verified
at `28d4aa2bee910cdac6ed80ffc4d79d10da3e054d`. Actual 1,410 unit cases, 315 PostgreSQL/broker cases and 24 focused cases, clean/real0006upgrade/
protected privacyrestore, types/style/OpenAPI/scanner controls pass. Exact evidence,
failed attempts and receipt custody are in [P2-12](docs/implementation/phase-02/reports/P2-12_REPORT.md)
and [P2-14](docs/implementation/phase-02/reports/P2-14_REPORT.md).

[Baseline liquidity](docs/architecture/BASELINE_LIQUIDITY.md) uses eligible available
cash and explicit confirmed planning, with its own per-metric freshness policy.
Primary excludes every future inflow; conditional stays separate. Missing critical
proof withholds; only qualified Mock/synthetic semantics are currently supported.
[Insights](docs/architecture/DETERMINISTIC_INSIGHTS.md) consume that actual producer
with typed current evidence and protected suppression/feedback. These are internal
services with the current P2-15 API; P2-19 owns review UI.

Independent phase acceptance and an approved mandatory percentage remain separate;
load / 1M and broader Phase 3 authoring retain their recorded deferrals. Application
publication is tracked separately in [deployment receipts](docs/implementation/review-environment/P2-11_PUBLICATION.md).
This source completion does not assert a new runtime rollout. Earlier checkpoints
below preserve their actual evidence.

API-EXT-01 (proposal, not approved scope): the tenant-frontend question identifies
an external-client contract to reconcile before P2-15 API delivery. Existing86 HTTP
operations/75paths include service endpoints; finance currently requires the
cookie BFF, selected tenant/generation and CSRF, not generic Bearer access from an
arbitrary domain. Propose registered applications, scoped user delegation,
redirect/origin policy, revocation, versioning/limits and a developer example.
Owner: maintainer/P2-15 planning; revisit before committing external-client auth.
No API key, new role, CORS exception or implementation approval is inferred.

Current acceptance: P1-23/P1-25 at1ac0cfa, maintainer-confirmed2026-12-08,
with further load testing deferred.25 steps closed/26 visible; P1-26 in review.
Prior accepted batch: P1-21/P1-22/P1-24 at9812b54.
Mainb055940 was published as review-20261208-p12325-b055940/schema0032;
[verified receipt](docs/implementation/review-environment/P1-23-25_PUBLICATION.md).
Six services are healthy in review/synthetic; provider/worker/privacy processing
activation remains unchanged/default-off, distinct from published code.

25 source steps closed/26 visible; Phase1 stays in_progress with unknown mandatory
denominator/percentage. P1-23/P1-25 are accepted with load testing deferred.
Their publication is verified at b055940/schema0032, review/synthetic; P1-26 is in review.
See [P1-23 report](docs/implementation/phase-01/reports/P1-23_REPORT.md)
and [P1-25 report](docs/implementation/phase-01/reports/P1-25_REPORT.md).
Final scoped realPG8, Linux units846, full actual PG/RabbitMQ531 and web128/build
pass; real OIDC/12preview, exact10k replay and clean/legacy/privacy restore pass.
F1-001–040 execution is verified. Retained load results:
10k capacity,25k actual writer replay,100 connections and1000 webhook events
pass. The50-client configured-privacy API burst has an unresolved overload
finding, reproduced with50 distinct sessions. Further load runs, performance
triage and the unexecuted1M reference aggregate are deferred on the current
limited host. Revisit on a representative, explicitly selected test environment;
this deferral is not a passing performance gate or proof of a hardware-only cause.
No new phase or independent phase
acceptance is inferred. P1-26 remains the separate completion gate.

Accepted prior-batch evidence remains source-bound:784Linux units,524actualPG/
RabbitMQ cases,118web, realKeycloak/12preview, exact10k/two-replay golden and real
legacy/privacy restore. Those earlier results are not relabelled as new full
regression. Manual external/backup confirmations, repeat-erasure replay repair,
provider/commercial rights and P0-09/P0-14/P0-16 follow-ups remain visible.

Published roadmap source43eec823 is Phase01/P1-25,25 closed/26 visible;
Phase02 has52 pending steps with unknown mandatory denominator/percentage.
Metadata source can advance independently of application release. See the
[52-step metadata receipt](docs/implementation/phase-02/reports/REGISTRATION_MANAGEMENT_INTEGRATION.md). Historical
CI48135580488 failed at the4895818 image build due to an exact Debian companion
dependency; the builder-only pin is now in accepted source. This planning task
claims no new hosted-CI verdict and changes no scanner threshold.

Current planning: [Phase02 pack](docs/implementation/phase-02/README.md),52 proposed
pending steps including MODERN, Plaid direct/Quiltt, Quiltt MX/Finicity and
separate mock-first registration/platform tenant management P2-38–51.
P2-25 is Plaid Sandbox integration; independent phase closure is P2-52. Public checklist visibility
is authorized; phase execution, denominator and acceptance remain separate. New
users default to MODERN after availability, existing users keep CLASSIC unless
they switch. Broader Phase03 authoring remains deferred until Phase02 development; targeted
early-stage additions are recorded under ADR-025.


Historical checkpoints below retain their original source-bound facts.

Version 0.2 | Evidence refresh | 2026-12-07

This document tracks phase intent, documentation readiness and implementation evidence. Read it with [PROJECT_VISION.md](PROJECT_VISION.md), [AGENTS.md](AGENTS.md) and the [Phase Planning Protocol](docs/implementation/PHASE_PLANNING_PROTOCOL.md). The manifest, source-bound acceptance reports and publication receipts are authoritative. Planned work, local implementation, acceptance and deployment are separate states.

## 1. Current phase inventory

| Phase | Intended outcome | Prerequisite phases | Documentation readiness | Implementation pack | Implementation evidence / authorization |
|---|---|---|---|---|---|
| 0 | Product & Technical Foundation | None | Active foundation pack; CR-0001 gate closed | `docs/implementation/phase-00/implementation.yaml` (16 tasks) |16/16 scoped task acceptances; P0-15 maintainer confirmation recorded; P0-16 assessment/F16-01/02 and failed CI follow-ups remain; no fully passing DoD or production-readiness claim |
| 1 | Financial Data Foundation | 0 | `reconciled`; independently accepted scoped synthetic outcome | `docs/implementation/phase-01/implementation.yaml` (26 listed tasks; numerical mandatory denominator unapproved) | All26 tasks and Phase1 accepted at26c49d2; load testing deferred and external/privacy/security limits retained. Published b055940/0032 review/synthetic; activation unchanged |
| 2 | Core Dashboard & Financial Analytics | 1 | `reconciled`; current P2-38 L0/L1 verified scope | `docs/implementation/phase-02/implementation.yaml` (52 listed IDs; mandatory denominator unapproved) | 26 completed, 25 pending, 1 partial; tested ae840d6. Shared runtime P2-31; load, actual external methods and independent phase acceptance remain separate |
| 3 | Business Expense Intelligence & Tax Readiness | 2 | `draft` retained with targeted early MAIL-01/HH-01/OPS-UI-01 stage under ADR-025; comprehensive authoring later during Phase02 | Not prepared | Named future delivery stages recorded; no implementation or pack/execution acceptance |

| 4 | Predictive Intelligence & Financial Digital Twin | 2; 3 for business scenarios | `concept` | Not prepared | Not verified; not authorized by this file |
| 5 | AI Financial Copilot | 2–4 | `concept` | Not prepared | Not verified; not authorized by this file |
| 6 | Gamification, Engagement & Monetization | 4–5 | `concept` | Not prepared | Not verified; not authorized by this file |
| 7 | Production Readiness & Controlled Beta | All relevant preceding gates | `concept` | Not prepared | Not verified; not authorized by this file |
| 8 | Platform Expansion | Beta evidence | `concept` | Not prepared | Not verified; not authorized by this file |

Existing phase documents:

- [Phase 0](docs/phases/PHASE_00_FOUNDATION.md)
- [Phase 1](docs/phases/PHASE_01_FINANCIAL_DATA_FOUNDATION.md)
- [Phase 2](docs/phases/PHASE_02_FINANCIAL_ANALYTICS.md)
- [Phase 3](docs/phases/PHASE_03_BUSINESS_EXPENSE_INTELLIGENCE.md)

Future specification filenames are to be resolved when created. Do not create empty placeholders. Phase order is the default delivery sequence; prerequisite relationships alone do not authorize overlapping phases. The roadmap can be amended only through the review process for material product or scope decisions.

Current P1-01 review artifacts: [report](docs/implementation/phase-01/reports/P1-01_REPORT.md),
[source reconciliation](docs/phases/PHASE_01_RECONCILIATION.md) and
[extension map](docs/architecture/PHASE_01_EXTENSION_MAP.md).
The public progress projection still counts only the approved Phase 0 task pack;
its earliest unfinished phase is not a prohibition on the explicitly authorized audit.
No Phase 1 completion percentage is published before its task denominator is approved.

## 2. Initial planning horizon

| During implementation of | Prepare or reconcile next phase (N+1) | Review or draft following phase (N+2) |
|---|---|---|
| 0 | Phase 1: validate detailed baseline and prepare pack | Phase 2: assess analytics contracts and provisional scope |
| 1 | Phase 2: reconcile and prepare pack | Phase 3: review classification, allocation and evidence requirements |
| 2 | Phase 3: reconcile and prepare pack | Phase 4: propose first specification for forecasting and digital twin |
| 3 | Phase 4: reconcile and prepare pack | Phase 5: propose first AI Copilot specification |
| 4 | Phase 5: reconcile and prepare pack | Phase 6: propose first engagement/monetization specification |
| 5 | Phase 6: reconcile and prepare pack | Phase 7: propose controlled beta readiness specification |
| 6 | Phase 7: reconcile and prepare pack | Phase 8: propose expansion specification and decision gates |
| 7 | Phase 8: reconcile and prepare pack based on available beta evidence; retain open hypotheses | None defined |
| 8 | Closure and proposed future roadmap, if justified | None defined |

Do not wait for these milestones if a decision or contract change affects a later phase now. Keep Phase 2 deterministic baseline liquidity and recurring-pattern functionality distinct from Phase 4 predictive modeling, as provisionally described in the Phase 2 specification; reconcile the boundary explicitly. Production financial data, external AI processing and provider entitlements remain governed by their own gates. No date, vendor capability, budget or release commitment is implied by this sequence.

## 3. Active state and evidence record

The chronological entries below preserve historical checkpoints. The current
coordination summary above and source-bound manifests/reports supersede earlier
state statements; original failures and limited approvals remain evidence.

**CR-0001 foundational gate closed — 2026-12-03:** maintainer accepted the
P0-07 tenant financial implementation and explicitly authorized closure.
See [accepted revision/evidence](docs/implementation/phase-00/CR-0001_CLOSURE.md).
P0-01–08 are accepted; P0-08 source `da9e59c` is separately preserved. Its required
provider runtime/tests were reused exactly for local P0-10 validation; no new
deployment follows from either acceptance or local reuse.
P0-12 source `7f7dd24` is maintainer-accepted on `phase-00/p0-12`; its hard prerequisites
P0-02/03/07 are accepted. See the [P0-12 report](docs/implementation/phase-00/reports/P0-12_REPORT.md).
Shared migration/deployment remains separately gated.

Update the following fields after repository discovery and when relevant evidence changes. Use actual paths, accepted revisions and maintainer decisions; unknown remains unknown. The roadmap is a projection of the accepted manifest/report state, not a second task scheduler or source of truth for task acceptance.

- Last assessed implementation source: `e22ea15`, worker validation overlay/harness `ad5ee42`; prior accepted P0-08 `da9e59c`, worker `7f7dd24`, observability `422ed73`, P0-10 source `53932d7` / handoff `835894f`. Accepted history merged in `f04ee87`; GitHub main acceptance projection verified at `22923a2`. FinGoal checkpoint is `db0f89c`.
- Active phase: Phase0 only. CR gate closed. P0-08/P0-12/P0-13 accepted. Last publication recorded is separately authorized review/synthetic release review-20261204-p013-ccf448c; see its [publication receipt](docs/implementation/review-environment/P0-13_PUBLICATION_RECEIPT.md). This refresh does not recheck or change the live deployment.
- Accepted progress:13/16 (81.25%); maintainer accepted P0-09's existing Sandbox result at535422e with further research explicitly deferred. Source decisions are in reports; acceptance metadata is not a deployment.
- P0-09 preliminary Plaid evidence and Quiltt synthetic Sandbox experiments are recorded in its [report](docs/implementation/phase-00/reports/P0-09_REPORT.md):2 synthetic Profiles,2 accounts/168 transactions, repair/identity stability, Profile isolation, session revocation, disconnect and final404 purge verified. Balance refresh202 accepted; transaction refresh403 diagnosed on fresh SYNCED Mock data as disabled Environment feature access, requiring Quiltt beta enablement. No successful transaction refresh claimed. P0-08 comparison gaps retain their research-checkpoint evidence; its accepted runtime is now integrated. Full comparative/business/enrichment/webhook/commercial-rights work remains incomplete. No provider selection or deployed banking integration is inferred.
- Approved task changes: P0-04 hard/start adds P0-03; P0-12 hard/start adds P0-07. Other graph edges preserved; authorized reopening is staged, not a blanket reset.
- [FinGoal Sandbox](docs/providers/fingoal.md): Enabled with Quiltt-managed credentials; API schema exposes fingoal transaction/profile remoteData. Actual enrichment/insights, business coverage and commercial rights remain unverified. P0-09's scoped acceptance retains these limits and FOLLOWUP-P009-01; configuration is not proof of enrichment or a production provider integration.
- P0-10 was explicitly maintainer-accepted at source `53932d7` / handoff `835894f`. Its accepted history and prior P0-08/12/13 branches are merged/published to GitHub main; acceptance projection `22923a2` passed all4 Linux progress checks. See the [P0-10 report](docs/implementation/phase-00/reports/P0-10_REPORT.md). Source publication is separate from deployment.
- P0-11 was the sole continuation-selected task and is maintainer-accepted: explicit purpose/version consent, financial RLS/writer checks, immutable worker binding, scoped audit, privacy UI and required security documents. Linux296 units; PG108 current +1 clean +1 recovery/restore/database-loss; actual broker/worker128 with no skips; pinned web70/build passed. The20 backend worker skips are covered by the dedicated run. See [source-bound evidence](docs/implementation/phase-00/reports/P0-11_REPORT.md). Accepted progress is12/16;75% reached. No next task dispatched.
- P0-14 retains the maintainer's conditional882249e baseline decision and declined Wolfi experiment. The subsequently authorized Debian/C security change is locally verified and submitted for review: all six available installed security upgrades, system libpq17.12/OpenSSL3.5.10, C-only runtime/tests, full Python/PG/worker/web/browser/native checks passed. Fresh unchanged-policy scan has API0 Critical/61 High (17 CVEs), web0 Critical/High/3 Medium. Two new transitive CVEs are outside the prior acceptance and require review. [Source-bound report](docs/implementation/phase-00/reports/P0-14_REPORT.md), [CVE reconciliation](docs/security/P0-14_API_CVE_RECONCILIATION.md). Full task remains blocked by High findings and the known hosted Docker28 preview inspection defect; no new Actions, push, deployment or publisher activation in this local remediation. Current acceptance stays13/16.
- Phase closure/Phase1 authorization: not reached. At the actual75% milestone, the maintainer authorized PLAN-01-001 documentation preparation. [Provisional reconciliation](docs/phases/PHASE_01_RECONCILIATION.md), [draft26-task pack](docs/implementation/phase-01/README.md) and [planning report](docs/implementation/phase-01/reports/PHASE_01_PLANNING_REPORT.md) await independent review. The approved mandatory denominator remains unknown for Phase1; public progress deliberately excludes the draft pack. Final reconciliation at Phase0 closure, pack/spec approval and explicit Phase1 execution remain mandatory. Phase2 N+2 contract questions are retained.
- Infrastructure: unchanged4GiB/20GiB. Review rollout used a fresh proven encrypted recovery point, applied additive p012_0009 and resumed its existing protected backup/scan schedules; financial data/security unchanged. Original dev resources and owner-deferred dev backups remain separate; future deployments retain approval/recovery gates.

The [initial reconciliation](docs/phases/PHASE_00_RECONCILIATION.md) and P0-01–03
reports describe their historical foundation scope. Later accepted tenant/finance,
worker and observability work is recorded above; preserve its source revisions
and distinguish the published snapshot from that original baseline.

| Tasks | Current coordination status | Remaining gate |
|---|---|---|
| P0-01–08 | Accepted; P0-08 preserved at da9e59c and reused locally | Separate future deployment gate |
| P0-09 | Accepted for existing Phase0 Sandbox scope | [Maintainer decision and FOLLOWUP-P009-01](docs/implementation/phase-00/reports/P0-09_REPORT.md); return to comparison, FinGoal/business/webhook/refresh and costs/rights research before affected Phase1 approvals or expanded use |
| P0-10 | Accepted; source53932d7 / handoff835894f; published main22923a2 | Separate deployment gate |
| P0-11 | Accepted; handoff4ea4c48, application/test e22ea15, worker harness ad5ee42 | RISK-13 shared broker startup review before enablement; separate rollout gate |
| P0-12–13 | Accepted at recorded source revisions | No new deployment authorization inferred |
| P0-14 | Maintainer accepted current implementation; further attention required | Local full regression passed previously; exact-image audit covers17 CVEs/61 High matches with no approved dispositions or suppressions. Maintainer deferred targeted SQLite/infocmp fixes on2026-12-05. Operator binary/native limitation and hosted preview compatibility remain; [audit](docs/security/P0-14_CVE_APPLICABILITY_AUDIT.md), [report](docs/implementation/phase-00/reports/P0-14_REPORT.md) |
| P0-15 | Maintainer-accepted existing implementation with follow-ups | Six-persona catalog, atomic Personal+Business onboarding, scoped Today/Accounts reads, exact cash summary and reset-after-refresh passed local unit/isolated PostgreSQL; hosted identity, synthetic UI and worker checks passed at source-bound revisions. [Report](docs/implementation/phase-00/reports/P0-15_REPORT.md); full new-demo E2E/clean setup evidence remain F16-01/02; [maintainer confirmation](docs/implementation/phase-00/P0-15_ACCEPTANCE.md) corrects stale in_progress. No missing check is claimed passed. |
| P0-16 | Accepted by maintainer at bfc08ae | [25-criterion/test/WL matrix](docs/implementation/phase-00/reports/PHASE_00_COMPLETION_REPORT.md) and [Phase 1 handoff](docs/implementation/phase-00/reports/PHASE_01_HANDOFF.md); main CI quality/integration passed, browser/security failed with follow-ups; accepted assessment with follow-ups; P1-01 audit authorized |

Infrastructure bootstrap update (2026-12-02 UTC): separately authorized tooling
and direct Proxmox inventory are recorded in the
[bootstrap report](docs/infrastructure/reports/INFRASTRUCTURE_BOOTSTRAP_REPORT.md).
The owner selected a compact4GiB RAM/20GiB disk guest and deferred backup.
The private Ubuntu/Docker baseline is deployed and ready for independent review;
SSH, firewall, real Compose execution and persistence across guest reboot passed.
This separate bootstrap did not itself complete P0-01/P0-02. Subsequent P0-01
through P0-07 maintainer acceptance and foundational CR closure are recorded above.

## 4. Planning action register

Use stable proposal IDs (not task IDs); link existing reports rather than duplicate them. These are initial planning candidates, not approved implementation tasks. Update in place when accepted, rejected, superseded or deferred; preserve history and revisit conditions.

| Proposal | Target | Action / reason | Status | Owner / revisit condition |
|---|---|---|---|---|
| PLAN-TENANT-REG-001 | Phase02 P2-38–47/51 | [English registration plan](docs/implementation/phase-02/TENANT_REGISTRATION_PLAN.md): branded entry, explicit enrollment, email/phone and three distinct social internal slices | Maintainer keeps Phase01 unchanged; L0/L1 now, named real L2 early Phase03 and release L3 Phase07 | Identity/pack owner; actual compatibility, scoped contracts and evidence levels |
| PLAN-REG-MOCK-001 | Phase02 P2-39/42/43/51 | [Protected mock delivery](docs/implementation/phase-02/REGISTRATION_MOCK_DELIVERY_PLAN.md),18 MR cases and real internal identity/browser | Planning scope only; no external sender/SMS dependency or false hosted readiness | Identity/QA owner; source-pinned verifier, capture isolation and cleanup |
| PLAN-PLATFORM-TENANT-001 | Phase02 P2-38/48–51 | [Platform tenant management](docs/implementation/phase-02/TENANT_MANAGEMENT_PLAN.md): lifecycle/bootstrap, atomic brand/capability publication and safe presets | Separate manually granted management authority; not inherited from technical operations or own-tenant admin | Platform/tenant owner;20 TA cases, global mode preference and actual RLS/privacy |
| PLAN-P2-REVIEW-001 | Phase02 all52 steps | [ADR-025](docs/decisions/ADR-025-phase-02-review-decisions.md), [concrete test assignment](docs/implementation/phase-02/TEST_ACCEPTANCE_MATRIX.md) and [future delivery](docs/implementation/FUTURE_ACCESS_AND_OPERATIONS_DELIVERY.md) | Ten maintainer choices recorded; pack validation/reconciliation and independent phase gates remain | Pack owner; refresh at accepted P1-26 and review intended revision |
| PLAN-PLAID-P2-001 | Phase02 P2-25 | [Managed Plaid through Quiltt](docs/implementation/phase-02/reports/P2-25_REPORT.md) | Maintainer accepted the synthetic read and replay | [PLD-DIRECT-01](docs/implementation/phase-02/PLD-DIRECT-01.md) tracks the direct route and supplied-key compatibility. Retain open checks in P2-52. |
| PLAN-UI-MODERN-001 | Phase02 P2-26/27 and shared P2-15–20 | [English MODERN plan](docs/design/modern/IMPLEMENTATION_PLAN.md), preserved44-story source/gallery and [design system](docs/design/DESIGN_SYSTEM.md); new users Modern, existing users Classic after readiness | Integrated into draft52-step pack; not implemented | Shared UI/domain owner; exact preference/cutover/privacy and API contracts before coding |
| DEC-P2-P4-PLANNING-001 | Phase 2 / Phase 4 scope boundary | [ADR-024](docs/decisions/ADR-024-phase-02-04-planning-boundary.md): baseline conservative available-spending calculation from known cash/commitments/reserves in Phase 2; forecasts and scenarios in Phase 4; [documentation audit and remaining findings](docs/implementation/reports/PHASE_02_03_DOCUMENTATION_AUDIT.md) | Maintainer selected the staged boundary on 2026-12-08; vision and Phase 2 aligned; no full-pack, phase, runtime or deployment approval | Phase 2/4 planning owners; reconcile calculation/readiness contracts at approved source and retain separate execution gates |
| DESIGN-DASHBOARDS-2026-12-08 | Role/Phase 2 overview implementation reference; bounded P1-22 presentation reuse | [Accepted English dashboard package](docs/design/mockups/README.md), [standalone preview](docs/design/mockups/role-dashboards.html) and preserved source: system/tenant administration, four End user contexts and restricted Business recipient; [storage report](docs/implementation/reports/ACCEPTED_DASHBOARD_MOCKUPS_REPORT.md) | Maintainer accepted the mockups and authorized repository/main integration on 2026-12-08; design acceptance only, no task/pack/phase or deployment approval | SADM/TADM/EUSR and P1-22 owners; read the package with current scope/API contracts before authorized implementation; retain design acceptance history for revisions |
| PLAN-END-USER-001 | Existing Phase 2 context/scope/financial dashboard work; Phase 3 handoff | [Personal, Household, Business and Unified data/actions/limits](docs/product/END_USER_ACCESS.md); [draft delivery mapping](docs/implementation/END_USER_ACCESS_PLAN.md) preserves source/consent gates, exact recipient allowlist and qualified same-tenant Unified | Context boundary recorded on maintainer instruction, 2026-12-08; no broader sharing, new roles, implementation or progress-count change | Maintainer and financial/security/UI owners; Phase 2 reconciliation and affected sharing/metric/privacy decisions; [planning evidence](docs/implementation/reports/END_USER_ACCESS_PLANNING_REPORT.md) |
| PLAN-SYSTEM-ADMIN-001 | P1-22 diagnostic reuse; separate system-console track during Phase 2 reconciliation | [System administrator data, actions and limits](docs/product/SYSTEM_ADMINISTRATION.md): scoped technical monitoring, incident workflow and runbooks without financial access; [draft delivery plan](docs/implementation/SYSTEM_ADMINISTRATION_PLAN.md) keeps mutation controls conditional on an approved catalog | Role boundary recorded on maintainer instruction, 2026-12-08; technical plan/pack review and execution pending; no implementation or count change | Maintainer and operations/security/identity/UI owners; P1-22 scope reconciliation and Phase 2 planning; [planning evidence](docs/implementation/reports/SYSTEM_ADMINISTRATION_PLANNING_REPORT.md) |
| PLAN-TENANT-ADMIN-001 | Separate administration track during Phase 2 reconciliation | [Approved tenant administration scope](docs/product/TENANT_ADMINISTRATION.md): participants, tenant roles, invitations and safe organization settings without access to other users' finances; [draft delivery slices and tests](docs/implementation/TENANT_ADMINISTRATION_PLAN.md) | Product scope approved by maintainer on 2026-12-08; technical plan/pack review and execution authorization pending; no implementation or progress-count change | Maintainer and identity/security/UI owners; reconcile during Phase 2 planning, resolve technical decisions before affected coding; [planning evidence](docs/implementation/reports/TENANT_ADMINISTRATION_PLANNING_REPORT.md) |
| INFRA-REVIEW-01 | Separate infrastructure / collaboration | Review deployment and persistent customer progress portal, independent of AWS | Source80c5aa6 accepted for publication; deployed; final independent task acceptance pending; excluded from Phase0 denominator | Maintainer; [publication evidence](docs/implementation/review-environment/SOURCE_PUBLICATION_ACCEPTANCE.md) |
| CR-0001-PLAN | Phase0 checkpoint / downstream phases | Tenant-isolation reconciliation, targeted remediation and recovery | Foundational gate closed by maintainer; shared cutover separately gated | [Closure](docs/implementation/phase-00/CR-0001_CLOSURE.md); future task requirements retained |
| P0DOC-001 | Phase0/P0-04 | Propose consolidated product requirements/decision log when actual UI/product choices are made | Proposed; optional for current task | Maintainer/P0-04; revisit before UI/workspace flows; see P0-01 report |
| P0DOC-002 | Phase0/P0-11 | Consolidate compact-stack, privacy, provider and lifecycle risks | Delivered with accepted P0-11; actual isolation/consent races verified, no general production capacity claim | Maintainer/security; retain RISK-01–13 and qualified future gates |
| P0DOC-003 | Phase0/UI | Consolidate reviewed tokens/components/accessibility into docs/design/DESIGN_SYSTEM.md before UI grows | Proposed; provisional foundation documented in UI_FOUNDATION.md | Maintainer/P0-04 or next UI flow; no final brand approval implied |
| P0DOC-004 | Phase0/P0-06→07 | Propose docs/product/GLOSSARY.md for canonical workspace/source/attribution/permission vocabulary before financial semantics expand | Proposed; required current semantics already in workspace/source contract | Maintainer/P0-07; no new financial rule or implementation task authorized |
| PLAN-01-001 | Phase 1 | Reconcile tenant/config/source/worker contracts, provider capability evidence and consent/cursor/event ordering; prepare traceable pack | Authorized documentation run; provisional reconciliation and26-task draft prepared for planning review; no implementation approval | Maintainer; review P1-DEC-01–08 and pack, repeat delta at accepted Phase0 closure before execution |
| PLAN-P1-HISTORY-001 | Phase1/P1-03/10/12/15/19/20/21/22/25/26 | [Local history and bounded synchronization plan](docs/implementation/phase-01/HISTORY_STORAGE_SYNC_IMPROVEMENT_PLAN.md); seven sections below, preserving completed steps and financial/access invariants | Proposed; incorporated into roadmap/development planning on maintainer request, no new implementation or policy approval | Maintainer and section owners; verify capabilities/rights and baseline before optimization, storage/retention decisions before affected client use; [integration report](docs/implementation/phase-01/reports/HISTORY_STORAGE_SYNC_PLANNING_REPORT.md) |
| PLAN-02-001 | Phase 2 | [52-step pack and checklist](docs/implementation/phase-02/README.md), [provisional reconciliation](docs/phases/PHASE_02_RECONCILIATION.md), shared presentations, explicit admin tracks and Quiltt Sandbox follow-up | Maintainer-authorized preparation/display; all pending, pack/phase review and execution still separate | Pack owner; refresh at accepted P1-26, review exact source and authorize execution |
| FOLLOWUP-P009-01 | Phase 1/provider approval | Resume provider comparison, FinGoal enrichment/business/webhook/refresh and cost/data-use-rights research | Deferred by maintainer acceptance of existing Phase0 Sandbox scope; capabilities/rights not inferred | Provider owner/maintainer; before affected P1-02/P1-03/P1-15 approval, expanded Sandbox capability, live/paid/customer-data use; carry into Phase0 closure |
| FOLLOWUP-SECRET-BASELINE-01 | CI / historical source metadata | Review4 existing generic-detector alerts: one marked synthetic fixture and3 independently rehashed public source digests; no new P1-10 findings | Further attention required; no scanner rule/threshold changed, no new credential exposure | Maintainer/CI owner; [P1-10 evidence](docs/implementation/phase-01/reports/P1-10_REPORT.md), before claiming full-history security green |
| FOLLOWUP-CI-PREVIEW-01 | CI tenant preview | Hosted identity scenarios pass; subsequent preview fails before browser scenarios on main b573271; investigate actual reusable-image inspection/tool compatibility and reproduce | Further attention required; no scenario claimed passing or assertions weakened | CI owner; [rollout receipt](docs/implementation/review-environment/P1-10_PUBLICATION_RECEIPT.md), before full browser-green claim |
| FOLLOWUP-QUILTT-MULTI-01 | Phase02 P2-28–30, maintainer-directed placement | [MX/Finicity Sandbox plan](docs/implementation/phase-02/QUILTT_MX_FINICITY_SANDBOX_PLAN.md), stages A–F/QMF-01–18; preserve the [configuration receipt](docs/providers/QUILTT_MULTI_AGGREGATOR_ASSESSMENT.md) | Configuration is not hosted proof; isolated ingestion verified, rights/cost recheck and per-upstream Sandbox E2E remain open; MX Enrichment stays off | Provider/pack owner; no P1 reopening or provider activation; actual fallback/history evidence before use |
| PLAN-03-001 | Phase 3 | Preserve provisional spec; targeted early MAIL-01/HH-01/OPS-UI-01 stage now recorded; complete pack authoring later during Phase02 | Bounded amendments authorized by review answers; no implementation pack or execution | Pack owner; map new stages and full tests after P3-02 reconciliation |
| PLAN-04-001 | Phase 4 | Create first predictive intelligence specification; apply accepted ADR-024 boundary and reconcile reuse of Phase2 contracts | Proposed | Planning agent; Phase 2 lookahead, or earlier material dependency change |
| PLAN-05-001 | Phase 5 | Create first AI Copilot specification with tool boundaries and evaluation gates | Proposed | Planning agent; Phase 3 lookahead |
| PLAN-06-001 | Phase 6 | Create first engagement/monetization specification with user protection and commercial assumptions | Proposed | Planning agent; Phase 4 lookahead |
| PLAN-07-001 | Phase 7 | Create first controlled beta readiness specification with security, provider, legal and operational gates | Proposed | Planning agent; Phase 5 lookahead; security work already begins in Phase 0 |
| PLAN-08-001 | Phase 8 | Create first expansion specification, conditional on beta evidence and product priorities | Proposed | Planning agent; Phase 6 lookahead; revisit after beta |

## 5. Maintenance and approval

Direct requests in the roadmap-maintenance chat trigger documentation, planning
and compatible hosted-metadata updates in that request. The existing daily09:00
America/New_York check is additional control, not the primary update mechanism.

Follow the Phase Planning Protocol for readiness definitions, thresholds, proposal handling, reconciliation and independent approval. Preserve phase task IDs and accepted evidence. A planning draft is not authorization to change code, provision infrastructure, access financial data or begin the next phase. Read-only status requests may identify stale roadmap fields but must not silently edit them. Where planning and code work conflict, keep the affected dependency blocked and request a decision. Do not block an unrelated current task merely because an optional later-phase proposal is pending.

## 6. Proposed history and synchronization work — PLAN-P1-HISTORY-001

Source: [maintainer-supplied plan](docs/implementation/phase-01/HISTORY_STORAGE_SYNC_IMPROVEMENT_PLAN.md).
HIST identifiers are proposal sections, not manifest task IDs. All seven remain
proposed; existing completed steps retain their source-bound acceptance. No
phase denominator, implementation batch or provider/paid/live use is approved.

| Section | Planned result | Existing step / owner | Next action and readiness evidence |
|---|---|---|---|
| HIST-01 | Verified changed-range and storage-rights contract | P1-03/10/12; provider owner | Dated documented/demonstrated/unsupported/unknown matrix for filters, signed ranges, page limits, ordering, old corrections/removals and applicable rights. Missing capability keeps that optimization off. |
| HIST-02 | Changed-range ingestion with safe reconciliation | Follow-up to completed P1-12; P1-03/10/13, sync owner | Propose run/filter-bound cursors and qualified catch-up/sweep; prove exact result equivalence, crash/revocation safety and no deletion from missing/incomplete pages. Cadence awaits evidence/decision. |
| HIST-03 | Local PostgreSQL reads with honest freshness | P1-19/20; API/UI owner | Zero provider calls for history reads/reopens; authorized stored history survives provider outage; separate local-write time, source freshness, gaps and job state. |
| HIST-04 | Reuse qualified enrichment observations | Follow-up to completed P1-15; P1-19/22, enrichment owner | Reconcile against accepted b106f1b results; verify version/route/schema-bound reuse and no duplicate send/effect for unchanged history. No upstream billing saving is assumed. |
| HIST-05 | Proven storage/key/recovery protection | P1-21/25; security/infrastructure owner | Inventory volumes/WAL/exports/copies/keys; evidence for encryption/TLS, key custody and recovery/negative access. Infrastructure changes and RPO/RTO remain separate decisions. |
| HIST-06 | Scoped retention/export/erasure and restore suppression | P1-21; privacy owner | Propose per-data-class rights/purpose/retention matrix and ordered erasure/export; verify partial failure, revocation and deletion after restore. No universal or indefinite retention period. |
| HIST-07 | Measured calls, quotas and cost model | P1-22 and sync follow-ups; operations owner | Compare identical 1/24-month and10,000-transaction synthetic scenarios, counting inventory/schema/retries/enrichment/refresh. Separate request counts, contractual estimates and invoices before budget/cadence decisions. |

Recommended sequence: HIST-01 and a minimal HIST-07 baseline; documentary
HIST-05/06 audit can proceed independently; then an explicitly assigned HIST-02
follow-up. HIST-03 can use existing local reads independently in P1-20; HIST-04
builds on closed P1-15. Required protection/retention decisions precede affected
real-data use, followed by P1-25 regression and independent P1-26 acceptance.
This adds no hard dependency edges or release dates. P1-16 remains the next
normal development candidate on a fresh continuation. Phase2/3 reuse qualified
local history/readiness under existing PLAN-02-001/03-001; no new phase is started.

## P1-26 phase review candidate - 2026-12-08

All25 source steps are accepted with recorded limitations; further load testing
is deferred by the maintainer. Source b055940/0032 is published review/synthetic,
health/ready200. The43-obligation [completion audit](docs/implementation/phase-01/PHASE_01_COMPLETION_AUDIT.md)
and [handoff](docs/implementation/phase-01/PHASE_01_HANDOFF.md) are ready for
independent phase review. P1-26 is review, not completed; no full end-to-end
Sandbox Ready/Production Ready or numerical phase percentage is claimed.
Current-source Phase2 planning is52 steps under ADR-025/026, all pending.
Phase2 execution and broader Phase3 authoring do not start in this task.

## Verified P2-01 checkpoint publication

At2026-12-09T00:23:24.376278Z (December8,19:23 America/New_York), source58d253e
was published as roadmap metadata only: Phase1 completed/26 accepted, current
Phase2/P2-01 with1 closed/52 listed and51 pending, no mandatory percentage.
Actual deployed parser/reader and normal HTTPS200 pass; six container identities,
images/start times and release markers remain unchanged. App remains
b055940/0032 review/synthetic. See the [P2-01 receipt](docs/implementation/phase-02/reports/P2-01_REPORT.md#metadata-publication).
Load testing remains deferred. No P2-02 implementation or new application rollout.

## Verified P2-02/03 analytics foundations

The maintainer accepted P2-01 and explicitly authorized technically independent
parallel steps. P2-02 delivers bounded current-authority analytics selection,
non-capability evidence/cache validation and selected recipient expense totals;
P2-03 delivers21 versioned definitions and independent golden fixtures.
Actual35-case PostgreSQL/concurrency/rollback profile, clean/upgrade/privacy restore,
889units,145-file mypy and repository/format/API checks pass at their documented
source revisions. See [P2-02](docs/implementation/phase-02/reports/P2-02_REPORT.md)
and [P2-03](docs/implementation/phase-02/reports/P2-03_REPORT.md).
Load testing remains deferred. No phase acceptance, app rollout, provider activation
or extra task chain follows. P2-04 and trusted coverage P2-13 are next candidates;
P2-13 should precede complete/comparative analytics claims. Existing Phase3/4
planning deferrals and unapproved mandatory denominator remain unchanged.

Metadata publication verified2026-12-09T02:05:12Z (December8,21:05 NewYork):
source49550ad, Phase2/P2-03,3/52 listed. Deployed reader stale=false and HTTPS200;
six container identities/images/start times and runtime release markers unchanged.
App remains b055940/0032 review/synthetic. Receipt in the P2-02/03 reports.


## P2-04/P2-13 verified parallel handoff

Atbdec9b2341760f84042e44539f5b4e3af4e0eb72, exact relationship conservation/lifecycle/rights and trusted bounded
Mock history/metric readiness are verified. See the [coordination and actual
evidence](docs/implementation/phase-02/reports/P2-04_13_PARALLEL_COORDINATION.md).
Only the assigned pair closes; future engines and operational ages are not
simulated. All earlier load/provider/security/privacy conditions remain.


Roadmap-only publication350d8124 is live: Phase2/P2-13,5closed of52listed,
stale=false/HTTPS200. Six runtime services/release markers remain unchanged.
[Publication proof](docs/implementation/phase-02/reports/P2-04_13_PARALLEL_COORDINATION.md#final-metadata-verification-and-roadmap-publication).


## P2-05 verified handoff

Atef84ae4dc009d3c78617be7cf269f6b9f39e616f, scoped indexed candidates and qualified per-leg transfer/card
settlement effects are verified. [Actual evidence and limitations](docs/implementation/phase-02/reports/P2-05_REPORT.md).
Only P2-05 closes; P2-06 and later calculators retain their assigned scope.


Roadmap-only publication84077c4e is live: Phase2/P2-05,6closed of52listed,
stale=false/HTTPS200. Runtimeb055940/schema0032 and six services remain unchanged.
[Actual receipt](docs/implementation/phase-02/reports/P2-05_REPORT.md#final-metadata-verification-and-roadmap-publication).

## P2-06/P2-07 verified handoff

The explicitly authorized bounded parallel pair is verified at15067db with1091units,
224PG/broker cases, clean/legacy/privacy restore and current scope/financial checks.
[P2-06 evidence](docs/implementation/phase-02/reports/P2-06_REPORT.md) and
[P2-07 evidence](docs/implementation/phase-02/reports/P2-07_REPORT.md) retain failed
trials and precise repairs. Refund/financing/unresolved signed parts feed qualified
gross/refunds/net and exact source/purpose/currency breakdowns; current recipient
grants remain eight-field only. No provider issuer, live source, role or retention
expansion. Only these two tasks close;8of52listed,44pending, independent Phase2
closure and mandatory denominator remain separate. Next eligible continuation is
P2-08 income/balances/cash movement, not an automatic chain. Existing Phase3/4
planning and load/provider/security/privacy follow-ups remain unchanged.

## User-story reconciliation — 2026-12-09

The [current story/criterion map](docs/implementation/phase-02/USER_STORY_TASK_MAP.md) binds accepted USR-01–20 (60 criteria)
and OPD-17–25 (36 criteria) to existing pending Phase2 steps. TAD/TAN detailed
stories keep their recorded draft status; administrator all-eligible-account AND
transaction access, specialist role direction and the role sidebar are approved
product decisions under [ADR-027](docs/decisions/ADR-027-tenant-staff-analysis-access.md). This supersedes the absolute future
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
in the [reconciliation report](docs/implementation/phase-02/reports/USER_STORY_RECONCILIATION_REPORT.md).

## P2-39 verification / real email-semantics decision — 2026-12-12

Frozen `36c8077` passes2079 Python/zero skips,20 Node contracts, actual owned
issuer/capture and unchanged OIDC/tenant/financial/privacy browser regression.
Secret checks/findings[] and nonce-owned cleanup pass. [Current report/evidence](docs/implementation/phase-02/reports/P2-39_REPORT.md).
P2-39 is review, not completed: [ADR-029](docs/decisions/ADR-029-sandbox-email-verification-semantics.md)
requests the real MR-04/MR-05 choice for native signed email-action reuse/resend
and alternate-browser confirmation. This is not blanket independent step review.
26closed/24pending/1in_progress/1review of52 listed; mandatory denominator stays
unapproved/null. Phase2 acceptance remains separate. Load and L2 delivery remain
deferred; P2-42 owns full email/password flow. No P2-39 main publication/deployment.

## P2-39 accepted — 2026-12-12

The maintainer accepted the verified P2-39 scope and narrow
[ADR-029](docs/decisions/ADR-029-sandbox-email-verification-semantics.md). This
supersedes the pending-decision checkpoint above. Native L1 email-contact
semantics are reconciled in the affected requirements; runtime/tests and R8
evidence at36c8077 are unchanged.27of52 listed steps are completed,24pending
and1preliminary in_progress; mandatory denominator remains unapproved/null.
[Report](docs/implementation/phase-02/reports/P2-39_REPORT.md). Load/1M, L2
delivery, full password signup, phase acceptance and deployment stay separate.

## P2-25 current capability checkpoint — 2026-12-12

P2-25 is in_progress: actual direct Sandbox supplied-key create/exchange/read
and owned cleanup pass at aa22f47 (14accounts/48additions);27 focused tests and
format gate pass. Earlier R1 evidence is retained. This does not complete
the persistent application or Quiltt-Plaid route.
[Report/receipt](docs/implementation/phase-02/reports/P2-25_REPORT.md) records
proposed ADR-030 custody and unavailable browser tooling; no missing keys are
invented.27completed/23pending/2in_progress; mandatory percentage remains null.
P2-39 acceptance, deferred load and separate deployment/phase gates are preserved.

## P2-25 accepted custody / independent foundations — 2026-12-13

The maintainer accepted ADR-030 for Sandbox and resumed P2-25 with subagents.
The default-off transport, volatile delta batch, credential kernel and shared
normalizer have native deterministic evidence; SQL/application/hosted integration
remains incomplete. Actual new-client sync is still failed/unverified despite
green unit checks. One owned diagnostic attempt has unknown Item issuance/cleanup;
new Item creation is held pending exact Dashboard outcome/removal. Working browser
access or manual confirmation is required; new keys are not requested.
[Current report and preserved receipts](docs/implementation/phase-02/reports/P2-25_REPORT.md).
27completed/23pending/2in_progress; mandatory denominator remains unapproved/null.
No accepted predecessor is reopened, no subsequent task or phase is started.
Load stays deferred; runtime publication/deployment remains separate.


## P2-25 mediated route continuation — 2026-12-13

The maintainer prioritizes Plaid through Quiltt while the separate direct cleanup
hold remains. Browser access and Quiltt authentication are restored. Sandbox key
introspection and public schema verify exact Environment/API and PLAID provider
metadata. Dashboard activation was requested with managed Quiltt keys; it still
shows Activating. The separately owned Connector is not yet published Plaid-only;
no new Profile/session/connection or real hosted import has been verified.
Origin-pinned configuration/receipts/discovery/readers and UI are implemented at
b339797; current regression and remaining actual evidence are tracked in the
[report](docs/implementation/phase-02/reports/P2-25_REPORT.md). P2-25 stays in_progress,
accepted tasks/counts unchanged. Load remains deferred; no runtime deployment.

## 2026-12-14 — published tenant entry verified

P2-40 is completed as implementer_verified at659a201 under the approved L0/L1 scope: two public brands, bound authentication intent, current policy/write guards and saved CLASSIC/MODERN journeys pass actual SQL and hosted browser checks. [Evidence and criterion map](docs/implementation/phase-02/reports/P2-40_REPORT.md). P2-25/P2-41/P2-42 remain in progress; their provider/admission/recovery requirements are not inferred from this closure. Overall CI still fails its unchanged image-security gate; load testing remains deferred. No permanent deployment or phase acceptance is implied.

Current source checkpoint — P2-41 is completed as `implementer_verified` within
its approved internal L0/L1 scope. Current v2 document/SQL/API and all46 native
entry cases pass at `f6be3e3`; CI67 passes quality (2,839 Python/624 frontend),
restricted PostgreSQL (876passed/81 broker-only skips), real broker/worker
(957passed) and ordinary hosted browser, including customer Refuse → fresh state
→ Accept → withdrawal. At `70d2988`, all12 genuine admission milestone fields
and protected0058 dump/restore/revocation replay pass. P2-41 runtime equivalence
through the current integration was checked; its
[12-criterion closure map](docs/implementation/phase-02/reports/P2-41_REPORT.md)
preserves earlier failed/partial evidence. The enclosing P2-42 recovery run still
fails at pre-change lease preparation; no recovery pass is inferred.

Phase2 now has29completed/21pending/2in_progress of52 listed tasks; P2-25 actual
banking/import and P2-42 full recovery remain in progress. The mandatory
denominator/percentage stays unapproved/null and load remains deferred. CI67
security/aggregate retains its original failure: its historical invented-JWT
finding was classified and exact-fingerprint maintenance at `15b4b0f` passed a
fresh293-ref Gitleaks scan with zero findings and unchanged canary self-tests.
That is no fresh image audit or green overall CI. Independent phase acceptance,
production/provider activation and deployment remain separate.
