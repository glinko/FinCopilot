# Access and audit controls — P0-11

## P2-16 current Owner plan picker

Today uses existing browser/CSRF proof and Owner analytics selection. A bounded
SQL function reuses planning_plan_read for each own same-tenant plan, including
current source/financial-consent checks. The service intersects selected accounts
and currency before returning bodies. Only function execution is added; PUBLIC,
worker execution and raw plan-table access remain denied. No new financial grant,
plan mutation, source refresh or staff/recipient impersonation is introduced.

## P2-26 principal presentation metadata

The [presentation contract](../architecture/PRESENTATION_CONTRACT.md) defines a
current-principal-only preference, independent of all tenant/financial roles.
Authenticated GET and CSRF-protected browser PATCH use transaction-local user
context, restricted functions, forced RLS and no runtime raw table privileges.
PATCH additionally binds X-Preference-Principal to the current identity and uses
optimistic revisions. Runtime/worker cannot activate MODERN. No preference or
tenant preset grants a source read, staff role or financial permission.

## P2-12 / final P2-14 cash evidence

The internal liquidity collector rechecks the actual Owner/tenant/source/consent,
explicit single-context plan and selected current balance observations. A readable
account is insufficient: known compatible ownership, unrestricted available-cash
semantics and configured trusted age/calendar are separately required. Current
support is Mock/synthetic, not a generic bank-available fallback. Unknown, changed
or stale prerequisites withhold the numeric estimate. No recipient, staff/admin,
Household or Unified permission is expanded. No user input can assert a ready cash
proof or bypass actual reflection checks. See [contract](../architecture/BASELINE_LIQUIDITY.md).

The new shortfall family uses the existing private insight lifecycle.0041 extends
current proof to the latest selected balances/source metadata and denies direct
application execution of its private predecessor function. Saved numeric insights
require actual refresh. Equal-cash observation rotation cannot undo suppression.
No HTTP/client/provider/worker or operational default is activated.

## P2-11 planning and P2-14 insight boundaries

Usefulness (helpful/not_helpful) and reviewed actions share current source proof,
CAS/request replay and history; they never confirm bank facts, settle an obligation,
restore dismissed content or grant financial access. Expanded proof includes actual
selected planning revisions, relationship state and current attribution.

Planning writes/read/calendar/settlement require current same-tenant Owner,
financial-data consent, one selected workspace and its explicit canonical cash
accounts. Account kind/currency/access eligibility is not proof of legal/economic
cash availability or an available-balance observation. Manual input readiness
always leaves estimate=null; P2-12 separately validates usable cash and reflection.
Tenant/portal/operations roles and Unified display confer no planning authority.

All seven new private planning/insight tables enforce RLS with no direct app DML.
Fixed scoped functions fence revision/request replay, source choices, canonical
settlement families and current permissions. Later reconciliation cannot make one
bank posting silently settle two obligations. Current unknown/incompatible
settlement retains the original intent and requires review. Insight financial
identity is stable across technical authority/receipt changes; current proof is
revalidated separately. Captured quantitative facts require actual refresh;
quality delivery also requires actual matching-profile evaluation. Dismissal is
scoped and revision-bound; no new recipient fields, roles, HTTP or external grant.

P2-09/P2-10 internal analytics reuse current Owner/source/consent. Recurrence
candidate/review tables have forced RLS and no direct application DML; fixed
functions verify selected canonical account, exact source evidence and optimistic
revision/request receipts. Stored automatic inference is captured evidence until
fresh evaluation. Incompatible removed sources disclose only a minimal review
state after account authorization, not old source payload. No tenant-admin bypass,
recipient/source expansion, new role or external-app credential is introduced.

## End-user context boundary — 2026-12-08

[END-USER-2026-12-08](../product/END_USER_ACCESS.md) consolidates Personal, Household,
Business and Unified authority and English UI requirements. Context, economic
ownership and attribution are not permission grants. Current Owner/source/consent
checks and the separately granted ADR-021/022 actual-recipient exception remain
unchanged; general household sharing and workspace roles are not enabled here.
Unified computes a same-tenant permitted selection, not a financial Owner or
bulk-write scope. No hidden-source names/counts, implicit financial access from
tenant/system roles or consent from a context switch. See the [draft development
mapping](../implementation/END_USER_ACCESS_PLAN.md) for Phase 2 and privacy handoff.

