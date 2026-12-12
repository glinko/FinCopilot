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

## R1 diagnostic and local interface results (historical)

Frozen backend checkpoint f56517d2ee1c652ec8813d1a4e70c0313406a5ab,
digest07acdc4ffbcfd8ee384fc21e94b7e107814d4e779ba9e035ef7b634b6fde9a13.
The isolated 19-case diagnostic stopped at the first directory HTTP500
(1failed/17.72s); no passing profile receipt is claimed. New0052 PL/pgSQL row
variables collided with SQL aliases in directory and write-lock queries. Rename
the variables/aliases inside this new migration (not applied to shared runtime), retaining signatures,
ACL and sealed predecessors. Add a direct real-service positive before HTTP so
SQL failures cannot hide behind the generic transport error. R1 remains failed.

Actual local extended checks:
- Root reran existing66units:66passed/27.61s. An initial two-file MyPy invocation
  failed import-untyped because it excluded the configured domain source roots;
  native full configured MyPy remains required, not reported passed here.
- New API/DTO tests:29passed/20.98s. Closed evidence guards:19tests/1.848s,
  exporter guards14tests/1.367s, all exit0; inventories357backend/476worker/555required.
- First focused frontend four-file run:10failed/23passed/40.25s. Twelve new fetch
  mocks returned synchronous Response instead of native Promise. Correct mocks,
  preserving production admission guards and assertions. The next own-module
  run revealed an actual Cancel focus race; restore focus after the React commit.
  Current own-module result15passed/6.59s, complete frontend typecheck and focused
  ESLint pass. New explicit session-recheck tests passed in the initial group;
  full current-source frontend regression is still required.

The new Settings/Organization component uses current selected tenant, not a
financial workspace gate. Each write clears scoped data on all outcomes. A new
request-only SESSION_RECHECK invokes existing bounded server verification after
invalidation; it never fabricates SESSION_VERIFIED or changes older invalidation
and timer behavior. Real browser proof must cover subsequent recovery.

Protected restore now additionally composes four operator-only membership
phases around the actual dump/restore: independent private current record,
actual pre-restore revoke, explicit downward-only reconciliation before
admission, then old-authority denial/unchanged unrelated ownership. This is the
already-required manual operator gate, not an unattended product journal.

Native resource maintenance admits only unused owned API-test image tags and
verifies installed migration hashes/container absence before release. An initial
attempt also considered an older worker-test image and rejected its missing0052
before changing any image; narrow cleanup to this run's verified API image.
No global prune, shared runtime/port/VM change, SQL deadline or scanner relaxation.

## R2 diagnostic checkpoint (historical)

Frozen4fa9879ee16f73a355498ec14be105f4ca322e5d,
digest3f4a7d3e1d38b9a5bb8c9ed61ac932a9e67dfb2e69a0a23864c014dc337540bf.
After fixing the new SQL alias conflicts, actual directory/detail, CAS/replay,
source preservation and single-last-admin cases pass. The diagnostic stops at
case4:3passed/1failed in24.27s. Self-demotion correctly rotates CSRF and session
generation, so the old POST returns403 before reaching the membership predicate;
the test incorrectly expected404/409. Strengthen it to assert the actual rotated
proof plus exact403, then a fresh current non-admin session must receive404 for
the same old successful receipt. No passing full-profile result is claimed.

Configured local MyPy on Windows reports26 existing POSIX-only attribute errors
in5platform-specific modules. The actual Linux target check
`python -m mypy --platform linux` passes all210sources; native Linux configured
MyPy remains part of the final required check, without suppressions.

To preserve compact-VM headroom, five own superseded synthetic test clones are
reclaimed only after clean Git/ancestor/full-bundle proof, all container bind-
mount and protected dependency-link checks. Private artifacts are archived with
hashes; complete source history remains in the retained current bundle. Native
records p231-owned-prior-source-reclaim.json and its -2 continuation preserve
actual paths/hashes/free-space evidence. No live checkout, accepted external
receipt, current dependency target, VM size, SQL/worker deadline or scanner gate
is changed. Diagnostic runs export no full-profile passing receipt.

## R3 current backend diagnostic and interface regression

Frozen83ef02677bc35cab8f084318cd97341403ed83bf,
digest4166c8bff8d07cd35104de46886ab87e1a2c54e2e43fa6ccb84c0def722b72f8.
All19 actual member/privacy/owned-DDL cases pass with zero skips in63.68s
(stage131.27s), including all9new member scenarios. The diagnostic collects all
cases rather than stopping after one failure, but does not change required
profile assertions or export a full-profile receipt. Stopped-database fault
still verifies readiness503 and liveness200. Earlier failures remain historical.
Full local frontend:46files/526tests, exit0/254.11s. This runtime-code result
includes the corrected Promise fixtures, post-commit Cancel focus and explicit
fresh session recheck; it is not hosted browser or provider evidence.

