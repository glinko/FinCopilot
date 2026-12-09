# Data lifecycle and retention — P0-11

## Tenant analysis lifecycle proposal — 2026-12-09

[Analysis plan](../implementation/phase-01/TENANT_ANALYSIS_ACCESS_PLAN.md) requires
specific lifecycle for staff grants, customer agreement evidence/versions, identified
read audit, cached/query/job results and derived analytical outputs. Role/grant/source/
agreement loss stops new unauthorized reads and stale results; departure, disconnect,
withdrawal and deletion remain different operations. Restore must reapply current
revocations. Legal retention/accepted service terms determine any evidence retention;
no new blanket duration or deletion promise is chosen by this planning note.

## Proposed operator workflow/statistics lifecycle — 2026-12-09

[Statistics plan](../implementation/phase-01/TENANT_STATISTICS_PLAN.md) requires explicit
retention/deletion/restore decisions for minimized events, linkable contributor keys,
aggregate snapshots, exports/cache and backups. Aggregation or hashing alone does
not justify indefinite retention. Personal pins/saved filters/snooze and shared
assignee/workflow audit need actor/tenant scope and cleanup on access/identity loss.
No duration or irreversible-anonymization claim is added here; accepted lifecycle
and consent requirements remain in force pending a concrete implementation contract.

This records the current synthetic lifecycle and outstanding production decisions.
It approves no invented universal period, tax/legal hold, indefinite source-history
right or customer deletion SLA. Existing backup schedules keep their prior scope.

| Data | Current lifecycle | Production decision / owner |
|---|---|---|
| BFF credentials/session | Short absolute TTL bounded by token expiry; logout/revocation denies local session; no refresh-token retention | Identity/security production policy and upstream logout bounds |
| Source/history/decisions | Preserve exact facts/revisions while authorized fictional dataset exists; exact owned demo reset removes descendants | Phase1 deletion/derived-data/retention policy; integrity does not authorize indefinite storage |
| Processing consent | Immutable grant identity; revoke once; regrant new ID; exact workspace deletion cascades consent | Qualified purpose/rights review and justified historical evidence periods |
| Minimal security audit | App cannot rewrite/delete; target UUIDs survive workspace/user cleanup; physical tenant deletion cascades its audit | Maintainer/legal/security approval of period/access/offboarding and any lawful exception |
| Worker messages/effects | Existing scoped queue/execution lifecycle; revoked exact bound consent prevents execution | P0-15/Phase1 redrive and scoped cleanup runbook |
| Private financial cache | No backend financial response cache; browser clears/refetches under current authority | New cache/export/derived paths need tenant/actor/source/purpose/generation invalidation |
| Technical telemetry | Existing private operator output and ephemeral tmpfs metrics | Approved collector retention/export policy before new storage |
| Portal documents | Existing project ACL/quarantine/deletion rules remain separate | Collaboration owner; no implicit bank-document store |
| Backups | Prior authorized protected review backup and restore process | Recovery owner defines expiry/key lifecycle and restore-time revocation reconciliation |
| Disposable tests | Labelled nonce-owned containers/network/tmpfs DB; exact cleanup verified | Test owner investigates residue; never sweep other projects/live DBs |

## Separate operations

Revoking consent prevents new corresponding access/writes. It does not disconnect
a provider, purge financial data, delete an identity or erase derived data/backups.
Disconnect is not a deletion receipt. Tenant/member revocation or tenant suspension
denies access independently. Former Owners may revoke their own consent without
regaining source permission. Offboarding must reconcile these independent states.

Owned demo reset is authenticated synthetic deletion limited to exact registered
descendants. It remains available after processing revocation. Only proven empty
registered shells are removed; manual sources, incoming allocations, other members
and subsystem references retain shells. Exact deleted workspace consent cascades;
audit keeps minimal nonfinancial references. No owner/tenant-wide sweep follows.

