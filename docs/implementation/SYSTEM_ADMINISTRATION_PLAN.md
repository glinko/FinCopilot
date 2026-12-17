# PLAN-SYSTEM-ADMIN-001 — system administration delivery plan

Date: 2026-12-08 (America/New_York)

Status: **Draft delivery plan; role boundary recorded, implementation not authorized.**

Source: [SYSTEM-ADMIN-2026-12-08](../product/SYSTEM_ADMINISTRATION.md).
Baseline: main `f3d792d42fc0a6e013b6046d7bdeccfa1443b96e`.
Evidence: [planning report](reports/SYSTEM_ADMINISTRATION_PLANNING_REPORT.md).

Accepted design input: [English dashboard overview and agent handoff](../design/mockups/README.md),
accepted by the maintainer on 2026-12-08, with [standalone preview](../design/mockups/role-dashboards.html).
SADM-01/02/03/05/06 must reconcile the System administrator screen with actual
contracts and verification. The accepted design keeps SADM-04 recovery controls
conditional; it does not grant execution, phase approval or a generic command API.

The maintainer authorized the [manual enrollment and incident procedure](../operations/PLATFORM_REGISTRY.md) on 2026-12-16 for isolated synthetic tests only. The [technical projection](phase-02/reports/P2-35_REPORT.md) and [incident service](phase-02/reports/P2-36_REPORT.md) do not enable repair actions or public monitoring.

Current task mapping: [Phase02 pack](phase-02/README.md). SADM-01/02 -> P2-35, SADM-03 -> P2-36, SADM-05/06 -> P2-37 and P2-23/24. SADM-04 stays conditional/deferred until a separate approved recovery-action catalogue.
The pack/checklist is prepared, not accepted for execution; further Phase03
documentation is deferred until Phase02 development. Historical future-pack
wording below means final reviewed mapping, not that no draft now exists.

## 1. Placement and handoff

Reuse P0-13's private synthetic telemetry and P1-22's observability/usage work.
P1-22 remains a bounded diagnostic/dashboard/runbook task: this plan does not
silently add incident writes, a global operator role, tenant lifecycle actions or
an action-execution gateway to it. Reconcile a separate system-console track
during Phase 2 planning, alongside tenant administration and financial dashboards.
The three surfaces share compatible components, not permissions or financial APIs.

SADM references below are **planning slices, not dispatched task IDs**. Keep
existing P1/P2 IDs, task states, accepted history and visible progress counts.
At reconciliation, pin current accepted source, review the pack and obtain the
existing phase/task execution authorization. A deliberately earlier independent
slice needs explicit assignment and verified interfaces; numerical sequencing
and unrelated follow-ups alone are not blockers under the advisory-dependency rule.

## 2. Reuse and required gaps

| Area | Reuse | Gap / constraint |
|---|---|---|
| Observation | Existing closed telemetry registry/events, local view, private monitoring definitions and P1-22 contracts when verified | Authenticated bounded read projection, explicit environment authority, timestamps and stale/unknown semantics; do not publish the private scrape listener |
| Identity | Existing verified identity, server-side session, Origin/CSRF and principal invalidation patterns | Separate operations enrollment/grants, assurance and revocation contracts; tenant or portal roles cannot grant operations access |
| Tenant operations | Existing tenant metadata/lifecycle roots | Narrow separately authorized technical registry; no participant directory, wildcard finance scope or identifier labels |
| Incident handling | Existing private maintainer triage/response process and runbooks | Minimal incident records, authorized-responder assignment, sanitized notes and protected audit; no invented on-call service or notifications |
| Usage | Measured calls and approved cost/budget contracts when actually verified | Distinguish measured calls, versioned estimates and invoices; define exact allowed summary fields |
| Recovery controls | Existing worker idempotency/scope/consent and separately authorized operational runbooks | Conditional reviewed action catalog/gateway; no arbitrary shell/SQL/URL or runtime credential access |
| UI | Existing shell, state/focus and generated-client conventions | English operations-only navigation, environment context, data/action states and no implicit role switching |

## 3. Proposed delivery slices

| Reference | Reviewable outcome | Concrete prerequisites and evidence |
|---|---|---|
| SADM-01 | Reconcile operations identity, scopes, read/action matrix and data contracts | Inspect accepted telemetry/P1-22, actual identity and runbooks; resolve section 4; prepare reviewed task mapping, migration/recovery and negative/race tests |
| SADM-02 | Read-only operations API/projections | SADM-01 read/identity contracts; minimum fields, bounded queries, safe correlation, technical tenant registry, cost provenance and freshness; no financial grants |
| SADM-03 | Minimal incident workflow and audit | SADM-01 workflow/retention contracts and actual environment/grant interfaces; acknowledge/assign/note/resolve/reopen with version conflicts and fresh authorization |
| SADM-04 | Conditional bounded operational actions | Explicitly approved catalog and scoped assignment; exact action/target authority, idempotency, current worker/source/consent proofs, critical-queue protection and truthful uncertain outcomes |
| SADM-05 | English system-administration console | Verified SADM-02/03 APIs; expose SADM-04 controls only when individually implemented/authorized; responsive accessible overview and protected scope invalidation |
| SADM-06 | Integrated synthetic verification and handoff | Intended source revisions; real database/identity/browser evidence, revocation races, financial-isolation regression, clean upgrade/recovery and documentation |

