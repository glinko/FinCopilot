# Financial Copilot — Development Roadmap

Current implementation: P1-16 Internal Financial Taxonomy verified at
`8fb771d1f930bfefcaf867b1df7e0c10e7aed698`:585 native units and373 actual
PostgreSQL/broker cases without omissions. Current303/70 exact broker omissions,
clean1/recovery1/protected0024 restore and database-loss checks pass. Stable
category IDs, exact versioned mappings and protected confirmations follow the
maintainer's explicit Owner conflict-resolution decision. See
[report](docs/implementation/phase-01/reports/P1-16_REPORT.md) and
[taxonomy contract](docs/architecture/FINANCIAL_TAXONOMY.md).
Sixteen Phase1 steps closed; no denominator or independent phase acceptance inferred.
P1-17 is next only on a fresh continuation; no second task started.

Accepted P1-14 history is on main. The separately accepted Phase1 checklist runtime
remains8e9ca1c/p114_0022, review/synthetic; [runtime receipt](docs/implementation/review-environment/ROADMAP_CHECKLIST_PUBLICATION_RECEIPT.md).
All26 tasks are approved for display independently of a numerical denominator.
P1-15/P1-16 are local source work; no new application/provider/worker activation.
Source progress selects Phase1/checkpointP1-16 with16 verified completions and no
percentage. The previous15:40Z metadata receipt showed15 completions; current
metadata verification/publication is recorded in the P1-16 report.

Corrections: PLAN-P1-HISTORY-001 is registered as proposed, with provider-range/
cost research and P1-19/20/21/22/25 handoffs. No higher-priority eligible Sandbox
task supersedes P1-16/P1-17. Storage/retention/erasure proof is a priority before
real data. Existing security/hosted-CI follow-ups remain; thresholds stay unchanged.

Current step/phase governance: [STEP_ACCEPTANCE_POLICY.md](docs/implementation/STEP_ACCEPTANCE_POLICY.md). Ordinary Phase1+ steps may close after verified checks within the approved plan without independent step acceptance if no questions/deviations remain. Independent phase review/acceptance remains mandatory. No new phase or implementation task batch is authorized.

Current coordination: advisory dependencies; P0-09/P0-14/P0-16 retain their
accepted scopes and follow-ups. Phase0 has16/16 scoped task acceptances; F16-01/02
remain. Phase1 has sixteen verified closed steps. Current checklist runtime is
8e9ca1c/p114_0022 with accepted P1-14 history; P1-15/P1-16 are source work.
See the [acceptance log](docs/implementation/phase-01/ACCEPTANCE_LOG.md) and
[publication receipt](docs/implementation/review-environment/P1-10_PUBLICATION_RECEIPT.md).
P1-11 is verified, now maintainer-confirmed local source; provider
activation, publication and independent phase acceptance remain separate. Historical checkpoints below retain their
original source-bound facts. Current main CI has green quality/backend jobs and
recorded preview/history-scan failures; no thresholds or detectors were weakened.

Version 0.2 | Evidence refresh | 2026-12-07

This document tracks phase intent, documentation readiness and implementation evidence. Read it with [PROJECT_VISION.md](PROJECT_VISION.md), [AGENTS.md](AGENTS.md) and the [Phase Planning Protocol](docs/implementation/PHASE_PLANNING_PROTOCOL.md). The manifest, source-bound acceptance reports and publication receipts are authoritative. Planned work, local implementation, acceptance and deployment are separate states.

## 1. Current phase inventory

