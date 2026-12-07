# Observed transaction lifecycle and canonical identity

P1-13 extends the accepted normalized-page writer with a minimal immutable bank
observation in the same transaction as its checkpoint, issues and outbox. The
record includes scoped account/external reference, normalized exact SourceFacts,
normalization/schema versions, captured canonical revision and source proof. It
does not store raw provider responses, enrichment, credentials or arbitrary notes.

## Evidence and application

The current Quiltt selection establishes neither a change-feed ordering nor an
explicit pending link/removal protocol. Changed snapshots remain review candidates;
retrieval time and webhook time never establish bank revision order. A fixed Owner
operation can select an already observed bank version, never supply new amounts.
It independently rechecks tenant/Owner/consent, the observation's entire immutable
source proof, target binding access and expected canonical source revision. A stale
observation of the same canonical record cannot overwrite a newer revision even
if a caller supplies the new expected revision. Request UUIDs have immutable argument
receipts; reuse with different arguments fails. Bank application and its minimal
outbox event commit together. No HTTP mutation surface or browser token is added.

`revise` requires the same proved scoped transaction, or a previously confirmed
source alias. `remove` additionally requires a captured explicit Mock removed fact;
the Quiltt adapter cannot synthesize this evidence. Empty/incomplete/unavailable
snapshots never imply removal. A removed canonical transaction cannot be resurrected
by a later posted snapshot. Provider-specific authoritative restoration would need
its own verified evidence/contract; this step does not infer it.

## Pending/posting and uncertain matches

New external IDs initially remain distinct bank records. There is no fuzzy merge.
An explicit Owner `pending_posted` identity confirmation must pair one current
pending canonical record with one observed posted record in the same confirmed
account. A75USD authorization followed by90USD posted becomes canonical90USD,
with both source revisions and the posted shadow's original history retained.
The confirmed shadow is excluded from current lists and is read-only to later
classification/allocation writers. Repeating the request does not apply it twice.

`same_transaction` confirms an observed identity duplicate with matching current
status/normalized amount/date; matching fields alone never trigger this action.
Two identical purchases remain two records until explicit confirmation. Partial
captures, multiple captures, abandoned authorizations and refunds have no inferred
pairing. A shadow with independent classifications/active allocations, a conflicting
identity link or a changed revision requires separate review rather than silent
loss of its decisions. Canonical confirmed classification history remains intact.
An amount change/removal uses the existing source writer to invalidate active
allocations atomically; preserved allocation history is re-finalized against the
new source revision. No scaling or guessed redistribution occurs.

## Reconnection, source composition and rollback

Original per-source namespace/connection/account/transaction references remain
immutable. An Owner can explicitly link an incoming source account to a canonical
account after independently proving both current binding scopes, same workspace
and exact currency/exponent. Neither a matching label/mask nor a tenant admin grants
identity/access. Links are one-directional, immutable and non-chaining; original
canonical IDs and alternative source history are retained. Current account/cash
lists exclude proved alternative copies; balances are not summed across them.
New balance acquisition/authoritative balance routing remains P1-14.

A versioned source choice gives a canonical account one selected financial-commit
binding for transaction pages. It does not choose its accounts, balances or
enrichment provider; those capability routes remain independent under ADR-016. Cutover and rollback require explicit Owner intent plus expected choice
revision and current source proofs. Old sources remain provenance/read-only input:
pages retain observations/issues but cannot import financial changes from the
unselected binding. Reconciliation from an unselected source is denied. Bank
checkpoints remain bound to their original binding/run/stream; no cursor is copied.
Rollback changes the source choice, preserving all accepted bank-version history;
old observations still need their original revision/authority to remain valid.

This is a synthetic, explicit internal operation contract, not verified live
Finicity/MX migration. Both source scopes must remain independently accessible;
an identity confirmation does not bypass a revoked/expired original consent or
namespace. It is not token portability, a vendor disconnect or a deletion promise.

## Operations, privacy and downstream handoff

