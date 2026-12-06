# ADR-018 — Sandbox Connector browser boundary

Status: accepted for bounded P1-05 implementation. Maintainer selected option1,
Mock + Quiltt Sandbox, after the explicit alternatives at source169071b
(conversation reply `1`). This approves the design, not unfinished implementation,
live-customer rights, deployment or task acceptance.
P1-05 / existing P1-DEC-02/03; no production or customer-data right.

P1-04 deliberately exposes only a local one-use metadata lease. Quiltt's Connector
uses a real Profile-wide Session token. These are different capabilities; do not
silently pass the metadata lease to its SDK or reinterpret Phase0 consent.

## Recommended bounded P1-05 scope

Implement both the local Mock synthetic flow and optional Quiltt SANDBOX flow.
Before launching, display the actual provider/environment and minimal read-only
synthetic account/balance/transaction permissions, and require explicit per-attempt
`sandbox-connect-v1` authorization in addition to current Owner/tenant consent.
This grants no real bank/customer-data purpose or external enrichment permission.

For Quiltt browser exposure, use only a newly created independently owned context
whose actual remote Profile is verified empty and exclusively bound to the actor/
tenant/configuration. Deny shared, existing, unknown-coverage and subset-authorized
contexts. No profile-wide token to a partial member. No bank login credentials,
account numbers, SSN/EIN or payment capability is collected by FinCopilot.

The token is transient browser memory only, never URL, logs, storage, analytics or
general financial API input. SDK storage behavior must be checked and tested at a
pinned version before enablement. A backend-owned encrypted session reference in
existing protected storage permits server revocation on finish/cancel/expiry and
retry/recovery after restart. Retain only until verified revocation or actual
provider expiry, not indefinite history. This is an approved exception to P1-04's
metadata-only no-token-persistence boundary, scoped to revocation recovery only.

The local attempt expires after five minutes. This is not a claim that the
provider's token expires then. Revoke failures/unknown issuance remain explicit;
block new external sessions while cleanup cannot operate. No new VM, database,
public listener, paid tier or worker financial-processing authority is authorized.

Callbacks are untrusted hints. Bind opaque nonce, provider issuer, actor, tenant,
workspace, BFF generation, configuration/Profile generations, exact consent and
expiry. Backend independently queries the expected Profile's connection/accounts
before recording a verified result. Replay/substitution/current-scope loss fails
closed. Stage minimal verified IDs/status for P1-06; do not import facts, assign
ownership, infer deletion or enrich data in this task.

Default review deployment stays Mock/synthetic; real Quiltt needs an explicit
verified Sandbox configuration, cleanup capability and runtime enablement after
source review. Tests cover local browser/real PostgreSQL and fixed HTTP fixtures;
no fresh remote mutation is claimed without separately recorded actual evidence.

Alternative: deliver only Mock P1-05 now, retain this explicit Quiltt contract as
follow-up. Do not pretend the mock is a live Quiltt connection.

Evidence: [P1-04 contract](../architecture/PROVIDER_PROFILES.md),
[Quiltt React SDK](https://www.quiltt.dev/connector/sdk/react),
[official SDK interface](https://github.com/quiltt/quiltt-sdks/blob/main/packages/core/src/api/browser.ts),
[issuance semantics](https://www.quiltt.dev/authentication/issuing-session-tokens).