## System administration role boundary — implementation pending

The maintainer requested [system administration scope](../product/SYSTEM_ADMINISTRATION.md)
on 2026-12-08. Operations authority is separate from tenant_admin, portal roles,
financial Owner and database/host maintenance authority. Future console reads and
incident workflow require current environment/capability grants and minimum-field
technical projections. They grant no financial data, source/consent inventory,
participant directory, impersonation or tenant/operations self-assignment.
Conditional operational mutations need an explicitly approved action catalog,
fresh target authority and existing worker/source/consent gates; deployment and
infrastructure permissions are not inherited. See the [draft delivery plan](../implementation/SYSTEM_ADMINISTRATION_PLAN.md).
Current private telemetry and implemented financial/audit matrices remain unchanged.

## Approved tenant administration scope — implementation pending

The maintainer's 2026-12-08 [product decision](../product/TENANT_ADMINISTRATION.md)
approves participant, tenant-role, invitation and safe organization-settings
management for a current same-tenant `tenant_admin`. These future administration
permissions require separate verified APIs, narrow writers, audit and revocation
controls under the [draft plan](../implementation/TENANT_ADMINISTRATION_PLAN.md).
Management endpoints do not return workspace/source/consent permissions,
participant financial payloads or financial counts, or grant global identity
management/impersonation. The later explicit staff-read authority is described
below. Last-active-admin
protection and invitation race/identity checks are mandatory acceptance criteria.
The current own-user security-audit surface is not widened to all tenant events.
The source-bound implementation matrix below remains the current baseline.

### Tenant staff analysis amendment — 2026-12-09; implementation pending

[ADR-027](../decisions/ADR-027-tenant-staff-analysis-access.md) supersedes the
absolute metadata-only administrator role assumption for future Phase2 reads.
Tenant Administrator role supplies all eligible own-tenant customer account AND
transaction scope without an additional analyst self-grant. Narrower Statistics
Analyst, Account Reviewer and Transaction Analyst profiles are delegable within
actual authority. Every staff read independently checks active staff membership,
selected tenant, role/resource/field/period, effective customer analysis agreement,
source/provider/purpose rights and current generations. No Owner impersonation,
source ownership change, RLS bypass, global operator raw access or implicit export,
AI/mutation capability. The customer must be told about identified human access.
No automatic acceptance for legacy customers; revoke/withdrawal fences reads,
jobs, caches and restore. [Phase2 delivery](../implementation/phase-02/TENANT_ANALYSIS_ACCESS_PLAN.md)
owns the extension and real restricted DB/API/browser tests. Statements below
describe the current implemented Owner/recipient paths, not a prohibition on this
approved future capability. This documentation does not claim it implemented.

## Current implemented access baseline

P1-20 adds the [financial browser](../architecture/FINANCIAL_BROWSER.md) over the
same locked BFF/current-generation/source-Owner/financial_data authority. Its
filters, cursor, bank history, category/purpose writes and quality reads do not
grant access. Enrichment evidence has its independent accepted gate; denial makes
it unknown while retaining authorized bank facts. ADR-022 records the approved
read/list API/UI for existing ADR-021 recipient grants. Its eight-field projection
requires the actual recipient and current independent grant/consent/source/
membership proofs, without a source-Owner resolver or identity substitution.
No tenant-wide directory, grant/role writer, source access or new table grant.

Scope: current synthetic application, not production certification. Authorization
is verified identity AND active tenant/member AND source permission AND applicable
purpose consent. Neither tenant_admin nor operators have an application financial
bypass. Legal ownership and attribution do not create access. ADR-014 and
WORKSPACE_ACCESS.md remain authoritative.

