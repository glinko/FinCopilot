# Threat model — P0-11

## P2-22 derivative lifecycle and customer access transparency

Threats include misleading customers about human access, treating membership or
banking OAuth as staff-analysis agreement, replaying a saved evidence/download
reference after revocation, cross-workspace export expansion, and restored jobs
or grants reviving old authority. A separate threat is overbroad cleanup: deleting
another Owner's facts, another tenant's records or a global presentation choice
when one source workspace is erased.

Controls reuse current server-side Owner/source/consent, recipient and explicit
staff/service boundaries. Customer Data and access consumes current self-authority
and document APIs, customer-filtered activity from the existing actor/customer
audit endpoint, and reviewed withdrawal actions. It identifies
human administrator/specialist review, document/version/purpose and effects on
service; no UI assertion supplies permission. Staff reads do not grant export,
financial mutation, erasure or source management. The synthetic agreement neither
backfills legacy acceptance nor authorizes hosted-provider human review.
Existing-record withdrawal retains its recorded scope/proofs and bypasses bank
inventory recapture, so newly added accounts or revoked processing consent cannot
trap a customer in old review authority. Current Owner/document, exact scope and
CAS/replay validation still prevent another actor or altered grant from using it.
Surviving multi-workspace agreements must not retain obsolete erased-source
connection proof keys. Scoped cleanup removes those private coordinates while
preserving retained source proofs and shared namespace generation fences; a
blanket namespace purge could destroy independently valid remaining authority.

Current authority is rechecked for financial reads, evidence, queued execution,
publication and private download. Recipient projections remain exactly eight
fields; unresolved overlap withholds affected totals. No-store responses and
browser request/tenant/session invalidation prevent late responses from being
presented as current data. Source scope never follows from tenant navigation,
presentation mode, an audit reference, a dirty generation or a receipt.

Ordered scoped erasure covers relationship, recurrence, planning and insight
history plus staff authorization/audit and analytics job/invalidation descendants.
Cross-source bank facts remain independent; multi-workspace insight content is
withheld from a single-workspace export. Private journal verification/replay
precedes restored service; staff and analytics quarantine runs even for an equal
journal head. Service withdrawal or quarantine cannot erase manual decisions or
become a fresh Owner grant. Global preference read/reset retains its independent
identity boundary. Physical local cleanup never manufactures provider/backup
confirmation, a production retention term or global identity deletion.

Absent contacts/challenges/capture, invitations/enrollment, administrative
history, versioned brand and preset producers remain explicit integration attack
surfaces for their assigned tasks. They must prove secret/contact minimization,
protected capture TTL/size and nonce-owned cleanup, scoped lifecycle and current
generation fences before use. Unavailable protected statistics also grants no
identified or aggregate access; its actual collector needs separate disclosure,
purpose/source and lifecycle evidence. Current negative checks are not future
MR-16/TR-20/STAT-04 implementation proof. Source-bound P2-22 results and remaining
producer obligations are recorded in its report and P2-24/51 integration handoff.

## P2-26 presentation boundary

Threats: cross-account late writes, stale multi-device overwrite, user-controlled
tenant defaults, forged MODERN availability and restoration of an old cutover.
Controls: authenticated current-principal function context and explicit write
binding, strict CAS with reset tombstones, no tenant override, runtime-denied
rollout function, consistent protected DB restore and session invalidation.
Client invalidation rejects late replies and preserves the prior confirmed state
on failure. UI metadata exemption from financial quarantine is one exact route;
unknown child routes remain quarantined. Mode never grants financial/source rights.
See [contract](../architecture/PRESENTATION_CONTRACT.md).

## P2-11 / P2-14 derived decisions and replay

Expanded insight rules revalidate actual planning, economic relationship and
attribution producers. Robust anomaly/income policies are explicit versioned
inputs, not universal financial thresholds. Feedback never revives a dismissal
or confirms source facts; absent P2-12 cash evidence cannot create a shortfall rule.

Threats include forged paid/reflected flags, duplicate settlement after canonical
source reconciliation, future income silently funding a primary estimate,
reserve double counting, and technical receipt changes resurfacing dismissed
observations. Controls keep manual intent and original bank facts separate, allow
only explicit current canonical settlement references, recheck family collisions
on delivery, preserve unknown reflection/coverage and segregate conditional
income. No Safe to Spend value is computed by these input services.

