# Processing consent — P0-11

The 2026-12-08 [end-user context contract](../product/END_USER_ACCESS.md) preserves
these consent boundaries for Personal, Household, Business and Unified. Selecting
a context, joining a household/business, receiving an allocation or holding an
administrative role cannot grant consent on another person's behalf. Unified
combines only separately authorized inputs. Disconnect, withdrawal, retained
history, export and erasure remain distinct; planned [dashboard/privacy work](../implementation/END_USER_ACCESS_PLAN.md)
does not activate an unimplemented lifecycle service or revive revoked access.

Status: accepted foundation consent contract with subsequent scoped synthetic
[ADR-023 privacy lifecycle](../decisions/ADR-023-sandbox-privacy-lifecycle.md).
Original Phase0 sections below retain their source scope; they are not a current
pending independent step review. Consent is independent of identity, active tenant membership,
workspace permission, legal ownership and provider authorization. It cannot grant
any of those permissions. ADR-014 and the source-access contract remain mandatory.

## Explicit grant and scope

`app.consents` stores id, tenant_id, grantor_user_id, workspace_id, purpose,
policy_version, revision, granted_at and revoked_at. Purposes are `financial_data`
(read-only synthetic financial processing in one source workspace) and
`synthetic_demo` (the existing fictional worker marker). The only policy version
is `phase0-synthetic-v1`. Unsupported purpose/version fails closed.

A workspace scope covers its independently authorized source projection; it is
not a profile-wide or cross-tenant grant. Account-level provider consent and finer
sharing need Phase1 reconciliation; this synthetic contract does not prove a live
provider profile is safely scoped. No customer/live adapter is activated.

Grant is an explicit Owner action under the selected active tenant and current
browser generation/CSRF. Owner permission never creates consent automatically.
No migration backfills grants; roles, namespaces and feature flags imply none.
Repeating an active identical grant returns its ID without another grant event.
Regrant after revocation creates a new ID; revoked records are not reactivated.
Purpose-specific grants remain independent.

Demo activation explicitly names the supported consent version before creating
new workspaces and granting `financial_data` for that fictional action. Cached
activation never silently regrants withdrawn consent. Owned demo reset remains
separately authorized deletion after revocation. Financial consent does not infer
synthetic worker permission.

The authenticated CLI requires `--consent-version phase0-synthetic-v1` for demo
activation; Make uses `CONSENT_VERSION=phase0-synthetic-v1`. Existing financial
data without an explicit grant stays inaccessible after migration. A rollout must
obtain genuine scoped authorization rather than silently backfill old data.

## Revocation and concurrency

`privacy_grant(uuid,text,text)` returns a consent UUID; `privacy_revoke(uuid)`
idempotently revokes the current grantor's record in the active tenant. A grantor
may withdraw their own consent after losing workspace ownership; withdrawal does
not restore source access. `privacy_require_consent(uuid,text)` takes a shared
consent row lock through the owning transaction. Revoke updates the row/revision
under an exclusive lock. Only an explicit new grant creates later authority.

Financial SELECT policies require active tenant/member, current source Owner
and active same-grantor `financial_data` consent. Fixed source writers also lock
consent; finalization/classification use the guarded transaction lock. Allocation
targets still require independent Owner permission, without gaining source access.
Provider paths recheck authorization before delivery and persistence. Direct
table DML and remembered scope IDs cannot bypass these checks.

Worker scopes bind an immutable exact consent_id/revision, workspace, owner and
`synthetic_demo` purpose. Legacy unbound scopes fail closed. Regrant cannot revive
an old queued scope. Existing principal/tenant/Owner/generation/expiry checks
remain. Worker consent locks cover effect and completion commit: if work wins,
revoke cannot report success until that authorized transaction ends; if revoke
commits first, later work is denied. Revoke does not update worker scope rows
while holding consent, avoiding an inverse scope/consent lock order.

There is no backend financial response cache. Private responses remain no-store;
the privacy UI clears/refetches affected state. Remembered client state and worker
envelopes are not authority. Revoke cannot retract data delivered before its
commit; it prevents new corresponding retrieval/persistence. Future caches must
bind tenant, actor, source, purpose and consent generation and revalidate before
serving. These controls are not live-provider revocation guarantees.

## Audit and lifecycle

Grant/revoke events commit atomically with changes. Audit contains fixed actor,
action, target, outcome and timestamp fields without financial payloads. Failed
transactions roll back their attempted events; durable denial audit is not
claimed. Closed technical failure telemetry is separate.