| Phase | Intended outcome | Prerequisite phases | Documentation readiness | Implementation pack | Implementation evidence / authorization |
|---|---|---|---|---|---|
| 0 | Product & Technical Foundation | None | Active foundation pack; CR-0001 gate closed | `docs/implementation/phase-00/implementation.yaml` (16 tasks) |16/16 scoped task acceptances; P0-15 maintainer confirmation recorded; P0-16 assessment/F16-01/02 and failed CI follow-ups remain; no fully passing DoD or production-readiness claim |
| 1 | Financial Data Foundation | 0 | `specified`, source reconciliation maintained per task; full-pack/material proposals reviewed individually | `docs/implementation/phase-01/implementation.yaml` (26 listed tasks; denominator not approved) | P1-01 through P1-16 closed with source-bound evidence; accepted P1-14 history/checklist published at8e9ca1c/p114_0022; P1-15/P1-16 remain source work; phase closure requires independent review/acceptance |
| 2 | Core Dashboard & Financial Analytics | 1 | `draft` (substantial provisional specification; reconciliation and detail review needed) | Not prepared | Not verified; not authorized by this file |
| 3 | Business Expense Intelligence & Tax Readiness | 2 | `draft` (substantial provisional specification; reconciliation and detail review needed) | Not prepared | Not verified; not authorized by this file |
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
The separately approved Phase1 checklist displays all26 curated steps and verified
completion checkmarks without a counting denominator. See the
[checklist receipt](docs/implementation/review-environment/ROADMAP_CHECKLIST_PUBLICATION_RECEIPT.md).
The daily09:00 America/New_York documentation upkeep established by that workflow
does not authorize application deployment, a new task or phase acceptance.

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

### 2.1. CLASSIC / MODERN dashboard delivery — planning addition, 2026-12-07

The maintainer supplied a Modern design bundle and requested scheduling around
Classic UI/dashboard work. [PLAN-UI-MODERN-001](docs/design/modern/IMPLEMENTATION_PLAN.md)
integrates its 44 stories and [wireframes](docs/design/modern/reference/DASHBOARDS_EN.md)
with the [Design System](docs/design/DESIGN_SYSTEM.md). Preparation is authorized;
the implementation baseline remains proposed pending the applicable planning review.

Build shared API/view models/components with Classic. Verify one Classic Today
and history vertical slice, then add Modern Present/Past and the safe mode switch
in the same Phase 2 delivery wave; do not wait for every Classic dashboard.
Modern ordinary entry opens Present. Basic Future follows the shared Phase 2
commitment/calendar capability. Phase 3 supplies business evidence, Phase 4
advanced forecasts/scenarios/runway, and Phase 5 contextual Copilot. These
capabilities serve both interfaces through the same financial domain and permissions.

This is documentation-only planning, not Phase 2 approval, a new task dispatch,
parallel execution policy, provider/AI activation or deployment. The original
M0–M4 release labels are not repository phase IDs. Scope decisions, source-baseline
corrections and validation are recorded in the [integration report](docs/design/modern/INTEGRATION_REPORT.md).

### 2.2. MX / Finicity through Quiltt — Sandbox planning, 2026-12-08

The existing FOLLOWUP-QUILTT-MULTI-01 recorded enabled Sandbox configuration,
not full application support. The maintainer requested a detailed plan for both
upstreams: [MX / Finicity Sandbox plan](docs/implementation/phase-01/QUILTT_MX_FINICITY_SANDBOX_PLAN.md)
and [planning report](docs/implementation/phase-01/reports/QUILTT_MX_FINICITY_SANDBOX_PLANNING_REPORT.md).

Proposed sequence: verified Sandbox/config/rights contract; bounded adapter and
allowlist extension; hosted connect/discovery/lifecycle; canonical initial/history
and incremental import; per-upstream real Sandbox/DB/browser evidence; integration
handoff to P1-20/25/26. Existing Quiltt readers and canonical storage are reused.
MX Enrichment stays outside this bank-connectivity scope. Fallback readiness is
verified separately from individual MX and Finicity link/import success.

Prioritize this Phase1 extension before declaring either new upstream ready in
the app. Do not wait for Phase2 dashboards; coordinate the minimal history/status
views with P1-20. Independent current work remains eligible under advisory rules.
This planning addition creates no new hard edges, task IDs, denominator, task
completion or automatic phase blocker. Actual extension needs a reviewed bounded
assignment; Sandbox tests, worker/provider activation and deployment are separate.