Insight rules consume authorized deterministic producers and closed exact template
facts; no LLM or permanent price/fraud inference. Current source/history/decision
proof and current Owner/consent are rechecked independently of stable financial
identity. Captured quantitative facts are withheld until recomputation. Forced
RLS, CAS/request receipts, scoped history and first-consumer export/erasure/reset
wrappers prevent alternate app-table writes or restored disclosure. Real negative,
concurrency and restore evidence is recorded in the
[joint report](../implementation/phase-02/reports/P2-11_14_PARALLEL_COORDINATION.md);
a pending test is never a verified control or phase acceptance.

P2-09/P2-10 extend internal derived analytics only. Coverage/client flags and old
automatic recurrence results are not current truth or access grants. Mitigations:
actual acquisition-bound coverage, current canonical/source/consent checks,
same-definition comparable windows, exact arithmetic, private RLS recurrence
tables, append-only review/request records, CAS and current-proof replay guards.
False/null/stale enrichment never reuses an older positive hint; unknown history
cannot prove cancellation. Manual confirmations/overrides survive detection;
incompatible source evidence becomes review, and source/Owner revocation still
denies. Privacy export/delete/reset/restore cover new stored state from its first
consumer. No new public API, provider request, financial AI or processing activation.

Scope: current modular monolith and separately authorized synthetic review system.
Consent/audit extend accepted identity, tenant, source, worker and telemetry
contracts. Customer banking, payments and external financial AI are disabled.
This is an engineering model for review, not penetration-test or compliance proof.

## Assets and trust boundaries

Browser IDs/inputs, provider responses, broker envelopes and portal uploads are
untrusted. The BFF validates hosted OIDC and owns encrypted server sessions;
selected tenant/generation/CSRF are checked server-side. PostgreSQL separates app,
migration and worker roles; FORCE RLS plus narrow writers protect canonical source
facts, revisions, balances, allocations, consent and audit. Tenant, workspace,
economic ownership, attribution and purpose consent are distinct boundaries.

Mock delivery is network-free and fictional. P0-09 Sandbox experiments remain
separate operator-authorized activities. RabbitMQ carries typed references to a
worker allowed only its fictional marker, with no financial table access. Redis
holds authenticated sessions, not a financial cache. Private technical telemetry
excludes source/customer IDs and payloads. Portal collaboration uses separate
project grants and untrusted quarantine. Root/Docker/migration operators, approved
secret storage and backup holders remain privileged trusted boundaries.

| Threat | Mitigation | Residual / verification |
|---|---|---|
| TM-01 token substitution/login CSRF/session theft | Fixed OIDC issuer/audience/type, PKCE/state/nonce, bounded JWT/JWKS, HttpOnly host cookie, short encrypted session, Origin/CSRF | Upstream revocation/MFA and production identity policy need separate evidence |
| TM-02 guessed/cross-tenant objects/admin bypass | Active tenant/member, source Owner, compound FKs, FORCE RLS, no email/domain/default inference | Object/list/count/balance/attribution and pooled-context negatives |
| TM-03 role mistaken for consent | Explicit versioned grant; no backfill; independent financial_data/synthetic_demo purposes | Old sources/unbound scopes become inert until explicitly authorized |
| TM-04 revoke versus in-flight write | Shared consent row lock through effect+commit; exclusive revoke lock; exact immutable worker binding | Both lock orderings tested; no timeout/RLS weakening |
| TM-05 stale cache/queue revives access | No backend financial cache; no-store/refetch; exact consent ID/revision at worker execution | New grant cannot revive old scope; future cache/export/derived paths need invalidation |
| TM-06 exceptions/log disclosure | Closed telemetry schema, suppressed raw library/access logs, hidden SQL parameters, safe API errors, no audit payload JSON | Fake-token/amount exceptions and exporter negatives |
| TM-07 audit forgery/actor misattribution | App SELECT-only; private event writer; session_user distinguishes operators; lifecycle triggers | No fabricated user UUID; rolled-back events are not durable denial audit |
| TM-08 correction/allocation corruption | Exact Money, immutable source history, revision locks, atomic signed allocations, no implicit FX | Existing financial regressions remain mandatory |
| TM-09 broad provider profile token | Mock namespace/source gates; no browser profile token; independent Sandbox configuration | Live account scopes, signatures/replay and rights remain Phase1 gates |
| TM-10 worker privilege/message injection | Non-bypass role, typed references, immutable principal/source/owner/purpose/generation/expiry and exact consent | Actual broker/retry/crash checks; no impersonation or financial privilege |
| TM-11 tenant offboarding/Owner transfer | Active tenant/member/Owner independently rechecked; grantor-specific consent; immutable old service binding | No cross-tenant transfer or hidden support/admin access |
| TM-12 backup restores withdrawn state | Protected isolated recovery evidence; no automatic live cutover | Production recovery must replay authoritative revocations before service |
| TM-13 root/shared host/backup compromise | Separate operator authorization, protected secrets/backups, private listeners, environment pinning | Trusted-root and compact single-host availability risks remain explicit |
| TM-14 untrusted uploads/SSRF/resource abuse | Existing portal ACL/quarantine, bounded requests and fixed hosts/transports | No arbitrary URL fetch/webhook or financial upload feature |

