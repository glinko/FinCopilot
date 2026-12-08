# System administration: role, data, actions and limits

Decision ID: SYSTEM-ADMIN-2026-12-08

Decision date: 2026-12-08 (America/New_York)

Status: **Role scope recorded on the maintainer's instruction; implementation pending.**

The maintainer requested the same documentation/planning treatment as tenant
administration: define the system administrator's available data, actions and
restrictions, entirely in English. This record establishes the operations-role
boundary; it does not accept an implementation, authorize live actions or approve
the draft technical delivery plan. English is required for its documentation,
dashboard labels, action confirmations, error messages and synthetic examples.

Authority: [ADR-014](../decisions/ADR-014-tenancy.md),
[access controls](../security/ACCESS_CONTROL.md),
[telemetry privacy](../security/TELEMETRY.md) and
[incident response](../security/INCIDENT_RESPONSE.md).
Delivery: [PLAN-SYSTEM-ADMIN-001](../implementation/SYSTEM_ADMINISTRATION_PLAN.md).

Accepted overview: [dashboard reference and implementation handoff](../design/mockups/README.md)
(maintainer acceptance, 2026-12-08); [standalone preview](../design/mockups/role-dashboards.html).
Use the System administrator example within this scope; its local incident
workflow does not execute repairs or grant financial/tenant authority.

## 1. Purpose and identity

The system administrator maintains platform availability and investigates
technical failures. This is a separately authorized **operations role**, not
`tenant_admin`, financial Owner, portal administrator, database superuser or host
root. `system administrator` is a product-role description; no existing token
claim, database role name or newly implemented permission enum is implied.

Every request requires a verified operations principal with current permission
for the exact environment, capability and target. Tenant membership is not an
operations grant. Conversely, operations access does not create tenant membership,
tenant administration, workspace access, source permission or consent. One person
may have multiple independently granted roles, but each surface uses its own
authority and clears protected state on principal/environment/scope change.

## 2. Data and action matrix

The following is the target capability boundary. Unless stated otherwise, the
console/API behind it is planned, not implemented.

| Area | Available data | Permitted role activity | Boundary |
|---|---|---|---|
| Service health | Environment, component/release identity, readiness/liveness observation and observation time | Inspect health, compare observations and open the applicable runbook | No secrets, raw host inventory, topology export or claim that a heartbeat proves financial-data freshness |
| Technical performance | Bounded request/error/latency metrics and queue age/backlog/consumer observations | Inspect aggregates and configured alert state | Preserve fixed low-cardinality labels; no user, tenant, source, merchant or amount dimensions in general telemetry |
| Technical events | Existing closed-field sanitized events and opaque technical correlation references | Investigate an authorized technical incident | No raw traces, SQL, request/response bodies, headers, cookies, tokens or broker payload viewer |
| Incident workflow | Technical symptom, severity, component/environment, sanitized notes, assigned authorized responder and status history | Acknowledge, assign to an eligible responder, record a sanitized note and resolve/reopen a technical incident | These workflow actions change incident records only; they do not execute a repair or send a message |
| Tenant operations registry | Minimum tenant reference/display name, administrative lifecycle state and technical service condition, if explicitly authorized | Inspect operational impact and request the applicable tenant-lifecycle runbook | A separate minimum-field projection is required; no participant directory, financial-workspace inventory, consent/source inventory or financial counts |
| Provider and worker operations | Sanitized adapter/environment condition, lag and failure codes, measured calls and existing queue summaries | Diagnose and prepare an approved recovery action | Provider tokens, bank facts, external Profile identifiers and raw job records remain hidden; source/consent gates are never replaced |
| Usage and budgets | Measured technical calls; separately identified approved/versioned estimates and authorized platform-provider invoice summaries, when actually available | Compare observations with approved budgets and request a policy change | Unknown cost remains unknown; request count is not an invoice or permission for paid refresh; customer financial reports are excluded |
| Operational controls | Only minimum parameters and outcomes for an explicitly approved action catalog | Execute a specifically granted diagnostic or bounded recovery action after its prerequisites pass | No generic execute/retry/configuration endpoint; section 3 controls and separate implementation authorization apply |
| Release and recovery status | Authorized revision/check/publication status and protected recovery-point verification metadata | Inspect status and prepare an authorized change/recovery request | No deployment, migration, backup download/restore or credential disclosure from the role alone |

The operations registry may compare permitted **technical** states across tenants.
This is not cross-tenant financial access or a multi-tenant financial query. Do not
build it by granting a tenant scope wildcard or bypassing financial RLS. Tenant
references are not new telemetry labels. Directory/contact fields and any invoice
summary need separate minimum-field contracts before exposure.

## 3. Actions requiring explicit operational authority

Incident workflow is distinct from actions that affect processing. The initial
read/incident console must not ship enabled repair controls merely because a
button appears in a mockup. Potential controls are **conditional candidates**:

| Candidate control | Required boundary before implementation or execution |
|---|---|
| Run a diagnostic/readiness check | Fixed local target and bounded work; no arbitrary URL, shell command, query or payload; no provider refresh or ingestion side effect |
| Retry an eligible failed job | Exact allowlisted job class/reference and environment, current worker/source/consent proofs, idempotency and bounded retry budget; ambiguity or external side-effect uncertainty fails closed |
| Pause/resume eligible processing | Explicit queue/service/tenant scope, bounded effect, actual permission and recorded reason; protect privacy/revocation/cleanup queues and approved critical capacity |
| Adjust an operational threshold/cooldown | Validated versioned policy within previously approved caps; no feature release, paid expansion, financial-semantic change or hidden source acquisition |
| Request a tenant lifecycle or security response | Separate approved tenant/identity incident workflow; no automatic tenant creation/suspension, global identity change, role assignment or financial-data access |

