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