SADM-04 is conditional and must not block a useful read/incident console merely
because no mutation catalog has been approved. Record its disposition explicitly
when forming the pack; do not count conditional controls as completed or excluded
from a phase denominator without the applicable decision. Dependencies express
actual interfaces and do not authorize multi-task execution or self-acceptance.

## 4. Technical decisions before affected implementation

Owner: maintainer with security/identity/operations implementers. The role boundary
is recorded; the following details are draft, not newly granted infrastructure
authority:

- Operations-principal enrollment, issuer/subject mapping, permitted environments,
  scoped grants, revocation, session lifetime and authentication assurance/step-up.
  Do not infer a platform role from email/domain or reuse tenant_admin membership.
- Exact read-projection/registry fields, search/filter bounds, technical correlation
  access and cost/invoice summaries; no customer lookup via log or metric dimensions.
- Incident severity/status transitions, eligible responders, evidence/note controls,
  audit and retention. No external notification service, staffing commitment or SLA
  is selected by the plan.
- The optional action catalog: permitted diagnostic/job/queue/policy operations,
  targets, caps, version/idempotency keys, reversal, uncertainty, actual authorization
  and any existing change-approval requirements. Omit controls that lack a contract.
- Administrative incident/audit storage, minimum references, retention/cleanup and
  backup-recovery implications. Privileged identities/tokens never enter responses.
- Concrete routes, database roles/migrations and client contracts after inspection;
  generate the client from implemented OpenAPI. No arbitrary command executor,
  public metrics route, external collector or competing orchestration service.

Resolve routine compatible details under existing policy. Material changes to
access, exposure, budgets, providers, retention or deployment need their existing
maintainer decision; do not accept them through an operations-role label.

## 5. Required future acceptance evidence

This catalog describes tests to implement/run for the affected slices; no runtime
test result is claimed by this documentation run.

| Case | Required evidence |
|---|---|
| SADM-TEST-01 | Exact current operations/environment grants permit only their capability; tenant_admin, portal admin, ordinary user, revoked operator, wrong environment and forged scope are denied |
| SADM-TEST-02 | System administrator without independent financial grants cannot read accounts, transactions, balances, source/consent inventories, exports or hidden financial counts through direct or indirect paths |
| SADM-TEST-03 | Hostile tokens, emails, tenant/source IDs, SQL, bank payloads and exception text cannot enter technical events, dimensions, incident notes/exports or error responses; registry remains a separate allowlisted projection |
| SADM-TEST-04 | Incident writes preserve actual attribution, allowed transitions and revision ordering; responder assignment cannot grant authority; resolve/reopen never fabricates health or sends messages |
| SADM-TEST-05 | Privilege/environment revocation versus in-flight read/write/action and late responses has defined fail-closed outcomes; returned roles cannot revive old capabilities |
| SADM-TEST-06 | Conditional action authorization, allowlisted targets, replay/idempotency, retry caps, current worker/source/consent and both revoke/effect orderings hold; timeout/unknown outcome cannot duplicate an external effect |
| SADM-TEST-07 | Pausing/retrying/configuration cannot starve revocation/privacy/cleanup, bypass approved capacity/budget caps, enable paid refresh, release unavailable features or change financial semantics |
| SADM-TEST-08 | No arbitrary command/SQL/URL/file access, direct payload/writer access, public scrape exposure, backup export, impersonation or tenant/operations self-grant is introduced |
| SADM-TEST-09 | English desktop/mobile UI handles loading, partial, stale/unknown, empty, denied, conflict and uncertain outcomes; keyboard/focus and scope invalidation work; unavailable counts are not zero |
| SADM-TEST-10 | Real PostgreSQL privilege/RLS negatives, clean/nonempty upgrade and protected recovery, identity/browser integration and existing tenant/financial/privacy regressions pass at the intended revision |

## 6. Documentation and release

Update API/OpenAPI/client, operations grants, threat model, telemetry privacy,
classification/retention, incident/runbooks, recovery/migrations, UI routes and
task/manifest evidence with each implemented slice. Preserve the tenant-admin
decision and accepted ADRs. Independent phase acceptance, deployment, infrastructure
and customer-data/provider gates remain separate. No live permission, service,
scheduled automation or checklist payload is changed by this plan.

## Accepted Phase02 enrollment and near-term UI follow-up

[ADR-025](../decisions/ADR-025-phase-02-review-decisions.md) selects protected
manual platform-owner enrollment/revocation in Phase02. No product grant-management
UI is included in P2-35/37. Early Phase03 OPS-UI-01 adds that UI after P3-02 contract
reconciliation and accepted Phase02 authority; it needs explicit enrollment-manager
authority, assurance and recovery, not tenant/portal role inference. See the
[delivery register](FUTURE_ACCESS_AND_OPERATIONS_DELIVERY.md).

## Phase02 registration/management planning amendment

ADR-026 does not grant platform tenant-management writers to technical operations. P2-48 uses separately manually granted management authority; first tenant-admin bootstrap is not operations enrollment. OPS-UI-01 remains Phase03. P2-52 is independent phase closure.

See [ADR-026](../decisions/ADR-026-phase-02-registration-and-tenant-management.md). Implementation and release gates remain separate.