### 2.3. Tenant-branded registration and enrollment — planning, 2026-12-08

The maintainer requested [PLAN-TENANT-REG-001](docs/implementation/phase-01/TENANT_REGISTRATION_PLAN.md):
published organization branding before login; email and phone registration/login;
Google, Apple and Facebook; explicit safe customer enrollment and recovery.
A tenant is an organization and isolation boundary, distinct from its customers'
financial workspaces. Brand, capabilities/dashboard presets and data permissions
are separate configurations; tenant administration gives no customer financial access.

Proposed delivery: Phase1 bounded identity extension A–G, first public brand/email/
enrollment, then phone and each social method, lifecycle and actual per-method E2E.
Coordinate P1-20/21/25/26. Phase2 supplies approved tenant dashboard presets through
the shared financial engine and CLASSIC/MODERN components. Do not postpone basic
enrollment to Phase6/8; production delivery and public launch remain Phase7/release gates.

Existing dev Keycloak registration does not prove email delivery, SMS, social login
or tenant enrollment. Full completion requires all five methods and the 24-case
matrix; a partial delivery is labeled by method. The [planning report](docs/implementation/phase-01/reports/TENANT_REGISTRATION_PLANNING_REPORT.md)
records evidence and open decisions, including Apple/SMS compatibility and delivery
ownership. Implementation baseline is proposed; no new task IDs, manifest edges,
completed states, provider setup, paid messages, public domains or deployment follow
from this documentation. Current independent work and accepted scope are preserved.

### 2.4. Tenant administration — planning, 2026-12-08

No full management console/API exists in the inspected source; current tenant
metadata/settings are read-only. [PLAN-TENANT-ADMIN-001](docs/implementation/phase-01/TENANT_ADMIN_PLAN.md)
proposes separate platform and own-tenant administrative capabilities: lifecycle,
first-admin invitation, brand draft/preview/publish/history, permitted capabilities,
registration policies and approved dashboard presets. Management metadata access
does not grant access to customer finances, secrets or global identity profiles.

Place the bounded control-plane/brand/capability foundation beside Phase1 enrollment
and P1-20/21/25/26; Phase2 supplies versioned widget/template management. Full
commercial partner portal/billing/custom domains remain separate. The A–F plan
has 20 TA cases, concurrency/RLS/audit/restore checks and independent phase/release
gates. [Planning report](docs/implementation/phase-01/reports/TENANT_ADMIN_MOCK_PLANNING_REPORT.md)
records the gap and preserves accepted task states; no console is implemented here.

**Operator dashboard stories, 2026-12-09:** [25 user stories](docs/design/PLATFORM_OPERATOR_DASHBOARD_USER_STORIES.md)
detail the main platform-operator overview: scoped tenant/status summaries, quick
actions, attention settings, recent changes, truthful readiness and partial errors.
Read-only overview and management action slices remain Phase1 planning; Phase2
template management is separate. These stories refine PLAN-TENANT-ADMIN-001 and
add no task IDs, authority or implementation completion. [Preparation report](docs/implementation/phase-01/reports/PLATFORM_OPERATOR_DASHBOARD_STORIES_REPORT.md).

Maintainer supported the original direction and requested personal pinned tenants,
saved filters, eligible issue assignment, in-progress and snooze states. Added
OPD-17–25 and [tenant statistics planning](docs/implementation/phase-01/TENANT_STATISTICS_PLAN.md):
client counts, explicit account-designation shares and proposed activation/activity/
connectivity metrics. Purpose/rights, small-cohort and repeated-release controls
precede customer-derived collection; aggregates do not create financial admin access
or become anonymous merely by removing names. Registry projections align with Phase1,
guarded account/activity analytics with Phase2; synthetic planning/testing can proceed.
[Extension report](docs/implementation/phase-01/reports/OPERATOR_WORKFLOW_STATISTICS_REPORT.md)
records workflow, data lifecycle and verification scope. No customer data is collected here.

