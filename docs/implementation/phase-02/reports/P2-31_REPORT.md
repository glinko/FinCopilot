# P2-31 — Tenant participants and tenant-role management

Status: completed. Closure mode: implementer_verified under
[STEP_ACCEPTANCE_POLICY](../../STEP_ACCEPTANCE_POLICY.md), within the approved
P2-31/ADR-025/027 scope and current maintainer continuation. No unresolved decision.
Implemented and fully tested source: `9e2e8f563b6a0a00155d131319a5195c907d5bd1` (schema p231_0052).
Actual current checks pass: 1,770 Python units, 531 frontend tests, 476 restricted
PostgreSQL/RabbitMQ scenarios, actual OIDC/member browser flow, 57 frontend browser
scenarios, clean/nonempty upgrade/recovery and protected restore. Exact source,
stage results and strict receipts: [P2-31_EVIDENCE.json](P2-31_EVIDENCE.json).
The failed/diagnostic checkpoints below retain their historical meaning.

Base:606405a4d831f27cddfed68a9a216bc23c7ac59e; branch
codex/p2-31-tenant-members; worktree
C:/Users/admin/.codex/worktrees/p231-members/FinCopilot. Final documentation,
manifest/progress, evidence and migration seal are later metadata-only changes;
no runtime code or tests are changed after the source above. Load remains
maintainer-deferred. No push, merge, Actions, deployment or phase acceptance.

The original bounded P2-15 slice and intermediate pending/running statements
below are historical checkpoints, superseded for current status by this header
and the final current-source closure section.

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

## R6 frozen integrated verification checkpoint (historical)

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

## R7 frozen integrated verification checkpoint (historical)

Current code9e2e8f563b6a0a00155d131319a5195c907d5bd1, digest
e43c27d3f747bd64c6962d47baffa17003757c357144938638da4c7c8272e9c2.
Native carrier `deployment-records/p231-api-r7-full-status.json` remains active;
do not duplicate it. Current actual results pass:1770Python/531frontend,
types/style/API/source checks, real OIDC/member browser0/619.11s, all57frontend
browser cases0/178.67s and actual clean/nonempty upgrade/recovery/protected
restore0/261.48s. The four membership restore phases execute before readmission
and pass. Full476PG/RabbitMQ profile is still running (observed30% execution,
not a passing whole-profile claim). No task closure is recorded yet.

The actual current-source390px editor capture has SHA256
024209760e8ff5fd757975d328997aa896bd8badd0739f66aac575ea695ded10.
Implementer and interface-peer visual review found no layout defect; this is
synthetic member metadata, not credentials or bank values. Native private
`p231-api-r7-rendered-review.json` binds the review to this source. No physical
Safari/browser-zoom or production/phase-acceptance claim follows.

## Final current-source verification and closure — 2026-12-12

Existing canonical financial engines and banking/read-only boundaries remain unchanged. The new directory/detail/change/audit APIs expose IDs, role/status/version and minimal attributed administration records only. Tenant-first write locking precedes normal shared read locks; current admin/browser/generation/CSRF, exact revision and request checks protect all mutations and replays. Self-changes rotate the browser proof. No invitation, identity deletion, permanent removal, ownership transfer or new financial authority is introduced.

| Actual command on the existing isolated synthetic Linux host | Exit / stage seconds |
|---|---|
| `node --test tests/browser-contracts/tenant-progress.test.mjs` | 0 / 0.22s |
| `pnpm --filter @fincopilot/web run lint` | 0 / 26.49s |
| `pnpm --filter @fincopilot/api-client run typecheck` | 0 / 6.79s |
| `pnpm --filter @fincopilot/web run typecheck` | 0 / 29.80s |
| `pnpm --filter @fincopilot/web run test` | 0 / 109.97s |
| `python scripts/export-openapi.py --check` | 0 / 5.73s |
| `pnpm --filter @fincopilot/api-client run check:generated` | 0 / 2.33s |
| `python scripts/ci-check.py python` | 0 / 205.92s |
| `Bounded release of unused exact-source API-test image and completed task-local type cache` | 0 / 0.16s |
| `python scripts/verify-tenant-identity.py` | 0 / 619.11s |
| `python scripts/verify-tenant-frontend.py` | 0 / 178.67s |
| `python scripts/verify-backend.py --isolated-only --migration-checks --evidence-dir <private-dir>` | 0 / 261.48s |
| `python scripts/verify-workers.py --task-checks --evidence-dir <private-dir>` | 0 / 1505.67s |

