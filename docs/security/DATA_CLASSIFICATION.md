# Data inventory and classification — P0-11

## P2-22 lifecycle and customer transparency

Staff agreement document/version/digest, the customer's own accept/refuse/withdraw
decision, selected resource/field/purpose/period, source-rights evidence,
delegation generations and minimized access audit are confidential authorization
metadata. They are neither bank consent nor public tenant settings. Customer
Data and access reads expose only the current principal's selected-tenant
document/state/audit through existing staff APIs. Staff actor references in an
authorized audit remain sensitive, linkable metadata; no contact directory or
financial payload is added. The synthetic Mock agreement confers no hosted
provider or production legal right.

Analytics grants/jobs, claim leases, executor provenance, invalidation notices,
epochs, completion and private proof hashes are sensitive execution metadata.
Hints carry opaque references only; permitted enrollment/attempt exports omit
usable claims and private proof material. Dedicated service authority is separate
from the human authorizer, receipt worker and Owner. Restore quarantine cannot be
treated as new customer consent. Relationship/planning/recurrence/insight history
and evidence retain the private financial classification described below.

Recipient totals/evidence retain the exact current eight-field projection
boundary: id, business_id, amount_minor, currency, currency_exponent, date,
merchant and purpose. Derived totals may not introduce category, source account,
original amount, remainder, balance, private proof or other financial fields.
They do not establish a new canonical financial store or broader staff grant.
Principal UI preference remains private identity metadata, outside workspace
financial erasure and outside tenant presentation overrides.

No complete Phase2 contacts/challenges/capture, enrollment/invitations,
administrative history, versioned public/private brand or preset producer is
invented by this inventory. Their assigned tasks must classify actual fields and
destinations before collection. Codes, tokens, invitation URLs and contact PII
must stay out of unapproved logs/analytics/screenshots and financial export
artifacts; delivery vendors receive no financial payload. Future public brand
allowlists must remain separate from private revisions/settings. P2-39 capture
and P2-35 statistics evidence remains a producer/integration obligation, not a
completed current data flow. See [lifecycle boundaries](PRIVACY_LIFECYCLE.md).

## P2-26 presentation metadata

Principal presentation choice, monotonic CAS revision and modification timestamp
are private account/UI metadata, never tenant financial facts or role grants.
Rollout availability/cutover is protected operational configuration. Browser uses
memory only; no preference/financial payload is placed in localStorage. API exposes
only current-principal resolved preference, not creation time/cutover internals.
See [presentation contract](../architecture/PRESENTATION_CONTRACT.md).

## P2-12 liquidity and shortfall evidence

Available-cash paths, reserves, dated minima, primary/conditional assumptions,
observation times and IDs, missing reasons and private proof revisions are financial
derivatives under current Owner/source/consent, never public roadmap metadata.
P2-12 results are ephemeral internal values; P2-14 stores only the existing scoped
insight content/history with typed plan/balance/commitment references. No new raw
provider/identity field, third-party destination, logging payload or AI disclosure.

## P2-11 / P2-14 private planning and insight data

Insight usefulness/reviewed state is private financial feedback under the same
authority and lifecycle; it is never public progress metadata or a source fact.

Expected income, reserves (including user-designated tax/goal labels), planned
amount/date ranges, occurrence/settlement links, manual revisions and request
receipts are private financial derivatives. A tax-purpose reserve is user intent,
not a computed tax obligation or deductibility decision. Typed insight facts,
scoped evidence IDs, meaningful-fact/current-proof hashes, suppression and
history have the same private classification. A hash is not public metadata.

No raw provider payload, credential, new identity field, third-party analytics or
LLM destination is added. Existing authorization applies independently to these
records and every referenced source. Public progress contains sanitized task
status/evidence only, never financial IDs/facts/digests. See
[planning](../architecture/PLANNING_INPUTS.md) and
[insights](../architecture/DETERMINISTIC_INSIGHTS.md) for bounded internal shapes.

P2-10 derived recurring candidates and explicit review history are sensitive
financial data: permitted source references, merchant, cadence/date estimates,
exact amount ranges and Owner overrides. They stay in the existing tenant-scoped
database, never logs/metrics labels or external services. Current Owner/source/
consent is required; an inferred pattern is not a confirmed financial obligation.

All current financial records are fictional synthetic fixtures. Treat the same
fields as sensitive by design; synthetic-only does not make secrets or authenticated
metadata safe to disclose. Never collect bank passwords, full account/card numbers,
CVV, SSN, unnecessary EIN or customer financial records for development.

Staff agreement proof keys and their source/namespace/generation tuples remain
sensitive internal metadata even when omitted from public responses and exports.
Scoped cleanup removes obsolete erased-source connection proofs; independently
needed retained-source proofs and shared namespace fences keep that classification.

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

## P1-17 review and projection data

Purpose/transfer receipts, revision digests, recipient/grant metadata and projection
amount/date/merchant are private financial derivatives. An approved business
projection is still scoped private data, never public dashboard metadata. Do not
log snapshots, digests, identifiers, notes or amounts; no raw provider payload,
personal remainder, account balance or supporting files are added to the projection.

## P1-23 local synthetic CSV input

