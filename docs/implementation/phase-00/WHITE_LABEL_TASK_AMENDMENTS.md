# Phase 0 task amendments — CR-0001

**Status:** Candidate additions to existing specs; approve after reconciliation. Do not reset manifest states. Original tests and acceptance criteria remain in force. All examples synthetic. Use actual names and accepted code contracts.

## 1. Impact matrix (all tasks)

| ID | Focus | Candidate change / expected evidence |
|---|---|---|
| P0-01 | Repository | Register change, docs map, persistent AGENTS gate; preserve accepted repo structure and baseline history. Usually documentation only. |
| P0-02 | Infrastructure | Check DB runtime/migration roles, isolated synthetic fixtures and env secrets; review network changes only if needed. No new VM or DNS required. |
| P0-03 | Backend | Verified request tenant context, centralized authorization interfaces, safe context lifecycle, scoped API/repositories; extend tests and generated client if affected. |
| P0-04 | Frontend | Tenant-aware session/query/cache keys, safe switching and configurable brand seam; preserve UI, no redesign or full partner console. |
| P0-05 | Identity | Verified issuer/subject; explicit tenant membership and active status; token/host mismatch denial, revocation and switch behavior. No email-based automatic membership. |
| P0-06 | Workspaces | Tenant ownership, compound references, tenant-scoped roles and grants, atomic creation, no cross-tenant Unified view, RLS. Migrate existing rows safely. |
| P0-07 | Financial domain | Tenant-consistent entities, external identity, allocation constraints, exact money, runtime isolation, migration and regression proof. Critical checkpoint. |
| P0-08 | Provider abstraction | Tenant-aware provider scope/config references, Mock isolation; no credential exposure, no cross-tenant deduplication. |
| P0-09 | Provider feasibility | Validate white-label and embedded contract rights, disclosure, namespaces, billing, separation, retention/deletion; record blockers, no assumption of approval. |
| P0-10 | Synthetic data | Two independent tenants plus first-party (first-party may be one of the two); same external IDs only in distinct valid namespaces; multi-membership identity; negative fixtures. |
| P0-11 | Security | Threat model, data classification, access matrix, consent, tenant isolation, support and offboarding threats; enforce early and review final scope per existing dependencies. |
| P0-12 | Workers | Verified tenant/purpose context on jobs, namespace locks/retries, clear DB context, deny unknown or mismatched targets. |
| P0-13 | Observability | Redacted logs, scoped audit events, prevent tenant metadata leaks, avoid personal labels; future tenant metering seam only. |
| P0-14 | CI/CD | Runtime-role PostgreSQL tests, tenant fixtures, clean and upgrade migration tests, security and cache/worker regression. Preserve existing pipeline; add gates. |
| P0-15 | Integration/demo | Two synthetic organizations, separate brand settings and financial history, correct first-party experience, deny cross-tenant requests. |
| P0-16 | Closure | Verify CR evidence, revised DoD, approved ADR and reports, all original gates and downstream planning. Do not assume Phase 1 authorized. |

## 2. Priority remediation requirements

### P0-03 — Backend Foundation

Audit middleware, DI, repositories and DB sessions. Define a verified tenant context contract derived from an authenticated principal and active membership, never solely from a header, URL, host or client payload. Use centralized checks before financial queries. Keep health/public endpoints minimal. Ensure exceptions, pool reuse and background contexts fail closed. Preserve current API versioning and error conventions; update contracts only if required. Deliver context contract, policy integration and tests for missing/mismatched context and non-leaking errors. No global request default tenant.

### P0-04 — Frontend Foundation

Audit authentication integration and workspace selector. Introduce small validated brand config if not present, tenant-aware cache keys and clear/invalidate on switch/logout/revocation. Prevent stale requests from rendering other tenant data; cancel or discard in-flight results on switch. Frontend guards are UX only; backend enforces all access. Preserve responsive design and existing UI. No custom domains, arbitrary CSS/scripts, billing UI or full management portal. Test two brands and switch after cached results.

### P0-05 — Identity & Authentication

Retain accepted OIDC implementation. Confirm stable issuer+subject identity; do not auto-link identities by email. Introduce or reuse explicit tenant membership and active tenant selection; allow multiple memberships only with explicit grants. Reject unknown/suspended tenants, revoked memberships and mismatches. Define service identity policy; admin roles cannot imply customer financial access. Update permission matrix and tests for multi-membership switching, forged selector, revocation, role escalation, unsupported delegated roles and stale session. Do not introduce custom authentication or live partner SSO.

### P0-06 — Workspace Management

Retain existing workspace and membership semantics. Scope every workspace and business entity to a tenant; ensure memberships refer to valid tenant users and workspace in that tenant. Create workspace and owner relationship atomically. Enforce same-tenant relationships in DB and app, not merely UI. Preserve household privacy, independent legal ownership, explicit financial grants and Unified projection inside one tenant. Test direct object/list/aggregate/write, membership escalation, pool reuse and cross-tenant references. Backfill only verified synthetic legacy data after approved plan; preserve IDs. Update schema, RLS and API docs.

### P0-07 — Financial Domain Model (mandatory)

Read original P0-07 and verified remediation reports before implementation. Ensure accounts, connections, transactions, versions, classifications, allocations and balances have exactly one authoritative tenant boundary with enforceable parent/target relationships. Source identity keys include verified provider environment/config and connection/account namespace; prevent duplicate import in that scope; permit coincident external IDs in independent legitimate namespaces. Reject cross-tenant allocation, transfer candidate, revision, account reference, owner reassignment and grant; preserve legal ownership and existing source facts. Exact minor units/Decimal, sign/currency rules, null balances and atomic allocation sums remain unchanged. Revisions invalidate inconsistent allocations, do not overwrite confirmed user interpretation. Use tenant-consistent foreign keys and scope all repositories; RLS with real runtime role. No global fallback, no cross-tenant linking, no live provider calls. Test fresh and upgraded schema, concurrency, data integrity and access; publish stable tenant-aware contracts for P0-08/10/12/15.

