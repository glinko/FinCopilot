# Workspace authorization and source privacy

The 2026-12-08 [end-user context matrix](../product/END_USER_ACCESS.md) documents
Personal, Household, Business and Unified without expanding the current Owner
source boundary or the exact ADR-021/022 recipient exception below. Household
membership/joint ownership and Business attribution do not authorize private
sources. Unified is a same-tenant computed selection, never another owner or a
cross-context write grant. New shared access, roles and projection fields require
their own approved contracts under the [draft plan](../implementation/END_USER_ACCESS_PLAN.md).
The source-bound historical table and later narrow exception remain evidence.

Current tenant scope follows [ADR-014](../decisions/ADR-014-tenancy.md), accepted
[CR-0001 closure](../implementation/phase-00/CR-0001_CLOSURE.md) and current
[review publication](../implementation/review-environment/P1-21-24_PUBLICATION.md).
The following foundation06 table/implementation narrative is historical, with
later narrow recipient/privacy exceptions explicitly retained below; it is not a
claim that the accepted tenant foundation still awaits review or deployment.

| Actor | Read/create own workspace | Read/patch someone else's workspace | Cross-tenant | Source sharing |
|---|---|---|---|---|
| Active tenant member with Owner membership | Yes; create Owner atomically | Deny404 | Deny404 | Not implemented |
| Tenant/platform admin without workspace permission | Own creations only | Deny404 | Deny404 | Not granted |
| Workspace Admin/Member/Accountant/Viewer | Unsupported/deny | Deny | Deny | Not granted |
| No/revoked membership or suspended/closed tenant | Deny | Deny | Deny | Deny |

`workspace_authorization.py` accepts only lifetime-bound VerifiedTenantTransaction
from the005 browser transaction (or explicit verified internal transaction in tests).
Legacy `authorization.py` remains solely the quarantined07 financial baseline;
it is not an adapter, default tenant or production workspace path. Global issuer/sub
identity, tenant participation, workspace permission and consent remain independent.

The browser transaction serializes each opaque session with a PostgreSQL advisory
transaction lock, rereads encrypted Redis data, checks exact selector/generation,
revalidates active tenant/member versions and holds share locks through commit.
Writes recheck fresh CSRF under that lock. Revocation either precedes verification
and denies, or waits for the earlier authorized operation to finish; it cannot
complete before a later unauthorized write commits. Switch/logout ordering is the
same. Global auth/JWKS/revocation remain global. No bearer financial fallback.

Services explicitly constrain tenant+actor and require canonical Owner membership.
WorkspaceScope includes the entire verified tenant scope; a scope from A is invalid
in B even for the same actor, and is invalid after its transaction lifetime ends.
Unified lists only this tenant's permitted IDs. Source authorization requires the
canonical source workspace in that scope; attribution/destination/household or an
administrative role never substitutes for it. No sharing grants/consent are added.

New0006 adds immutable NOT NULL tenant roots to workspaces, memberships and business
entities; compound FKs join tenant/workspace, tenant/user participation, deferred
canonical Owner and business type. An inactive tenant membership is retained as
historical evidence, with active status checked at use; FK status does not obstruct
revocation or grant access. Existing UUIDs, owner/type, settings versions, one-Owner
unique index and old constraints remain. Runtime cannot edit roots/owner/type/roles,
delete rows or execute trigger helpers. Business metadata is unverified.

Replace old Owner policies, rather than OR-combine a permissive tenant policy.
ENABLE/FORCE RLS and least-privilege column grants remain under the non-superuser,
non-owner, non-BYPASSRLS app role. Missing/malformed tenant or inactive membership
returns no rows. Pooled transaction-local GUCs clear after commit/rollback/error.
App-controlled GUCs are defense in depth, not protection from a compromised trusted
runtime or database owner. Trusted migration maintenance is never a product role.

All eight old financial SELECT policies pass through the tenant-scoped workspace
RLS root. Direct app financial writes remain revoked, and0006 additionally revokes
EXECUTE on the six old SECURITY DEFINER writers.0007 replaces the writers and
repository, adds financial compound tenant references and explicit namespaces,
and scopes HTTP by browser generation/CSRF and source permission. Old two-argument
connection entry point is removed. Current0007 original/WL/recovery tests establish
implementation evidence only; independent07 acceptance remains pending.

Frontend stores workspace state only under tenant+actor+server generation/version
and local scope epoch. Tenant changes unmount the provider/drafts, abort reads,
discard late results and prevent late mutation navigation. Fresh session proof is
checked before mutation; DTO tenant mismatch rejects. Server checks remain decisive.
No credentials/choices are persisted in browser storage. Timeout recovery is reload
before retry; creation has no idempotency contract. Metadata may not authorize money.

Review-portal refresh remediation separates a routine request epoch from scope
identity: bounded healthy rechecks retain the exact scope object only when actor,
server generation, tenant/member/settings versions and validated configuration
are unchanged. Workspace grants still refresh after session verification; ready
content and selection remain mounted during routine reads. Explicit tenant or
workspace selection, changed proof, denial/error or timeout clears the applicable
state; old responses cannot restore a revoked scope. Server mutation proofs and
tenant/source authorization are unchanged. See the
[follow-up evidence](../implementation/review-environment/reports/INFRA-REVIEW-01_REFRESH_FIX.md)
for this candidate's verification and separate acceptance status.

See [migration/recovery runbook](../development/WORKSPACES.md), [API](../api/WORKSPACES.md),
and [06 report](../implementation/phase-00/reports/P0-06_CR-0001_REMEDIATION.md).

## P1-17 narrow Accountant projection exception

The generic Owner-only table above still governs metadata and original source
finance. Accepted [ADR-021](../decisions/ADR-021-limited-business-projection.md)
adds only a separately granted internal synthetic business projection to one
existing same-tenant Accountant. Membership alone reveals nothing. Fixed allowlist
read/list cannot expose personal account IDs/balance/history or hidden counts.
No role-management/invitation/source-sharing or accountant writer is introduced.
ADR-022 adds the bounded recipient API/UI; accepted ADR-023 separately permits a
protected eight-field recipient privacy export. That is not source-bank access,
a general export writer on the financial share page or a broader field grant.