| Surface | Required authority | Additional boundary |
|---|---|---|
| Eligible tenant metadata | Authenticated identity and active membership | No fallback tenant or email/domain inference |
| Browser scoped operation | Locked BFF session and current tenant/generation | Origin/CSRF for mutations; header IDs are not grants |
| Workspace metadata | Active tenant and current Owner | Financial facts require separate consent |
| Financial object/list/balance/history/count | Tenant member + source Owner + active own financial_data consent | Same rules for indirect IDs and allocation views |
| Consent grant | Explicit version/purpose and current Owner | No automatic grant from migration/role/flag |
| Consent list/revoke | Active tenant and own grantor record | Withdrawal after Owner loss grants no renewed source access |
| Security audit list | Active tenant and own user-actor events | Operator events require maintenance authority, no admin bypass |
| Synthetic worker | Dedicated non-bypass role + exact immutable service scope + matching synthetic_demo consent | Same tenant/source/owner/principal/generation/expiry; no financial table privileges |
| Demo reset | Exact synthetic instance, current Owner and registered provenance | Separate deletion authority, no tenant/user-wide sweep |
| Telemetry/backup/migration | Separate private operator authorization | No customer financial access API or runtime admin credentials |

## Database and service enforcement

Runtime roles remain NOSUPERUSER/NOBYPASSRLS with parameterized SQL. Tenant/actor
context is transaction-bound and expires with it; pools must not retain prior
principals. FORCE RLS remains. Direct financial DML stays revoked; narrow hardened
fixed writers preserve exact Money, revisions, allocations and source/target
checks, adding source consent locks. Fixed search paths are pg_catalog/pg_temp.

Current consent is checked on actual retrieval and before protected persistence,
not only on opening a frontend view. Source/target access remains independent.
Remembered cache metadata, stale session generations, guessed IDs, enum strings
and service envelopes never replace current authorization. No source grant
authorizes another tenant/workspace/profile or unavailable external AI feature.

## Sanitized security audit

`app.security_audit_events` stores id, tenant_id, actor_kind, nullable actor_user_id,
actor_db_role, fixed action, target_id, outcome and occurred_at. User actors derive
from app transaction context. Maintenance actors derive strictly from session_user
and have actor_kind=operator with no invented human UUID, even if a maintenance
connection happens to carry a user GUC. Supported DB roles are app, migrator,
admin and PostgreSQL maintenance. Callers cannot submit actor/payload values.

Closed actions cover consent grant/revoke, tenant changes, tenant membership
changes, Owner transfers and workspace membership changes. Provider namespace
enrollment/revocation and worker
principal/scope changes are also audited with fixed target references, covering
service authority and expiry/version changes without recording their raw values.
All triggers commit with the real control transaction; rollback removes the
event. Consent INSERT/revocation UPDATE also use row triggers, so direct authorized
maintenance changes receive truthful operator events. Grant/revoke functions do
not duplicate them; conflicting inserts and repeated revocation produce no new
row event. No raw before/
after JSON, credentials, financial values, names, merchants, headers or SQL text
is stored. Target UUIDs are sensitive references, not access proof. Canonical
classification/allocation history remains the financial decision history.

App audit access is SELECT-only with active-tenant/own-user-actor RLS. Operator
records require separately authorized maintenance access. User/workspace target
references deliberately lack destructive-cleanup-blocking FKs. A tenant FK
cascades physical tenant deletion; status closure/offboarding remains audited.
No physical-delete trigger claims indefinite history. See [retention](DATA_RETENTION.md).

## Review and outstanding gates

Verify actual grants, pooled context, object/list/count/attribution denial, browser
generation/CSRF and both worker/revoke orderings with real PostgreSQL. Task reports
contain executed evidence; this matrix does not replace tests. Production MFA,
account-level provider scope, support/emergency access, live webhook verification
and real offboarding/deletion remain separately gated. No support/admin financial
bypass is implemented. See [consent](CONSENT_MODEL.md).

## P1-08 provider substrate

New provider tables FORCE RLS and deny runtime INSERT/UPDATE/DELETE. Only
maintenance can provision profiles/configuration/bindings or append mappings and
route revisions. Runtime cannot SELECT profile/configuration rows. Source-scoped
SELECT additionally requires the actual authorizer/Owner, selected tenant/member,
active binding/profile/config/original namespace and current financial consent.
Administrator membership and a business allocation do not grant source access.

`provider_lock_source` is a fixed Mock/synthetic gate, not a generic writer or a
Sandbox consent grant. It locks existing authorization and source rows, pins the
binding generation and denies stale/revoked/foreign contexts. Mutations of the
new authorization metadata emit minimal operator audit references. See
[complete privilege and lock order](../architecture/PROVIDER_STORAGE.md).

