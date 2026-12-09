# Data inventory and classification — P0-11

## Identified tenant staff analysis target — 2026-12-09

[Role/access plan](../implementation/phase-01/TENANT_ANALYSIS_ACCESS_PLAN.md) adds
proposed purpose-scoped staff reads of identified client accounts/transactions,
versioned agreement evidence, staff role grants and protected read audit. These are
restricted identity/financial data, not anonymous metrics; bank secrets/tokens remain
unavailable to staff. Default Tenant Administrator accounts+transactions read applies
only to the authorized own-tenant customer/source scope. Narrow analyst fields and
purpose controls apply to APIs/cache/jobs, never raw payload logs or external AI.
Current source/classification rules stay active pending implemented TAA evidence.

## Proposed operator statistics inventory — 2026-12-09

[Tenant statistics plan](../implementation/phase-01/TENANT_STATISTICS_PLAN.md) proposes
restricted registry counts, behavioral/financial-derived aggregates and temporary
contributor/dedup state. Tenant identifiers, small cells and hashed user keys are
not automatically anonymous. Raw events/contributions stay purpose-scoped and
outside the operator projection; no amounts, merchants or financial payload are
needed for the proposed metrics. Personal pins/filters and shared attention workflow
also require scoped storage/audit. This planning note does not activate new processing,
retention or admin source access; update the actual inventory before implementation.

All current financial records are fictional synthetic fixtures. Treat the same
fields as sensitive by design; synthetic-only does not make secrets or authenticated
metadata safe to disclose. Never collect bank passwords, full account/card numbers,
CVV, SSN, unnecessary EIN or customer financial records for development.

| Class / examples | Current locations | Permitted handling |
|---|---|---|
| Authentication secrets: OIDC tokens, CSRF/session proofs, provider/service/encryption/SSH keys | Protected process/local configuration; encrypted server sessions in authenticated Redis | No source/examples/chat/log/audit/metrics or browser token store |
| Identity/access metadata: UUID, issuer+subject, optional verified email, tenant/member/workspace/version | Scoped PostgreSQL; minimal BFF/client metadata | Purpose-limited; no email identity merge or implicit membership; no ID metric labels |
| Synthetic bank facts: amount/date/currency/status, account/balance/merchant/provenance/history | Canonical PostgreSQL and authorized Mock delivery | Exact source/tenant/consent scope; no external AI or telemetry payload |
| Decisions versus expected truth | Authorized classifications/allocations versus tests/evaluation | Separate source/enrichment; evaluation labels never runtime/API/frontend data |
| Consent/audit: grantor/purpose/version/revocation, actor role/action/target/time | RLS PostgreSQL; own-user API and separate maintenance access | Sensitive pseudonymous history, no financial payload or admin bypass |
| Broker references/execution | Private RabbitMQ and worker schema | Typed IDs only; service generation/consent scope; no financial payload/result backend |
| Technical telemetry | Private process output/collector and tmpfs metrics | Closed enums and technical linkage only; no tenant/user/source IDs or bodies |
| Collaboration uploads/notes | Separate project ACL, quarantine and portal storage | Untrusted input; no financial permission or credential store |
| Backups/test artifacts | Authorized encrypted review backup; nonce-owned tmpfs test DB and ignored output | Operators only; no production-to-dev copies or public attachments |

Current flows are browser↔BFF, BFF↔OIDC/Redis/PostgreSQL, synthetic provider↔gateway↔
canonical data, typed broker↔worker↔scoped DB and operator↔backup/telemetry. Authorized
P0-09 Sandbox experiments use separately protected test credentials and disposable
fictional Profiles. FinGoal configuration does not activate runtime authority or
external financial AI.

TLS protects the authorized review/browser route. Private HTTP/loopback is a
specific development trust assumption. Session encryption, local secret protection
and encrypted backup are scoped controls; root/Docker operators remain trusted.
Production database/storage encryption and managed-key lifecycle need independent
design and acceptance.

Minimize every flow. Do not create a second financial cache or log raw provider
responses. Private responses must be no-store and bound to current consent.
UUIDs/correlation hashes/audit references may be linkable; they are not anonymous.
Schema, provider or destination changes must update this inventory, retention
contract and threat model. No legal basis or production retention policy is
established by this classification.

## P1-08 provider metadata

`p108_0012` adds protected configuration slugs, scoped profile/source/external IDs,
mapping proof digests, route revisions, sync/consent/generation references,
verified event metadata, versioned minimal enrichment and nullable readiness.
These are linkable restricted data, not anonymous telemetry. Configuration/profile
tables are not runtime-readable; source tables require owner/tenant/consent RLS.
No provider API key, session/access token or raw webhook/financial response is
stored. Bounded checkpoint bytes must be sealed by a separately reviewed P1-12
writer; no cursor writer or encryption claim is implemented here. Optional actual
enrichment labels/confidence remain restricted financial-derived data; missing
values stay null. See [schema/privileges](../architecture/PROVIDER_STORAGE.md).

## P1-04 lifecycle metadata

Context/request/remote UUIDs, Profile references, workspace/consent snapshots,
generations and lease times/states are restricted linkable authorization metadata.
Provider POST contains only an independent random UUID, without name/email or
application user/workspace IDs. The upstream session exists only in protected
server memory for a closed operation and is revoked after use; it is never a
stored field or browser payload. The local lease is an authenticated one-use
resource ID, not a provider token. No new financial/PII payload is collected.
Unknown issuance/revocation outcomes remain explicit. See [Profile contract](../architecture/PROVIDER_PROFILES.md).


## P1-05 Mock Connector records

