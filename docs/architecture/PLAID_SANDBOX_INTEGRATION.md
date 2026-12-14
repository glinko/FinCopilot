# Direct Plaid Sandbox integration — P2-25

Current scope: default-off transport, volatile complete-update staging, credential
kernel and pure bank-field normalization. [ADR-030](../decisions/ADR-030-sandbox-plaid-item-custody.md)
was explicitly accepted for Sandbox on 2026-12-13. These modules are not yet
registered in the application, a durable SQL store or an operational worker.
[Task evidence](../implementation/phase-02/reports/P2-25_REPORT.md) is authoritative
for actual source-bound results and the remaining hosted/application work.

## Implemented boundaries

- `providers/plaid.py` uses the installed HTTP transport with fixed Sandbox
  origin, API2020-09-14, exact minimal request shapes and Transactions only.
  No environment proxies, redirect following, Auth/Identity/account numbers,
  enrichment, paid refresh or caller-selected endpoint. Enablement defaults off.
  Provider bodies are bounded and decoded with exact Decimal/integer semantics;
  duplicate JSON keys, nonfinite values and malformed shapes fail closed.
  Exceptions expose closed local categories, never response text or identifiers.
- Link creation/get/exchange are server-only transport primitives. The Link user
  reference must be a server-owned opaque attempt pseudonym, not contact PII or a
  caller-selected canonical identity. A callback remains a hint, not proof of an
  authorized Item. Parsing an empty Link result does not prove that the account
  has non-Hosted-Link events enabled. No Link browser handler is currently wired.
- `stage_update` buffers all added/modified/removed pages from the original
  committed cursor. A pagination mutation discards the entire volatile batch and
  restarts from that cursor, within fixed page/row/restart/deadline bounds.
  Conflicting/duplicate delta identities fail closed. An empty terminal update
  is valid; it is not evidence of complete history. An initial terminal empty NOT_READY may have an empty cursor; its
  checkpoint_available descriptor is false. Only that narrowly validated first
  response is allowed, with no incoming checkpoint reset. No partial cursor is committed.
  This is volatile staging, not the future atomic SQL promotion or durable retry.
- Account observations and sync currently cover a whole exclusively authorized
  Item. There is no selected-account-subset promise. A future per-account stream
  needs its own `options.account_id` and independent cursor; never reuse the
  Item-level cursor. A cached balance is an observation, not fresh available cash.
- `providers/plaid_custody.py` reuses AES-GCM with caller-owned independent
  versioned keys, a distinct domain, purpose and exact Item/source/generation
  associated data. It never loads an operational key or keeps a global store.
  Internal records support explicitly private ciphertext serialization;
  ordinary dumps/repr omit the token, Item reference and ciphertext. Current
  proofs pin binding, revision, state and tombstone. Constructing a proof is not
  database authorization: the eventual adapter must derive it from locked rows.
- Revocation returns a tombstone and cleanup-only envelope; lost key/counter
  exhaustion returns denied quarantine instead of leaving active authority.
  Cleanup cannot fetch financial data; only verified removal/Item-not-found
  clears the envelope. Rotation, remote removal and local-history erasure remain
  distinct. Restore/uncertain outcomes quarantine; explicit recovery still needs
  current authority and a current external tombstone disposition. The kernel
  does not itself enforce boot-time quarantine, durability or replay a journal.
- `providers/plaid_normalization.py` delegates to the existing financial domain.
  Exact debit-positive source values become canonical debit-negative values with
  their original sign/provenance preserved. Unknown currency/account currency,
  precision/amount mismatch and malformed records quarantine. Merchant/category
  enrichment is not copied into bank facts or manual decisions. Actual provider
  authorization/posting timestamps remain separate; no timestamp is guessed.
  Pending references and removal evidence remain separate from bank facts and
  cannot heuristically merge transactions or imply deletion from missing pages.

## Independent real client verifier

`scripts/verify-plaid-sandbox-client.py --synthetic-disposable --use-local` reads
the existing CurrentUser DPAPI fixture through the accepted diagnostic loader.
It creates one owned synthetic Item, exchanges through the new client, waits
only within a3attempt/2second operator-fixture readiness bound on NOT_READY, reads a
bounded whole-Item update and invokes the shared normalizer. It exercises an
ephemeral random-key ciphertext roundtrip, quarantine denial and cleanup-only
transition, then removes the exact Item and verifies `ITEM_NOT_FOUND`.

Its generated local binding/proof values are synthetic kernel test inputs, not
real tenant membership, source consent or PostgreSQL/RLS evidence. Neither the
Item token nor its encryption key/ciphertext is persisted. A kernel failure must
still attempt independent cleanup with the exact token already held in memory.
Ambiguous creation/exchange/removal remains unknown; no blind creation retry or
false expiry/removal claim. The output contains only closed stages/counts/flags.
No hosted Link, canonical persistence or app admission is implied by success.

## Required integration remaining in this same task