## P1-04 Profile contexts and mediated leases

Append-only migration p104_0013 adds actor/tenant/configuration contexts, explicit
workspace consent scopes and one-use120-second leases. Runtime DML remains denied;
fixed writers require actual Owner membership, exact current synthetic consent,
active tenant/config/Profile and pinned generations. RLS reads also require the
actual scoped Owner and current consent. A tenant administrator has no bypass.

The gateway commits creation intent/claim and lease consumption before network
operations; uncertainty cannot authorize a second POST or replay. The closed
lease operation only introspects Profile identity. No Profile-wide token is given
to a browser or subset member; no bank data query is exposed. Local context revoke
does not require ongoing processing consent and cannot delete a remote Profile.
New context/scope/session audit actions describe local transitions, not remote
success. See [Profile contract](../architecture/PROVIDER_PROFILES.md).


## P1-05 Mock Connector boundary

Connector POST operations use current BFF tenant/generation, Origin/CSRF and actual
source Owner/consent checks. Nonce + issuer/expected connection + expiry and exact
context/configuration/Profile/consent snapshots bind completion. Callbacks cannot
choose an adapter, Profile or account records. FORCE RLS hides revoked/foreign
source attempts/staging; runtime direct DML remains denied. Narrow proof-checked
source lookup avoids broadening Profile table read privileges. Cancel allows
local withdrawal after consent loss, without granting financial read access.
See [Connector runbook](../operations/CONNECTOR_RUNBOOK.md) for lock/recovery rules.


## P1-05 approved client capability and maintenance

ADR-018 authorizes fresh exclusively owned Sandbox Profiles only. Current BFF,
Owner, exact consent/config/Profile/context snapshots, nonce, issuer, Connector
and expiry bind launch/verification. Multiple scopes, old leases/source bindings
prevent disclosure and trigger cleanup; callback accounts are never trusted.
Default registry/runtime opt-in is absent. Tenant rotation/logout withdraw the
server generation; each changed persistence rechecks source rights.

Encrypted revocation escrow capture authenticates a durable random issue claim,
even after source loss. Cleanup requires a separate256-bit capability whose hash
is operator-installed for the exact tenant/config. It receives only one leased
configuration-bound ciphertext and cannot grant financial access; no actor
impersonation or administrator bypass. User/cleanup audit kinds are explicit.
Runtime direct DML and direct escrow/control SELECT remain denied. Cleanup
capability, lease ID or issue claim never enters an API response.

Sandbox attempts also pin tenant/membership/workspace versions and the original
Owner-membership ID. Quick revoke/regrant or membership replacement cannot revive
a browser capability between cleanup ticks; current status alone is insufficient.


## P1-06 account setup

[Account discovery](../architecture/ACCOUNT_DISCOVERY.md) requires original verified
receipt/nonce/browser generation and current Owner/source/consent snapshots in
PostgreSQL. Runtime DML and internal receipt-reader EXECUTE remain denied.
Designation uses current source Owner/consent plus authorized target Owner/type
and expected revision. Business/household target selection confers no account or
transaction access to workspace members; source workspace and ownership are
unchanged. GET/history RLS follows actual source visibility, never target membership.
## P1-07 source lifecycle extension

Connection lifecycle/action/repair metadata is tenant/source bound with FORCE RLS;
runtime direct DML and predecessor writer EXECUTE are denied. Fixed functions
recheck actual source Owner, tenant, consent, namespace and pinned revisions.
Gateway and financial writers serialize acquisition with local disconnect through
the same source lock. Existing history access is independent of acquisition control.
Repair cannot create grants, migrate ownership, substitute a connection/account or
restore revoked consent. Current generation is checked before protected commit.
Cleanup-only disconnect/cancellation preserves its narrow post-consent-loss path.
See [lifecycle contract](../architecture/CONNECTION_LIFECYCLE.md) and ADR-019.

## P1-10 provider-authenticated metadata boundary

