# Multi-tenant architecture — foundational contract

**Status:** Accepted foundational scope through [ADR-014](../decisions/ADR-014-tenancy.md) and [maintainer approval](../implementation/phase-00/CR-0001_APPROVAL.md). Implementation remains staged and independently reviewed. Reconcile with actual implementation and approved ADRs before coding. All names and snippets below are illustrative, not a mandate to replace compatible code. Phase 0 uses synthetic data only.

## 1. Architecture and invariants

The 2026-12-08 [system administration boundary](../product/SYSTEM_ADMINISTRATION.md)
defines a separately authorized operations plane, with a [draft console plan](../implementation/SYSTEM_ADMINISTRATION_PLAN.md).
Environment/capability-scoped technical projections and incident workflow do not
create tenant membership or financial authority. A technical tenant registry must
use its own minimum-field contract, not wildcard tenant contexts, financial RLS
bypass or customer identifiers in telemetry. Infrastructure/database maintenance
is a separate trust boundary; product operators receive no shell or DB credentials.
No deployment or operational mutation is authorized by this documentation.

The 2026-12-08 [tenant administration decision](../product/TENANT_ADMINISTRATION.md)
adds approved product scope for participant, tenant-role, invitation and safe
organization-settings management. Its [delivery plan](../implementation/TENANT_ADMINISTRATION_PLAN.md)
remains draft. Administrative APIs must use current tenant-admin authority and
separate narrow writers/audit; they must not call financial Owner resolvers with
substituted identities or broaden source grants. Role loss and membership lifecycle
changes invalidate access without transferring ownership or deleting financial
facts. ADR-014 and the foundational financial/privacy invariants remain unchanged.

**2026-12-09 future staff-read extension:** [ADR-027](../decisions/ADR-027-tenant-staff-analysis-access.md)
approves the administrator-role default for all eligible accounts and transactions
of customers of the selected tenant, intersected with effective customer analysis
agreement and source/provider/purpose rights. Narrower specialist profiles are
delegated explicitly. Implement separate bounded staff readers with current-role
checks and real RLS, not an Owner identity substitute or widened ADR-021 recipient
projection. Platform authority stays separate. The Phase0 role table and current
Owner runtime below remain historical/current implementation descriptions;
they do not override this planned Phase2 authorization extension. Delivery:
[analysis plan](../implementation/phase-02/TENANT_ANALYSIS_ACCESS_PLAN.md).

```mermaid
flowchart TD
    ID[OIDC identity] --> CT[Verified tenant context]
    T[Tenant configuration] --> CT
    CT --> TM[Tenant membership and policy]
    TM --> WM[Workspace membership and explicit grants]
    WM --> API[Scoped financial services]
    API --> DB[PostgreSQL tenant-consistent constraints and RLS]
    API --> J[Scoped jobs and events]
    J --> P[Provider gateway namespace]
    T --> UI[Brand and feature configuration]
```

- Tenant is the contractual and isolation boundary for an organization's instance of the platform. Workspace is a financial context within one tenant; neither tenant membership nor branding implies financial access.
- User identity authenticates; verified tenant relationship authorizes participation; workspace roles and explicit grants authorize specific actions and objects. An identity may belong to multiple tenants, but each request has exactly one authorized tenant context. No cross-tenant data aggregation or automatic customer matching.
- Financial source facts, legal ownership, purpose, tax classification and allocations remain distinct. Tenant ID describes security scope, not the legal owner of money. No cross-tenant allocation, transfer match, grant, provider record link or shared financial object in the initial model.
- A feature flag is not authorization or consent. Server enforces entitlement, platform policy, phase availability, resource scope and purpose independently; fail closed. Read-only integrations remain mandatory.
- No bypass for first-party tenant, tenant admin, support, background jobs or internal API. Administrative operations and financial access are separately authorized. No production customer data in Phase 0 or review.

## 2. Conceptual entities and ownership

| Entity | Scope and constraints |
|---|---|
| `users` / `external_identities` | Global identity with unique verified issuer + subject (not email); sensitive profile fields minimized; audit existing OIDC mapping |
| `tenants` | Stable ID, slug, lifecycle (active/suspended/closed), display name; first-party tenant is explicit, not a null or magic bypass |
| `tenant_memberships` | Unique tenant/user pair, role and status; no implicit membership from email domain, login or branding |
| `tenant_settings` | Versioned safe brand tokens, configured feature keys; tenant ID, timestamps; no arbitrary executable content or raw secrets |
| `workspaces` | Non-null tenant ownership; stable existing ID preserved; unique `(tenant_id, id)` for compound references |
| `workspace_memberships`, `business_entities` | Tenant-consistent user relationship and workspace FKs; separate roles and entity metadata |
| `consents`, `connections`, provider profiles (when implemented) | Tenant, verified subject/authorized connection and purposes; external identifiers scoped to verified provider environment/configuration |
| `accounts`, `transactions`, `transaction_versions`, `transaction_allocations`, `classifications`, `balance_snapshots` | Inherit authoritative tenant from parent; compound tenant+object FKs for each parent and target; source identity remains scoped |
| `audit_events`, jobs, sync checkpoints, inbox/outbox (as implemented) | Tenant scope and minimal permitted metadata; distinguish platform-level operational events from tenant financial events |
| Future grants, exports, receipt files, forecasts, AI artifacts and insight records | Tenant ownership and effective user/workspace permissions; extend as implemented, not empty speculative tables |

