# Scoped privacy lifecycle — current source and derivative inventory

Status: synthetic-only implementation contract. This inventory records actual
source descendants and boundaries; source-bound verification belongs in the
applicable task reports. It is not a deletion receipt or new retention
policy. Existing accepted consent, Owner and ADR-021/022 grant contracts remain.
The maintainer approved the bounded [ADR-023 Sandbox policy](../decisions/ADR-023-sandbox-privacy-lifecycle.md).
Runtime activation remains explicit; absent private control configuration, no
privacy lifecycle or restore-safety guarantee is advertised.

## P2-22 scope and lifecycle boundaries

The current Phase2 lifecycle extends the accepted Owner operation, rather than
creating tenant-wide or identity-wide erasure. Membership deactivation, source
financial-data withdrawal, staff analysis withdrawal, analytics service-grant
withdrawal, provider disconnect and financial erasure are separate operations.
None implies deletion of another tenant, another Owner, a global identity or an
external provider Profile. Permanent member removal and global identity deletion
remain outside the accepted ADR-025 scope. Local, external and backup receipts
retain their separate meanings.

| Current Phase2 records | Export / retention / erasure / restore boundary |
|---|---|
| Economic relationship intent, history and receipts | Source-bound export rechecks every referenced endpoint; scoped erasure removes touching derivatives while preserving the other endpoint's bank facts. Existing suppression authority applies before restored access. |
| Recurring candidates, overrides, review history and requests | Workspace export includes authorized revisions in section7; bounded child-first erasure includes requests/history/headers. Restored history does not recreate source authority or turn an inference into a confirmation. |
| Planning plans, occurrences, settlements, revisions and requests | Authorized history is merged into export section8; bounded child-first erasure precedes source cleanup. Cross-source settlements do not authorize another source's disclosure or deletion. |
| Insights, typed evidence, dismissal/usefulness/review history and requests | Section9 exports authorized revisions; multi-workspace content is withheld from a single-workspace export. Erasure removes overlapping derivatives before source parents; restored decisions cannot bypass current source/consent checks. |
| Customer staff-analysis agreement, source-rights evidence, delegations, requests and minimized read audit | Self-authority, existing actor/customer-scoped audit reads and authorized workspace export are distinct from staff financial reads. The customer view displays only activity concerning that principal. Workspace erasure removes or shrinks overlapping metadata without widening remaining scope; protected restore quarantines agreements, rights and delegations before service resumes. |
| Analytics invalidation epochs, notices and completions | Export includes only minimized requester-owned completion metadata. Bounded workspace erasure drains notices/completions, including empty source workspaces; restore rotates epochs and clears old completions/notices even at an unchanged journal head. |
| Sandbox analytics service grants, jobs, claims and execution contexts | Export minimizes own enrollment/attempt metadata and omits internal claim/proof material. Erasure clears overlapping job authority and descendants. Withdrawal immediately denies old execution/results while preserving independent Owner records; restore revokes grants and quarantines pending work/contexts. |
| Principal presentation preference | Current-principal GET is its export; reset clears the explicit choice while retaining CAS revision/time. Workspace erasure/reset preserves this global identity metadata. Protected full-database restore includes preference/cutover; no global identity erasure operation is added. |
| Recipient-derived totals and evidence | Reads recompute/revalidate current verified contributions; no new persistent recipient financial store or source permission is introduced. Exact eight-field projection exports remain unchanged. Revocation denies totals, references and download before asynchronous cleanup. |

No new retention duration, legal basis, collection field, production storage
protection or complete-backup deletion claim follows from this inventory. Current
financial responses use no-store and current authority; browser state must reject
late responses after tenant/session/scope changes. A cached reference, role,
agreement, event or completion is not a current data grant.

