# Tenant member management

P2-31 implements the existing selected-tenant administration contract and the
membership lifecycle approved by ADR-025. It extends the bounded P2-15 staff
delegation slice; it does not introduce a new identity or financial grant.

## Current boundary

An active `tenant_admin` may list existing members of its selected active tenant,
read one member, inspect minimized membership-change audit and change an existing
member's `tenant_user`/`tenant_admin` role or active state. The wire-level `active`
boolean maps to the existing `active`/`revoked` membership status. Reactivation
retains the same user, tenant and membership UUIDs and advances the membership
version when state changes. The last active administrator cannot be demoted or
deactivated, including concurrent requests by different administrators.

An ordinary member, inactive administrator, foreign-tenant administrator or
anonymous caller cannot enumerate members, infer counts, inspect member objects
or change them. These interfaces return no contact details, issuer/subject,
display names, workspaces, bank sources, financial values, processing consent or
security-event inventory. Directory identity is the existing member's user UUID;
it is not an invitation address or identity-search API.

There is no create/join/invitation writer here. Permanent membership removal,
global identity deletion and ownership transfer remain unavailable. Deactivation
does not delete accounts, workspaces, decisions, global presentation preferences
or customer history. It does not disconnect a provider or revoke source consent.
Reactivation does not restore an obsolete captured staff delegation or background
job grant: those separately versioned capabilities still require current proof.

## Transport and SQL contracts

The browser transport uses existing authenticated BFF sessions, an explicit
selected tenant, `X-Tenant-Id`, `X-Session-Generation` and CSRF for writes. A caller
cannot substitute an arbitrary tenant or version in a request body. Current
tenant and actor membership versions are supplied by the verified context.
The API uses existing no-store and current-generation response handling.

| SQL entry point | Payload beyond current `tenant_version` / `membership_version` | Result |
|---|---|---|
| `app.tenant_members_read(jsonb)` | `limit`, `offset` for directory; alternatively `user_id` for one existing member | Bounded page or member |
| `app.tenant_members_change(jsonb)` | `user_id`, `expected_version`, `role`, `active`, `idempotency_key` | Current member after the decision |
| `app.tenant_members_audit(jsonb)` | `limit`, `offset` | Bounded change-audit page |
| `app.tenant_members_write_lock(jsonb)` | `tenant_id` plus the selected tenant/actor versions | Transaction-owned serialization; no data result |

The member projection is exactly `{tenant_id,user_id,role,active,version}`. Page
envelopes are `{tenant_id,items,limit,offset,has_more}`. Directory order is the
stable user UUID; audit order is newest `(recorded_at,id)` first. Limits are 1–25,
offsets 0–10,000, and at most one extra row is fetched to establish `has_more`.
There is no unbounded total count or cross-tenant user lookup.

Audit items contain only `id`, `actor_id`, `user_id`, `previous_role`, `role`,
`previous_active`, `active`, `previous_version`, `version`, and `recorded_at`.
No request body, opaque session material or idempotency digest is returned.
All JSON payloads reject unknown keys and invalid types or ranges. SQLSTATE
`42501` denotes unavailable authority/object, `40001` a current-version or replay
conflict, and `23514` an invalid operation, including removal of the last active
administrator. Transport errors use the existing sanitized error envelope.

## Locking, current authority and retries

Membership writes first retain the existing browser's opaque-session lock and
validate headers, selected tenant and CSRF. Before normal tenant revalidation
obtains shared tenant/member row locks, the narrow security-definer write-lock
entry point verifies the actual session actor is an active administrator, takes
the selected tenant row `FOR UPDATE`, and locks/rechecks its current membership.
It does not grant the application role direct `UPDATE` on the tenant table.
The browser then performs its normal tenant-context verification while retaining
that lock through commit.

The tenant lock serializes product member writers and conflicts with the shared
tenant lock already retained by current financial/staff/job verification. Target
membership is locked after tenant and actor; the current administrator and
expected versions are checked again before any decision or receipt is read.
An in-flight authorized read may finish before deactivation commits; reads
starting after that commit must revalidate the new membership state/version.
The writer does not take the reconciliation advisory lock used by staff reads:
mixing it with tenant row locks in the opposite order would create avoidable
cycles. Direct SQL test callers must acquire the write lock before establishing
a shared tenant context, rather than concurrently upgrading pre-held shared
locks. Normal SQL/lock timeouts and bounded retries remain unchanged.

`expected_version` protects the target member. A real role/state change uses the
existing membership version trigger and existing privacy/invalidation triggers;
source identity and ownership are unchanged. A request already matching current
state leaves that version unchanged but records its successful decision once.
The idempotency identity is tenant + actual actor + request UUID. Its digest
covers the exact target decision and expected target revision, not refreshed
browser-context versions. Current administrator authority and context versions
are always checked before replay. An exact replay returns only while its saved
result is still the current target revision; changed payload or a later target
revision conflicts. Losing administrator authority prevents replay, including
after self-demotion. No replay re-applies a historical state.

## Persistence, privacy and recovery

Append-only migration `p231_0052` follows `p222_0051`; predecessor bodies are
unchanged. `app.tenant_member_changes` combines the minimal successful-decision
audit and idempotency receipt. It stores tenant, actor and target user UUIDs,
request UUID and digest, old/new role and active state, old/new membership
versions and timestamp. It stores no contact, credential or financial payload.
The table has forced RLS and a migrator-only maintenance policy. Application and
worker roles have no direct table read/write privileges. Only the four bounded
entry points are executable by the application role; projection/context helpers
are private. An unavailable synthetic environment or non-application session
cannot use these entry points.

These are tenant-administration records, independent of any financial workspace.
Scoped financial export/erase or demo reset cannot enumerate or delete another
member's administration history; they preserve the identity/membership shell and
minimal security metadata under the existing retention policy. Authorized audit
pagination is the administration metadata export/read surface. No new retention
duration, permanent member removal or global identity erase is claimed.

Protected restore must follow the existing admission stop and operator-record
reconciliation in [the privacy lifecycle](../security/PRIVACY_LIFECYCLE.md).
Database change receipts are historical records, not independent current
authority and not commands to replay. A restored active role/status cannot be
accepted merely because it appears in a backup: reconcile membership and
generation changes against the independently retained operator record before
readmission. Existing staff/job restore quarantine still applies. If current
membership authority cannot be established, keep admission closed and obtain
the authorized recovery decision; do not manufacture a new administrator or
revive a historical grant. Forward repair or protected restore is the supported
database recovery path; destructive downgrade is unavailable.

## Verification and follow-up

The task report records actual source-bound restricted-PostgreSQL/RLS, API,
identity/browser, last-administrator races, role-loss and financial-preservation
evidence. This contract is not passing test evidence or a hosted rollout.
P2-32/33/34 own invitations, organization settings and complete administration
dashboard composition. Enrollment and platform bootstrap remain P2-38–49.
Future consumers must retain current authorization and minimal audit boundaries;
navigation and membership never substitute for ADR-027 customer/source rights.
