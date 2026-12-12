# P2-31 — Tenant participants and tenant-role management

Status: in_progress. Continuation selected after explicit maintainer acceptance
of P2-22. Base:606405a4d831f27cddfed68a9a216bc23c7ac59e; branch
codex/p2-31-tenant-members; initially clean worktree
C:/Users/admin/.codex/worktrees/p231-members/FinCopilot.

## Selection, audit and plan — 2026-12-12

This is the first resumable partial task in the manifest. Its P2-01/02 interfaces
are implemented and accepted. The earlier P2-15 bounded delegation slice remains
preserved below, not mistaken for full membership management. P2-38/41 contain
other explicitly partial prerequisite slices; they are not interrupted full runs.
P2-23 has independent work but full integrated coverage must still incorporate
future provider/management producers; load tests remain maintainer-deferred.
No new product decision is needed for approved deactivate/reactivate and role
changes under ADR-025/027. Exactly one task is selected.

Reused: actual tenant metadata/context, browser selection/session generations,
CSRF, membership version triggers, Owner/source/consent authorization, separate
staff delegation/read functions, analytics job fences and protected restore.
Missing: bounded selected-tenant admin member directory/detail, narrow audited
CAS/idempotent role/status writer and last-active-administrator protection.
No member creation, invitation, permanent removal, identity deletion, ownership
transfer or financial permission bypass is introduced.

Coordinated ownership:
- Contract agent: new append-only p231_0052 after p222_0051 and architecture
  contract. Preserve all 53 predecessor migration seals.
- Test agent: new real-PG integration and unit dispatch/validation modules.
- Interface agent: narrow shared Settings/Organization directory and confirmed
  role/status form, adapter, scoped style and tests; no P2-34 full dashboard.
- Root: typed backend API/service, OpenAPI/client generation, shared evidence
  inventories/native serialized checks, documentation/progress and integration.

Writer locks the tenant before existing read-context SHARE locks; a narrow
security-definer lock preflight avoids giving the app table UPDATE privileges.
Current actor/selected tenant/generation/CSRF, version checks and last-admin
serialization stay authoritative. Data fields are IDs, role/status/version and
minimal attributed administration audit, without email/contact/financial data.
Migration/privacy details and exact current-source evidence are recorded as work
progresses. Recovery is forward repair/protected restore; source facts and
ownership must be preserved. Reverting UI cannot restore revoked authority.

## Baseline and required validation

Existing local Python3.12 venv, current API/domain PYTHONPATH:
`python -X utf8 -m pytest -q tests/backend/unit/test_staff_routes.py tests/backend/unit/test_privacy_admission.py`
Exit0:66passed/30.67s (test agent actual run). This is a unit baseline only.
Current source requires real restricted PG/RLS, concurrent last-admin changes,
revocation/stale-session/job checks, clean/upgrade/protected restore, actual
OIDC/browser, frontend/unit/type/style/contracts and exact evidence inventories.
Load/25k/1M remains deferred, not passed. No push, merge, Actions, deploy, new
shared activation, infrastructure resize or phase acceptance is authorized here.

## Documentation and planning assessment

Update member-management contract, API/client, current access/privacy inventory,
report/manifest, root README/ROADMAP/phase README and public progress. Assess
retention/export/erase/restore of any minimal new administration audit/receipts;
no production retention term or identity-deletion policy is adopted.
P2-22 acceptance is recorded at606405a; existing full test evidence stays atb563599.
24 of52 listed Phase2 steps completed,25pending and3partial; this resumed partial
claim does not change those counts. Projected closure:25completed/25pending/2partial.
Mandatory denominator/percentage remains unapproved/null, no50/75% threshold
inferred. Phase3 broad authoring/load remain deferred; its existing draft and
Phase4 PLAN-04-001 proposal are retained. No next-phase implementation is implied.

## Historical bounded P2-15 prerequisite slice

# P2-31 — Scoped staff delegation: bounded P2-15 prerequisite slice

Status: **in_progress — partial only**. The maintainer explicitly authorized the
minimal P2-38/P2-31/P2-41 parts needed for P2-15 in parallel, with separate reports
and without closing these entire steps. This is that authorization, not a new
phase, deployment or full-task-completion claim. Integration branch
`codex/p2-15-analytics-api`, base `c7acfbe8803e706dfaaa00d450dc7b3e14ed4b25`.

## Reconciliation and implemented scope

Admin-only bounded staff delegation/revocation for existing same-tenant active members. Tenant Administrator reads all eligible customer accounts/transactions by its own role; no self-grant. No tenant enrollment, membership/tenant-role writer, invitation, last-administrator mutation or broader role-management UI is implemented by this slice.

Current Owner financial consent and tenant metadata privileges are reused only
for their actual purpose; they do not substitute for customer human-review
agreement or source rights. New isolated authority functions preserve Owner RLS,
separate recipient projection and non-impersonation. Only synthetic Mock source
rights can be established; no claim of hosted provider or production entitlement.
One owner coordinates migration0042; all earlier migrations stay immutable.

## Evidence and lifecycle

Current implementation and actual source-bound verification are tracked in the
[P2-15 integration report](P2-15_REPORT.md). Tests are pending at this initial
checkpoint. No actual DB/API/identity/browser test is claimed by creating this
report. The new state must participate in existing erasure/export/restore/reset
controls without a new retention SLA. Database rollback is forward repair or
protected restore, preserving historical consent/audit records; no destructive
rollback of accepted history is authorized.

## Remaining work and handoff

This limited interface does not complete the full P2-31 specification or its
story map. Keep remaining enrollment/management/UI and final integrated requirements
visible and revalidate this seam at the next task continuation. P2-15 receives only
this verified contract after its current native checks pass. No phase acceptance,
load testing, external service activation, push/main merge or deployment is included.

## Verified prerequisite handoff

Actual minimum implementation source `0c3dbc0525680d873a1645d0922c45b90f703cd2` passes the P2-15 native
1566unit/361restricted PG-RabbitMQ regression and clean/upgrade/protectedrestore,
including actual customer authority, scoped delegation/read/races/audit and
same-head restore quarantine. Full source-bound receipt custody and failed
attempts are in [P2-15](P2-15_REPORT.md). Those receipts prove only the listed
minimum slice here. **P2-31 remains partial in_progress**; no full-step acceptance,
UI/enrollment/management completion or phase approval is asserted.