Settle and approve the exact catalog, scope, reversibility and action permissions
before coding these controls. Existing maintainer gates for deployment, exposure,
infrastructure, paid usage and material policy changes remain in force. This
planning decision is not permission to perform any of them now. An implemented
bounded operation may later run under its explicitly approved standing policy;
this document does not invent a second approval for every routine action.

Mutations require current server-side authority, Origin/CSRF protection for browser
requests, optimistic revision checks where applicable and atomic scope/revocation
ordering. Record the actual actor, target reference, sanitized reason, action,
outcome and time. Denials, timeouts and uncertain outcomes are explicit; never
report a repair as successful merely because a request was accepted. Revalidate
all financial/source/consent invariants at the actual worker effect and persistence.

## 4. Excluded authority

- No customer account/balance/transaction/merchant/category/allocation/financial
  report access; no hidden object counts, personal consent inventories or financial
  exports. Masking a bank payload does not make it an allowed technical event.
- No impersonation, login-as-user, consent on another person's behalf, source
  grants, account connection/repair/refresh on another user's authority, financial
  classification edits, ownership transfer or financial-data erasure.
- No automatic tenant-admin role, participant-directory permission, tenant-role
  writer or invitation capability. Use the separate [tenant administration
  contract](TENANT_ADMINISTRATION.md) with actual grants when separately applicable.
- No self-assignment of operations privileges, global role management, identity
  provider configuration, arbitrary security-audit search or disabling safeguards.
- No shell/SQL console, arbitrary file/log access, broker payload editing, direct
  database writes, secret retrieval or export of protected backups. Infrastructure
  custodians retain separate private authority; the UI does not inherit it.
- No bypass of tenant/source/RLS/consent, retention or revocation; no automatic
  data resurrection after restore. No money movement, live banking activation,
  external AI processing or production readiness claim.
- No automatic external notifications, provider support messages, public incident
  publication or customer contact. Existing communication authorization still applies.

## 5. Dashboard and English copy

Keep the operations console separate from tenant management and financial Today.
Show the selected authorized environment, observation time and stale/unknown states
on every overview; never offer a role selector that grants access.

| Area | Initial English labels |
|---|---|
| Context | `System administration`, `Environment`, `Synthetic review` |
| Overview | `Service health`, `API errors`, `Oldest queued job`, `Last observed` |
| Investigation | `Incidents`, `Technical events`, `Runbooks`, `Open incident` |
| Incident workflow | `Acknowledge`, `Assign responder`, `Add sanitized note`, `Resolve incident`, `Reopen incident` |
| Tenant metadata | `Tenant operations`, `Technical status`, `Lifecycle status` |
| Usage | `Measured calls`, `Estimated cost`, `Invoiced cost`, `Budget policy` |
| Conditional actions | `Review action`, `Required permission`, `Expected effect`, `Action outcome` |
| Recovery/release | `Release status`, `Recovery verification`, `Request change` |

Use fictional fixtures such as DEMO-042, Northstar Demo and Harbor Demo. Fixture
counts, timestamps, incident status and metrics must agree. Render loading, empty,
stale, unknown, denied, conflict, partial failure and uncertain action outcome.
Stale health cannot remain an unqualified green status; unavailable queue data is
unknown, not zero. Incident resolution does not fabricate fresh service health.
Keep technical durations/calls separate from durable effects and monetary totals.
Support keyboard/focus, screen readers, responsive views and non-color status cues.

## 6. Current implementation and gates

At inspected main `f3d792d42fc0a6e013b6046d7bdeccfa1443b96e`, P0-13 provides private
synthetic telemetry, a bounded local view, monitoring definitions and an
observability runbook. These do not establish an authenticated product operations
console, incident workflow API, tenant operations registry or mutation gateway.
The private metrics listener has no tenant authentication and must remain private.
That historical source predates P1-22 closure. At current planning baseline1120246,
P1-22 private usage/observability is completed and review publication4895818/schema0031
is verified. This still does not establish the separate product operations console;
its current task mapping is P2-35–37 in the Phase02 draft pack.

Reuse the verified observability substrate. Extend P1-22 only within its existing
diagnostic/usage scope; reconcile the separate console track during Phase 2
planning. Candidate write controls need their own reviewed catalog and explicit
implementation scope. Phase/pack acceptance, infrastructure and deployment gates
remain separate; this record changes no running permissions or checklist counts.

## Phase02 enrollment decision and Phase03 interface

[ADR-025](../decisions/ADR-025-phase-02-review-decisions.md) uses protected
platform-owner manual operations enrollment/revocation in Phase02. Early Phase03
OPS-UI-01 adds a grant-management interface after P3-02 and verified P2-35/37;
tenant/portal membership never supplies that authority. Finance/source access,
impersonation and arbitrary repair execution remain outside the role. See the
[delivery register](../implementation/FUTURE_ACCESS_AND_OPERATIONS_DELIVERY.md).

## Phase02 registration/management planning amendment

ADR-026 separates platform tenant management P2-48 from this technical operations role. An operations reader gains no tenant lifecycle/bootstrap or grant-management writer by inheritance. Protected manual enrollment remains Phase02; OPS-UI-01 remains early Phase03.

See [ADR-026](../decisions/ADR-026-phase-02-registration-and-tenant-management.md). Implementation and release gates remain separate.