Preflight read-only review found the new end-of-flow browser fixture selected a
tenant that an earlier scenario intentionally suspended. Restore only that exact
nonce-owned test tenant to active in guarded seed_member before the separate
member scenario; preserve the earlier suspension assertions. The browser probe
also checks editor reflow at320/390/768/1440, real checkbox keyboard interaction
and explicit CSS200% reflow, distinct from physical-device/browser zoom.
The final integrated source will repeat all required current checks.

## R4 integrated static checkpoint (historical)

Frozenbf5e6bd3355d84f0258d19a40368ad4df2909031,
digestadc7fc21e5a2abed69b83e07b39db38cdaec60239d3a7366e7ab495a6ac33ad7.
Actual Linux browser-contract/lint/client-types/web-types/526frontend tests and
OpenAPI/generated-client checks pass. Python stage exits1/213.20s: Ruff/format,
configured MyPy210sources and172repository/22bootstrap/26infrastructure checks
pass; Python units1769passed/1failed in126.11s. The exact API-surface allowlist
omits the three newly approved member path templates. Add those exact three
paths, preserving set equality and all earlier paths/response assertions.
No application permission or scanner/test threshold changes. Native identity,
browser, migration and full worker stages did not run in this failed carrier.
The next frozen candidate repeats the current integrated checks; R4 stays failed.

## R5 browser checkpoint and definitive-rejection feedback repair

Frozen8819297 (the native evidence preserves the full hash/digest). All current
Linux static checks pass, including1770Python/526frontend tests, MyPy210 and
repository/bootstrap/infrastructure checks. Actual identity stage exits1/666.22s:
the new member browser scenario times out at its broad participant-edit marker,
last observed helper HTTP200. It reaches and captures the real synthetic mobile
directory, but does not establish completed identity/member-flow evidence.
No later frontend-browser/migration/worker profile is claimed for R5. Its failure
and the coordinated next-stage stop record remain unchanged; the boundary stop
helper did not cause or waive the identity failure.

Separate real composition review found that the global post-write reset destroys
the last-admin422 notice. An explicit server HTTP422 is a rejected transaction
with no committed membership/audit/receipt effect. Only this definitive response
now preserves the generic rejection while immediately clearing the directory and
draft and reloading actual current tenant authority. Healthy unchanged authority
keeps the message; role/generation loss still unmounts it and fails closed.
Success, malformed/substituted local result, denied/stale/network/other uncertain
outcomes retain full invalidation and real bounded session recheck. No new
notification store, client persistence or fabricated verified event is added.

Actual composed frontend checks now cover a rejected command with unchanged
versus revoked authority, and a successful other-member command whose directory
can return only after fresh server verification. Three integration cases pass;
combined membership checks20pass (17main+3real-provider composition), with
TypeScript and ESLint passing. The real browser probe now requires visible422
feedback and explicit verified directory refresh, and records closed granular
edit-stage names for diagnosis. Final full-source revalidation remains pending.

## R6 frozen integrated verification checkpoint

Current sourceba2afb2284a85ca901fcc76f3e80d48b0bdc2459, digest
3cb7ab265c1faacc4b741e362eeb2aa18ec9692ab53057d5d0c4fd1ae53ef8fa.
Native checkout /srv/fincopilot/p231-api-r6-verification; current external carrier
`deployment-records/p231-api-r6-full-status.json`. Source is frozen. Do not start
a duplicate carrier or modify its runtime/tests while it is running. Current
actual static results pass:531frontend/1770Python tests, types/style/API contracts
and repository checks; bounded exact-source image/cache release passes. Actual
OIDC/member browser flow is running; remaining frontend browser, migration/
protected restore and full476PG-broker outcomes are still pending. No passing
full-profile receipt or completed P2-31 claim is made at this checkpoint.

## R6 actual browser diagnosis and accessible label repair

CurrentR6 static checks pass:1770Python/531frontend, configured MyPy210, actual
OpenAPI/client and repository checks. Actual identity exits1/579.06s at the new
closed marker `P2-31 last administrator open editor`, last helper HTTP200. No
remaining full profiles are claimed for that failed carrier.

A minimal real Chromium reproduction of the exact nested label/select markup
isolates the cause: fieldset group count1, exact Role label count0, partial Role
count1, exact Status count0. Browser label text includes option text
RoleMemberAdministrator/StatusActiveInactive, unlike the testing-library helper.
Use explicit separate label htmlFor/select id associations with unique React
useId values; preserve scoped field grid/spacing. No browser selector/assertion
is relaxed. Corrected real Chromium reproduction returns both exact label counts1.
Current20focused interface cases, TypeScript, ESLint and formatting pass.
The next frozen source repeats the complete required checks, including the
actual editor, visible rejection, scoped changes and stale-proof denial.