### P0-08 through P0-16 — follow-on obligations

Amend their existing specs before dispatch according to the impact matrix, including phase-specific test evidence. Do not add early final-acceptance dependencies that create cycles. Record later provider contract restrictions as actual blockers or approved sandbox exceptions, never as successful vendor validation. Phase 0 remains a synthetic foundation; commercial onboarding and lending are not deliverables.

## 3. Additional test catalog

Map each test to the existing task owner and the actual suite; retain these IDs in reports. Pending until actually executed. Tests requiring later functionality are assigned to that task, not claimed passed at P0-07.

| ID | Owner | Scenario and expected result |
|---|---|---|
| WL-01 | P0-03 | Request missing tenant context cannot read or mutate financial rows. |
| WL-02 | P0-05 | Forged tenant header/host/path or token mismatch denied; no metadata leak. |
| WL-03 | P0-05 | Same identity explicitly enrolled in A and B switches safely; no automatic combined visibility. |
| WL-04 | P0-05 | Suspended tenant/revoked membership and stale session denied. |
| WL-05 | P0-05/06 | Tenant admin cannot read customer accounts absent explicit scoped grant; no role escalation. |
| WL-06 | P0-06 | Workspace creation creates valid owner atomically in tenant; forged other-tenant parent rejected. |
| WL-07 | P0-06 | GET/list/search/count/aggregate/mutation for tenant B by tenant A denied without existence leak. |
| WL-08 | P0-06 | Unified view excludes unauthorized and all other-tenant workspaces. |
| WL-09 | P0-06/07 | PostgreSQL runtime role: direct select/write with wrong or missing tenant denied; verify WITH CHECK. |
| WL-10 | P0-03/06 | Pool reuse across A/B, commit/rollback/exception/concurrent transactions no context leak. |
| WL-11 | P0-07 | Direct DB cross-tenant account/transaction/version/classification/balance FK rejected. |
| WL-12 | P0-07 | Cross-tenant allocation rejected atomically; legitimate -120000 -> -90000/-30000 USD succeeds. |
| WL-13 | P0-07 | Same scoped external ID imported twice/concurrently produces one record; independent valid namespaces remain separate. |
| WL-14 | P0-07 | Attempt tenant reassignment/source fact rewrite rejected; revisions preserve provenance. |
| WL-15 | P0-07 | Same-tenant cross-workspace allocation without source grant does not grant access. |
| WL-16 | P0-07 | Invalid mixed-currency/sum/float/concurrent allocation rejected; null available balance remains unknown. |
| WL-17 | P0-06/07 | Clean migration and representative legacy upgrade preserve IDs, counts and totals by currency, existing allowed access. |
| WL-18 | P0-06/07 | Ambiguous ownership blocks migration; failure/retry and approved restore/forward recovery verified. |
| WL-19 | P0-04 | Tenant switch discards cached/in-flight prior tenant responses; two validated themes and first-party defaults. |
| WL-20 | P0-04/05 | Feature/branding flag cannot grant permission, enable unavailable function or inject executable content. |
| WL-21 | P0-08 | Mock provider uses isolated tenant configuration and scope; unknown/mismatched refs rejected. |
| WL-22 | P0-09 | Contract feasibility checklist distinguishes verified, unsupported and unknown rights; unresolved rights block live pilot. |
| WL-23 | P0-10 | Repeatable fixtures demonstrate A/B isolation and multi-membership without real customer data. |
| WL-24 | P0-12 | Wrong-tenant job rejected; context reset, retries and locks scoped; revoked consent stops writes. |
| WL-25 | P0-13 | Logs, metrics and audit do not reveal unauthorized customer or other tenant records. |
| WL-26 | P0-11/14 | Runtime DB roles not superuser/owner/BYPASSRLS; all applicable negative tests run in CI. |
| WL-27 | P0-15 | E2E two brands/accounts, legitimate scoped reads and denied cross-tenant attempts. |
| WL-28 | P0-16 | Closure validates new and original DoD, acceptance reports, migration evidence and Phase 1 handoff. |

## 4. Revised acceptance gates

- [ ] Tenant and Workspace distinct; explicit first-party tenant plus independent synthetic tenant(s).
- [ ] Approved identity/membership/authorization contract; no implicit customer financial access for tenant/platform admin.
- [ ] Tenant-consistent schema, stable identifiers, exact financial semantics and reviewed migration/rollback evidence.
- [ ] Required applicable tests WL-01–18 pass at P0-07 checkpoint, including real DB role and pool isolation. WL-19/20 also pass before P0-07 where frontend/identity changes are prerequisite; otherwise documented as approved pending scope with no unsafe exposed UI.
- [ ] Original affected task tests pass; reports and independent acceptance current for changed prerequisites.
- [ ] Remaining WL tests assigned to actual tasks; all mandatory tests pass at Phase 0 closure; no speculative functionality represented as implemented.
- [ ] Documentation, ADR, manifest and roadmap reflect approved changes; original evidence preserved.
- [ ] No live data, new partner access, commercial provider calls, lending or money movement introduced.
- [ ] Independent P0-07 acceptance and separate closure of change gate recorded; later phase still requires normal approval.

## CR-0001 approved amendment — 2026-12-02

The [maintainer-approved reconciliation0.1](CR-0001_APPROVAL.md) adopts foundational scope and integrates it into authoritative vision/Phase0–3/task specs and ADR-014. Original proposal text is retained as history. Commercial rights/features remain unapproved unless separately recorded; implementation/CR closure remain independently gated.
