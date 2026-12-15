# Source lifecycle contract (P1-07)

Scope: synthetic Mock and explicitly configured Quiltt Sandbox. Accepted
[ADR-019](../decisions/ADR-019-sandbox-repair-boundary.md) extends only the existing
populated-Profile repair boundary; [ADR-018](../decisions/ADR-018-sandbox-connector-boundary.md)
continues to govern fresh initial links. Runtime activation is separate.

## Independent dimensions

`GET /api/v1/connections` is an Owner/source/consent-scoped, bounded list with
optional workspace filter. `GET /{connection_id}` returns the same typed state.
Tenant membership and account usage alone confer no source access. Each state
contains canonical identity, tenant/workspace, provider/environment, revision and
generation, plus the following independent fields:

| Field | Values and meaning |
|---|---|
| control | enabled / disconnected: local acquisition policy, not bank authorization |
| authorization | unknown / authorized / expired / revoked: upstream evidence, independent of local consent |
| connectivity | unknown / initializing / syncing / active / needs_repair / degraded / disconnecting / disconnected |
| coverage | unknown / initial / partial / complete: history completeness, never inferred from connectivity |
| enrichment | unknown / pending / partial / complete / failed: independent processing completion |
| provider_observed_at | Actual nullable provider timestamp; local checks do not fabricate bank freshness |
| acquisition_enabled | Server gate for new acquisition, not proof that a worker or provider is running |
| repair_available | Mock, or installed matching Sandbox service with healthy cleanup; final scope proof is still required |
| refresh / next_action_at | unsupported and nullable cooldown deadline; no promise of new transactions |