General runtime tenant/user deletion is not exposed. Separately authorized physical
tenant deletion removes its audit via FK; child lifecycle triggers skip new events
when that parent is already absent. Status closure/offboarding is audited. This
behavior is documented, not an approved production records policy. Failed control
transactions roll back audit events; no durable denial receipt is claimed.

A backup restore can restore old grants. Before customer recovery, reconcile
authoritative revocations/tombstones before serving and verify worker/cache/export/
derived propagation. Current isolated restore checks prove synthetic schema, ACL
and financial history; they do not prove customer erasure or provider retention
rights. Never claim a legal hold, exception or completed deletion without evidence
and approval. Unresolved periods remain proposals owned by the maintainer and
qualified reviewers, with resolution required before customer data.

## P1-08 provider storage lifecycle

New provider mappings/routes/enrichments/inbox/outbox preserve source history;
UPDATE is rejected. Runtime deletion is not granted. This is not indefinite
retention: authorized maintenance deletion remains available, while compound FKs
prevent silent removal of referenced parents. P1-21 must implement ordered scoped
deletion/export for these descendants, distinguish processor disconnect/revoke/
delete, and reconcile restored revocations before customer recovery. No period,
customer erasure guarantee or customer-data processing approval is added.
Synthetic test fixtures clean only their owned rows. Schema downgrade fails closed;
use protected restore or forward repair under [storage recovery notes](../architecture/PROVIDER_STORAGE.md).

## P1-04 Profile lifecycle records

New context/scope/lease rows retain minimal idempotency and revocation history;
the 120-second lease expiry is an authorization deadline, not a records-retention
period. Consumed/expired/revoked rows are not silently deleted or resurrected.
Runtime purge is not granted. P1-21 must cover these FK-linked descendants and
audit references in scoped deletion/export/restore suppression; no production
duration or erasure guarantee is added. An uncertain creation retains its owned
remote UUID for recovery; local revoke does not claim remote deletion. A token
whose issuance timed out or whose revoke failed can remain upstream until provider
expiry/recovery; no successful cleanup is invented. Synthetic fixtures remove
only their owned rows. See [lifecycle/recovery contract](../architecture/PROVIDER_PROFILES.md).


## P1-05 Mock-only descendants checkpoint (historical)

Mock attempt and staged identity rows preserve restricted synthetic idempotency/
audit history. Five-minute attempt expiry bounds authorization, not retention.
Runtime purge is not granted. P1-21 must cover staged accounts -> attempts ->
Profile scopes/contexts -> consent/configuration parents, plus audit references,
backup recovery and revocation suppression. No retention duration or external
erasure guarantee is introduced. No provider token is persisted in this slice;
ADR-018 temporary encrypted Quiltt cleanup storage remains an unimplemented
proposal. Tests delete only their disposable tenant's descendants in FK order.


## P1-05 temporary Sandbox token escrow

Approved ADR-018 exception: AES-GCM encrypted session payload solely for bounded
revocation/restart recovery. Erase ciphertext after verified204 revoke, known
token401 invalidation, or actual sealed provider expiry matching metadata; do not
claim Profile deletion. Five-minute local expiry merely queues cleanup. Failed
revoke, mismatched keys/tampered expiry or unknown mint retain unresolved records
and prevent new issuance. Unknown mint is not retried or automatically cleared after a local window;
provider-verified/operator recovery is required. Minimal audit/history remains
subject to P1-21; no indefinite-retention or customer erasure promise is added.
Delete events/accounts/sessions before attempts/controls and Profile/consent
parents. Protected restore must include vault/cleanup keys and process restored
revocations before enablement. Default deployment contains no provider keys.


## P1-06 handoff

Canonical account/ref/binding metadata and immutable account designation revisions
inherit restricted financial-source handling. No new retention duration is chosen.
Designation history cascades on authorized canonical account deletion; target
workspace is a metadata reference, never an access grant. Full provider dependency
cleanup/export/deletion (including staging, refs, bindings and backups) remains
P1-21 and must be verified end to end before promising deletion. No customer data
or external processing is enabled by these local synthetic metadata writers.
## P1-07 lifecycle and cancellation