Webhooks use subscription-specific raw-body authentication, not an impersonated
browser user. The operator-controlled endpoint resolves exact tenant/configuration/
Environment/Profile/binding; narrow database functions independently lock actual
source authorizer, workspace Owner/member, current consent and source state. They
write only minimal notifications. Runtime direct subscription/delivery reads/DML
and private helpers are denied; existing inbox RLS remains source-owner-only.
The separate restricted worker can only consume an assigned active subscription's
exact claim after current proof checks, producing a durable wakeup. No financial
table grant, tenant-admin bypass or new end-user permission is introduced.
[Detailed contract](WEBHOOK_SECURITY.md).

## P1-11 source work

Four new sync relations FORCE RLS and grant no runtime table access. Fixed app
schedule/status functions require the source's actual Owner, current tenant and
consent; a tenant administrator or business allocation grants nothing. Assigned
least-privileged worker login/principal and immutable source proof constrain
claim/commit/recovery; stale leases and roots cannot write. Only the narrow page
writer can import Sandbox facts through the existing private canonical core.
Public Mock import stays restricted, and private core helpers remain uncallable
by the worker/app roles. No direct financial SELECT/DML or public key exposure.
## P1-12 polling and cooldown

Enrollment/refresh/status/stop are fixed functions requiring current source Owner
and tenant proof. Worker polling derives actor only from immutable enrolled state
and its assigned actual principal. New operational tables expose no runtime DML
or direct reads; private predecessor writers cannot bypass shared cooldown.
Stop fences captured work; new consent/enrollment does not refresh old proof.
See [incremental contract](../architecture/INCREMENTAL_SYNC.md).


### P1-13 observed-version reconciliation

All six reconciliation evidence/UUID-anchor tables are forced-RLS/private; app/worker roles
have no direct table access. Fixed operations recheck actual Owner, tenant, consent
and complete current source proof; account/transaction identity requires separately
authorized source and canonical bindings. A link never grants access. Canonical
current predicates check tenant membership and actual source workspace ownership
before excluding confirmed historical aliases; they expose no foreign canonical
identifier. Confirmed shadows remain historical/read-only to financial writers.

### P1-15 enrichment scope

Fixed prepare/commit/configure/history require current tenant, actual Owner,
financial_data consent, acquisition lifecycle and source proof. Alias adoption
requires independent source/canonical authority and equal bank versions; a link
grants no access. Commit rechecks proof after network I/O. History checks every
included source. Private route receipts grant no app access; existing result
RLS/append-only restrictions remain. Profile Insights are unsupported: no
subset-to-Profile-wide data or token flow.

## P1-16 category boundary

Catalogue requires a verified tenant. Mapping publication reuses sync source locks;
category snapshot/confirm/history require actual Owner and financial_data consent.
Snapshot also reuses enrichment-history source checks. Four forced-RLS private
tables have no app direct access; fixed functions use restricted execution/search
paths. Cross-tenant, non-Owner and revoked consent must fail on the real database.
Reserved accountant provenance introduces no accountant permission or writer.

## P1-17 explicit derivative disclosure

Owner snapshots/review queues/history and both sides of transfer review retain
current tenant/source/consent authorization. ADR-021 separately authorizes one
minimal synthetic business snapshot per explicit Owner grant to an existing active
Accountant. Private helper execution and direct table access stay revoked; original
financial RLS is unchanged. Reader locks/checks both authority generations, exact
business membership/disclosure version, consent and source input digest. Revocation
is independent; no admin bypass, global hidden count or arbitrary source filter.

## P1-19 quality evidence

Quality uses current source Owner and financial_data consent, independently of
business attribution/disclosure. Additive0027 grants the app only EXECUTE on a
fixed, bounded `quality_lock(uuid[])`; no direct UPDATE/financial access is added
and workers receive no EXECUTE. Existing RLS filters before limits/denominators.
Authorization roots remain locked through the calling transaction; changed source
revisions cause conflict. An unavailable enrichment snapshot is unknown evidence,
never permission to bypass its access checks. Results are ephemeral evidence,
not transferable grants or reusable authorization. See
[DATA_QUALITY](../architecture/DATA_QUALITY.md).

## 0028 bounded synthetic reset

The new fixed batch repeats the legacy reset's environment/instance/verified
tenant/actor/actual Owner/registered Mock-source checks. Existing source locks
persist across all batches; no table DELETE grant, admin bypass or consent change.
Only app EXECUTE on the bounded function is granted. Completion guard/forced-RLS
marker are private to the migration role; worker/public execution and table access
remain denied. Deferred completion rejects partial COMMIT, including direct SQL
batch calls. The finalizer deletes the marker with its dataset, leaving no
committed marker/extra retained financial record. See the synthetic contract.