**Product requirements accepted — 2026-12-09:** maintainer explicitly accepted
OPD-17–25 and their 36 acceptance criteria, as recorded in the [product decision](docs/design/OPERATOR_STORIES_17_25_ACCEPTANCE.md).
Use them for bounded W1 preferences, W2 issue assignment/work, W3 reminders,
W4 registry statistics and W5 guarded derived-statistics slices. Do not request
repeat product approval for unchanged accepted behavior; resolve only concrete
technical/data-rights departures and follow current task/phase/release policies.
This records product acceptance, not code completion, task dispatch or customer-data
activation; no manifest/task-state/denominator change. OPD-01–16 direction remains
endorsed without a new blanket criteria acceptance. [Tenant-admin stories TAD-01–16](docs/design/TENANT_ADMIN_USER_STORIES.md)
are the next discussion draft and are not accepted by the OPD decision.
[Acceptance/draft preparation report](docs/implementation/phase-01/reports/OPD_ACCEPTANCE_TENANT_STORIES_REPORT.md).

### 2.5. Mock-first registration development — planning, 2026-12-08

The maintainer explicitly requires development without external SMTP/email sender
or SMS provider. [PLAN-TENANT-REG-001 / mock delivery](docs/implementation/phase-01/REGISTRATION_MOCK_DELIVERY_PLAN.md)
adds L0 unit/contract and L1 real internal Keycloak/BFF/DB/browser flows using
isolated email/SMS capture, before L2 actual provider delivery and L3 release.
The [registration plan](docs/implementation/phase-01/TENANT_REGISTRATION_PLAN.md)
is updated to start with this path; missing provider credentials block only the
affected real delivery evidence, not independent mock/internal work.

Mock delivery keeps normal verification, expiry, rate limits, explicit enrollment
and financial authorization. A scoped test inbox supports manual/automated scenarios
with no outbound sends; it is not a tenant-admin feature. Release configuration
rejects mock/test issuers and inbox access; real errors never silently fall back
to mock. The 18 MR cases are additional evidence, not proof of real SMS/email or
social readiness. These remain proposed documentation additions: no new task IDs,
manifest edges/denominator, services, messages or deployments are created.

### 2.6. Tenant staff analysis access — maintainer amendment, 2026-12-09

Maintainer explicitly clarified that a Tenant Administrator reads **all authorized
customer accounts and all transactions** of its own tenant by role and delegates
separate Statistics Analyst, Account Reviewer and Transaction Analyst profiles.
Default transaction access was specifically confirmed; do not ask for it again.
Users accept a versioned analysis agreement at registration/onboarding; dedicated
analyst dashboards are separate from general platform/tenant administrative control.

[Access/role/agreement plan](docs/implementation/phase-01/TENANT_ANALYSIS_ACCESS_PLAN.md)
and [ADR-021 Proposed](docs/decisions/ADR-021-tenant-analysis-access.md) extend the old
Owner-only/admin-metadata target through explicit staff grants intersected with
customer/source/purpose authority, not RLS bypass or Owner impersonation. Platform
operators do not acquire blanket cross-tenant financial access. Agreement disclosure
must name identified human account/transaction reads, not only anonymous statistics.

Phase1 carries agreement/grants/role/RLS/API reconciliation, Phase2 the distinct
analytical workspaces, with TAA-01–16 integration/privacy/revocation evidence and
separate actual customer/provider/legal/release gates. Product direction is confirmed;
technical acceptance/source behavior remains unchanged until bounded verified work.
[TAD-01–16](docs/design/TENANT_ADMIN_USER_STORIES.md) and [TAN-01–08](docs/design/TENANT_ANALYST_USER_STORIES.md)
record updated/new discussion details. Accepted OPD sections/digests, completed tasks,
manifest/denominator and P1-17 continuation remain untouched. [Report](docs/implementation/phase-01/reports/TENANT_ANALYSIS_ACCESS_REPORT.md).