The verified [Quiltt schema](https://www.quiltt.dev/api-reference/graphql) defines
INITIALIZING, SYNCING, SYNCED, ERROR_REPAIRABLE, ERROR_INSTITUTION, ERROR_PROVIDER,
ERROR_SERVICE, DISCONNECTING, DISCONNECTED. They map respectively to initializing,
syncing, active, needs_repair, degraded (three error values), disconnecting and
disconnected. All other enums remain unknown. Provider SYNCED does not establish
complete history, current balances, completed enrichment or granted authorization.
Coverage/enrichment stay unknown in this implementation.

## State transitions and acquisition

`check` reads the explicit Mock emulator status or, for the installed matching
Quiltt Sandbox configuration, current server-resolved Connection metadata. The
Quiltt path requires a genuine current Owner BFF session/CSRF/generation, current
financial-data consent and exact configuration/Profile/binding/inventory pins.
It uses the existing server-only Profile read and snapshot, never creates a
browser session or refreshes a bank connection. It rechecks source/consent pins
before the call, through usage metering and before committing the actual raw
status with its nullable provider timestamp through `lifecycle_observe`.
The source transactions do not span network work; lifecycle locking precedes
Profile resolver row locks, matching the protected repair/disconnect order.
The private read-only `profile_single_source` resolver checks complete Profile
binding/context-scope cardinality under the existing context lock; an extra
revoked scope cannot be mistaken for absence because runtime RLS hides it. This
adds only app execution permission to that narrow boolean function, no table
grants or financial writes.
The initial unknown lifecycle can therefore obtain a real observation without
bypassing the existing acquisition gate. Repair keeps its bounded inventory path;
there is no arbitrary session creation on page load.
Observations require matching generation/revision, cannot supersede
newer provider timestamps, pending repair, local disconnect or known revoked/
expired authorization. A null timestamp cannot overwrite a known newer timestamp.

`disconnect` is a durable local policy change: generation/revision advance,
acquisition pauses, pending repairs are cancelled and captured tokens enter
existing cleanup. Historical accounts/facts remain. The receipt explicitly says
upstream authorization is unconfirmed. This does not claim bank disconnect,
consent withdrawal or data deletion. Disconnect remains possible after financial
consent loss and bypasses action cooldowns.

The gateway and fixed database account/balance/transaction writers recheck the
same source acquisition gate. An advisory source lock plus row lock serializes
acquisition and disconnect even before a lifecycle row first exists. An operation
that held the lock first finishes before disconnect commits; subsequent work is
denied. Existing authorized Mock sources retain their compatible pre-observation
acquisition path; new/non-observed Quiltt sources stay paused. Already verified
account metadata setup is not a fresh financial sync; it still rejects locally
disconnected sources. Source/history reads and usage edits remain separate.

Gateway preflight reads current namespace availability without locking that row
across the provider call. Its existing post-call check rejects a namespace revoked
in flight before delivering/importing results. Original protected financial writers
retain their namespace lock/recheck at persistence. Lifecycle source locks serialize
local disconnect independently; namespace revocation must not wait on a provider
callback running in the same transaction.
Existing repair attempts also require their canonical source namespace to remain
active. Revocation invalidates launch/completion and makes captured tokens eligible
for the independent cleanup process; no new financial read is needed for cleanup.

Actions carry strict expected_revision and actor-bound request_id. An exact
retry reuses the durable result; conflicting intent/revision fails. Refresh and
repair impose 30 seconds between new intents; retries reuse their original ID.
Refresh records an unsupported outcome and never invokes a denied vendor mutation
or changes provider_observed_at. Provider permissions/entitlements are not inferred.

## Repair proof

Explicit confirmation is required: lifecycle-synthetic-v1 for Mock, or
sandbox-repair-v1 for Quiltt. Original financial_data consent remains mandatory;
repair does not grant or replace it. A five-minute attempt pins actor/browser
nonce, tenant/member/workspace/Owner and source generations. Late callbacks cannot
restore withdrawn rights. Mock verification transitions to syncing with unknown
authorization/coverage/enrichment; it is explicitly synthetic.

Sandbox requires exactly one current Profile scope, source binding and remote
connection, with all 1..100 remote accounts exactly matching canonical external
refs. No metadata lease, shared/subset Profile or unmapped account is accepted.
Configuration, Profile/context/binding and source generations stay pinned.
Inventory proof runs before every browser launch (including retry), then again
after callback. The SDK uses its documented
[reconnect flow](https://www.quiltt.dev/guides/reconnect-broken-connections);
backend success requires the original connection/account IDs and SYNCED or SYNCING.
Replacement IDs need a future explicit identity reconciliation; names, dates or
amounts never establish equivalence. Repair neither imports nor deletes bank facts.

Token issuance reuses P1-05 durable claims, encrypted revocation escrow and
independent authenticated cleanup. The browser holds the token only in memory,
permits one active SDK launch and clears it on cancellation, completion, scope
change and timeout. The five-minute app attempt is not provider token expiry.
Unknown issuance is not retried. Cleanup uses actual revocation/invalidation or
validated upstream expiry, including after consent loss/restart. The existing
`empty_verified_at` storage field denotes initial empty proof for connect and
whole-inventory readiness for repair; it is not evidence that repair Profiles
are empty. Repair cancellation withdraws only the attempt/token and preserves
the populated Profile. Initial connect cancellation keeps its existing behavior.

## Storage, migration and handoff

Append-only migration p107_0017 follows p106_0016, preserving all predecessor bytes.
connection_lifecycle, connection_actions and connection_repairs are tenant/source
bound, FORCE RLS, read-only to runtime; fixed definer functions validate writes.
Private predecessor writers lose runtime EXECUTE; public wrappers enforce the
acquisition gate. Compound foreign keys preserve tenant/workspace/source identity;
deleting an authorized source cascades dependent lifecycle metadata, never vice
versa. Existing initial Connector attempts retain one-per-context uniqueness;
repair has one live attempt per context and its own explicit purpose/policy.

No destructive downgrade: reviewed forward repair or protected restore. Application
rollback alone must not bypass these writers or revive cancelled work. Test clean
creation, legacy upgrade and protected restoration before any rollout. No shared
database migration is implied by local verification.

P1-09/11/12/14/19 consume generation-safe state and preserve independent coverage;
future workers must recheck before acquisition and persistence. P1-15/16 retain
independent enrichment/provenance. P1-20 expands UI, P1-21 owns broader deletion/
retention and restored-revocation suppression. A local repair is not provider
switching: new bank sources still require explicit scoped mappings and cutover.
