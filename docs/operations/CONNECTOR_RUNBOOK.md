# P1-05 current Sandbox extension

ADR-018 was accepted by maintainer option1 against169071b. The candidate now
includes Mock and opt-in Quiltt Sandbox code; the published review runtime remains
accepted e6686e1/p104_0013 with no provider activation. The Mock-only description
below is the earlier checkpoint. Current external flow and operations follow.

## Opt-in configuration (after independent source review)

No new secret is needed for Mock. Quiltt requires the existing authorized Sandbox
API key, verified Sandbox Environment/Mock-only Connector IDs, approved local
tenant/configuration UUIDs/reference, and two independently generated256-bit keys:
vault encryption and cleanup authorization. Never reuse API/BFF/vault/cleanup keys.
Keep them in an explicit native Linux operator file, mode0600, readable by API
UID10001. No symlink, relative path, world/group access or automatic .env discovery.
Do not place real values in source, logs, examples or command arguments.

The descriptor has these fields (all secret values are placeholders):

```json
{
  "tenant_id": "<approved-local-tenant-uuid>",
  "configuration_id": "<approved-local-provider-config-uuid>",
  "connector_id": "<verified-mock-only-connector>",
  "environment_id": "<verified-sandbox-environment>",
  "provider": {"reference": "<matching-config-reference>", "environment": "sandbox",
    "api_version": "2026-04-01", "api_key": "<protected-existing-sandbox-key>"},
  "vault_key": "<independent-random-64-lowercase-hex>",
  "cleanup_key": "<different-independent-random-64-lowercase-hex>"
}
```

An authorized operator must install the matching active quiltt/sandbox
provider_configurations row and sandbox_connector_controls row containing only
SHA256(cleanup_key UTF8) in capability_digest. Runtime direct DML is denied; no
request/page load activates a provider or creates this control. The narrow cleanup
function requires that256-bit configuration capability even without a user's
consent: it can recover one encrypted session for revocation, never read/import
financial records or impersonate an actor. Invalid/missing configuration/key or
cleanup failure prevents issuance. Keep both key files in approved encrypted
recovery storage; losing a vault key is not successful revocation/deletion.

Set SANDBOX_CONNECTOR_FILE to the explicit container path. The optional
infrastructure/compose/quiltt-sandbox.override.yaml demonstrates a read-only bind
and environment wiring; default scripts do not select it. No new service, port,
broker/worker activation or infrastructure is added. Enablement/deployment and
protected key provisioning remain separate from this implementation review. Before
external enablement run the new source through a live synthetic bank-link E2E,
including vendor-frame storage behavior and final callback/revoke verification;
fixture/static host-SDK evidence is not that live proof.

## Quiltt request and failure contract

GET /api/v1/connectors/quiltt is authenticated/current-tenant availability only.
POST same path requires strict confirmed=true and sandbox-connect-v1 in addition
to current BFF/Owner rights. It explicitly grants/reuses existing local synthetic
financial_data consent and records separate per-attempt Sandbox opt-in. No global
purpose is silently extended to real records or enrichment. The browser first
loads the exact SRI-pinned low-level SDK; see the SDK audit. It then requests one
independent Profile intent. Replays retain the same request UUID/nonce.

A durable SQL issuance claim precedes any upstream POST. Profile creation uses
P1-04 durable claim/reconcile-only-on-uncertainty rules. Known Session response is
AES-GCM sealed immediately, bound to tenant/config/Environment/attempt. Introspection
and an independently queried empty Profile are required before client disclosure.
Only a single exclusively authorized scope, no old metadata leases/source bindings,
unchanged tenant/membership/workspace/config/Profile/context versions, original
Owner-membership ID and current exact consent can receive the Profile-wide token.

Callbacks bind connector/profile/connection as hints; backend re-queries the
expected Profile. Only bounded MOCK connection/account IDs, kind and nullable
currency are staged; every account must belong to that expected connection.
No source amounts, balances, transactions, ownership attribution or enrichment are
imported. A SYNCING connection is not called financial-data ready.

POST /<attempt>/complete, /status and /cancel reuse current BFF/CSRF/nonce bindings.
Launch/complete have a40-second total network deadline and a local50-second outer
BFF idle guard; normal source/financial statement/lock/idle timeouts are unchanged.
SDK token clears on exit/scope loss/expiry; tenant rotation/logout additionally
withdraw old server-generation attempts. UI retains no token outside memory.
Cancel204 means local withdrawal and queued revocation, not upstream erase.
Finish queues revocation too. Five-minute attempt expiry is not provider expiry.