Consent row triggers cover both normal fixed-writer operations and authorized
direct maintenance INSERT/revocation UPDATE. Maintenance records identify the
operator DB role rather than inventing a user action. Functions do not emit a
second event; idempotent conflict/repeated-revoke paths create no additional event.

Revocation differs from disconnect, deleting financial data, closing a workspace,
offboarding a tenant and deleting identity. Consent rows cascade only when their
exact workspace is removed. Minimal audit references survive workspace cleanup
and are removed with physical tenant deletion; worker references may retain a
workspace instead of deleting scope history. No production retention period or
provider deletion guarantee is approved. See [retention](DATA_RETENTION.md) and
[access control](ACCESS_CONTROL.md).

## P1-08 compatibility boundary

Provider schema adds pinned consent ID/revision and source generation references,
not a new purpose or legal basis. Existing Phase0 grants remain synthetic-only.
Runtime writes to the new tables are denied; the fixed source-lock helper permits
Mock/synthetic only. Profile/config/binding lifecycle rows are not consent rows.
P1-04/21 must review actual Sandbox account/provider/enrichment purposes and fixed
writers before processing. Current metadata reads still require current financial
consent; revocation hides them without claiming upstream deletion. No grants are
created by migration or by a route's external-processing approval boolean.

## P1-04 synthetic metadata boundary

The new Profile context uses existing explicit Phase0 synthetic financial consent
as a local source-Owner authorization gate for synthetic Profile/session metadata
only. It grants no new external financial purpose: no account linking, bank query/
import, enrichment or client-visible Profile token. No existing grant is migrated,
extended or auto-created. Actual configured Sandbox experiments remain synthetic.

Each explicit workspace scope pins consent ID/revision; regranting consent cannot
replace that snapshot or revive an old lease. Consume checks current source rights
and generations again after its durable one-use claim. Concurrent revoke either
wins first or waits for the bounded authorized closed operation. Local context
withdrawal is still permitted after consent loss, without implying upstream erase.
P1-05/21 must approve actual Connector/browser exposure, finer purposes and rights.
See [Profile contract](../architecture/PROVIDER_PROFILES.md).


## P1-05 pre-approval Mock checkpoint (historical)

The checked Connect demo bank action sends strict confirmed=true and the existing
phase0-synthetic-v1 policy. It grants/reuses local synthetic financial_data consent
atomically with the attempted operation; page load, rollout or callback cannot
request that grant. Exact consent revision is pinned; revoke/regrant does not
revive an old context. Cancel withdraws a local attempt/Profile, not the separate
consent or recorded history. No real bank, external enrichment or Profile-wide
browser token is authorized. The Quiltt-specific sandbox-connect-v1 contract is
still proposed in ADR-018 and is not implemented pending maintainer decision.


## ADR-018 accepted Sandbox opt-in

Maintainer selected Mock + Quiltt Sandbox. Strict checked sandbox-connect-v1 is
recorded per attempt, in addition to current Owner/tenant rights and the existing
phase0-synthetic-v1 financial_data grant. UI states the existing synthetic
accounts/balances/transactions read scope and the narrower identity-only result
of this step. There is no new global real-data/enrichment purpose or automatic
rollout consent. Exact underlying consent revision and exclusivity are pinned.
Cancel, logout or tenant change withdraw attempts; processing consent and
deleting data remain distinct. A maintenance capability authorizes revocation
only, never new provider financial reads after consent loss.


## P1-06 metadata setup

Account discovery consumes only P1-05 server-verified synthetic inventory under
the original current source Owner/financial_data consent and bounded attempt.
It creates no provider session and contacts no institution. Original revoked
consent cannot be replaced by a fresh grant to revive the receipt. Designation
rechecks source consent; choosing an owned business/household context neither
creates a grant nor extends bank authorization, processing purpose or data rights.
## P1-07 explicit repair

Accepted ADR-019 permits bounded existing-Profile synthetic Sandbox repair only.
Strict lifecycle-synthetic-v1 / sandbox-repair-v1 confirmation is independent of
the existing current financial_data grant; it never silently creates/replaces
that grant. Original Profile scope consent and current Owner/generations are
required before launch and completion. Revocation/regrant cannot revive an old
attempt. Local disconnect, repair cancellation, upstream bank authorization,
financial consent withdrawal and data deletion are separate operations. The
independent cleanup capability can revoke captured tokens after consent loss;
it cannot acquire financial data. See [lifecycle contract](../architecture/CONNECTION_LIFECYCLE.md).

## P1-10 receipt versus processing consent