## Review conditions

Require real DB grants/RLS, raw-writer denial, browser session/CSRF negatives,
worker revocation races, audit scope/redaction and synthetic clean/upgrade/restore
evidence. Reports record actual source pins, commands, failures, skips and limits.
No critical isolation defect may be deferred merely to reach review.

See [risk register](../management/RISK_REGISTER.md), [classification](DATA_CLASSIFICATION.md)
and [incident response](INCIDENT_RESPONSE.md). Reassess for new provider/account
scopes, caches, tenant lifecycle APIs, external processing or production plans.

## P1-08 storage boundary delta

New risks are forged cross-tenant/source references, provider identity relabeling,
stale source generations, duplicate external processing and lost provenance on
cutover. Compound FKs, immutable identity/history, explicit route revisions,
known-disabled upstream checks and no runtime DML reduce these at storage level.
Source metadata RLS and lock checks retain actual Owner/authorizer/consent scope;
profile-wide metadata is not exposed. Trusted maintenance remains privileged and
is audited by minimal references. A proof digest is not a verifier or an access
grant. No Sandbox ingestion, token issuer, webhook receiver or dispatcher is
activated; those tasks must verify rights, signatures, budgets and current consent
again. See [storage contract](../architecture/PROVIDER_STORAGE.md).

## P1-04 Profile/session delta

Threats: forged/cross-tenant Profile IDs, mislabeled key/configuration, concurrent
duplicate provisioning, ambiguous mutation retries, lease replay, revoked-consent
resurrection, broad token disclosure and failed cleanup. Controls: independent
remote UUID, explicit tenant/config/actor/scope records, durable attempt/consumed
claims, fixed hosts/version and Sandbox Environment verification, exact source/
consent/generation locks, single-use local expiry and no raw browser tokens.
Provider tokens are used only for the closed metadata identity check and revoked
after use. Unknown issuance/revoke outcome is a residual risk, not success.
No Connector, account query or financial-data processing is activated; finer
rights/purposes and full Profile coverage remain P1-05/21 review. See
[Profile contract](../architecture/PROVIDER_PROFILES.md) and task evidence.


## P1-05 synthetic Connector trust boundary

Untrusted UI/SDK-style exit hints cross the BFF into a proof-checked attempt,
then a server-owned Mock source verification port and restricted atomic SQL
staging writer. Defend callback substitution/replay, cross-tenant/source access,
stale session/consent/configuration, duplicate start, late callback after cancel
and completion/cancel races. No real token, external SDK, bank credential or
financial payload crosses this boundary. Modal state/proofs clear on scope loss;
unknown results remain errors/status checks. The pending ADR-018 explicitly
separates future Profile-wide token exposure from this closed Mock boundary.


## P1-05 approved Sandbox bearer boundary

Profile-wide token disclosure requires fresh remotely verified empty exclusive
Profile and current source scope. Fixed server queries verify Profile and each
account connection independently. AES-GCM binds escrow to tenant/config/env/
attempt; sealed expiry is checked before forgetting a known token. Separate
cleanup capability/leased claim prevents arbitrary cross-config escrow retrieval;
no user impersonation, financial imports or direct runtime DML. Durable issue
claims prevent uncertain POST retries. Process loss after revoke can recover
via explicit invalidated401 outcome. Outages delay cleanup and block issuance.

