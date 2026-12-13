# ADR-030 — Direct Plaid Sandbox Item credential custody

Status: **Accepted for Sandbox by the maintainer on 2026-12-13.** Proposed: 2026-12-12.
Scope: P2-25 direct Plaid Sandbox, synthetic records and existing read-only
financial-data permissions only. Maintainer: «Да, принимаю ADR-030 для Sandbox.
Продолжай P2-25 с субагентами. Нагрузочные тесты пока оставляем отложенными».
This accepts the bounded credential contract below, not activation, deployment,
provider experiment results, task completion or a Production retention policy.

## Concrete problem and decision boundary

[P2-25](../implementation/phase-02/P2-25_PLAID_SANDBOX_INTEGRATION.md) requires
direct Sandbox connect, repeat acquisition and lifecycle evidence alongside the
separate Quiltt-Plaid route. Actual supplied-key Sandbox authentication works;
no replacement credential or additional account is requested by this proposal.
Authentication alone does not establish the remaining application integration.

Plaid exchanges a short-lived public token for an Item access token that does not
expire by default. Removing the Item revokes its access; rotating an access token
is a different operation. These are the normal documented
[Item token semantics](https://plaid.com/docs/api/items/), not the lifetime of our
browser attempt or a Quiltt Session. The provider separately documents a
Sandbox Item lifetime (`SANDBOX_ITEM_EXPIRED`); this proposal does not promise
unlimited Sandbox Item availability or treat a local attempt deadline as the
provider's revocation/expiry proof.

[ADR-018](ADR-018-sandbox-connector-boundary.md) and
[ADR-019](ADR-019-sandbox-repair-boundary.md) authorize transient Quiltt browser
capabilities and encrypted escrow for revocation recovery. They do not authorize
retaining a nonexpiring direct Plaid credential for ongoing financial reads. The
existing encryption primitive is reusable; its former purpose and retention
authority cannot silently be broadened. A Plaid Item must not be represented as
a Quiltt Profile or borrow a Profile-wide session contract.

The accepted extension is **backend-only, purpose-bound custody of a
direct Plaid Sandbox Item token for current authorized acquisition, followed by
cleanup-only escrow when that authority ends**. The maintainer decision is
required by [AGENTS.md §12](../../AGENTS.md#12-review-escalation-and-phase-closure)
because this changes the credential-use and retention contract. Security
criticality alone is not an additional step-review gate. Ordinary adapter,
normalization and already-approved canonical pipeline work does not require a
second approval merely because this proposal exists.

## Accepted bounded contract

### Identity, authority and storage

- Represent a direct Item with its own server-owned binding: current Owner,
  tenant, protected configuration, source workspace, namespace, Item identity and
  their current authorization/configuration/source generations. Direct Plaid and
  Quiltt-Plaid retain distinct namespaces and provenance. Matching contact,
  merchant, account name, suffix or amounts cannot establish continuity.
- Bind every acquisition to the current permitted account set, financial-data
  consent and its version, in addition to the Item credential. An Item token
  authenticates the provider request; it grants no local source, tenant or
  financial authority. Tenant/platform administrators obtain no financial bypass.
- Store the access token only in protected backend custody, encrypted with an
  independent versioned AEAD key. Authenticated associated data includes the
  exact tenant/Owner/configuration/workspace/namespace/Item binding and credential
  generation. Ciphertext substitution across bindings or generations fails
  closed. Keep key material outside database backups and separate from provider
  keys, cursor keys and browser-session keys.
- The application/browser, public API DTOs, URLs, logs, traces, analytics,
  screenshots, ordinary reports and user exports must never contain an Item
  access token, decrypted custody payload or encryption key. User exports also
  exclude ciphertext and unnecessary provider-private identifiers. Only the
  trusted backend operation receives the credential temporarily in memory.
- A short-lived Link/browser capability and its attempt are separate from Item
  custody. Callback metadata remains an untrusted hint. Prove the exact owned
  attempt and provider result server-side before binding an Item; do not accept
  arbitrary token imports or infer that a supplied token belongs to a Profile.

### Active use and immediate denial

- Active custody permits only the assigned read-only Sandbox operations while
  current Owner/source/account authority and consent remain valid. Recheck
  before provider work and before canonical persistence; stale queued work and
  late responses cannot write after revocation, erasure or generation change.
- Revocation, erasure, disconnect or lost authority immediately denies ordinary
  acquisition and queued execution. Change the local state/generation atomically
  with a durable denial/tombstone. Async remote cleanup is not permission to keep
  reading or to resurrect a source.
- A local five-minute attempt deadline, user logout or provider request timeout
  is never reported as expiration or revocation of the nonexpiring Item token.
  No new production retention period or indefinite-history exception is adopted.

### Cleanup, ambiguity and rotation

- When acquisition authority ends, any retained decryptable credential is
  **cleanup-only escrow**. A separate narrowly authorized backend cleanup path may
  use it only to remove the exact owned Sandbox Item and reconcile that removal.
  It may not fetch balances, transactions or enrichment, reconnect, create an
  Item or establish new authority.
- Report remote removal complete only after an actual successful `/item/remove`
  result or a verified authoritative Item-not-found result for that exact owned
  Item under the pinned provider contract. An arbitrary invalid-token error,
  absent local row, missing page, timeout or generic not-found response is not
  equivalent proof. Discard escrow only after that confirmation; do not promise
  remote revocation or deletion while its outcome is unknown.
- Persist unknown issuance/exchange/removal/rotation outcomes explicitly. Do not
  blindly repeat an ambiguous Item-creating mutation or replace the source to
  manufacture success. Unresolved cleanup or custody prevents new remote
  acquisition for the affected binding/attempt until reconciled; unrelated
  authorized sources remain independent. Bounded cleanup/recovery remains
  possible through its dedicated path.
- Recovery uses bounded operation deadlines, attempts and backoff with durable
  receipts; exhaustion stays unresolved and needs an explicit operational next
  action. It neither expands the budget nor manufactures an expiry. Key loss or
  a provider outage cannot be described as successful remote removal.
- Credential rotation preserves the exact Item/source binding and atomically
  advances its credential generation after the genuine result is verified.
  An uncertain rotation suspends ordinary use until reconciled. Rotation is not
  disconnect, provider migration, renewed consent or proof of new account rights.

### Local history, export, erasure and restore

- Separate permitted local financial-history retention from external Item
  access. Disconnect/revoke never implies that local history was erased; local
  erasure never implies that remote removal succeeded. Existing financial,
  consent, source-selection, retention and deletion requirements still govern
  canonical facts, classifications, allocations and derived data.
- Erasure blocks use immediately. Any still-required cleanup escrow is isolated
  from ordinary application/export access and retained solely for the unresolved
  removal operation; report that distinction honestly. Preserve only the minimum
  nonsecret receipts/tombstones required by existing lifecycle controls after
  confirmed cleanup.
- A database backup containing encrypted custody is not an active credential
  backup. Wrapping/decryption authority stays outside that backup. Restore starts
  custody **quarantined**, with no automatic worker/provider use; apply the
  current revocation/erasure tombstones before enabling jobs or reading sources.
  Restoring an older database cannot restore an earlier consent, credential
  generation, active binding or removed Item.
- Validate current source/Owner/tenant/configuration/account authority and an
  explicit recovery disposition before releasing restored custody for any
  permitted purpose. If unavailable, remain quarantined. Never restore a deleted
  key from the same backup or fabricate a fresh acquisition authorization.

## Explicit exclusions

This decision does not authorize Production, real customer/bank data, paid
products, unsolicited refresh, Auth, Identity, account-number collection,
payments, external AI/enrichment processing, a new webhook receiver/ingress,
public callback deployment, additional infrastructure or shared runtime changes.
Default provider activation remains unchanged. Product rights, budgets and
supported operations must be observed separately, and errors never select a
different provider or fall back to Production.

No change to ADR-014 tenancy, ADR-016 provider/source composition, ADR-020 protected
classification or the accepted consent and financial invariants is proposed.
Quiltt Session custody and its existing repair boundary remain separate.

## Alternatives and verification

1. **Memory-only capability probe.** Create/exchange/read a synthetic Item within
   one bounded run, keep its token only in memory and remove it with actual
   cleanup evidence. This can prove direct supplied-key capability; it does not
   complete persistent application integration, restart recovery or ongoing sync.
2. **Accepted operational Sandbox custody.** Apply the contract above to support
   authorized repeat acquisition and real application lifecycle tests. The maintainer explicitly accepted
   this bounded option on 2026-12-13; the implementation must prove its controls.

Implement the smallest additive custody/binding writers, current
authority checks and worker integration, with exact cross-binding/generation
ciphertext negatives; revoked queued work; uncertain mutations; rotation;
cleanup-only operation restrictions; export/erasure and protected-restore tests.
Retain sanitized source-bound receipts and verify owned remote cleanup. A green
test or this decision alone is not actual provider evidence,
P2-25 completion, phase acceptance or deployment authorization.

The maintainer's explicit decision authorizes the bounded contract for P2-25
implementation. All required actual acquisition/cleanup, financial, access and
privacy checks remain mandatory; no further step approval is required solely
because the approved implementation handles a credential. Load remains deferred.
Recording acceptance alone changes no runtime or shared environment.