Manual amounts/dates/descriptions, canonical source identities and import receipts
are private financial source data. A manual source is user supplied, never labeled
Mock or official provider verification. Raw CSV/filename remains transient bounded
request/browser memory; never put it in logs, metrics, queues, disk staging or reports.
Sensitive headers and SSN/full-number shaped values are rejected before optional
source-ID hashing. Hashes and request digests remain private metadata. Current
Owner/source consent applies independently of tenant/admin membership. See the
[bounded format and source contract](../development/MANUAL_CSV.md).

## P2-04 economic relationship intent

Matched amounts, source references/revisions, relationship decisions, confirmation
actors, evidence digests and idempotency receipts are private financial
derivatives. They grant neither source access nor recipient disclosure. Source
amounts/classifications/allocations remain authoritative and separate. No new
provider payload, notes, credentials, external destination or financial event
payload is collected. Current Owner and consent checks apply to both endpoints;
eight-field recipient projections stay unchanged. See the
[internal lifecycle contract](../architecture/ECONOMIC_RELATIONSHIPS.md).

## P2-21 invalidation metadata

Scoped workspace/configuration generations, opaque query/evidence digests,
request/completion identities and delivery notices are private internal metadata.
They contain no source snapshot or cached Money, but their identity links are
not public telemetry. New tables use FORCE RLS with no direct app/worker grant.
Only current Owner helpers return permitted scoped metadata; a receipt is never
financial authorization. Protected export exposes only the requester's request
ID, completion time and selected workspace with a record type. Private hashes,
other workspace inventories, worker/principal and restore state stay internal.
See [invalidation lifecycle](../architecture/ANALYTICS_INVALIDATION_AND_REBUILD.md).


## P2-21 bounded service metadata

Owner authorizations, selected canonical/source references, explicit UTC support
bounds, policy identities, claims, job clocks and transaction descriptors are
private financial-access metadata. They are not a copied ledger and do not belong
in telemetry or broker bodies. Automatic history preserves the existing financial
derivative classification and records null human actor plus actual job/principal/
claim. Minimum-column readers never expose a raw provider or proof blob. See the
[service contract](../architecture/ANALYTICS_SERVICE_JOBS.md).

## P2-31 membership and administration history

Existing membership role/status/version and the new `tenant_member_changes`
records are private identity/administration metadata. Opaque tenant, actor and
target UUIDs remain linkable private identifiers, not public telemetry labels.
Request UUIDs and digests are internal retry evidence, not bearer capabilities.
Neither submitted JSON nor its private digest is returned by the audit reader.
No contact details, issuer/subject, credentials, source inventories or financial
values are collected in this table or exposed by member-management endpoints.

The selected current administrator receives only the closed membership and
old/new role/status audit projections described in the
[contract](../architecture/TENANT_MEMBER_MANAGEMENT.md). Forced RLS and revoked
direct runtime table privileges protect the stored audit/receipt. Do not export
these references in logs, traces, metrics labels or public roadmap evidence.
Source-scoped financial erasure preserves this identity metadata under its
separate existing lifecycle; no new global identity erase or retention period is
implied. Independently retained operator recovery records contain only minimum
membership references/state/versions and remain private and purpose-limited.

## P2-38 management and identity contract inventory

`app.platform_management_grants` is private administrative authority metadata: opaque user/grant/tenant references, captured canonical issuer/subject, synthetic environment/instance, one capability and exact target scope, status/revision and timestamps. It contains no contact address, credential, provider token, bank fact or financial count. Captured identity stays private; the own-context API exposes only the closed grant/scope/revision projection. The table is forced-RLS with protected maintenance and fixed-function application access.

Identity-method readiness and enrollment/delivery descriptors are evidence and correlation metadata, not verification/admission or financial consent. Stored `Principal.email` can be historical and cannot prove fresh contact ownership. Delivery addresses and action secrets remain separate SecretStr arguments to the future private port, never ordinary request/result DTO fields or telemetry. No capture store or real sender is added here. See the [compatibility matrix](../architecture/IDENTITY_PROVIDER_COMPATIBILITY.md).

## P2-39 private synthetic capture boundary

Synthetic message bodies, action links/codes, recipient aliases and capture/SMTP capabilities remain secret. Delivery metadata is minimized. Bodies live only in bounded harness process memory and authorized private pipes, with no public API, ordinary log, screenshot, table, export or backup destination. No real contact or financial payload is introduced.

Current owned R8 prevents the test issuer's contact-detail console events only in
explicit capture mode; root service diagnostics and the secret guard remain.
Default/shared logging is unchanged. Fresh actual verification must produce no
secret findings; deleting logs after a failure is not a passing check. Retained
findings are only bounded fixed service/kind enums, never matched text or derived
identity references. This is not a production audit-policy decision: real delivery
must separately preserve privacy-safe security monitoring and appropriate event
redaction. Source-bound results/failures remain in the P2-39 report.

Implementation preparation and current evidence: [capture contract](../architecture/IDENTITY_DELIVERY_CAPTURE.md) and [P2-39 report](../implementation/phase-02/reports/P2-39_REPORT.md). Actual protocol launch requires the scoped resource decision; code or L0 checks alone are not L1/provider/release proof.