Polling/consumers and these operations are opt-in; this implementation installs
no service, timer, subscription or provider configuration. Rollback stops consumers
and preserves0021 evidence; use additive forward repair or protected isolated
restore, never downgrade/reset a non-demo ledger. New evidence tables, including a minimal UUID reference anchor, are FORCE-RLS,
with no app/worker direct DML/read grants and fixed scoped entry points only.
Operations store static enums/UUID receipts, never arbitrary financial log payloads.

Observation/decision minimization follows the existing bank-source lifecycle;
no new retention duration or consent purpose is defined. Page/run removal cascades
their observations/decision receipts, while identity/source-choice histories need
explicit matching privacy cleanup. Full revoke/delete/export/restore suppression
is P1-21; no claim of end-to-end deletion is made here. P1-18 owns delivery of the
minimal `source.reconciled.v1` outbox hint; P1-19/20 surface ambiguity/source gaps
and confirmed canonical histories. Future analytics must use the canonical current
projection, preserve per-currency totals and exclude removed facts from active
financial totals. Historical source rows remain separately available under RLS.


For a reconnected external reference without an importable original-location
proof, the observation may have no shadow transaction. Explicit identity
confirmation stores its scoped binding/account/external-reference link directly;
a later observation can address the existing canonical UUID without recreating
its account or transaction. Confirmed aliases capture the canonical revision as
well as any shadow revision. Page commit and explicit identity/source-choice
operations share a tenant-scoped transaction lock after the worker work-row lock,
before source locks; no network acquisition occurs while this lock is held.
Thus a source choice cannot change between the page's selection check and commit.

Canonical account/provider/reference fields retain original identity provenance.
P1-20 must resolve source-choice/decision receipts for the current selected provider
and current bank-version provenance; do not relabel the original namespace or
assume its provider field describes the selected replacement. Full source-specific
vendor cutover, readiness/coverage and pricing validation remain external operating
work. These synthetic contracts do not prove actual Finicity/MX fallback or import.


Current list queries retrieve the authorized exclusion IDs once per statement,
then filter before the global LIMIT/OFFSET. The fixed reader checks tenant, actual
Owner workspace and current financial-data consent and omits nullable reference-
only links. Base account/transaction RLS still filters every returned source row;
large offsets do not repeat a separate identity lookup for every bank header.
No raw private identity table or foreign canonical ID is exposed by this reader.


Before operating a cutover, explicitly stop the old opt-in polling policies and
consumers using the existing P1-12 controls, then choose the new transaction source
and validate its overlap. The source choice fences financial commits, including
already acquired late pages; it does not itself cancel network acquisition, revoke
vendor authorizations or retire paid institution links. Restoring an old source
choice likewise does not start its processes. Current synthetic reconciliation
requires both binding scopes to remain verifiable; production retirement/retention
rights and new vendor E2E remain separately reviewed operating work. Do not infer
successful vendor disconnection or continued source rights from an identity UUID.


The batched exclusion reader is STABLE: identities, bank headers and current bank
versions use one statement snapshot during concurrent reconciliation. Tenant and
membership validation/locks remain through the existing verify_tenant call.
See [PostgreSQL function snapshot semantics](https://www.postgresql.org/docs/17/xfunc-volatility.html).


Transaction references use native composite foreign keys through one minimal
private `reconciliation_transaction_roots` anchor per tenant/transaction UUID.
Its own native FK points to the existing bank transaction; all observation/link/
decision references point to this anchor. A private insert trigger reserves anchors
without copying bank facts. Native referential integrity protects missing/foreign
parents, referenced-ID updates and concurrent deletion at supported PostgreSQL
isolation levels. One parent FK replaces five independent parent checks during
unrelated bulk demo resets. Tenant/account/run FKs remain. Evidence and anchors
must be cleaned in order before deleting referenced financial records; full scoped
privacy deletion/restore suppression remains P1-21. No reset deadline or integrity
criterion is waived. All six private tables remain forced-RLS with no app/worker
direct table access. Existing test cleanups remove anchors only after their child
metadata; no bank fact or runtime permission is bypassed.