Shared non-sensitive reference data (currency metadata, public category definitions) may be platform-scoped if documented and immutable or managed through privileged operations. Tenant-specific category overrides are scoped. Merchant catalog must not contain tenant-specific financial or user data. Avoid unnecessary duplicated tenant columns where a parent-derived policy is provably equivalent; prefer explicit tenant ownership on access roots and tenant-consistent constraints on financial relationships. Document exceptions and prove them with tests. Every financial row must have exactly one enforceable tenant, directly or via an unambiguous parent.

### Example relational constraints (illustrative)

```sql
-- Apply via reviewed Alembic migration using actual names and types.
-- Parent has UNIQUE (tenant_id, id).
FOREIGN KEY (tenant_id, account_id) REFERENCES accounts (tenant_id, id)
FOREIGN KEY (tenant_id, target_workspace_id) REFERENCES workspaces (tenant_id, id)
```

Include tenant scope in external identity unique constraints only alongside the actual provider namespace. Do not change deduplication semantics to infer identity by amount/date or merge records across tenants. Use unique compound references even with globally unique UUIDs, so a forged relationship fails at the database boundary.

## 3. Tenant resolution and authorization

1. Validate OIDC token issuer, audience, signature, expiration and existing identity mapping per accepted P0-05 design. Do not trust email or arbitrary client role claims.
2. Resolve requested tenant from approved host mapping, explicit tenant selection or a trusted server session. The host/route/header is a selector, not proof of access. In Phase 0 a simple authenticated selector or static synthetic host mapping is sufficient; no custom DNS required.
3. Confirm active tenant and membership in authoritative server-side data. Enforce session invalidation/revalidation after role change, revocation or suspension; switching tenant must not retain cached previous tenant data. A token with a mismatched tenant context is rejected.
4. Resolve workspace permissions, explicit grants, resource scope and consent; query only within verified tenant. Reject mismatches consistently without existence leaks. Default deny unsupported roles and operations.
5. Return minimal DTOs; do not expose another tenant's metadata via errors, counts, search, analytics, download links or logs.

Conceptual policy:

```text
allow = valid_identity
    AND active_tenant AND active_tenant_membership
    AND requested_resource.tenant == verified_tenant
    AND operation_is_supported AND entitlement_permits
    AND resource_role_or_explicit_grant_permits
    AND purpose_and_consent_permit_if_required
```

For platform-level administration use separate narrowly scoped routes, roles and service credentials; access tenant financial records only through separately approved support policy (not Phase 0). Tenant configuration access must not require broad financial database rights. Background tasks use narrowly scoped service principals with server-verified tenant and appropriate consent; never pretend to be an authorized end user.

| Role | Phase 0 behavior |
|---|---|
| Platform operator | Manage approved synthetic tenant configuration; no implicit financial read |
| Tenant admin | Own tenant metadata/configuration if implemented; no automatic access to customer finances |
| Tenant user | Access only granted financial workspaces; existing Owner semantics within tenant |
| Accountant/coach/support | Unsupported or explicitly scoped where already approved; default deny |
| Worker/service | Task-specific verified tenant and purpose, least privilege |

## 4. PostgreSQL row-level isolation

- Maintain both centralized application authorization and RLS defense in depth. Database migrations use separately controlled privileges; normal API and worker roles are not superuser, table owner or `BYPASSRLS` (force RLS where appropriate). Restrict ownership, grants and direct writes; review security-definer functions and views for privilege escalation.
- Establish a verified transaction-local tenant context plus principal/policy context required by the existing workspace security model. Use parameterized `set_config(..., true)` or an approved equivalent in the same transaction as protected queries. Missing/invalid context denies access; do not use a global default tenant for requests. Never concatenate untrusted values into SQL. Application-controlled RLS session variables are defense in depth, not an independent substitute for application authentication or protection against a compromised privileged process.
- Policies for SELECT/INSERT/UPDATE/DELETE require tenant consistency (`USING`/`WITH CHECK`) and existing role/ownership checks. Do not weaken existing workspace RLS. Prevent unauthorized reassignment of tenant ID at service and DB layers.
- Carefully bootstrap identity/membership lookup without exposing financial rows; use narrowly scoped identity queries or reviewed functions. Tenant selection does not itself authorize setting financial context.
- Test real PostgreSQL with actual runtime roles, including pool reuse after commit, rollback, exception and concurrent requests; ensure no missing context or stale session can reveal previous rows. Avoid session-wide SET. Test nested transactions and job reuse.
- Validate tenant-specific queries/indexes and unique/FK constraints; verify aggregate/list paths, views, migration behavior and service imports. ORM scoping alone is insufficient.