The Python stage covers 1,770 units with zero skips, configured Linux MyPy over
210 sources, Ruff/format and the repository/bootstrap/infrastructure checks.
Frontend covers 47 files/531 tests with zero skips. Four verified source-bound
PG receipts cover 476 worker scenarios plus one case each for clean, recovery
and privacy-restore profiles. Exact inventories are backend357, worker476 and
required555; all earlier mandatory identities and broker exceptions are retained.
Generated OpenAPI and TypeScript client match the actual backend. Existing pinned
dependencies are reused with current workspace-package links, no shared installer
or dependency mutation. The actual isolated browser runtimes build production
web/API images from this source; no redundant large host .next build is needed.

SQL1500ms/lock1000ms and existing per-task/worker deadlines, assertions, retry and
scanner gates are unchanged. Heavy native checks are serialized under the existing
resource lock with disposable nonce-owned PG/Redis/RabbitMQ/Keycloak resources.
No real customer/bank data or private payload enters committed reports/evidence.
No metric cardinality or public telemetry listener is added.

### Acceptance and story evidence

| Criterion | Actual current evidence and scope |
|---|---|
| TADM-TEST-01 | Real bounded same-tenant administrator directory/detail/audit and confirmed writes; missing browser proofs, ordinary/inactive/foreign/anonymous actors and forged context cannot enumerate members or counts. UI withholds unverified/non-admin and obsolete replies |
| TADM-TEST-02 / TAA-01/02/03/05/06 | Member DTO contains exactly tenant/user IDs, role, active and version; no contact, source, consent, ownership or financial payload. Current full staff regressions retain administrator eligible account/transaction positives and customer/source/purpose/current-version negatives under ADR-027 |
| TADM-TEST-03 | Actual single-last-admin rejection and both two-admin demotion/deactivation races; tenant-first serialization leaves exactly one active administrator, rejected mutations preserve state |
| TADM-TEST-05 | Actual in-flight Owner read versus deactivation lock observation, old browser/role denial, current CSRF versus actual admin-loss distinction, self-demotion session rotation and real browser re-selection; old staff and claimed job authority remain denied after off/on |
| TADM-TEST-07 | Real forced-RLS/direct SELECT-DML/EXECUTE/worker-role negatives, exact attributed minimal audit and one idempotent receipt; foreign data, raw request, idempotency digest and unrelated security/operator event inventories are absent from responses |
| TADM-TEST-08 | New append-only0052; 53 predecessor seals unchanged. Actual clean/nonempty upgrade/recovery retain financial history/IDs/exact currency/consent/ownership. Actual old full SQL restore composes independent current member record, operator downward-only reconciliation before admission, higher version and old member/staff proof denial; the protected restore profile separately proves actual staff-grant quarantine. The full worker profile proves an enrolled/claimed analytics job is denied after the actual restore-quarantine function in `test_current_authority_revocation_denies_queued_service_reads_and_publication[restore]`; this is a separate database scenario, not an analytics-job claim for the full-dump restore carrier |
| MEM-01 | Existing membership UUID/user/tenant and bank facts/ownership remain stable through deactivate/reactivate/role changes. New fresh Owner access may be re-established, but old captured staff/job authority does not revive. Permanent removal, identity delete and ownership transfer are unavailable |
| Assigned tenant-management story slice | Narrow shared Settings/Organization directory and explicit role/status confirmation reuse actual typed API, current selected tenant without requiring a financial workspace. No whole P2-34 administration dashboard, enrollment/invitation or protected statistics completion is inferred |