Host SDK bytes are SRI-pinned; debug-query/framed launch denied, SDK state cleared
on exit/expiry/scope loss, no app browser storage or token URLs. Global parent
CSP blocks vendor telemetry even after SPA navigation. The vendor iframe remains
a distinct processor/deployment boundary, not certified by a parent-script audit.
See QUILTT_CONNECTOR_SDK_AUDIT and CONNECTOR_RUNBOOK for actual evidence/limits.


## P1-06 account metadata persistence

The verified Connector inventory now crosses into canonical account metadata via
a fixed database writer. Forged callback IDs, wrong tenant/actor/nonce/browser
generation, stale Profile/configuration/consent or expired attempts must have no
write effect. Database locks bind validation to commit; every staged inventory
item is processed and no absence means deletion. Unknown currency cannot become
USD/zero. No matching by label/suffix establishes an account relationship.
A business/household designation is versioned metadata: target membership confers
no source access and a stale revision cannot overwrite a newer decision. Source
owner/consent RLS governs reads; runtime DML/internal receipt execution is denied.
The token cleanup boundary stays unchanged; no populated Profile token is minted.
See [account contract](../architecture/ACCOUNT_DISCOVERY.md) and P1-06 test evidence.
## P1-07 existing-Profile repair boundary

Accepted ADR-019 adds an opt-in populated Sandbox Profile capability. Defences:
sole source Owner/full exact inventory proof on every launch and after callback,
no subset/shared/unmapped scope, pinned tenant/member/Owner/consent/config/Profile/
binding/source generations, nonce/browser proof, one active memory-only SDK launch,
durable one-use issuance and authenticated encrypted cleanup. Foreign/replaced IDs,
unknown enums and stale callbacks fail closed. Acquisition gates serialize with
local disconnect at gateway and protected financial writers. Cooldowns bound new
intents without blocking disconnect. Refresh denial cannot fabricate freshness.
Repair cancellation preserves the populated Profile; no broader Profile revoke is
used as a shortcut. A remote inventory may change after verification; this remains
a synthetic-only bounded capability, requiring vendor E2E before external enablement.
See [runbook](../operations/CONNECTION_LIFECYCLE_RUNBOOK.md). No production rights,
customer-data access or provider permission is established by fixture tests.
## P1-09 untrusted bank-field normalization

The pure boundary rejects non-exact amounts, unsupported currency/exponent,
ambiguous date precision, bounds and mismatched account references without
truncation, rounding or guessed classifications. Duplicate page identities yield
gaps; successful/empty pages prove no history completeness or authoritative absence.
Enrichment cannot overwrite bank facts. Scoped references are metadata, never an
authorization cache. Current non-bypass writers still deny foreign, stale, revoked
or disconnected sources; future ingestion rechecks current consent/generations
before atomic facts/metadata/issues/checkpoint persistence. No new network/HTTP
surface, credentials, raw issue archive or production processing is enabled.

## P1-10 receiver/notification delta

New optional boundary: fixed Quiltt raw HTTP route → signature/timestamp/bounds
verification → exact operator/config/Environment/Profile/source resolution →
minimal durable inbox → lease-fenced publisher → restricted notification consumer.
Default-off registry and unchanged proxy preserve current activation state.
Wrong key/environment, future/replayed requests, duplicate headers/JSON, oversized
requests, spoofed tenant metadata and ambiguous refs cannot produce a receipt.
Current source/Owner/consent checks and captured generations prevent stale/revoked
notification work; no event directly mutates facts, connectivity, history coverage
or a cursor. Crash/lost-publish receipts recover with fenced claims/idempotent
wakeups, bounded retries and durable terminal state. No raw body/secret diagnostics.
See [verification](WEBHOOK_SECURITY.md) and [inbox](../architecture/WEBHOOK_INBOX.md).
Hosted delivery/rights, future importer atomicity and P1-21 retention/deletion/
restore suppression remain explicit enablement/consumer obligations.

## P1-11 initial/history delta