1. A direct Item stays separate from Quiltt Profile. Existing source bindings have
   a mandatory Profile FK, so the coordinated additive migration must introduce
   a direct Item association with an exact Profile/Item XOR. Keep canonical
   accounts, transactions, versions, selected sources and reconciliation; never
   manufacture a Profile or broaden the generic Mock financial writers.
2. Record a server-owned Link attempt bound to BFF/session/tenant/workspace,
   configuration, policy/source consent and generations. Verify actual provider
   completion before discovery/selected-account admission. Implement the distinct
   Plaid-only Quiltt route under its fresh/exclusive Profile contract.
3. Derive custody proofs from locked current Owner/tenant/source/account/consent
   state. Store sealed envelopes under protected functions/RLS, versioned keys
   outside backups, durable denial/tombstones and bounded cleanup recovery.
   Bind every credential generation and exact account set; no role/admin bypass.
4. Add durable staged changes with a separate committed cursor and one atomic
   canonical promotion after the terminal page. The existing `worker.sync_commit`
   is per-page and cannot simply receive a Plaid cursor. Recheck authority before
   the provider request, staging and final commit; no late revoked write.
5. Explicit removal must resolve the exact existing source reference, preserve
   facts/decision history and use reconciliation/allocation revalidation. Unknown
   removal IDs remain issues. Integrate new staging/custody into consent loss,
   erasure, export minimization, external cleanup and protected restore before
   runtime activation. No raw secret/ciphertext/cursor in customer exports.
6. Wire authorized acquisition/status/import/UI through existing typed contracts.
   Verify current owned Quiltt configuration, actual Plaid-only hosted flow,
   same-key support (or evidenced unsupported finding), canonical import, database
   isolation, concurrency, lifecycle and browser regressions. Current browser-tool
   initialization failure is an operational evidence gap, not provider rejection.

Migration slot `p225_0054` after `p238_0053` is a coordination note only; no such
migration or database change is delivered by this foundation checkpoint. Load
remains deferred. Runtime/provider activation, shared configuration, external
ingress, paid services, deployment and independent phase acceptance are separate.

## Actual operational hold — 2026-12-13

One root diagnostic attempt retained no owned Item handle. Its creation/exchange
outcome and cleanup remain unknown; see the task report and R2 evidence. Both operator CLIs
now honor a fixed CurrentUser cleanup marker before credentials/network; the
legacy create transport rechecks immediately before mutation. Read/removal remain
available. This is a current operator hold, not durable application custody or
a substitute for the future SQL generation/tombstone gate. No more Item may be
created until exact cleanup is confirmed and the hold is explicitly cleared.


## Quiltt-mediated Plaid origin boundary (P2-25, 2026-12-13)

This independent route reuses Quiltt Profiles, hosted Connector, account discovery,
GraphQL pagination and normalize_quiltt; provider adapter stays quiltt, environment
sandbox, connectivity origin plaid. Direct Plaid REST cursor/sign/custody semantics
must not be applied to the Quiltt payload. Protected QuilttConfig defaults to MOCK;
PLAID explicitly selects one expected upstream, not a fallback list. Every returned
connection/account/transaction origin must match, including alternate enrichment
reads. Foreign, mixed and unknown origins are denied before returning facts.

Migration0054 adds immutable expected_connectivity_origin to provider configuration
and pins it in the server-owned attempt. Existing rows remain mock; operators must
create a distinct plaid configuration, never relabel history. Current configuration
and attempt generation/origin, server-verified receipt, discovery and immutable
source binding agree. Legacy SQL finish may attest only mock. Existing lifecycle,
history serialization and scoped ownership/consent checks remain. Worker claims,
balance/enrichment scopes include origin; protected runtime and source locks reject
mismatch before provider work/persistence. Schema rollback is forward repair or
protected restore, preserving receipts. Disabling runtime stops new acquisition;
cleanup authority and retained authorized local history remain distinct.

Availability and returned attempts expose expected_connectivity_origin. Start
requests pin what the user saw before consent; omitted field defaults MOCK for
existing clients. A mismatching launch/status never opens the SDK. These browser
fields do not prove origin: only server inventory validates upstream and accounts.
No profile-wide token is issued for shared/subset profiles.

Dashboard observed managed credentials and activation requested, still Activating.
The separate Connector is not yet published with Plaid selected; no hosted success
or canonical import is claimed. The Sandbox credential-replacement UI offers blank
Client ID/Secret fields; actual supplied-key use remains unverified. No credential
was entered. Further activation/configuration, whole fresh owned Profile and actual
SDK/backend/import/cleanup evidence remain required. Direct held diagnostic cleanup
is neither cleared nor implied by this separate route.


Compatibility detail from actual native regression: historical bindings for the
Mock adapter in synthetic mode can have nullable connectivity_origin. Only that
verified Mock/synthetic namespace, with expected=mock and NULL|mock binding, is
read as mock without rewriting history. Quiltt/Sandbox NULL, foreign or mismatched
origin remains denied. No similar inference applies to a Plaid source.
