# ADR-017 — Explicit synthetic Profile contexts and mediated sessions

Status: Accepted with P1-04 at ee51f48; maintainer «Принял. Задеплой и продолжай».
See [acceptance log](../implementation/phase-01/ACCEPTANCE_LOG.md).
Does not supersede ADR-014/016 or activate
provider financial processing. [Task](../implementation/phase-01/P1-04_PROFILES.md).

Create an explicit authorization-context UUID per user intent, tenant and protected
provider configuration. Its independently generated remote UUID is neither the
actor UUID nor a workspace UUID. Multiple contexts may exist for one workspace;
additional workspace scopes require their own actual Owner and consent checks.
No email matching, profile-per-workspace or cross-tenant reuse is inferred.

Reserve a durable idempotent intent before contacting the provider. Commit the
attempt claim before POST. On uncertain response, reconcile only by GET of its
exact reserved remote UUID; never automatically POST again. Record owned orphan
references without treating them as completed profile creation or deletion.

The P1-04 scope is synthetic Profile/session metadata only: no account linking,
financial queries/import, external enrichment or new consent purpose. Existing
Phase0 synthetic consent and tenant/source Owner checks remain. The explicit
Sandbox experiments authorize only synthetic test resources. New account/provider/
enrichment purposes, customer data and browser Connector exposure retain P1-05/21
review; no existing consent is reinterpreted as that authority.

Expose no Profile-wide bearer token to a browser or subset-authorized user. Issue
a local opaque, 120-second, actor/tenant/workspace/context-bound one-use lease.
Consumption resolves all external IDs server-side, rechecks exact consent and
configuration/profile/context generations, performs only a closed Profile identity
check, and revokes its temporary upstream session in a finally block. Upstream
expiry is reported truthfully, not rewritten to the shorter local lease lifetime.
No upstream token is persisted, logged, put in a URL or returned in a public DTO.

Local context revocation invalidates leases immediately and never claims upstream
Profile deletion. Revoke each session after use; failures are explicit and require
provider expiry/recovery rather than a fabricated successful revocation. Connector
tokens, full Profile coverage proof, remote deletion and financial lifecycle are
separate owning-task contracts. The new gateway registry is empty by default;
no deployed application integration or environment/key change is made by P1-04.

Sources checked for this design: [REST reference](https://www.quiltt.dev/api-reference/rest),
[issuance](https://www.quiltt.dev/authentication/issuing-session-tokens),
[token management](https://www.quiltt.dev/authentication/managing-session-tokens).
Current REST supports `userUuid`, environment identity and token introspection;
the standalone issuance guide has older examples. Keep the API version pinned.
