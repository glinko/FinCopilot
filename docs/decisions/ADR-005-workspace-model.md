# ADR-005 — Workspace ownership, authorization and RLS

Status: Proposed,2026-12-02; independent acceptance pending. P0-06 implements the
existing Phase0 workspace requirements, not a new sharing/product policy.

## Decision and alternatives

Use separate Personal/Household/Business workspace UUIDs, membership roles and
optional one-to-one Business metadata. Allow multiple business contexts without
a one-business assumption. Unified is a computed authorized ID set, never a
persisted owner or transaction store. Only Owner operations are enabled; every
unsupported delegated role/action denies by default. No invitations, deletion,
owner/type transfer, verified legal ownership or banking grants are introduced.

An immutable canonical owner and deferred FK to its unique Owner membership ensure
creation cannot commit a workspace without its Owner. Business metadata creation
shares the transaction. Business type FK prevents attaching legal/activity metadata
to a personal/household workspace; metadata remains explicitly unverified.

Central services authenticate first, bind principal UUID with transaction-local
set_config and apply membership+owner predicates to list/object/mutation/scope.
PostgreSQL ENABLE/FORCE RLS separately checks canonical ownership on every tenant
table. This avoids recursive membership policies/security-definer bypass functions.
Runtime has only required column privileges, no DDL/BYPASSRLS/maintenance membership.
Owner and role/type identifiers cannot be edited through runtime DML. A trusted
migration-owner maintenance policy supports reviewed migrations/fixtures; it is
never available to the app. SET LOCAL/explicit transaction teardown is tested on
the same pooled connection after commit and rollback.

RLS defends omitted query predicates; it cannot authenticate a malicious runtime
that can choose arbitrary SQL/GUC values. The trusted backend derives context only
from verified Principal, binds queries, never accepts user/owner/role SQL context
from browser input, and independently enforces service policies. Migration/table
owners remain trusted operators. No claim of protection from a compromised DB
administrator follows from FORCE RLS. Identity users stay a minimal separate
provisioning boundary; this task applies tenancy RLS to all three tenant tables.

Source access requires membership-derived permission for the source workspace and
inclusion in the current resolved scope. Attribution/allocation/destination access
is insufficient. No cross-scope sharing is implemented; future sharing needs an
explicit, purpose/minimum-field/revocable grant and new reviewed enforcement.
Household/Accountant membership cannot expose private accounts or their metadata.

## UX, concurrency and consequences

Creation is explicit, with synthetic development data and no automatic Owner grant
on sign-in. Selector lists authorized workspaces; selection stays in component
memory and is revalidated by the API. Settings PATCH requires the current version;
concurrent edits return409 rather than overwrite silently. Unknown/foreign IDs
both404. Bound projection sizes and pagination without treating them as a paid
business limit. Browser scope IDs are requests, never proof of access.

Use the existing cookie/CSRF/error/client conventions. No balances, provider,
banking, consent/share UI, accountant workflow or production tenancy is inferred.
Recovery is additive/forward-fix; destructive owner/membership removal is not an
automatic rollback. P0-07/10/11/15 and later-phase contracts must reuse this seam.

Primary PostgreSQL17 references: [RLS](https://www.postgresql.org/docs/17/ddl-rowsecurity.html),
[transaction-local settings](https://www.postgresql.org/docs/17/functions-admin.html#FUNCTIONS-ADMIN-SET).

## CR-0001 approved amendment — 2026-12-02

Tenant-related scope is amended by accepted [ADR-014](ADR-014-tenancy.md) and the [CR approval](../implementation/phase-00/CR-0001_APPROVAL.md). Preserve all compatible original decisions and historical Proposed/review status; this amendment does not self-accept implementations. Use explicit tenant plus existing permissions, additive migrations and reviewed cutover; no first-party fallback, implicit admin finance, cross-tenant links or infrastructure expansion.

## P0-06 CR-0001 implementation amendment

Current06 source implements ADR014 with immutable tenant roots/compound FKs and
lifetime-bound workspace scope, browser generation+fresh CSRF verification and
Owner permissions. Tenant membership status is checked at use, retained inactive
for history; it never grants foreign workspace access. Replace old policies instead
of adding permissive OR alternatives.0006 mapping must be complete and explicitly
reviewed, with existing tenant membership evidence and same-tenant financial links.
No historical IDs/fields/financial rows are rewritten. Six old financial writers
are revoked at runtime until07; HTTP501 remains. Legacy0005 tests are a separate
historical regression profile, not tenant finance acceptance. See current workspace
API/access/migration runbooks. Independent06 review remains pending.