Optional ready hint or actual Owner intent -> immutable scoped work -> fenced
claim -> verified Sandbox key/Profile inventory -> bounded bank-only read ->
normalization -> current-authorization atomic facts/provenance/issues/checkpoint/
outbox. Current roots reject queued/in-flight revoked or regranted consent,
foreign identities, expanded inventory and changed generations. Source/work locks
serialize imports; ciphertext authenticates run/source/revision; cursor loops and
late constraints cannot advance progress or overwrite a newer claim. Missing or
unordered history never proves removal or replaces confirmed financial decisions.
Quiltt Basic Auth is fixed-host, two-query, server-only and introspected SANDBOX;
there is no new browser token/session-issuance path. Dedicated queues and bounded
claims/retries/cooldowns recover broker/process loss without raw-data messages.
Default-off operation and customer/production gates remain. Vendor-hosted Basic
read validation, deployment/usage budgets and P1-21 erasure remain pre-enablement
work, not claimed experiments or production readiness.
## P1-12 polling/coalescing/cooldown threats

Mitigate lost/reordered/duplicate hints with durable request UUIDs, captured run
barriers and periodic overlapping reads. Failed pages cannot acknowledge later
requests or advance a financial checkpoint. Current source/consent proof and
fenced leases apply before acquisition/persistence. Fixed source/configuration
cooldown prevents fresh runs/bindings bypassing429; exhaustion closes polling for
Owner attention. Direct old fixed-writer entry points are private after wrapping,
so workers cannot bypass the new guards. Actual negative/race/recovery evidence
belongs to the [P1-12 report](../implementation/phase-01/reports/P1-12_REPORT.md).


### P1-13 ambiguity, stale bank facts and source substitution

A similar amount/date/merchant never merges records. Fixed operations select only
immutable worker-observed bank facts; current consent/full source proof, canonical
revision and source choice fence stale or unselected-source writes. Independent
source authorization is mandatory even after identity confirmation. Removed bank
facts cannot resurrect from posted snapshots, ambiguous captures remain separate,
and a shadow with independent decisions cannot be silently discarded. No public
mutation route or arbitrary bank-amount input is introduced.

### P1-15 stale/foreign enrichment and overcollection

Fixed minimal reads verify schema/exact Profile inventory; bank identity and
current source/canonical/route proof fence stale or substituted results. Alias
rights remain independent. Digest uniqueness and atomic run/result/outbox writes
prevent duplicate effects. Bank-only import survives enrichment failure. Unknown
upstream causal alignment/confidence stays explicit; no confirmed-class overwrite,
Profile Insights or direct duplicate submission. Contract/native SQL evidence is
synthetic-only; production/data-use rights remain separate.

### P1-16 category overwrite and mapping substitution

Manual category CAS/history and legacy-manual fingerprints prevent silent overwrite;
source changes require re-review. Exact tenant/binding/schema mapping releases cannot
be substituted across providers. Ambiguous/tied latest observations fail to a visible
conflict; no guessed confidence or economic/tax meaning. Forced-RLS fixed functions,
Owner/consent checks and reconciliation-before-row lock order protect persistence.
Reconciliation atomically refuses to hide a source with category decisions. No
network capability, additional writer role or administrative bypass is introduced.

### P1-17 purpose overwrite, false transfer and disclosure resurrection

Independent purpose CAS/manual fingerprints and exact allocation writer preserve
other dimensions and old valid state. Opposite-amount/date candidates are uncertain
and cannot merge facts or silently alter totals. Separate explicit allowlist grants
prevent business attribution from granting personal source access. Exact source,
consent and membership generations plus locked reads/revocation fence stale proofs,
role return and races. No global hidden counts, raw source IDs or admin bypass.
The source RLS boundary stays intact; synthetic-only guard gates the new reader.


### P1-21 export leakage, confused erasure deputy and restore resurrection

The bounded [ADR-023](../decisions/ADR-023-sandbox-privacy-lifecycle.md)
implementation supersedes earlier future P1-21 handoffs for this Sandbox scope;
[current controls and recovery limits](PRIVACY_LIFECYCLE.md) and
[source-bound evidence](../implementation/phase-01/reports/P1-21_REPORT.md)
remain authoritative. One source Owner workspace or one current recipient
projection is allowed. Recipient export contains exactly eight business fields, never the
personal source/remainder; recipient membership cannot authorize source erasure.