**Role navigation direction — 2026-12-09:** maintainer specified a left sidebar of
expandable role groups, own administrator dashboards first, then dashboards/tools
inside each tenant role. [NAV-01–08 contract](docs/design/ROLE_BASED_SIDEBAR.md),
TAD-17 and updated TAN-01 refine the shell without changing role assignment or
API/RLS authority. Tenant admin sees all tenant profiles; Platform Operator remains
a separately authorized context. General shell belongs beside Phase1 admin UI,
analytical destinations follow Phase2 readiness. [Report](docs/implementation/phase-01/reports/ROLE_BASED_SIDEBAR_REPORT.md).
No application/manifest/task-state change or implementation completion is claimed.

### 2.7. End-user product requirements — accepted, 2026-12-09

The maintainer explicitly accepted [USR-01–20](docs/design/END_USER_USER_STORIES.md)
and all 60 criteria as product requirements. The [acceptance record](docs/design/END_USER_REQUIREMENTS_ACCEPTANCE.md)
preserves authority, canonical section digests and staged developer handoff. Scope covers branded entry/authentication, explicit tenant analysis
agreement, own personal/household/business onboarding, read-only bank/account setup,
history/freshness/review, financial dashboards/contexts and data-access lifecycle.
They preserve confirmed own-tenant admin accounts+transactions visibility and scoped
analyst access; the customer sees clear agreement disclosure, not a false "only you"
promise. Staff role navigation does not become ordinary customer navigation.

