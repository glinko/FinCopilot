# Explicit Profile lifecycle and mediated session contract

P1-04 review contract; [ADR-017 proposal](../decisions/ADR-017-provider-profile-sessions.md)
and [task evidence](../implementation/phase-01/reports/P1-04_REPORT.md).
Accepted tenant/source/consent invariants remain authoritative. No public API,
Connector, financial query/import or customer-data permission is introduced here.

## Identity and gateway

The existing `ProviderGateway.profile_manager(factory)` uses a separately keyed,
empty-by-default Profile registry. It does not weaken the existing Mock financial
gateway or infer a real Profile from its actor mapping. Registry keys are explicit
tenant/configuration UUIDs and validated adapter/environment/configuration-ref
metadata; the actual port must report matching metadata on registration and use.
Quiltt supports only the configured Sandbox Environment; no production fallback.

`provider_profile_contexts` records an explicit user intent with its own random
UUID, independently generated remote UUID, actor/tenant/configuration, pinned
configuration generation, idempotency request key, state and eventual internal
Profile row. The remote UUID is not a user/workspace UUID. Multiple contexts can
exist in one workspace, and an authorized context may serve explicitly authorized
workspaces. There is no automatic Profile-per-workspace or email-based identity.

`provider_profile_scopes` binds the context to each workspace and exact existing
synthetic financial consent ID/revision. Actual workspace Owner membership and
active tenant membership are independently required. Adding another workspace
requires its own explicit Owner/consent checks. Retrying a creation request for a
different workspace does not silently add that scope. Regranting consent cannot
replace a revoked scope snapshot or resurrect its old leases.

## Durable creation and recovery

1. `reserve` commits an idempotent local intent and its initial scope.
2. `profile_claim` changes reserved→creating and commits before any provider POST.
   Concurrency cannot claim the same intent twice.
3. With current authorization locked, send only the reserved random UUID to the
   configured provider. Verify returned identity, persist an explicit Profile and
   move to active in the protected transaction. Do not send email/name/metadata.
4. On failure after claiming, keep creating/uncertain. Subsequent create calls do
   not POST again. `reconcile` GETs only that intent's exact remote UUID and may
   complete its mapping if verified. A 404 after an ambiguous write does not prove
   the write will never complete; it is not permission to create another Profile.

If process cancellation, identity/consent revocation or a database failure prevents
recording uncertain, the already committed creating state and UUID still preserve
the recovery reference. No success or upstream deletion is inferred. Expired
authorization can prevent final mapping while an owned remote orphan exists;
retain its protected intent for P1-07/21 recovery. No generic retry/delete loop.

## Session leases and token boundary

`issue` returns only a local `ProfileLease(id, expires_at)`, never an external
Profile ID or bearer token. The DB sets its 120-second lifetime. It is bound to
actor, tenant, context, workspace, exact consent and context/configuration/Profile
generations. It is a one-use resource for the closed metadata identity-check
operation, not a Quiltt token and not input for the Connector SDK.

`consume` verifies current authorization, atomically consumes and commits the
lease before any upstream issuance. A second request, even after network failure,
cannot replay it. In a new protected transaction it verifies expiry and generations
again, resolves the external identity server-side, issues a temporary upstream
session for that exact existing Profile, introspects it, and revokes it in finally.
The result is only a local Profile identity/state receipt. No token is stored in
PostgreSQL, browser storage, URL, analytics or logs. No arbitrary callback or
financial query can be executed through this lease.

Upstream token expiry is retained and checked as returned; it is not shortened
by pretending the local lease TTL changes the provider's token. Known issued
tokens are revoked after checking; a malformed known token response is also
revoked when safely usable. If issuance times out before a token is received,
upstream issuance may still have occurred and cannot be confirmed revoked.
If revoke fails, consumption fails explicitly and remains consumed. Do not claim
successful cleanup; provider expiry/operator reconciliation remains necessary.