API lifespan cleanup checks every10s, leases one configured ciphertext for30s,
and performs bounded fixed-host revoke outside database locks. It rechecks scope,
Profile/config/consent generation/ownership/coverage for cleanup eligibility. Outcomes:
revoked after204; invalidated after pinned Auth rejects the known token401 (not
Profile deletion); provider_expired only when the encrypted Session expiry matches
stored metadata and has elapsed. Only then is ciphertext removed. Network403/5xx,
wrong key, tamper or failed persistence retain unresolved state and block new
issuance. No plaintext backup/log fallback. Recovery after restart uses the same
protected keys/claim, not a duplicate token POST.

If issuance timed out without a token, retain the durable uncertainty record;
never retry POST. It blocks new issuance for that config until an operator/provider-verified
resolution. The90060-second local bound constrains receipt capture and is not
proof of expiry for an unknown token. No automatic timeout clears uncertainty or
retries the POST. Profile reconciliation/repair must preserve the original owned
remote UUID; it cannot reuse another Profile or assume remote deletion. Server/DB outages can delay revocation; no instantaneous vendor-revoke
promise. Restore keys and rows together and run cleanup before enabling issuance.

## Schema and downstream work

Candidate p105_0015 appends after unaccepted p105_0014;13 accepted migration
fingerprints remain unchanged. Five new FORCE-RLS tables separate attempts,
minimal account identities, explicit user/cleanup audit, encrypted sessions and
operator-installed cleanup controls. Runtime cannot directly read sessions/controls
or mutate any of them. Definer paths are fixed and generation/claim/capability bound.
No human admin bypass; cleanup events explicitly have actor_kind=cleanup.

New config issuance is serialized with an advisory lock after Owner/consent locks,
then context/config/Profile/attempt locks. Cleanup leases sessions independently,
never acquires financial grants and runs network calls outside transactions.
No destructive downgrade. Before deployment require isolated clean/legacy upgrade/
restore evidence and a protected predecessor backup. P1-21 deletion order is events,
accounts, sessions, attempts/controls, then Profile scopes/parents; reconcile restored
revocations before access. Expiry is authorization, not an approved retention term.
P1-06 owns source attribution; do not activate provider financial writers here.

---

## Earlier Mock checkpoint (preserved)

# Connector — P1-05 local synthetic flow

Current executable adapter: Mock/synthetic only, on the P1-05 development branch.
Not deployed. Quiltt browser integration is pending the explicit
[ADR-018 decision](../decisions/ADR-018-sandbox-connector-boundary.md); there is no
Quiltt token, SDK, bank login or remote operation in this implementation.

## Operator and user path

Use an isolated synthetic database at candidate `p105_0014`, current BFF login,
selected tenant and an owned workspace. Accounts → Try an account connection →
select workspace → read permissions → explicitly check authorization → Connect
demo bank. The local modal verifies two synthetic account identities. Success
does not import canonical accounts, balances, transactions or enrichment, and does
not assign ownership. P1-06 consumes the staged identities through a reviewed
source mapping; the old financial demo remains a separate flow.

No secret or new environment variable is required for Mock. Default review runtime
remains accepted `e6686e1/p104_0013`; do not run this migration or enable an external
provider on that system as part of P1-05 review. Future Quiltt enablement requires
the actual pinned SDK/storage proof, approved client-token/consent contract,
protected credential/cleanup integration and independent source review.

## Attempt contract and failures

POST `/api/v1/connectors` requires workspace ID, random request UUID, random
32-byte hex nonce, `confirmed: true` (strict JSON boolean) and existing policy
`phase0-synthetic-v1`. This explicit action grants/reuses local synthetic financial
consent, then creates one idempotent independent Profile intent/attempt. Deployment,
callback and page load never grant consent. Synthetic-only configuration creation
is narrow: no credentials, external adapter, revoked configuration reactivation or
direct runtime DML. Request retries retain exactly the same in-memory intent.

POST `/{attempt_id}/complete`, `/status`, `/cancel` use a nonce in the body; each
request also carries current X-Tenant-Id, X-Session-Generation, Origin and CSRF.
No nonce is a URL query, log, durable browser storage value or general account API
input. The server stores purpose-separated SHA-256 digests of nonce and BFF
generation. Callback issuer/connection are hints: the server checks the expected
server-owned source with the Mock verification port, and a restricted SQL writer
independently checks the closed Mock catalogue before inserting staged IDs.