## P1-21 current protected lifecycle boundary

[ADR-023](../decisions/ADR-023-sandbox-privacy-lifecycle.md) and the
[current privacy runbook](PRIVACY_LIFECYCLE.md) implement the earlier P1-21
handoff for one synthetic source workspace or one existing recipient grant.
Owner export checks current financial_data consent; explicit Owner erasure has
separate authority after withdrawal. Recipient exports contain exactly id,
business_id, amount_minor, currency, currency_exponent, date, merchant and purpose.
They reveal no personal source/remainder and grant no source deletion permission.

Fresh signed OIDC reauthentication creates a server proof for the exact action.
It lasts at most five minutes and can be used once. Protected downloads require current rights/session and artifact
expiry, with no public URL. Explicit private control/independent artifact and
journal keys gate activation. Verified independent authority is checked through
actual configured HTTP/worker transaction completion; metadata access is not a
financial bypass. Old restored grants are suppressed before financial use.

Private FORCE-RLS jobs/chunks/erasure receipts have no general app/worker table
grants. Fixed registered-principal functions bind tenant/workspace/object/job/
claim/generations/backend/xact; deferred verification rejects incomplete receipts.
Only closed scoped DELETE objects are allowed by existing audit hooks, preserving
normal app/operator policy and avoiding Owner GUC impersonation. Current explicit
source, consent and projection authority still apply; no new role is introduced.

Local completion never completes unsupported provider/backup erasure. Shared
Profile/configuration coordinates are preserved, and sequential same-workspace
replay conflicts require explicit operator forward repair without discarding any
intent. Finer account rights/retention/production authorization remain separate.
See [source-bound verification](../implementation/phase-01/reports/P1-21_REPORT.md).


Configured financial API sessions acquire authority before first SQL checks out
a pool connection. Engine.begin independently validates the actual authority
head, with its lease held through physical transaction cleanup. Root Session
transaction end and close/invalidate/reset fallbacks release their own lease;
metadata remains exempt from financial processing, not starved by lock waiters
holding the shared pool. Existing pool capacity and SQL/session deadlines stay
unchanged. See the current lifecycle runbook for exact ordering and evidence.

## P2-31 selected-tenant member administration

The [member management contract](../architecture/TENANT_MEMBER_MANAGEMENT.md)
adds a current-admin-only directory, existing-member read/update and minimized
change audit. Selected tenant, browser generation and current actor authority are
required independently; writes additionally require the existing CSRF check.
The role/status writer cannot create or permanently remove a member, change an
identity or Owner, or grant a workspace/source. ADR-027 staff analysis retains its
separate agreement/source/purpose checks.

The narrow write-lock function verifies the actual administrator, locks the
selected tenant before shared browser-context revalidation, and checks current
tenant/actor versions again. Product writes serialize the last-active-admin
decision and target CAS. Existing membership version and invalidation triggers
fence stale sessions, staff grants, queued work and cached results. Self-demotion
or deactivation clears the browser's selected tenant through the existing
generation/CSRF rotation; restoring an active role does not revive old proofs.

The application receives only fixed function EXECUTE, never direct tenant-table
UPDATE or `tenant_member_changes` SELECT/DML. The new audit/receipt table uses
forced RLS and private maintenance policy; current administrators see only the
closed same-tenant metadata projection. Ordinary members and foreign/inactive
administrators cannot enumerate lists, objects, audit pages or hidden counts.
There is no contact/issuer search or financial data in these responses.

Lock/state contention fails closed with the existing sanitized 409 or 503
responses, depending on the guarded call path. Neither outcome proves a mutation
committed. Clients must revalidate current authority and target revision before
retrying; logs and error envelopes must not expose SQL or submitted payloads.
Current-source tests are recorded in P2-31's report, separately from hosted rollout.

## P2-38 separately enrolled platform management