The Quiltt transport pins API version2026-04-01 and literal HTTPS hosts/routes,
does not follow redirects or trust environment proxies, uses a12-second request
deadline and bounded64KiB JSON, rejects duplicate keys/NaN/identity/environment/
expiry mismatches, and makes one attempt per operation. API-key introspection
must match the configured Environment ID and `SANDBOX` mode before create/get/
issuance. Returned token fields and introspection are checked, not unverified JWT
claims. This task tests the transport offline; no fresh external mutation or
live end-to-end contract pass is claimed.

## Revocation, privileges and audit

Local `revoke` requires current authenticated tenant/actor ownership of the context
and remains possible after processing consent is withdrawn. It revokes issued
leases and the local Profile state, terminally. It does not delete a provider
Profile, disconnect a bank, erase facts or revoke someone else's independent
authorization. It does not return financial data. The legacy consent policy and
bank/source namespace contracts are unchanged.

All three new tables FORCE RLS. Runtime DML is denied; fixed-path definer writers
perform actual tenant, Owner, current consent, source scope and generation checks.
Reads are current actor/source Owner/consent scoped; a tenant administrator or a
business allocation does not grant access. Identity/scope snapshots are immutable;
context and lease transitions reject resurrection. Minimal context/scope/session
audit events are transactional and contain only established audit references,
never tokens, external Profile IDs or request/response payloads.

Core lock order: verified tenant → workspace/Owner membership → processing consent
→ context → configuration → Profile → lease. Context UPDATE locks serialize its
creation/revocation/consumption. Authorization locks are held across the bounded
closed operation; a concurrent revocation waits or wins before any new call.
The creation attempt's durable claim and the lease's durable consumed state are
separate transactions, preserving uncertainty/replay protection after rollback.

## Migration and handoff

`p104_0013` appends after accepted `p108_0012`; prior migration bytes and all
canonical financial writers/facts remain. Accepted p108 bytes are pinned in the
existing immutable-migration baseline. Existing P1-08 tables are reused, not
replaced. New rows start empty. Protected synthetic clean/legacy upgrade/restore,
RLS/negative/concurrent tests are required; actual results belong in the report.
Downgrade fails closed; preserve new Profile/lease/audit history and use a reviewed
forward fix or protected restore. No shared database migration/deployment here.

P1-05 must separately integrate the actual Connector and review any browser token
scope/coverage proof. P1-06 owns account/source discovery, P1-07 lifecycle repair,
and P1-21 finer external processing purposes, scoped deletion/export, retention
and restored-revocation suppression. These metadata contexts authorize none of
that future financial processing. P1-22 owns priced quotas and operations policy.


## P1-05 original Mock consumer checkpoint (historical)

The Mock Connector reuses independent explicit Profile intents and exact scope/
consent generations; no user/workspace identity is reinterpreted as remote UUID.
A candidate proof-checked lookup returns only the expected source to the server
verification port without widening provider_profiles SELECT. Attempt/staged IDs
are separate from canonical accounts and imported facts. See the
[Connector contract/runbook](../operations/CONNECTOR_RUNBOOK.md). Real Quiltt
browser token/cleanup policy remains ADR-018 proposed, not silently inherited
from the metadata lease or this Mock implementation.


## P1-05 accepted ADR-018 consumer

Optional Sandbox Connector reuses ProfileRegistry/ProfileManager and independent
durable intents. Exact empty/exclusive source proof permits transient browser
capability; encrypted receipt is retained for revocation only. General metadata
leases still never expose tokens. New per-attempt purpose, private cleanup
control and audit are isolated from canonical financial source imports. Actual
Auth API omits a version header: body apiVersion is verified before issuance;
financial API still requires the pinned header and conflicting Auth headers fail.
See Connector runbook, SDK audit and source-bound P1-05 report.
## P1-07 bounded repair consumer

Accepted [ADR-019](../decisions/ADR-019-sandbox-repair-boundary.md) permits explicit
existing populated Sandbox Profile repair under full-inventory/source scope proof.
Initial P1-05 empty-Profile linking remains separate. Repair reuses durable issuance
and encrypted revocation escrow, never a general metadata lease. Cancel withdraws
only the repair attempt/token; populated Profile/history remains. Pinned exact
identities and generations prevent stale restoration or implicit provider cutover.
See [lifecycle contract](CONNECTION_LIFECYCLE.md) and operations runbook.