Attempts expire after five minutes. Status/finish recheck actor, source Owner,
current exact consent revision, tenant, BFF generation, context/configuration/
Profile generation and expiry. A verified attempt cannot be replayed. Cancel is
idempotent, permitted for the same actor/proofs even after consent loss or expiry,
and withdraws its local Profile context; it does not revoke the separate processing
consent, erase history or assert upstream disconnection. There is no remote bearer
capability to revoke in Mock. Reload/scope loss drops browser memory; an abandoned
attempt cannot finish without its proof and expires without external processing.

On a lost start response choose Retry same request. On lost completion choose
Check status before another action. Do not fabricate success, new account IDs or
another attempt to recover an uncertain mutation. For an expired attempt cancel,
then explicitly authorize a new attempt. After a login/tenant generation change,
start a fresh flow; prior callback results are discarded. Generic errors contain
no provider payload. No automatic retry of a provider mutation is installed.

## Schema, authorization, recovery and downstream work

`p105_0014` appends two empty tables after accepted `p104_0013`. All accepted
migration bytes and canonical financial writers remain unchanged. Runtime has
SELECT via FORCE RLS and exact source visibility; writes use fixed definer
functions with pinned search paths. Profile rows retain their prior no-direct-read
privilege: only a proof-checked narrow source lookup exposes metadata to the
server verification port. Audit events contain local targets/actions, no proofs,
external identities, tokens, callback bodies or financial facts.

Lock order follows P1-04: tenant → workspace/Owner → consent → context → config →
Profile → attempt; cancellation serializes context before attempt and reuses
profile withdrawal without requesting new financial access. Completion/staging
and audit commit atomically; finish/cancel races yield one terminal result.

No reverse destructive downgrade. Before adoption use an approved protected
synthetic predecessor backup and isolated clean/upgrade/recovery evidence. After
new history exists prefer forward repair; restore is a separate operational
approval. P1-21 must delete/export connector staging/attempts before their FK-linked
Profile scopes/consents/configuration parents and handle audit references/restored
revocations. Five-minute authorization expiry is not a data retention promise.

P1-06 owns attribution/discovery, P1-07 connection repair, P1-11 source sync,
P1-21 external purposes/retention/deletion and P1-22 quotas. No customer-data,
production, priced API, worker activation or external enrichment right is added.

Actual checks, failed runs and limits belong in the
[P1-05 report](../implementation/phase-01/reports/P1-05_REPORT.md). Browser fixture
tests demonstrate UI behavior; the separate real PostgreSQL/Redis BFF suite
demonstrates server isolation. Neither proves a live Quiltt bank connection.
## P1-07 repair purpose

Existing populated-Profile repair follows accepted ADR-019 and the separate
[lifecycle runbook](CONNECTION_LIFECYCLE_RUNBOOK.md). Initial connect retains
ADR-018 empty-Profile proof and original cancellation. Both purposes share durable
issuance/escrow/cleanup; the legacy empty_verified_at column denotes whole-inventory
readiness for repair, not emptiness. Repair cancellation does not revoke the
populated Profile. Apply current source generations and avoid replacing identity
when the vendor reconnect flow returns a different connection/account ID.


## P2-25 configured Quiltt upstream (2026-12-13)

The current protected provider descriptor accepts
`provider.expected_connectivity_origin`: `MOCK` (legacy default) or `PLAID`.
The matching provider configuration / server-owned receipt / canonical binding
must agree under additive0054. Use a distinct immutable configuration for a
Plaid source; do not relabel an existing Mock binding. Browser Start only pins
the displayed choice and never provides origin proof. Old clients omitting the
field retain Mock behavior; they cannot silently launch Plaid.

A Plaid-only owned Sandbox Connector is published with required balances and
transactions only. This is configuration evidence, not a hosted connection.
Current source and actual evidence are in [P2-25 report](../implementation/phase-02/reports/P2-25_REPORT.md).
The isolated live-test carrier and exact cleanup/recovery ordering are in
[P2-25 hosted run](P2-25_HOSTED_SANDBOX_RUN.md); do not activate shared review,
Production, another upstream, credential replacement or paid products from this
paragraph. The separate direct Plaid cleanup hold remains in force.