Fresh signed OIDC auth_time for the same actor and an exact action proof resist
stale or replayed intent. The proof lasts at most five minutes and is used once. Independent AEAD keys bind encrypted chunks
to tenant/actor/job/scope/ordinal/expiry; downloads check current rights and expire
within one hour. Private key/control activation is explicit. Registered workers use
fixed scoped functions and verified per-transaction erasure receipts, with no
Owner impersonation/general table access. Pending token cleanup cannot discard
the only encrypted revocation material and falsely confirm local erasure.

An independently held signed journal/head survives financial backup restoration;
configured HTTP/worker transactions quarantine stale authority through actual
commit. Coherent rollback of the journal, trusted head and key custody together
is not cryptographically detected: operator custody is required. Direct authority
maintenance needs documented reconciliation. No generic unattended restore claim
is made; conflicting sequential workspace erasures require forward repair with
all intents/receipts preserved. Unsupported/shared provider deletion and backups
remain visibly manual; local success never becomes false remote/backup erasure.
Finer purposes/account rights, legal retention and production safeguards remain
separate decisions, rather than implicit permissions from this implementation.

## P2-21 stale work and completion threats

An event, dirty generation or completion receipt must never become a financial
grant. The fixed receipt wrapper returns status/opaque metadata only; no direct
financial table permission is added. Owner rebuilds recheck current rights and
source generations, preserve manual decisions, and roll back derived effects
with a failed final checkpoint. Input hooks exclude automatic output upserts to
prevent endless refresh loops. Separate workspace epochs avoid a tenant-wide
financial-change counter across unrelated owners. Restore quarantine and its
old-event cutoff prevent restored metadata from reviving stale authority.
The maintainer accepted bounded Sandbox service delegation in ADR-028;
metadata-only delivery is not proof of its actual implementation. Actual restricted
role, race and recovery evidence belongs in the P2-21 report.


The separate service has no canonical table SELECT/DML. Actual-login registry,
Owner grant, claim/lease and transaction-bound SQL descriptors gate closed reads.
Normal human getters return null even when the service sets forged identity
settings. The Python capability additionally seals its issued session, namespace,
policy and clock so copied contexts cannot alter financial evidence identities.
Repeatable Read plus locked rights roots and final epoch CAS prevent preflight/
projection races. Deferred automatic-history constraints prevent partial effects
from committing without the matching completed job/principal/claim. Scope guards
apply before data reads; missing support history or plans is denied rather than
silently widening the grant or manufacturing complete evidence. These controls
require actual restricted-role, concurrency and restore proof in the task report.

## P2-31 member enumeration, privilege loss and recovery threats

The [member-management contract](../architecture/TENANT_MEMBER_MANAGEMENT.md)
keeps directory/object/audit/count authorization at the current selected-tenant
administrator boundary. Membership endpoints disclose no contact/issuer search,
financial source inventory or bank facts. Direct writes and audit-table reads
remain unavailable to application/worker roles; forced RLS and narrow fixed
functions do not widen Owner or recipient authority.

Two administrators cannot concurrently remove the last active administrator:
the narrow tenant-first write lock serializes decisions before normal shared
context locks, then rechecks actor authority and target revision. Browser session
generation and CSRF resist stale/cross-site decisions. Current authority is
checked before receipt replay; a changed target, altered payload or lost role
cannot reapply an earlier grant. Self-demotion clears the active browser context.
Existing membership generation/invalidation fences prevent role return from
reviving old staff/job proofs while preserving independent bank facts.

Contention is an unavailable/conflicting operation, not successful authorization.
Sanitized 409/503 outcomes preserve fail-closed behavior and require fresh state
verification before retry; raw SQL, submitted JSON and private identifiers must
not appear in ordinary error logs or telemetry.

A coherent old database backup can contain obsolete active membership or admin
state. The database receipt itself cannot detect or authorize that restoration.
The existing protected restore gate therefore requires comparison with the
independently retained operator record before readmission, alongside journal
suppression and staff/job quarantine. Missing current evidence keeps admission
closed. This is an explicit manual recovery boundary, not unattended authority
replay or a claim that shared production deployment has been secured. Actual
restricted PostgreSQL, concurrent mutation and synthetic recovery outcomes belong
to the P2-31 report.