A signed webhook is never a consent grant. Minimized synthetic notification
receipt checks the existing exact financial_data grant/Owner/source, captures its
ID/revision and source/tenant/member/workspace generations, and holds conflicting
locks through commit. Claim/consumption require the same current proof. Revocation
suppresses prior receipts; a new grant cannot rebind them. A ready wakeup still
requires fresh authorization before future P1-11/12 financial persistence. No new
purpose, Profile-wide authority, real-data processing or retention policy is added.

## P1-11 initial/history persistence

Scheduling pins the existing actual financial_data consent ID/revision plus
independent tenant/Owner/source/context generations. Acquisition and commit
recheck current authority; commit locks conflicting roots through transaction end.
Regrant, repair or changed mapping never refreshes an old job's proof. New source
facts use only the guarded canonical page writer with provenance/issues/checkpoint/
outbox. Public finance_import retains its Mock-only boundary. Server-only Basic
Profile reads use a verified single-owner Sandbox context and exact current remote
inventory; no token is exposed/issued, new browser purpose or production rights
are inferred. See [sync contract](../architecture/INITIAL_HISTORY_SYNC.md).
## P1-12 enrolled polling

Owner-enrolled polling retains exact existing source/consent proof and assigned
tenant principal. Manual/notification/periodic hints confer no access or new
purpose. Every acquisition/commit rechecks current authority; regrant cannot
refresh an old job/policy. Stop/cancel fences captured work without deleting facts.
No provider refresh, real-data or additional enrichment consent is inferred.

### P1-15 permitted embedded results

Only selected existing fields in the approved owned synthetic Sandbox. Current
financial_data consent/full source proof are checked before read and locked and
rechecked before persistence; regrant/generation change cannot refresh old proof.
History checks incoming alias source rights independently. Local embedded selection
grants no new external/paid/Profile Insight/production/AI/advertising rights and
does not stop Environment processing. See [contract](../providers/FINGOAL_ENRICHMENT.md).


### P1-13 reconciliation consent fence

Selecting a previously observed bank version rechecks its immutable source proof
and independently rechecks canonical source scope. Revoke/regrant cannot validate
an older observation. Identity confirmation/cutover is explicit Owner intent, not
a new financial-data consent or browser-token grant. No existing bank authorization
is transferred to another provider. Both source scopes remain required.

### P1-16 category consent

Category decisions and mapping releases use existing financial_data purposes.
Owner operations check current consent; source mapping publication retains the
existing acquisition proof. Snapshot reuses enrichment-history source authority.
Category suggestions grant no business disclosure, accountant access, external
processing or tax rights. Revoked consent denies category reads/writes; it is not
a physical-erasure receipt. No new consent purpose or browser token is introduced.

### P1-17 disclosure intent and revocation

Purpose/allocation confirmation creates no disclosure. The separate explicit Owner
grant captures current source financial_data consent ID/revision and narrow ADR-021
intent; no new legal purpose/production right. Recipient read checks that exact
grant, source consent, both active tenant-member generations and exact business
membership/version. Regrant never revives captured old proof. Owner can revoke a
projection after source consent withdrawal, independently of disconnect/erase.
No Profile/browser token or external processing consent is introduced.


## P1-21 current action authority and lifecycle

The current bounded [ADR-023](../decisions/ADR-023-sandbox-privacy-lifecycle.md)
implementation and [lifecycle contract](PRIVACY_LIFECYCLE.md) supersede earlier
P1-21 handoffs for the approved Sandbox slice. Existing financial_data consent,
actual source Owner and tenant membership remain independent. Owner export is
one selected source workspace with current consent. Explicit Owner financial
erasure remains possible after that processing consent is withdrawn. A recipient
can export exactly the eight business fields of one existing grant. Attribution
and membership grant no source access, source deletion or broader purposes.

Real OIDC prompt=login/max_age=0 requires a signed fresh auth_time and the same
immutable actor. The server proof lasts at most five minutes and can be used
once. It binds the selected action, scope, request, tenant and session generation.
It authorizes creation only;
downloads recheck current session and source/grant rights and the artifact
expiry of at most one hour. A normal new login does not itself invalidate an
otherwise current artifact.

Private control/independent keys and journal custody are explicit activation
requirements. Source/projection revocation and erasure write ahead suppression;
configured HTTP and worker transactions deny stale restored authority. Registered
worker erasure receipts never impersonate the Owner or create a grant. Provider
and backup deletion remain separate/manual without supported proof. Conflicting
sequential erasure replay needs operator forward repair, preserving all intents.
No account-granular consent, additional purpose, live-data right, legal retention
period or new browser Profile token is inferred. Current evidence/limitations are
in the [P1-21 report](../implementation/phase-01/reports/P1-21_REPORT.md).