Candidate p105 stores actor/tenant/workspace/context/request IDs, purpose-separated
nonce/browser-generation SHA-256 digests, consent/generation snapshots, local
expiry/state, synthetic source reference and minimal staged account kind/currency.
Treat these as restricted authorization/source metadata; no balances, transactions,
bank identifiers or tokens are collected. UI holds nonce/request only in memory;
no storage/URL/analytics export. Existing protected backups inherit this scope.
Audit receives only local target/action references. See the Connector runbook.


## Approved P1-05 Sandbox extension

Restricted attempt records add exact Sandbox opt-in, source generations and SDK
identity metadata. Session ciphertext is a secret despite encryption; independent
vault key and cleanup capability live only in protected operator configuration.
Runtime direct session/control reads are denied; operator control stores only a
cleanup-key hash. A separate minimal event stream distinguishes user and cleanup
actors without impersonation or payloads. Account staging contains external IDs,
kind and nullable currency only; no financial facts. Special authorized launch
response alone returns a transient Profile token and expected SDK metadata.
See Connector runbook/SDK audit for memory and vendor trust boundaries.


## P1-06 canonical account metadata and designation history

Restricted source metadata adds canonical connection/account IDs, provider binding
and scoped external references. Original verified nullable currency/kind remains
separate from user designation. New history stores tenant/account/source workspace,
actor/revision, designation, optional authorized target and timestamp. It contains
no bank identifiers, provider tokens, balances, transactions or inferred ownership.
Neutral labels are generated locally. Audit records only local account/action IDs.
## P1-07 lifecycle metadata

Restricted source metadata adds independent lifecycle dimensions, nullable actual
provider observation time, local generation/revision/control and actor-bound
action/repair proofs. Nonce/browser digests remain protected metadata. Exact
external account inventory is held server-side to prove whole-Profile scope;
it is not returned by lifecycle lists or logged. Only the explicit Sandbox
launch response carries the memory-only capability and expected SDK identities.
Encrypted revocation escrow remains secret under the existing policy. No new
financial fields, customer records, raw payloads or monetary calculations are added.
## P1-09 internal normalization results

Normalized bank facts, scoped canonical/external references, source/rule versions
and timing/description remain restricted financial data. Private value repr/str
suppresses fields. Quarantine decisions retain only scope, position, a validated
external reference when available and static reason; never raw payloads, tokens
or invalid bank text. No logging, new API projection, telemetry label or durable
archive is introduced. Future ingestion/privacy consumers must preserve this
classification; references alone grant no access.

## P1-10 minimized notification inventory

Private operational webhook_subscriptions contain exact tenant/configuration/
Environment references, generation and optional assigned worker principal; signing
keys live only in a protected operator file. Existing immutable webhook_events
retain scoped event ID/type, semantic digest and receipt/verification times. New
webhook_deliveries retain local proof references/generations, actual event time,
optional date range, state/attempt/lease and opaque local claim. No raw payload,
provider token, monetary amount, merchant, balance or arbitrary metadata is stored
or queued. Queue hints contain four local UUID references only. Both new relations
FORCE RLS with no runtime table grants; source-owner inbox reads retain their RLS.
See [security](WEBHOOK_SECURITY.md); these records remain subject to future scoped
retention/export/deletion/restore handling in P1-21.

## P1-11 source-work inventory

Private sync_work retains immutable authorization references/proof, principal,
lease/cooldown, stage/counts, observed date bounds and bounded error codes. Pages
retain run/revision/cursor digests and stable outbox event key. Observations retain
canonical source revision/effect, original allowed bank description, source/rule/
upstream provenance and separate actual/unknown dates/timestamps. These remain
protected financial/source metadata, not public operational metrics. Issues store
only local page position/static reason, with no rejected values or raw payloads.
Cursor plaintext stays in memory; dedicated-key AES-GCM ciphertext is run/source/
revision-bound. Queue hints contain tenant/run UUIDs and a closed kind. No token,
API key, bank payload, balance or merchant enters a message/log. Worker-only0600
configuration holds approved Sandbox API and cursor keys; Basic headers remain
server-side. No Session token is issued for this reader.
## P1-12 polling derivatives

Owner/principal/source-proof polling policy, request UUID/sequence/reason, active/
last run references and source/provider cooldown counts/deadlines are private
operational/authorization metadata. No raw financial body, bank text, cursor or
provider error message is added. All new tables FORCE RLS without runtime table
grants; fixed status requires actual current source Owner rights. See
[contract](../architecture/INCREMENTAL_SYNC.md).


### P1-13 minimal bank observations

Reconciliation observations contain sensitive normalized SourceFacts, scoped
references, normalization/schema versions and immutable acquisition proof, not raw
provider/enrichment payloads. Decision/identity/source-choice receipts contain
UUIDs, static operations, revisions, actor and actual recorded timestamps. All are
private RLS-protected financial/audit records; do not log their financial payloads.

The private transaction anchor contains only tenant/transaction UUID pairs for
native reference integrity; it is not another bank-fact store or access grant.

### P1-15 derived enrichment

Provider category/recurring/tags are sensitive financial-derived evidence,
separate from bank facts and confirmed classifications. Times, local versions,
route, closed reason and proof are private provenance. No raw payload/value logs.
Missing confidence/model/merchant remains NULL; Profile Insights are never read.
Synthetic Mock evidence is labelled mock, not claimed as actual FinGoal data.

## P1-16 derived labels

Raw provider/manual labels, mapping entries, scoped observation IDs and category
decisions are financial-derived private data, not public catalogue metadata.
Keep them out of logs/metrics/reports. Stable catalogue codes/labels alone contain
no customer facts. No new provider disclosure or collection is introduced.