## P2-38 management confusion and identity readiness

New risks are role-to-platform privilege inference, exact-scope substitution, stale/rebound canonical identities, replay of restored management grants, and presenting descriptive or historical identity metadata as current verification. Controls are separate protected manual capability enrollment, forced-RLS private records, immutable identity/scope/instance capture, exact current predicates, transaction locks/revalidation, generation-bound BFF reads and unconditional pre-admission recovery quarantine. No management context bypasses financial/source/consent/RLS checks.

Readiness records explicitly preserve L0/L1 versus future external L2/release L3. Unconfigured phone/social delivery remains unavailable; generic OTP/catalog fixtures do not prove a phone verifier or hosted provider login. The isolated catalog probe uses only the existing nonce-owned issuer, a fresh synthetic bootstrap operator, fixed internal endpoints, disabled proxy/redirect following, in-memory secrets and a closed version/capability projection. It performs no external send, shared realm change, financial read or installation. A missing selected real delivery adapter never falls back silently to capture. Future capture, social and enrollment consumers retain their own actual integration obligations.

## P2-39 private synthetic capture boundary

P2-39 addresses wrong-run/actor/tenant/recipient/purpose/browser/generation lookup, leaked/guessed capability, ambiguous SMTP alias, idempotency conflict, delayed revoke race, resend budget reset, oversize/idle memory retention, delivery failure fallback and real/mock configuration mixing. Private internal network/no public listener, random separated credentials, immutable aliases, bounded parser/store and component-owned expiry compose the controls. Genuine issuer token semantics remain separately observed; hiding a capture is not token revocation.

Implementation preparation and current evidence: [capture contract](../architecture/IDENTITY_DELIVERY_CAPTURE.md) and [P2-39 report](../implementation/phase-02/reports/P2-39_REPORT.md). Actual protocol launch requires the scoped resource decision; code or L0 checks alone are not L1/provider/release proof.
# Published entry and customer admission candidate (2026-12-14)

P2-40/41 adds an anonymous allowlisted brand projection and protected publication/
customer-admission writers. Unsafe assets, arbitrary issuer/return URL, stale
publication/lifecycle, confused tenant, contact-based identity merging, invitation
prefetch/replay, approval escalation, partial provisioning and unknown delivery
are explicit negative cases. Candidate defenses retain immutable owned assets,
exact server-resolved one-use encrypted intent, current locks/CAS/generation/CSRF,
fresh signed contact, fixed customer role and deferred atomic-completion guards.
Private invitation outbox/key/capture boundaries are described in the
[runbook](../operations/CUSTOMER_ENROLLMENT_RUNBOOK.md). Unit evidence and prepared
native scenarios do not establish actual complete L1 enforcement; reports retain
outstanding SQL/browser/restore checks. Existing financial/source consent and RLS
remain governing. P2-42's all-old-session credential/contact revocation gap is
explicit; it is not fixed by action-status hints, optional logout UI or a brand
publication. No production sender, retention SLA or release is activated.



## ADR-031 owned revocation experiment

Threats include password/contact mutation leaving signed bearer or other-browser
SSO authority valid, callback loss, conditional logout, stale pending logins,
positive introspection caching, malformed authority replies and restore/cache
revival. The isolated option-A candidate combines exact-user issuer-side removal
with uncached signature-bound introspection and precommit browser revalidation.
Missing/inactive claims deny, outages fail unavailable, and transport is fixed,
verified-TLS, no-proxy/no-redirect with a2second total/16384byte bound. Source
inspection and proxy Java contracts do not establish atomic native cache/race
behavior: ADR-031 CR-01–12 remain the explicit evidence requirements. The
permanent portal and external delivery are outside this candidate activation.

The isolated previous-address notice must not turn untrusted event details
into an arbitrary mail relay or disclose a replacement contact. Only the
owned realm and private capture endpoint are allowed. A committed change
is rechecked in a fresh transaction against the verified subject. The
message is fixed and contains no action link. The harness consumes exactly
one bound notice, checks its sender, recipient and content privately and
returns only a receipt. Missing evidence fails the check. Delivery failure
does not reinstate revoked authority.

An old refresh may race a password change after session enumeration.
The ADR-031 isolated probe checks the newly issued bearer as well as the
original bearer after the new password works. Issuer-side overlap and
post-change refusal are separate required observations. The timing hook
never changes who is authorized. Only disposable test processes enable it.