## 5. Non-database boundaries

| Surface | Mandatory control |
|---|---|
| API / OpenAPI | Verified server tenant context, scoped identifiers, no arbitrary `tenant_id` mass assignment; preserve compatible existing endpoints where possible |
| Frontend | Tenant-aware query keys, session invalidation and route guards; clear prior tenant state on switch; API is the security authority |
| Redis | Namespace tenant and permission-sensitive caches, locks and idempotency; purge/revalidate on grants changes |
| Celery / RabbitMQ | Verified tenant and correlation ID on jobs; recheck authorization/consent before writes; reject unknown/mismatched target; retry and DLQ isolated |
| Files / exports | Tenant-specific object paths and access checks; scoped expiring links; no tenant IDs as sole authorization |
| Webhooks | Verify signature and provider environment; resolve connection to tenant server-side; unknown or ambiguous mapping quarantined; never trust incoming tenant claim |
| Logs/metrics | Redacted data, controlled access, no high-cardinality customer labels; limited tenant usage metering only in authorized store |
| AI / forecasts | Scoped retrieval, prompts, tool calls, output caches and conversation history; no cross-tenant context/training by default; future-phase gate |
| Infrastructure | Restrict review to synthetic data; no new public hosts or identity-provider changes without infrastructure approval |

## 6. Provider abstraction contract (Phase 0–1)

Provider configuration reference should resolve tenant, environment, connector configuration, upstream account/credential namespace, enabled products and permitted purpose. Store only opaque secret references, not provider credentials in config rows. In Phase 0 support Mock Provider with at least two tenant contexts and independent records; defer external credentials and lifecycle calls to approved stages.

Provider profile mapping must not be assumed one profile per workspace, tenant or global user. Verify provider-specific identity, subject permissions and contractual scope before selecting mapping. Preserve original upstream identity and source revision. Prevent profile/session tokens scoped more broadly than customer authorization; if provider cannot isolate data appropriately, block use or select a safer integration. Disconnect/revoke/delete applies only to authorized scope; never remove another tenant's connection or data. Phase 1 must verify profile mapping, webhook routing, data lifecycle and partner data-use rights. No direct partner access to provider credentials or raw feeds.

## 7. Branding and entitlements (minimal Phase 0)

Support a small validated configuration (display name, logo reference to approved asset, design tokens, optional known feature keys). Default first-party branding must remain functional; demonstrate a second synthetic theme without code fork. Deny arbitrary HTML, JS, CSS, unsafe URLs or user-supplied identity issuer configuration. Do not fetch remote logos by default. Use safe defaults and existing frontend design conventions. Domain provisioning, DNS/TLS ownership verification, tenant self-service, custom email, partner SSO, billing and SDKs deferred. Feature keys must not grant financial access, activate unavailable features or enable lending. No broad configuration system required.

## 8. Migration strategy for an existing Phase 0

Use expand/backfill/validate/enforce/contract as appropriate to actual state; if no existing schema, implement directly in new migrations. Never edit previously applied migrations or destructively reset a shared database. Preserve existing primary keys, identities, source facts, balances and allocation revisions. Inspect migration heads and dependencies. First verify all existing records are synthetic/sandbox; if live/unknown data exists, stop and escalate before copying/migration. Establish an approved source-to-tenant mapping; map proven first-party synthetic legacy data to explicit first-party tenant only. Ambiguous rows stop the migration; never guess by email or company name. Create memberships from existing authorized relationships, not blanket grants. Verify row counts, amounts by currency, source identity and ownership before/after. Add composite constraints, backfill idempotently with checks, validate non-null and RLS, update service/API context and run full regressions. Plan for old/new app compatibility or an approved maintenance window; no unscoped compatibility fallback. Use a clean and representative legacy synthetic database; verify backup/restore and failure recovery. Use forward fix or restore from approved backup when downgrade is unsafe; do not imply irreversible data transformations can always roll back.

## 9. Release boundary and minimum implementation

Phase 0 acceptance requires an explicit first-party tenant and at least two independent tenant fixtures, authenticated tenant selection, tenant-consistent workspace and financial schema, safe configured brand seam, runtime isolation, audit trail and regression evidence. Reuse existing code; defer unrelated partner management UI, commercial billing, actual banking, lending, custom domains and cross-tenant portability. No change to actual network infrastructure is authorized by this proposal. For tests and task-specific deliverables see WHITE_LABEL_TASK_AMENDMENTS.md.
