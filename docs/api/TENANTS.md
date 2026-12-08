# Tenant metadata and verified backend context — P0-03 / CR-0001

## Approved administration scope, not an implemented API

On 2026-12-08 the maintainer approved [tenant administration product scope](../product/TENANT_ADMINISTRATION.md).
Participant management, tenant-role changes, invitations and organization-settings
writes require their own contracts under [PLAN-TENANT-ADMIN-001](../implementation/TENANT_ADMINISTRATION_PLAN.md).
They do not exist as product routes at the inspected main baseline. Do not infer
endpoint names, generate client DTOs or grant broad table writes from this plan.
Existing metadata reads, selected-tenant/session checks and independent financial
permissions remain authoritative. A tenant-wide administrative history will need
its own minimum-field projection; the own-user audit API is not broadened here.

## Historical foundation and current route evidence

CR-0001 foundational acceptance is [closed](../implementation/phase-00/CR-0001_CLOSURE.md),
and current review publication4895818/schema0031 is [verified](../implementation/review-environment/P1-21-24_PUBLICATION.md).
References below to original07 deployment or then-pending independent acceptance
are historical staged-integration evidence. They do not override those current
records. Tenant administration write APIs remain planned in Phase02, not enabled
by this status clarification.

These are additive foundation contracts, tested on the isolated synthetic stack.
The shared VM application remains on the original P0-07 image/database; no partial
tenant deployment is allowed. [Approval](../implementation/phase-00/CR-0001_APPROVAL.md)
and [ADR-014](../decisions/ADR-014-tenancy.md) govern the staged integration.

## P0-05 session integration (current source)

GET eligible tenants remains a global authenticated chooser, with no enrollment.
Settings now require an explicit active **browser** tenant session and both
`X-Tenant-Id` (canonical UUID matching the path) and `X-Session-Generation`.
Bearer identity alone cannot select/read an active tenant; there is no service
identity/role/header/domain fallback. Missing/foreign/mismatched selection is404,
stale generation409, missing browser authentication401. Untrusted Host is400.
Duplicate/forged selectors never authorize another organization. No forwarded host
or tenant claim establishes membership. Independent DB checks/RLS still apply.

`GET /api/auth/session` returns user, CSRF, expiry, opaque `session_generation`
and nullable `active_tenant` with tenant/membership versions. Login leaves it null.
`POST /api/auth/tenant` accepts exactly `tenant_id` (UUID or null to clear) and
the expected `session_generation`; exact Origin and current X-CSRF-Token required.
It verifies DB membership/lifecycle, rotates generation/CSRF even when selecting
the same tenant, and preserves the session's remaining TTL. No enrollment write
or role assignment occurs. Unknown/suspended/revoked target is404. Old CSRF is403;
old generation with otherwise current proof is409. Re-read session after failure;
a timed-out request may have committed. Never blindly retry a selection.

Every selected operation verifies fresh active versions. Session revalidation
clears a revoked/suspended/version-changed selection and rotates proofs without
logging out the global identity. Old requests fail; a valid new selection must
be explicit. Session/logout/switch and scoped operations serialize with a
transaction-scoped advisory lock; row share locks hold membership validity through
transaction completion. Redis CAS retains TTL and cannot resurrect deleted records.
`browser_tenant_transaction` is the request seam for06/07, including its own DB
transaction: do not open a separate legacy user-only transaction inside it.

P0-06 workspace HTTP now requires this browser transaction and Owner permission;
see [workspace contract](WORKSPACES.md).0007 financial HTTP/writers now require
the same verified context and source permission; original financial assertions
run against current0007. See [financial contract](FINANCIAL_DOMAIN.md).
Independent07 acceptance and shared cutover remain gated.
See [identity runbook](../development/IDENTITY.md#cr-0001-active-tenant-sessions).

The remaining sections describe original P0-03 foundation behavior; the session
requirements above supersede its earlier auth-only settings route contract.

| Route | Contract |
|---|---|
| GET `/api/v1/tenants?limit=50&offset=0` |Authenticated caller's active eligible organization metadata only; bounded limit1–100/offset0–10000; no enrollment or combined financial scope |
| GET `/api/v1/tenants/{tenant_id}/settings` |Verify active membership and tenant from DB, hold row locks in the transaction, return safe brand/known feature metadata and tenant/membership/settings versions |

Foreign, revoked, suspended or unknown selectors return404 without metadata;
unauthenticated calls401. IDs/headers/hosts are not grants. There are no tenant,
membership or settings write routes. No implicit enrollment follows from sign-in,
email, domain, tenant admin role or the first-party slug. A caller with no memberships
gets an empty chooser, including when the first-party tenant exists.

Settings are display name, optional built-in `orbit` asset reference and three exact
hex color tokens matching existing first-party defaults. No arbitrary CSS/HTML/JS,
remote logo, URL, issuer or secret is accepted. The only known feature metadata key
is strict boolean `workspace_management`; unknown keys, including lending/AI/banking,
are rejected. Metadata is not permission, consent or release of a feature.

`tenancy.py` publishes immutable `TenantScope` and `VerifiedTenantTransaction`.
The manager takes an existing verified Principal and a typed explicit tenant UUID,
sets the actor GUC transaction-locally, calls the fixed DB membership verifier,
then binds tenant GUC. Missing selection never opens a transaction. Scope equality
includes actor/tenant and membership/tenant generations; expired transaction objects
cannot be reused. Revocation/suspension must serialize against held membership/
tenant share locks. Commit/rollback/error returns the connection with neither GUC.

The legacy `authorization.TenantTransaction` still means user/workspace context.
It is deliberately not an adapter/default for the new organization contract. P0-05
wires active BFF tenant switching/CSRF generations, P0-06 tenant workspace policies,
and P0-07 financial relationships/repositories/writers. Full WL-01–20 and hosted
tenant-switch evidence remain integration gates. Existing financial endpoints are
not newly declared tenant-aware. Do not expose the partial tenant stack to users.

OpenAPI/TypeScript are generated from actual code; no hand-written client DTOs.
See [backend runbook](../development/TENANT_FOUNDATION.md).

## Phase02 registration/management planning amendment

ADR-026 plans separate public published-brand/auth-intent and protected platform management/publication/enrollment surfaces in P2-38–51. Existing authenticated tenant settings remain protected and compatible. Exact routes/DTOs are defined/generated from implementation, not invented by this planning note.

See [ADR-026](../decisions/ADR-026-phase-02-registration-and-tenant-management.md). Implementation and release gates remain separate.