Local disconnect and repair cancellation retain historical accounts/facts and
do not claim bank revocation or deletion. New lifecycle/action/repair rows inherit
restricted source handling; source deletion cascades their compound FK children.
No retention duration is changed. Existing encrypted token escrow keeps actual
revoke/invalidation/validated-expiry cleanup rules; five-minute app expiry is
not token expiry or an erasure promise. Broader deletion/export and restored
revocation processing remain P1-21. Use forward migration repair/protected restore,
never reset a shared database or discard unresolved issuance evidence.
## P1-09 quarantine decisions

The normalizer returns in-memory minimal issue decisions and a coverage gap;
it does not retain raw records or implement durable quarantine, deletion/export
or checkpoint progress. No new retention period is chosen. P1-11/12/13 and P1-21
must coordinate durable minimal issues, source/rule/timing metadata and authorized
retention/deletion across future stores and backups before that runtime is enabled.

## P1-10 inbox and transport handoff

No retention duration or erasure promise is added. Minimized immutable receipts
and delivery/proof/claim state are private operational data; raw requests remain
transient verification input and are never archived/logged/queued. Failed transport
queues contain validated local notification references only; malformed messages
are discarded. P1-21 must cover subscription/inbox/delivery metadata, queued/failed
hints and restored receipts in authorized ordered export/deletion and suppression.
The inbox-to-delivery CASCADE enables scoped maintenance but is not erasure evidence
or authority to delete a parent. Production/customer-data activation remains gated.

## P1-11 durable-work privacy handoff

Source-work/page/normalization observations/minimal issues, checkpoint ciphertext,
outbox join keys, queued/failed run hints and private source descriptors add no
new retention period. Runtime has no direct deletion grant or erasure claim.
P1-21 must include these derivatives and cursor-key custody in authorized ordered
export/deletion and restored-work suppression; stopping acquisition, closing a
run or removing a protected file is not deletion. Preserve history/keys for
authorized recovery; never revive closed authority or replay after consent loss.
No customer data or production provider processing is enabled.
## P1-12 polling privacy handoff

Policies, request receipts and source/configuration cooldown metadata add no
retention period. P1-21 must cover ordered erasure/export and restored polling/
request suppression, alongside P1-11 derivatives. Stopping polling/cancelling a
run is not data deletion; new enrollment cannot revive closed captured proof.
FK cleanup remains scoped maintenance, not a new runtime deletion permission.


### P1-13 evidence lifecycle handoff

Minimal bank observations and explicit reconciliation/identity/source-choice
receipts follow existing bank-data purposes and protected synthetic backup rules.
No new duration or right is introduced. Observation/decision rows follow page/run
removal; independent identity/source-choice history must be included in P1-21
scoped deletion/export/restore-suppression validation. This task makes no complete
deletion promise and installs no new retention job.

Private UUID reference anchors are removed after their observation/link/decision
children and before physical bank-record deletion. They follow the same scoped
bank-data deletion/restore rules; no independent retention purpose is added.

## P1-15 enrichment lifecycle handoff

Selected observations and route receipts reuse existing financial-derived
purposes, with no new duration. P1-21 must include them and run/outbox/proof
derivatives in ordered erasure/export and restored-work suppression before bank
versions/mappings are removed. Disable/revoke fences access/acquisition, not
history retention. No delete grant/erasure promise. Encrypted experiment journals
remain until vendor purge is actually confirmed.

## P1-16 taxonomy handoff

Mapping releases/entries and category decisions reuse existing financial-derived
purposes; no new duration or deletion right. P1-21 must include these records in
scoped export, ordered erase and restore suppression before real-data enablement.
Source-version FK cascade preserves already authorized owned synthetic demo reset;
it does not grant application DELETE. Normal source corrections retain versions
and manual history. Revocation denies access rather than promising physical erase.
See [taxonomy contract](../architecture/FINANCIAL_TAXONOMY.md).
