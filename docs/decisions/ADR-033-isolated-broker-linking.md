# ADR-033 — Isolated identity broker and account linking

Status: accepted by the maintainer for the P2-44 disposable environment only.
Authority: [ADR-026](ADR-026-phase-02-registration-and-tenant-management.md)
and [credential revocation](ADR-031-sandbox-credential-revocation.md).

## Decision

Use the pinned Keycloak 26.8.2 OIDC broker with one synthetic upstream
realm in the same isolated instance. Keep the application issuer, BFF,
local subject and financial schema unchanged. Only the private test realm
has this method. No external account, real provider, customer contact,
new port, paid service, public button or shared installation.

Use a narrowly scoped first-party issuer extension in that fixture. A new
upstream identity must complete fresh upstream sign-in and explicit linking
with the existing local username and password. Never create, select or
merge an account using an email match. Cancel, failed proof, expired
state, wrong browser, duplicate or occupied subject must leave the
association unchanged. Bind the attempt to the owned realm, client,
browser transaction and provider. Enforce atomic uniqueness using the
issuer's federated identity store with a single-instance transaction
fence. Persist no upstream tokens. Require a fresh local password before
unlink and preserve an independently working local credential. Deny
removal from an account with only one broker method. Revoke existing
sessions on mutation. Require a new login after completion.

## Rationale and limits

The native [link action](https://github.com/keycloak/keycloak/blob/26.8.2/services/src/main/java/org/keycloak/broker/provider/IdpLinkAction.java)
requires account management scope. The [account resource](https://github.com/keycloak/keycloak/blob/26.8.2/services/src/main/java/org/keycloak/services/resources/account/LinkedAccountsResource.java)
checks remaining methods but cannot alone enforce this isolated policy.
Do not grant the BFF account management or expose side channels.
Use the existing session-removal listener and introspection, with
rollback on failure. Keep the existing independent password recovery path.
Destroy the run and associations on disposal. No production retention,
multi-node guarantee or hosted protocol readiness. A future real
broker needs separate issuer, operational and provider-specific review.

Rollback removes the owned run. Existing shared users and credentials
remain untouched.