The browser flow uses actual OIDC and public APIs with disposable synthetic
identities. It proves directory and editor reflow at320/390/768/1440 logical
pixels, keyboard confirmation, last-admin refusal, ordinary member activation/
deactivation/promotion, own demotion, rotated browser proof, explicit re-selection
and fresh non-admin directory denial. CSS200% reflow is tested explicitly; this
is Chromium evidence, not physical Safari/device or native browser-zoom evidence.
Retained screenshots show the synthetic directory/editor only, not a capture of
credentials, session material or bank values.

Protected restore proves the accepted manual operator gate: stop admission,
retain a private independently observed current role/status record outside the
SQL dump, reconcile downward before existing privacy replay, then verify current
authority and unchanged unrelated ownership. Restored audit rows are not current
authority. No new product journal kind, automatic recovery guarantee, production
retention duration or whole-backup deletion promise is adopted. Unknown current
authority keeps recovery admission closed.

### Documentation, local consistency and handoff

Updated architecture/API/client, current access/classification/retention/privacy/
threat docs, report/manifest, README/ROADMAP/phase README and public progress.
The earlier bounded P2-15 delegation evidence remains preserved; full P2-31 now
closes only its approved membership/staff contract. P2-32/33/34 retain invitation,
organization settings and full dashboard work; P2-38/41 remain partial for their
own broader contracts. Future consumers must revalidate role/source/consent
rather than treating directory or navigation as authority.

Manifest/progress now25completed/25pending/2in_progress out of52 listed steps.
Mandatory denominator/percentage remains unapproved/null, no50/75% gate inferred.
Load/25k/1M and comprehensive Phase3 authoring remain maintainer-deferred;
PLAN-04-001 remains a planning proposal. No phase transition is authorized.
Ordinary current-plan closure applies with actual evidence and no unresolved
decision; this is not independent Phase2 acceptance. Stop after this one step.

Final metadata-only checks on Windows, using the existing Python 3.12 venv:

- `python -X utf8 scripts/check_repository.py --syntax`: exit 0; 1,194 text files scanned, no errors. This is repository hygiene, not a new security certification.
- `git diff --check`: exit 0.
- Task-local manifest/seal/source checker: exit 0; 52 unique task IDs, valid paths and acyclic predecessor references, 25 completed/25 pending/2 partial; all 53 predecessor seals preserved, new 0052 seal verified. Runtime code and tests remain byte-identical to the fully tested source.
- Offline `scripts/review-sync.py` generation plus `ProgressSnapshot.validate_consistency()`: exit 0; Phase 2, checkpoint P2-31, 25 accepted listed steps, mandatory denominator and percentage null. This validates the publication input without updating the server.

The contract peer rechecked current SQL/API against architecture and five security documents without finding a concrete discrepancy. Interface peer visual review found no layout defect. These are scoped implementation checks, not independent phase acceptance. The full test carrier finished all stages with exit 0 before closure metadata was prepared.

The evidence peer verified source/counts, all four strict receipts, zero skips, failure history, migration seals and scope. One report attribution was corrected: full-dump protected restore proves staff/member restrictions, while the real enrolled-job restore-quarantine denial belongs to the separate full worker database scenario named above. No implementation change or new test result was implied.

## Maintainer acceptance and publication — 2026-12-12

The maintainer accepted this verified P2-31 delivery at `9769670e3a0e326191f48b8534a7353978e38c40` and explicitly requested push, review/synthetic deployment and one next step. Publication completed at `2026-12-12T16:32:53.445374+00:00`, release `review-p231-9769670`, schema `p231_0052`. Six services, private/public actual browser, retained original rows/security and roadmap Phase2/P2-31/25 listed completions are verified. [Publication evidence](../../review-environment/P2-31_PUBLICATION.md) preserves the preparation and operator-check failures/resumption as well as the successful outcome. Implementer verification above remains bound to 9e2e8f5; phase acceptance and load remain separate.