The [identity/enrollment/management contract](../architecture/IDENTITY_ENROLLMENT_MANAGEMENT.md) separates canonical identity, tenant membership, platform management and financial authority. Protected maintenance explicitly grants one capability against the current synthetic instance and exact platform or tenant target. Tenant/portal administrators, ordinary signup and technical operations receive no implicit management grant. The application can execute the minimized current-context verifier, never read or write the private forced-RLS grant table or invoke manual enrollment/revocation.

`GET /api/v1/platform-management/context` requires actual BFF identity/cookie and current session generation; financial tenant selection supplies no authority and is not required. Only grant ID, capability, scope kind, optional target tenant and current revision are returned. Captured canonical issuer/subject, instance and status are checked server-side; proofs are transaction-bound, held by database locks and rechecked before completion. They are not bearer credentials or a financial TenantScope. Source/Owner/staff agreement, consent, export and worker guards remain independent. No registry, lifecycle, enrollment, bootstrap or publication writer is supplied by this step.

Restored management grants are quarantined before admission even at an equal privacy head; fresh protected manual enrollment is required. No public grant-management UI or automatic role mapping is introduced.

## P2-39 private synthetic capture boundary

Private capture uses a random run capability and exact current actor/tenant/recipient/purpose/attempt/browser-generation binding. SMTP credentials and immutable registered aliases are separate; tenant/platform/operations roles and loopback access grant no inbox read. Every read, delayed completion and revocation rechecks scope/currentness. Capture authority never grants identity verification, membership, source consent or financial access.

Implementation preparation and current evidence: [capture contract](../architecture/IDENTITY_DELIVERY_CAPTURE.md) and [P2-39 report](../implementation/phase-02/reports/P2-39_REPORT.md). Actual protocol launch requires the scoped resource decision; code or L0 checks alone are not L1/provider/release proof.
# Published entry and explicit customer admission candidate (2026-12-14)

P2-40/41 implementation is in progress; no shared-runtime activation or completed
L1 claim follows from this section. Public slug/brand projection and private
encrypted browser auth intent confer no membership. The callback/continuation
recheck tenant lifecycle and publication/policy revisions. Only actual ordinary
membership can select a tenant; existing-member login remains possible under
closed enrollment. Publication requires separate exact configuration_publish
authority, not inferred tenant administration or financial rights.

Explicit customer joining requires current signed verified contact from the OIDC
identity, canonical issuer/subject, current intent/policy, Origin/CSRF/generation
and current terms/privacy descriptors. Cached Principal.email is not fresh proof.
Customer-only invitation/approval/open admission atomically creates tenant_user
and the actor's own empty workspace; deactivated membership is not reactivated.
Financial source rights, bank consent and the separate human financial-analysis
agreement remain independent. Current tenant administrators can review only their
selected tenant's customer requests, never issue staff/platform/owner privileges.
See the [enrollment runbook](../operations/CUSTOMER_ENROLLMENT_RUNBOOK.md) and
source-bound task reports for activation, custody and unverified limits.



## ADR-031 isolated credential revocation candidate

Only the approved owned development fixture opts into
`sandbox_credential_revocation`; its default is false and review configuration
rejects it. The pinned issuer extension removes the exact affected user's
regular/offline/current and pending authority before mutation commit. The [isolated native results](../implementation/phase-02/reports/P2-42_REPORT.md)
cover password and contact changes, rollback, existing membership,
dormant session removal and restart over the same database. Enabled API
requests retain signature/audience/local revocation checks plus uncached,
strictly bounded standard issuer introspection; protected browser transactions
repeat the check before commit. Inactive/mismatched authority is401; issuer
failure is503 with no cached/offline fallback. New signed verified contact is
required for admission; cached contact never supplies verification. This
candidate has not been installed on the permanent portal or accepted for a
shared/production issuer. See ADR-031 and P2-42 report for exact current proof.

## Isolated organization administration

The invitation inbox depends on the authenticated subject of the isolated
issuer. It is available before organization selection. Acceptance verifies
the capability, subject, tenant, expiry, current issuer authority and lack
of prior membership atomically. It creates only tenant_user. No source,
delegation, workspace or consent is created. Invitation management,
internal settings and administrative history require the current selected
tenant administrator. A platform operator has no implicit access.

See [ADR-036](../decisions/ADR-036-isolated-organization-administration.md)
and the [operator guide](../operations/ORGANIZATION_OVERVIEW.md).