The customer Data and access interface reuses the current staff document,
self-authority, audit and withdrawal APIs alongside the existing Owner privacy
lifecycle. It explains identified human administrator/specialist review, current
agreement document/version/purpose, and the consequences of withdrawal. Staff
read permission grants no export, source management, financial mutation or
erasure. The agreement is the bounded synthetic Mock policy, not a production
legal or hosted-provider license. UI/identity/browser evidence belongs in
[P2-22's report](../implementation/phase-02/reports/P2-22_REPORT.md).

Withdrawal of an existing recorded agreement keeps its captured resource, field,
period, document and source-proof metadata unchanged. Current Owner authority,
current document validation, exact recorded scope and revision/replay checks
remain mandatory; growing bank inventory or revoked processing consent cannot
prevent this withdrawal. The action changes only withdrawal state, revision/time
and its minimized receipt/audit. It never recaptures a wider source grant.

When a multi-workspace staff agreement survives scoped erasure, cleanup removes
the erased workspace/account roots and obsolete source-connection proof keys.
Retained workspace/account/connection proofs and shared namespace generation
fences remain. Explicit captured-account cleanup also resolves original
connection coordinates from the captured account proofs after demo parent
cleanup; it does not sweep other sources or prune namespace-wide authority.

## Pending producer integration

Contacts/challenges, protected delivery capture, enrollment, invitations,
administrative management history, public/private brand revisions and presets do
not yet have their complete Phase2 producer interfaces in this source. P2-38/39,
P2-31/33/40–49 and P2-50 must add explicit minimal lifecycle handling when their
actual stores are introduced, and integrate current generation/quarantine hooks.
P2-39 owns actual protected capture TTL/size, run/actor/tenant isolation and
nonce-owned cleanup proof. No code/token/contact may enter ordinary telemetry,
export artifacts or screenshots. No speculative capture store, retention duration
or implicit global deletion is authorized here. Existing partial staff agreement
contracts are covered above; that does not complete enrollment or management.

P2-35's protected statistical collector also remains a separate producer with
purpose/source/disclosure and lifecycle obligations. Denying an unavailable
collector does not prove its future implementation. P2-24/51/52 must revalidate
actual integrated producers; absent-interface MR-16/TR-20/STAT-04 portions remain
named follow-ups, never passing transport, capture or collector evidence.

## Authority and inventory

| Data class / existing source | Scope and protected descendants | Lifecycle treatment to verify |
|---|---|---|
| Canonical bank facts | connections.workspace_id; accounts/transactions/transaction_versions.source_workspace_id | Exact source workspace, bank revisions and external-reference lineage; never a tenant/user-wide sweep |
| Source decisions and money | classifications, allocation_sets, transaction_allocations, balance_snapshots | Keep exact currency/minor units in authorized export; scoped ordered erasure without altering surviving sources |
| Canonical reconciliation | reconciliation roots, observations, account/source/transaction links and decisions; balance_source_choices | Preserve independently authorized other sources; explicit conflict if a scoped delete would destroy their evidence |
| Provider storage | source_bindings, account/transaction refs, route revisions, profiles/configurations | Bindings/refs are source-scoped; shared Profile/configuration is not deleted by a subset request; no tokens/upstream IDs in export |
| Connection/Connector control | local lifecycle/actions/repair; profile contexts/scopes/leases; connector attempts/staging/sessions/events | Stop current scoped authority, expire protected sessions; do not confuse local revoke/disconnect with upstream erasure |
| Synchronization | runs/checkpoints/work/pages/observations/issues, polling policies/refresh requests/cooldowns, source_readiness | Old consent/binding/config/principal generations never revive after regrant or restore |
| Enrichment and category | transaction_enrichments, route requests, category_decisions | Preserve provenance/manual confirmation in authorized export; include derivatives and their source parents in erasure |
| Attribution/disclosure | attribution_source_versions, purpose_reviews, transfer_reviews, business_projections/projection_revocations, disclosure generations | Recipient export contains exactly eight current permitted fields; source Owner erasure invalidates grants; no personal source/remainder leak |
| Durable notifications/events | webhook metadata/subscriptions/deliveries, outbox/streams/subscriptions/deliveries/receipts | No raw provider payload; suppress old captured work before serving restored state; broker envelope carries only opaque references |
| Usage P1-22 | provider_usage_events/policies/rates by tenant/workspace | Include source-owned usage in inventory; erase scoped private rows, no invented post-erasure retention right |
| Artifacts and authority | future protected export artifacts; independent monotonic suppression journal | Encrypt/expire artifacts, authorize every download; journal must be authoritative outside restored financial DB before unblocking service |
| Minimal security audit / collaboration | existing security audit and separately authorized portal documents | Existing distinct lifecycle applies; financial erasure grants no unrelated project/identity/audit purge |

The privacy worker must not obtain general financial table reads or impersonate
an Owner. New fixed restricted functions must validate the actual configured
principal, captured requester/tenant/source generations and current authority.
Source erasure is a separate explicit Owner action after processing withdrawal;
recipient membership and attribution are never source deletion rights.

## Partial outcomes and restore

Local, external and backup outcomes are independent. Local completion cannot turn
unsupported remote deletion, a shared Profile, unexpired backup or missing journal
confirmation into completed erasure. Failed/pending/manual_action states must be
visible. No new destructive external call, customer deletion SLA or retention
duration is activated by this implementation inventory.

An older financial backup can contain old grants and worker scopes. A tombstone
stored only in that same snapshot is insufficient. Verify and replay the newer
independent suppression authority before restored records, exports or workers
can become accessible. Existing schema/ACL/history restore checks alone do not
prove this. Test only with disposable synthetic stores under the existing lock.

## Current bounded contract

An Owner selects one existing source workspace. Export requires its current
`financial_data` permission; erasure is a separate explicit Owner authority and
remains possible after that processing permission was revoked. A recipient can
export one existing, currently valid ADR-021/022 business projection. That file
contains exactly `id`, `business_id`, `amount_minor`, `currency`,
`currency_exponent`, `date`, `merchant`, and `purpose`. It contains no source
account, original transaction, personal remainder, provider identifier or raw
payload. Recipient membership does not permit source erasure.

The action performs real OIDC `prompt=login&max_age=0` reauthentication. Signature,
nonce, PKCE, issuer/audience and immutable same-subject checks remain. The signed
integer `auth_time` must fall between challenge creation and the current shared
synthetic clock; allowed clock skew is zero. Fresh `iat` is insufficient. The
five-minute action proof lives only in encrypted server BFF state, is bound to
the exact action/request/scope/actor/selected tenant/session generation, and is
consumed once at request creation. A retry of that same committed request is
idempotent. Downloads require a current session and current exact financial or
projection authority; an ordinary later login does not itself invalidate an
otherwise valid artifact.

Artifacts use independently keyed AES-GCM bounded chunks in the existing
financial PostgreSQL store. Associated data bind job, tenant, requester, scope,
ordinal and expiry. No bearer download URL or browser storage is used. The
configured expiry is at most one hour. Expiry cleanup commits before a download
is denied. The existing dedicated privacy worker parent timer sweeps its registered
principal's assigned tenant every10seconds, at most25expired artifacts per tick,
even when its queue is idle. Downloads deny exact expiry independently. Physical
purge resumes when that worker and verified authority are available; no outage
cleanup SLA is claimed. Request receipts can remain without plaintext or ciphertext
artifacts; their separate retention policy is not invented here.

Erasure blocks source consent, bindings, event delivery and connector leases
before child-first bounded physical cleanup. Canonical references/transfers
across source workspaces or allocations that belong to another Owner cause
`scope_conflict`; the worker does not silently delete the other scope. It keeps
the workspace/identity/organization shells and minimum suppression/job receipts.
Existing P1-18 triggers may retain a minimal opaque `connection.disconnected`
domain receipt after physical connection removal: no raw payload, upstream ID,
bank amounts or usable authorization proof. This is audit metadata rather than
a surviving financial source; no new retention duration is inferred.
Connector staging account identifiers and encrypted browser token escrow are
inside local cleanup. Pending token escrow and its attempt are preserved until
existing approved Connector cleanup verifies `revoked`, `invalidated`, or
`provider_expired`. A revocation failure or uncertain issuance leaves local
cleanup incomplete with `retry_required`. Privacy workers use bounded retries
and then explicit Owner redispatch; they do not spin or discard the only token
revocation material. Only the existing Connector cleanup service makes that
already approved token-revoke call; this is separate from Profile/data deletion. Shared Profile/configuration coordinates remain for
explicit external follow-up, with no whole-Profile destructive call. Provider
data is `manual_action` when an external source exists; backup copies remain
`manual_action` until a supported, independently verified erasure process exists.
`local=confirmed` does not promote either stage to completed.

Account-granular consent, additional independent processing purposes, external
deletion rights/capabilities, legal retention and production storage protection
remain separate follow-ups. This initial interface accepts no `account_ids` and
does not claim to resolve all P1-DEC-03 policy questions.

## Operator activation and recovery

No new service or infrastructure is installed. Trusted operators may explicitly
configure `FINCOPILOT_PRIVACY_CONTROL_FILE` under the existing private local
operator directory. API Settings carry the same optional path; async session
factory metadata carries its explicit value so an injected configuration cannot
silently omit revoke journaling. Workers use the trusted process configuration,
never a queue field or browser-supplied path. The private JSON control contains:

| Field | Bound |
|---|---|
| `instance_id` | Existing exact synthetic instance identifier |
| `artifact_key`, `journal_key` | Two independent generated 32-byte hex keys; never BFF/OIDC secrets |
| `journal_path`, `head_path` | Absolute files in different independently protected private directories |
| `proof_seconds` | Explicit integer1..300 |
| `artifact_seconds` | Explicit integer1..3600 |
| `chunk_bytes` | Integer1024..262144 |
| `max_artifact_bytes` | Integer1024..20000000 |
| `broker_url` | Optional existing approved local broker; absent means no network delivery |

Files require mode0600 and regular-file/no-symlink ownership checks; direct
directories require0700 and the approved process/root owner. Never put keys or
financial exports in Git, public artifacts, logs or commands that echo them.
Private test fixtures generate fresh keys without printing them. The journal
bootstrap is an explicit trusted operator action, never an API side effect.
The signed latest head and its key custody must be excluded from financial
backup rollback. Independent custody is a real operational requirement:
cryptography does not detect coherent rollback of journal, trusted head and all
keys together.

Source consent and existing internal projection revocation append/fsync a
minimal HMAC-chained intent before committing SQL authority. Explicit erasure
does the same. A missing, tampered, truncated, reordered or older journal/head
fails closed. A write-ahead intent followed by SQL rollback deliberately causes
quarantine; operators reconcile it rather than discarding the intent. There is
no automatic "repair" that replaces the trusted head with restored database
state. Registered privacy workers receive only fixed scoped functions, with no
Owner impersonation or general financial table reads.

Restore procedure, for a disposable synthetic or separately authorized target:

1. Stop financial API admission and all financial workers before restoring.
2. Restore the financial database using existing migration/ACL/environment
   checks; do not restore an older journal/head over independent authority.
3. Validate the retained latest trusted head and exact instance binding using
   the independently held control. Check each direct maintenance change to
   membership, disclosure generation or authority against the operator record.
   Direct SQL maintenance is not automatically captured by application wrappers.
4. Use the trusted migrator recovery entry point
   `privacy_lifecycle.replay_authority(engine, control)`. It is not granted to
   application or worker roles. Reapply newer source/projection revocations and
   erasure fences; reconstruct missing queued erasure receipts as needed.
5. Confirm database and independent authority heads match before resuming. API
   admission/readiness and each configured worker transaction enforce that
   comparison. The worker journal lock spans the actual DBAPI commit/rollback,
   not just engine creation or a preflight SELECT.
6. Continue bounded erasure and verify stage receipts. Retain external/backup
   pending status. A restored backup passing ordinary schema checks alone is
   insufficient evidence of deletion or revocation safety.

Dedicated queues `fincopilot.privacy_delete.v1` and
`fincopilot.privacy_export.v1` use separate one-concurrency/prefetch-one workers
(`python -m fincopilot_api.worker.privacy --kind delete` or `--kind export`).
Hints carry only version, tenant/job/claim references and the closed action kind.
Publisher confirmation is outside database/filesystem locks; an uncertain ACK
leaves the durable request with retry status and a fenced claim. Privacy revoke
and delete are exempt from financial acquisition budgets. Post-erasure provider
usage rows must not be recreated; any future external attempt uses the minimum
privacy-stage receipt under separately approved provider capability.

Migration `p121_0030` follows `p122_0029`, creates private authority in the owned
`app` schema, and grants no new privilege to create objects in `infra`. Rollback
is a reviewed forward repair; never undo an erasure or rewind authority to make
old exports/grants/work reusable.


Startup exception is narrow: existing SandboxConnector tick/run only performs
configuration-capability-bound token escrow revocation or verified expiry and
records its cleanup receipt. It does not discover accounts or fetch/persist bank
facts and must not be described as general restored-data processing. Keeping
that cleanup path available prevents pending escrow from becoming unrevokeable;
all request-based Connector inventory/import paths remain behind admission.


Required provider/Profile/Connector audit hooks remain active during erasure.
Private `app.privacy_erasure_audit` receipts bind the exact tenant, workspace,
closed object kind/id, job/claim, registered worker/principal generations and
current backend/transaction. Only an already authorized bounded erasure can
stage them. Hooks permit only that object's physical DELETE, verify current
job/Owner/fence/principal authority, and atomically mark its receipt verified.
A deferred constraint rejects any unverified staged receipt at commit. Normal
application/operator audit behavior and generic privacy_record_event actor
policy remain unchanged. Workers receive no general table access or user GUC.
Closed kinds cover source binding, profile scope/lease, Connector attempt and
staged Connector account; no Profile/context/configuration deletion is granted.
These minimal erasure receipts contain no provider IDs, payloads or bank amounts;
no new retention duration is inferred.


Recovery limitation: replaying multiple sequential erasures of the same workspace
from a snapshot older than both can meet an earlier active replay fence. This
fails closed and requires explicit operator forward reconciliation; it does not
automatically cancel/supersede older jobs. Preserve every intent, receipt and
external/backup obligation. Never rewind the trusted head or silently discard a
fence to make replay pass. P1-25 recovery coverage must include this negative
case and its authorized repair handoff. This implementation proves suppression
within its tested boundary, not general unattended restore automation.


Configured financial API transactions wait for local journal contention only
within their existing readiness budget (default2s, validated maximum5s). Pure
internal callers retain the350ms default; synchronous workers remain nonblocking
and use their existing bounded retries. Nested leases remain restricted to the
same Task/thread/control and physical lock release still follows actual commit.
No SQL, session, token or action-proof timeout is increased, and no filesystem
lock is held over a slow client response or provider network call.


Configured API session ordering is part of the current control. PrivacySession
acquires the authority lease at its first SQL execution, before database pool
checkout, within the existing readiness budget. Waiting financial requests
therefore cannot occupy every pool slot while waiting for the same filesystem
lock and starve exempt identity/tenant metadata requests. The separate Engine
begin guard still verifies the actual database head and holds its own nested
lease through physical commit/rollback and pool checkin; the Session hook is not
a replacement for that authoritative check. Root Session transaction end releases
the pre-checkout lease after owned connection cleanup. close/invalidate/reset
finally paths also release it when cleanup raises or is cancelled, while any
still-live Engine lease remains protective. No pool size, SQL/lock/session/token
timeout, tenant/actor rule or endpoint authorization is relaxed by this ordering.

## P2-21 metadata quarantine and erasure

Restore replay additionally calls the private analytics quarantine before any
serving/worker resumption, even when the external journal head is unchanged.
It rotates current coherence state and deletes old completion/notices; a private
cutoff prevents an old event from being repinned after restore. Existing staff
quarantine, suppression replay and journal custody remain required.

The guarded privacy erase chain drains workspace-overlapping completions and
notices in bounded batches before delegating to the existing staff/core chain.
This also covers a workspace with no financial source rows. The export chain
adds requester-only minimized completion metadata to its existing stable cursor
page. These changes grant no new financial service access and promise no external
or backup deletion. See
[invalidation/rebuild](../architecture/ANALYTICS_INVALIDATION_AND_REBUILD.md).


## P2-21 service authority

The limited grant from ADR-028 is separate from source financial-data consent and
from a human session. Current rights are checked at service start, reads and
publication. Removing or restoring data quarantines service capabilities before
worker resumption, including an unchanged suppression head. Erasure includes
job/claim/context metadata; own export remains minimized to the selected scope.
Background-grant withdrawal does not remove independent current Owner access.
Actual lifecycle proof is in the [task report](../implementation/phase-02/reports/P2-21_REPORT.md).

## P2-31 membership changes and protected restore

Tenant membership deactivation/reactivation and `tenant_user`/`tenant_admin`
changes are identity-administration operations. They do not erase financial
facts, transfer ownership, disconnect a provider or substitute for processing
consent. Current membership/version checks immediately fence later requests;
existing source/consent and separate staff/job authority still apply. Reactivation
does not make captured old delegation or worker proof current again.

`app.tenant_member_changes` retains the minimal successful-decision audit and
retry receipt: tenant/actor/target references, request UUID/digest, prior/current
role and active state, versions and timestamp. Its forced-RLS table has no
general runtime SELECT/DML. Current tenant administrators can read bounded
closed audit pages; the result omits request UUID/digest, raw JSON, contacts and
financial payload. Source financial export/erasure or demo reset preserves this
independent membership/history metadata and does not expose another member's
administration history. No new retention duration or global identity erasure is
introduced. See [member management](../architecture/TENANT_MEMBER_MANAGEMENT.md).

The existing restore procedure's operator-record step explicitly includes these
product membership writes. Before restoring, retain minimum current membership
change evidence privately outside the financial backup. Keep API/worker
admission stopped after loading an older database. Reconcile restored role/status
and generation against that independent operator record, preserving immutable
identity and financial facts; then run existing privacy suppression and staff/job
quarantine before any readmission. Database audit receipts are historical and
must never serve as grant-restoration commands. If the independently current
state is unavailable or inconsistent, keep admission closed and obtain the
authorized operator recovery decision. Do not silently reactivate an old admin
or synthesize a new one to make recovery pass.

Actual P2-31 protected-restore evidence must identify the outside-backup record,
old snapshot, pre-admission reconciliation and resulting current-proof denials;
ordinary clean/upgrade success is insufficient. This manual gate adds no new
automatic journal kind or production recovery guarantee. Source-bound results
and limitations belong in the [P2-31 report](../implementation/phase-02/reports/P2-31_REPORT.md).

## P2-38 management recovery and descriptor boundaries

After the existing role/instance/synthetic guard and verified external head check, `replay_authority` unconditionally invokes management quarantine alongside existing staff and analytics quarantine, including an equal journal head. An old full SQL backup may contain an apparently active management grant; the restored row is historical, and admission remains closed until its current authority is invalidated. Fresh manual enrollment, never receipt replay or ordinary login, is required to regain that capability. Application routes and workers cannot invoke management quarantine/enrollment/revocation directly.

Management grants are independent administrative identity metadata. Workspace financial erasure/export does not widen into another principal's capability inventory or delete global identities. No new journal entry type or production retention term is adopted. Current-source actual old-dump/revoke/restore/replay/denial evidence belongs to P2-38's report, not to this policy text.

Future enrollment must require fresh trusted issuer verification bound to the current subject, tenant, purpose and policy. A cached profile email, delivered/captured message, management grant, bank OAuth or generic signup is insufficient. Refusal/withdrawal of human financial review retains the existing ADR-027 agreement/source-rights lifecycle; no acceptance is backfilled.

## P2-39 private synthetic capture boundary

Captured synthetic delivery is harness-only process state. Financial export/erasure/reset creates no inbox entitlement. Revocation/expiry/close and verified nonce-owned fixture cleanup discard usable content without changing identity, membership, bank facts or consent. No captures enter application backups or get restored; genuine issuer sessions/tokens keep their own lifecycle. No shared issuer or public review activation is authorized by preparing this code.

Implementation preparation and current evidence: [capture contract](../architecture/IDENTITY_DELIVERY_CAPTURE.md) and [P2-39 report](../implementation/phase-02/reports/P2-39_REPORT.md). Actual protocol launch requires the scoped resource decision; code or L0 checks alone are not L1/provider/release proof.
