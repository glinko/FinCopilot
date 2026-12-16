# ADR-034 — Provider-specific synthetic sign-in

Accepted by the maintainer 2026-12-16 under AGENTS.md §12 for the isolated test environment only.
Extends [ADR-033](ADR-033-isolated-broker-linking.md) solely for disposable
P2-45 and P2-47 verification. The [compatibility assessment](../implementation/phase-02/SOCIAL_INTEGRATION_PREPARATION.md)
explains why the hosted adapters cannot be pointed at the synthetic endpoints.

## Decision

Run one private provider at a time with immutable issuer, client, alias and
callback per run. Use the pinned native OIDC verifier for Google with signature,
issuer, audience, expiry, nonce, state and S256 checks. For Facebook use a
first-party OAuth broker in the disposable issuer. Check state, inspect the
short-lived token on a fixed authenticated backchannel, require an active
user token for the configured app and match the returned profile ID exactly.
Allow missing email or a declined email permission with a valid public profile.
Deny an incomplete identity, expired or revoked token, wrong app or mismatched ID.

Preserve the full case-sensitive opaque subject within its authority. Use
the local issuer and local subject for all application sessions. Keep both
fresh proofs, confirmation, concurrency protection, revocation and last-method
checks from ADR-033. No signup, identity selection, membership or access
from email, domain, profile or permission claims.

Keep public authentication methods unchanged. A linked customer who wants
to join a tenant must separately complete the password-only local journey,
verify local contact and explicitly confirm admission under current tenant
policy. Reject broker authentication on that journey before admission. Test
method substitution, stale policy and unverified contact as well as an eligible
join. If proof cannot be enforced, leave the join disabled and report the gap.

## Boundaries and rollback

Ephemeral credentials and synthetic users only. No provider traffic, shared
realm changes, hosted configuration, new published ports, secrets in logs,
persistent upstream tokens or application schema changes. Discard the owned
test stack and temporary credentials after verification. Retain the generic
broker regression. Apple, direct Plaid, load tests and hosted activation are
outside this decision.