Existing Phase1 registration/data/privacy contracts and Phase2 shared analytics/
Classic/Modern/recurring-calendar supply the core sequence. Phase3 evidence/tax
readiness, Phase4 advanced forecasting/Safe to Spend, Phase5 Copilot and Phase6
engagement remain later separate story blocks. USR requirements are accepted_product;
end-to-end code readiness is verified separately. U1 entry/auth/agreement, U2 bank/
account/history, U3 context/history/review, U4 dashboards/relationships/presentation,
U5 recurring planning and U6 cross-cutting privacy are bounded work-package labels,
not new task IDs or an implementation batch. Privacy applies from the first affected
slice. No repeat approval is required for unchanged accepted behavior; actual
technical/data-rights departures and independent phase/release conditions remain.
Manifest/task states, current P1-17 and denominator are unchanged; no customer/provider
activation. [Acceptance report](docs/implementation/phase-01/reports/END_USER_REQUIREMENTS_ACCEPTANCE_REPORT.md);
[original preparation report](docs/implementation/phase-01/reports/END_USER_STORIES_REPORT.md) remains historical.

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
| INFRA-REVIEW-01 | Separate infrastructure / collaboration | Review deployment and persistent customer progress portal, independent of AWS | Source80c5aa6 accepted for publication; deployed; final independent task acceptance pending; excluded from Phase0 denominator | Maintainer; [publication evidence](docs/implementation/review-environment/SOURCE_PUBLICATION_ACCEPTANCE.md) |
| CR-0001-PLAN | Phase0 checkpoint / downstream phases | Tenant-isolation reconciliation, targeted remediation and recovery | Foundational gate closed by maintainer; shared cutover separately gated | [Closure](docs/implementation/phase-00/CR-0001_CLOSURE.md); future task requirements retained |
| P0DOC-001 | Phase0/P0-04 | Propose consolidated product requirements/decision log when actual UI/product choices are made | Proposed; optional for current task | Maintainer/P0-04; revisit before UI/workspace flows; see P0-01 report |
| P0DOC-002 | Phase0/P0-11 | Consolidate compact-stack, privacy, provider and lifecycle risks | Delivered with accepted P0-11; actual isolation/consent races verified, no general production capacity claim | Maintainer/security; retain RISK-01–13 and qualified future gates |
| P0DOC-003 | Phase0/UI | Consolidate tokens/components/accessibility in [DESIGN_SYSTEM.md](docs/design/DESIGN_SYSTEM.md) | Document delivered with CLASSIC source/target distinction and supplied MODERN design; final visual identity and implementation remain provisional | Maintainer / next UI planning; preserve accepted financial/access contracts |
| PLAN-UI-MODERN-001 | Phase2 shared UI / CLASSIC and MODERN; later Phase3–5 capabilities | Shared components with CLASSIC; Present/Past after its first verified dashboard slice; [44-story integration plan](docs/design/modern/IMPLEMENTATION_PLAN.md) | Proposed implementation baseline; documentation integration explicitly requested 2026-12-07; independent planning review pending; no task states changed | Maintainer + UX/domain/pack owner; reconcile at P1-20 handoff and before Phase2 pack approval; [report](docs/design/modern/INTEGRATION_REPORT.md) |
| P0DOC-004 | Phase0/P0-06→07 | Propose docs/product/GLOSSARY.md for canonical workspace/source/attribution/permission vocabulary before financial semantics expand | Proposed; required current semantics already in workspace/source contract | Maintainer/P0-07; no new financial rule or implementation task authorized |
| PLAN-01-001 | Phase 1 | Reconcile tenant/config/source/worker contracts, provider capability evidence and consent/cursor/event ordering; prepare traceable pack | Authorized documentation run; provisional reconciliation and26-task draft prepared for planning review; no implementation approval | Maintainer; review P1-DEC-01–08 and pack, repeat delta at accepted Phase0 closure before execution |
| PLAN-P1-HISTORY-001 | Phase1 history/storage/sync | HIST-01 provider range/change contract; HIST-07 call/cost baseline; HIST-03 local reads; HIST-05/06 storage/erasure | Proposed supplied correction assessed in [P1-16 report](docs/implementation/phase-01/reports/P1-16_REPORT.md); no new task IDs, hard edges or execution approval | Provider owner: HIST-01 before range optimization; P1-19/20 local-read consumers; P1-21/25 privacy/storage before real data; P1-22 budgets; maintainer to authorize expanded research |
| PLAN-02-001 | Phase 2 | Preserve provisional currency/coverage/freshness/removal rules and deterministic analytics; reconcile after Phase1 canonical/event evidence | Phase0 N+2 lookahead recorded in P0-13; specification/pack approval still pending | Maintainer/planning run; Phase1 milestones or material contract changes |
| FOLLOWUP-P009-01 | Phase 1/provider approval | Resume provider comparison, FinGoal enrichment/business/webhook/refresh and cost/data-use-rights research | Deferred by maintainer acceptance of existing Phase0 Sandbox scope; capabilities/rights not inferred | Provider owner/maintainer; before affected P1-02/P1-03/P1-15 approval, expanded Sandbox capability, live/paid/customer-data use; carry into Phase0 closure |
| FOLLOWUP-SECRET-BASELINE-01 | CI / historical source metadata | Review4 existing generic-detector alerts: one marked synthetic fixture and3 independently rehashed public source digests; no new P1-10 findings | Further attention required; no scanner rule/threshold changed, no new credential exposure | Maintainer/CI owner; [P1-10 evidence](docs/implementation/phase-01/reports/P1-10_REPORT.md), before claiming full-history security green |
| FOLLOWUP-CI-PREVIEW-01 | CI tenant preview | Hosted identity scenarios pass; subsequent preview fails before browser scenarios on main b573271; investigate actual reusable-image inspection/tool compatibility and reproduce | Further attention required; no scenario claimed passing or assertions weakened | CI owner; [rollout receipt](docs/implementation/review-environment/P1-10_PUBLICATION_RECEIPT.md), before full browser-green claim |
| FOLLOWUP-QUILTT-MULTI-01 | Phase1 Quiltt Sandbox: MX / Finicity connectivity | [Detailed A–F plan](docs/implementation/phase-01/QUILTT_MX_FINICITY_SANDBOX_PLAN.md): scoped adapter/config, connect/discovery, canonical import, per-provider real E2E and separate fallback proof; coordinate P1-20/25/26 | Configuration receipt verified 2026-12-07; detailed planning delivered 2026-12-08, implementation baseline proposed; app/E2E still open; MX enrichment off and separate | Provider/domain + UI/QA + maintainer; before new-upstream app use and relevant integration readiness claim; [receipt](docs/providers/QUILTT_MULTI_AGGREGATOR_ASSESSMENT.md), [planning evidence](docs/implementation/phase-01/reports/QUILTT_MX_FINICITY_SANDBOX_PLANNING_REPORT.md) |
| PLAN-TENANT-REG-001 | Phase1 identity/enrollment; Phase2 tenant dashboards; Phase7 release | [A–G plan](docs/implementation/phase-01/TENANT_REGISTRATION_PLAN.md): five methods/enrollment/recovery, 24 TR cases; [mock-first delivery](docs/implementation/phase-01/REGISTRATION_MOCK_DELIVERY_PLAN.md), 18 MR cases before external email/SMS | Documentation delivered/extended 2026-12-08; implementation baseline proposed; L0/L1 need no external provider, actual delivery/social E2E still unverified | Identity/security + UX/QA + pack owner; bounded mock/identity scope before implementation, real provider evidence before affected readiness claim; [original report](docs/implementation/phase-01/reports/TENANT_REGISTRATION_PLANNING_REPORT.md), [extension report](docs/implementation/phase-01/reports/TENANT_ADMIN_MOCK_PLANNING_REPORT.md) |
| PLAN-TENANT-ADMIN-001 | Phase1 control plane/agreement/analysis grants; Phase2 dashboard workspaces | [Admin plan](docs/implementation/phase-01/TENANT_ADMIN_PLAN.md), accepted [OPD-17–25](docs/design/OPERATOR_STORIES_17_25_ACCEPTANCE.md); [own-tenant admin accounts+transactions + specialist roles](docs/implementation/phase-01/TENANT_ANALYSIS_ACCESS_PLAN.md), [TAD-01–16](docs/design/TENANT_ADMIN_USER_STORIES.md)/[TAN-01–08](docs/design/TENANT_ANALYST_USER_STORIES.md) | OPD criteria accepted_product; later tenant admin full accounts+transactions default explicitly confirmed 2026-12-09; technical ADR-021 Proposed, updated details draft, code not implemented | Product/identity/security/domain/UX; bounded analysis A–E and OPD W1–W5 under current protocol, no repeat product approval; [current report](docs/implementation/phase-01/reports/TENANT_ANALYSIS_ACCESS_REPORT.md), historical decisions retained |
| PLAN-03-001 | Phase 3 | Review provisional expense intelligence specification; later reconcile against Phase 1–2 and prepare pack | Proposed | Planning agent; Phase 1 lookahead, Phase 2 milestones |
| PLAN-04-001 | Phase 4 | Create first predictive intelligence specification; resolve Phase 2/4 boundary | Proposed | Planning agent; Phase 2 lookahead, or earlier material dependency change |
| PLAN-05-001 | Phase 5 | Create first AI Copilot specification with tool boundaries and evaluation gates | Proposed | Planning agent; Phase 3 lookahead |
| PLAN-06-001 | Phase 6 | Create first engagement/monetization specification with user protection and commercial assumptions | Proposed | Planning agent; Phase 4 lookahead |
| PLAN-07-001 | Phase 7 | Create first controlled beta readiness specification with security, provider, legal and operational gates | Proposed | Planning agent; Phase 5 lookahead; security work already begins in Phase 0 |
| PLAN-08-001 | Phase 8 | Create first expansion specification, conditional on beta evidence and product priorities | Proposed | Planning agent; Phase 6 lookahead; revisit after beta |

## 5. Maintenance and approval

Follow the Phase Planning Protocol for readiness definitions, thresholds, proposal handling, reconciliation and independent approval. Preserve phase task IDs and accepted evidence. A planning draft is not authorization to change code, provision infrastructure, access financial data or begin the next phase. Read-only status requests may identify stale roadmap fields but must not silently edit them. Where planning and code work conflict, keep the affected dependency blocked and request a decision. Do not block an unrelated current task merely because an optional later-phase proposal is pending.
