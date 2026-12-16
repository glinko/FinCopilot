# ADR-035 — Isolated Apple broker and key custody

Accepted by the maintainer 2026-12-16 under AGENTS.md §12. Applies only to P2-46.
[ADR-034](ADR-034-isolated-social-brokers.md) excludes Apple.
The [compatibility review](../architecture/APPLE_ADAPTER_COMPATIBILITY.md)
rejects installing the third-party adapter unchanged.

## Approved scope

Use an owned adapter built from reviewed source against the pinned Keycloak
26.8.2 distribution. Keep it exclusive to disposable synthetic verification.
Pin the issuer, developer group, client, alias and return address. Use two
distinct HTTPS sites routed on loopback only with ephemeral certificates
and a real browser. Require a one-use authorization code, bound state, nonce,
valid signature, audience, issuer and expiry. Reject duplicate parameters,
unexpected methods, stale sessions, cross-browser substitution and replay.
Bind the returning browser without weakening shared cookie policy. Treat the
first form's user data as untrusted. Ignore relay addresses for linking,
contact verification, recovery and membership. Retain the local proof,
revocation and explicit admission rules in ADR-033 and ADR-034.

Use ephemeral synthetic signing keys only. Keep private keys out of realm
exports, application configuration, diagnostics and persistent storage.
Use short-lived ES256 client assertions and test fail-closed signing loss,
expiry, rotation and unknown keys. No external identity requests, real Apple
credentials, shared issuer changes, public DNS, public listeners, paid services,
database changes or deployment. Destroy the isolated stack and keys at teardown.
Hosted validation remains SOCIAL-APPLE-L2 in Phase 3.