### P2-42 isolated verification update

[Native evidence](../implementation/phase-02/reports/P2-42_REPORT.md)
now covers rollback and concurrent contact reads, old-session denial,
a persisted dormant session, issuer outage and recovery. The test-only
subject selector grants no client offline authority. The private probe
process is scoped to the contact stage to avoid overlapping enrollment
memory. On failed sibling startup, cleanup still requires project and
exact inbox ownership. The shared portal has no approval for these hooks.

### P2-43 synthetic phone verifier

The dedicated issuer accepts two fixed fixture destinations. A recycled
number cannot replace an existing password or independent recovery key.
No email alias or membership is inferred. Login requires password and
a fresh bound code. Contact replacement also requires a previously enrolled
recovery key, reset requires that key and a fresh code. Both rotate the key
and revoke sessions. The old destination receives a private notice.
[ADR-032](../decisions/ADR-032-sandbox-phone-verification.md) defines the
budgets. One JVM owns the rolling counters and committed selector map.
Never restart this as a persistent or clustered service. On loss of state
dispose of the full run and all identities. No active sessions, real SMS,
access to financial data or administrator grants may be migrated from it.
The internal capture process exposes no host port. Retrieval uses a separate
control secret and an owner-only socket. On incomplete cleanup stop the
probe and reconcile only resources matching its nonce and image.

### P2-44 disposable broker

Matching email, missing email and local identity are independent. Unlinked
upstream subjects reach an explicit confirmation form. They cannot create
a local account, receive a tenant, or obtain a financial permission. A fresh
upstream proof and the target local account password authorize association.
Removing a method also requires fresh local password verification and a
working independent password. An upstream-only actor cannot use that route.
Five failed proofs in fifteen minutes exhaust the shared disposable budget.

The issuer binds each form to the realm, client, authentication root, tab,
operation group and verified subject. Consumption is atomic. A single JVM
serializes association changes through transaction completion and invalidates
earlier forms. Failure rolls back the change. No reserved state survives a
run. This mechanism is unsuitable for multiple issuer replicas. Future hosted
configurations must verify concurrency, recovery, retention and logout again.
See [ADR-033](../decisions/ADR-033-isolated-broker-linking.md).

### P2-46 private Apple fixture

[ADR-035](../decisions/ADR-035-isolated-apple-broker.md) permits two
synthetic TLS sites in a disposable browser. DNS and public listeners are
unnecessary. The CONNECT allowlist fixes both sites to an ephemeral loopback
server with a per-process certificate pin. Its gateway forwards only the
specified routes. Registration, JWKS and token operations stay private.

A cross-site POST carries no application authority. Require exact origin,
cross-site navigation, a short-lived state and the corresponding host-only
Secure HttpOnly SameSite=None cookie. Reject duplicate fields and ambiguous
cookies. Bind each tab independently. A failed browser check must not consume
another tab's response. Redeem a valid return once, then exchange the new
opaque handle only with the bound S256 verifier, Basic client authentication
and short-lived signed client assertion. The synthetic signer stays in the
issuer JVM and registers only its public key. The bridge and test provider
share a disposable process. Hosted isolation and custody remain unverified.

The issuer checks the signed identity and nonce. Unsigned profile data,
relay addresses and missing or changed claims confer no local contact,
link, enrollment or financial permission. Keep native local proof, explicit
confirmation, last-method protection and session revocation. No activation
on shared realms. Rebuild the isolated stack on key loss or rollover.

### P2-51 · Combined registration and management checks

Test the transitions between trust domains. A verified contact proves control
of one challenge. It cannot merge subjects, enroll an operator, assign staff
or authorize source access. Re-evaluate admission after a policy change and
reject stale sessions on write. Revoke delegated searches on a role, agreement
or source change. Check counts and pagination as well as rows. An aggregate
reader must not be able to drill through to either individual endpoint.

Treat a captured challenge as a credential. Keep the test issuer and capture
transport private to one owned disposable run. Missing provider configuration
or delivery failure must never redirect real messages to a test inbox.
See the [verification and recovery guide](../implementation/phase-02/reports/P2-51_MANAGEMENT.md).
