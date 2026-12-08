# Workspace API

The [end-user context contract](../product/END_USER_ACCESS.md), dated 2026-12-08,
documents Personal/Household/Business and computed Unified semantics. It creates
no new workspace role, sharing writer or route. Current metadata/Owner scope
resolution does not grant financial-data consent; recipient shares use their
separate ADR-021/022 route without requiring source ownership. Unified writes must
resolve an exact authorized resource through an existing action contract; no
wildcard tenant, stored Unified workspace or bulk permission is introduced.

Current authorization remains tenant-isolated Owner operations plus the explicit
ADR-021/022/023 projection/privacy exceptions, not general delegated workspace access.
The foundation06/original07 review statements below are historical; CR-0001 is
[closed](../implementation/phase-00/CR-0001_CLOSURE.md) and review publication4895818/
schema0031 is [verified](../implementation/review-environment/P1-21-24_PUBLICATION.md).
Partial tenant deployment remains prohibited.
See [tenant session protocol](TENANTS.md) and [access policy](../security/WORKSPACE_ACCESS.md).

Every workspace request requires the opaque `fc_session` cookie, exactly one
canonical `X-Tenant-Id` UUID matching the active server selection, and exactly one
current `X-Session-Generation`. Global bearer identity alone is insufficient (401).
POST/PATCH additionally require canonical Origin and fresh `X-CSRF-Token`; both the
session proof and CSRF are rechecked under the session transaction lock. Tenant
selection is explicit through POST `/api/auth/tenant`, never implicit/default.

| Endpoint | Result |
|---|---|
| GET `/api/v1/workspaces?limit=50&offset=0` | Own Owner spaces in this tenant only, deterministic created_at/UUID order; limit1–100, offset0–10000, has_more |
| POST `/api/v1/workspaces` |201 workspace+Owner+optional business entity atomically |
| POST `/api/v1/workspaces/pair` |201 Personal and Business workspaces in one tenant transaction; both Owner memberships or neither |
| GET `/api/v1/workspaces/{workspace_id}` |200 own same-tenant workspace; missing/foreign404 |
| PATCH `/api/v1/workspaces/{workspace_id}` |200 settings with required positive version; stale409 |
| GET `/api/v1/workspaces/scope?mode=workspace&workspace_id=UUID` | Exactly one freshly authorized ID |
| GET `/api/v1/workspaces/scope?mode=unified` | Computed Owner ID set within this tenant, bounded100 |
| GET scope with repeated `workspace_id` | Explicit subset; any unauthorized ID rejects whole request404 |

Workspace DTO adds `tenant_id`; scope DTO includes `tenant_id`, mode and IDs.
Tenant is derived from the verified transaction, never writable request JSON.
Create accepts printable name1–100, personal/household/business type, optional
business metadata for business only. Server assigns IDs and Owner membership.
Owner/role/tenant/verification/identity fields in bodies reject422. Business accepts
optional legal_name and entity_type unknown/sole_proprietorship/llc/corporation/
partnership/other; verification stays unverified. No EIN/SSN or banking identifiers.

PATCH preserves ID, tenant, owner/type and ownership semantics. It requires version
and changes to name and/or business metadata; explicit legal_name:null clears it.
Concurrent edits return409 preserving earlier valid state. POST is not idempotent:
a timeout can have committed, so reload before retrying. Duplicate names allowed.

P0-15 onboarding adds `POST /api/v1/workspaces/pair`. The body has `personal`
and `business` `WorkspaceCreate` objects with those exact types; a Household
entry or extra fields returns422 before any write. Both workspaces, Owner
memberships and optional business entity commit together, or the verified
tenant transaction rolls back. CSRF and session/tenant proofs are identical
to single-workspace creation. A timeout may still have committed; reload
before retrying.

Missing/invalid/mismatched tenant selector404, stale generation409, invalid CSRF403,
invalid JSON/extra fields422, unavailable dependencies503, no identity401. Errors
are sanitized and reveal no foreign names/counts. Tenant admin and feature metadata
grant no foreign workspace access. Delegated Admin/Member/Accountant/Viewer deny.
Unified never persists ownership or spans tenants. Allocation is not source access.

Historical0007 introduced the same browser/Owner boundary for finance and replaced
scoped SQL writers, dropping the old unscoped connection overload. See the
[financial contract](FINANCIAL_DOMAIN.md). Independent07 acceptance and foundational
closure are recorded in CR-0001_CLOSURE; they are not pending current gates.
Use the generated [OpenAPI](openapi.json) / TypeScript client for exact contracts.
