# P1-20 — Financial API and Frontend

Current status: completed, implementer_verified under STEP_ACCEPTANCE_POLICY.
Tested source34255f3e7aa44e38aa4c52c545c8fa1a4b2892b6; documentation e59117b
preserves production code/tests unchanged. ADR-022 is the actual maintainer
approval for the narrow recipient surface. No unresolved scope question remains.
This is step completion, not independent phase acceptance or application rollout.
Current acceptance/evidence is in the final section; earlier checkpoints below
retain their historical status, failures and then-pending decisions.

Resume2026-12-07: maintainer explicitly approved the pending read-only recipient
API/UI extension, «Да. Разрешить»; [ADR-022](../../../decisions/ADR-022-business-projection-read-surface.md)
records the bounded decision. Resuming exactly P1-20 from48fe5a5 on the same clean
codex/p1-20-financial-ui worktree; no other source claim or user edits touched.
New scope: strict eight-field read/list BFF and tenant-bound recipient pages over
existing grants, with actual HTTP/DB and UI negatives. No grant/role writer,
migration, provider call, new infrastructure, push or deployment. Prior review
and test records below remain historical; closure awaited new verification at resume.

## Historical pre-approval review checkpoint

Status at48fe5a5: review, pending a real ADR-021 API/UI decision. Closure is not recorded;
no independent step review is imposed under STEP_ACCEPTANCE_POLICY. This task
is not completed while that scope question remains. Continuation after maintainer acceptance of the main
review/synthetic publication. Base8aa5c965bb30a335d2cf25aa57c24abf14c154c2;
branch codex/p1-20-financial-ui in the owned history-integration worktree.
Exactly one task; original root checkout/design changes preserved. No app
deployment, push, live provider activation or independent phase approval.

## Audit and baseline

Read AGENTS0.5 and effective dependency/step policies, execution/lifecycle/planning
protocols, vision/roadmap, Phase1 financial UI/API requirements, P1-20/21 specs,
accepted predecessor reports and current finance/connection/privacy/category/
attribution/quality services. Closed CR-0001 and source/tenant/consent boundaries
remain. P1-21 is pending; its export/erasure/retention implementation is separate,
and must not be simulated by this UI task.

Windows baseline, actual owned-worktree API/domain on sys.path:
`C:/Users/admin/FinCopilot/.venv/Scripts/python.exe -c "import sys;
sys.path[:0]=['apps/api/src','packages/financial-domain/src'];import pytest;
raise SystemExit(pytest.main(['-q','tests/backend/unit/test_financial_domain.py',
'tests/backend/unit/test_taxonomy.py','tests/backend/unit/test_attribution.py',
'tests/backend/unit/test_data_quality.py']))"`: exit0,99 pass,0.68s.
Previous full regression evidence is historical, not this task's test execution.

Reuse current BFF/CSRF/session-generation/workspace invalidation, exact Money,
canonical source RLS, connect/import/repair/disconnect/consent components and
restricted category/purpose/allocation writers. Adapt bounded financial reads
and browser presentation; no competing provider integration or source rewrite.
ADR-021 currently authorizes internal service only: permission for its limited
HTTP/UI projection was requested separately; dependent implementation waits.

## Plan and documentation impact

1. Canonical database-only, bounded server filters and stable UUID continuation;
   qualified empty windows/coverage, no hidden totals or whole-history browser scan.
2. Source detail/history, protected stable category/purpose decisions and atomic
   allocation editing with explicit save/cancel and conflict handling.
3. Accounts, transactions and review navigation reusing current shell/scoped
   components. Preserve unknown balances and acquisition versus local-read distinction.
4. Relevant unit/web contracts and real restricted PostgreSQL/HTTP/browser tests;
   unchanged accepted migrations and SQL timeouts. Update actual OpenAPI/client.
5. Maintain financial API, security, taxonomy/attribution, roadmap and source report
   with current evidence. No completion before mandatory results/decisions.

## Rolling-wave assessment

Current baseline has19 closed steps/26 visible; mandatory denominator remains
unknown, no percentage/milestone fabricated. Phase2/3 PLAN-02-001/PLAN-03-001
remain proposed, no new phase authorized. PLAN-P1-HISTORY-001/HIST-03 informs
local canonical history; acquisition/rights/cadence, retention/export/erasure and
usage costs retain separate owners P1-12/21/22. Existing hosted security-history
and later preview failures remain follow-ups; no scanner change inferred.

## Checkpoint

Inspection and baseline complete. Implementation, generated contract, relevant
integration/browser checks, documentation impact and final evidence remain.

## Actual verification checkpoint

Candidate556e26dd8ab2ec402ab3d8315dc9f9f6205e834d: restricted native Linux VM,
existing isolated nonce-owned PostgreSQL/Redis harness, fixed SQL limits. Eight
new actual BFF/session/DB cases pass (12.68s), strict eight-case/no-skip XML check,
DB-loss readiness503/liveness200 and owned cleanup pass. Native
`/srv/fincopilot/p015-verification/.venv/bin/python scripts/ci-check.py python`:
exit0,645 units/18.49s/zero omissions,123 typed source modules,126 formatted files,
107 unchanged debt files and all28 immutable migration pins retained. Repository,
infrastructure and frozen-lock checks in that command pass. Logs:
`/srv/fincopilot/deployment-records/p120-initial-focused.log` and
`p120-initial-python.log`. No shared review data or live provider was used.

Initial full web regression:101 pass/one failure because the old navigation test
still expected eight links after Transactions/Connections were added. Updated its
exact expected route list to ten, keeping the no-workspace-grant assertions; focused
navigation now passes. New five financial web tests pass. An earlier test-only
mock returned a fresh scope on every render and looped requests; fixed the mock's
scope identity, stopped that owned run and reran. No production guard was weakened.
Initial lint errors were resolved using the existing scheduled initial-load pattern;
current lint has zero errors and the one unchanged review-profile warning.

Initial Windows unit run:640 pass,3 fail,2 platform skips. One failure was the
exact old OpenAPI path list, now updated for seven explicit new routes. The two
other failures use unavailable Windows os.O_NOFOLLOW/fcntl. Native645/645 above
is actual Linux evidence; Windows failures/skips are not relabeled as passes.
Named quality metrics corrected the positional-tuple generated-client mismatch;
actual OpenAPI/client generation, strict types and mypy now pass. Existing OpenAPI
paths and schemas are structurally unchanged; additions are compatible.

Post-candidate: add the32-record/equal-date stable pagination regression and real
OIDC browser financial flow, exact client object-ID checks, current route-list
regression and required contract/security/roadmap docs. These deltas need native
verification at their own committed revision. ADR-021 API/UI decision is pending;
no recipient route/UI is implemented or claimed. P1-21 async export/erasure remains
separate; no fabricated endpoint, completion or retention promise.

## Browser verification and current repair checkpoint

Candidatec3c5ee14917594cd1e87b50f5bd256dc3069d688: nine focused restricted
HTTP/PG cases pass/15.50s, strict exact/no-skip evidence, DB-loss/readiness and
owned cleanup pass. Native web command passes102 Vitest cases,8 Node contracts,
lint/types/frozen lock/OpenAPI/client and actual Next production build. The actual
OIDC browser fails at the new broad category stage with TimeoutError/last explicit
HTTP200. This is not a passing browser flow. Its resources were removed correctly.
Logs are p120-final-* under the protected deployment-records directory.

Candidate5adb0b1557bbc10eb8e18561aaaaf8aad06244c5: ordinary decimal amount input
is converted exactly by string/BigInt presentation, no floating point or rounding;
rejecting a suggestion sends no allocation draft. Native full web/build passes
104 cases and existing eight Node contracts. New closed browser diagnostics prove
the explicit source record/category revision is available, but the standalone
transaction category control fails to become visible. No permission, role,
consent or timeout was relaxed; exact UI cause remains under investigation.
Logs p120-browser-* preserve this failure. New-source Gitleaks delta8aa5c96..5adb0b1
is exit0/zero findings, with unchanged default-rule and canary rejection verified.
This is not a full-history or dependency/image security pass.

The next local repair pins the inspector to its semantic keyed scope, keeps its
loaded revision fences/draft DOM through healthy verified refreshes, marks changed
inputs for explicit reload and clears facts on access/read failure. Explicit reload
alone discards drafts; history paging does not silently remount editors. Eight
financial web tests, strict types and lint pass locally, including healthy refresh,
changed revision and subsequent404 denial. This regression is verified separately
from the unresolved standalone browser failure; it is not asserted as that failure's
cause. Closed browser HTTP-kind/client-error diagnostics are added for the next run.

## Contracts, preservation and documentation impact

No migration or retained-data change; all28 applied bodies/pins, SQL1500ms/
lock1000ms/idle5000ms, pool and scanner settings stay unchanged. Existing APIs remain
compatible. Revert consumers/API additions together; no bank/history deletion or
unreviewed downgrade. New writes reuse the accepted restricted functions and
idempotency/revision contracts, not application table privileges.

| Trigger | Document | Action / state |
|---|---|---|
| New BFF/API and UI surface | docs/architecture/FINANCIAL_BROWSER.md; docs/api/FINANCIAL_DOMAIN.md; actual OpenAPI/client | Created/updated, source-only scope explicit |
| Scoped reads and decisions | docs/security/ACCESS_CONTROL.md; FINANCIAL_TAXONOMY.md; DATA_QUALITY.md | Updated without new rights/default age policy |
| Current task coordination | ROADMAP.md; Phase1 README/manifest; this report | P1-20 in_progress;19 completed/26 visible remains |
| Limited recipient disclosure | ADR-021 / ATTRIBUTION_DISCLOSURE | Existing internal-only contract preserved; API/UI extension awaiting explicit answer |
| Export/erase/retention and next phases | P1-21; PLAN-P1-HISTORY-001; PLAN-02/03 | Separate owners/proposals retained, no speculative implementation |

## Outstanding acceptance and next action

Positive Owner history/review API and relevant native unit/web evidence are present.
Mandatory actual browser completion, affected current DB regression and the requested
ADR-021 decision remain open. No P1-20 completion/phase acceptance, app rollout,
push/main merge or live provider result is claimed. Continue this same task from
its exact branch/source; inspect the closed standalone diagnostics, fix the actual
UI cause, run the affected browser/DB checks, then resolve only the real pending
disclosure decision. Do not dispatch P1-21 as part of this invocation.

## Confirmed E2E locator cause

The d9c8c06 run confirms catalogue/detail/history200, no client error and zero
browser API5xx before the same control-locator TimeoutError. Header Transaction
is visible and the source/category revision is independently verified. The full
current PostgreSQL regression continues independently after this failed browser.

A separate actual headless Chromium probe on Windows, using an isolated static
HTML fixture (no user browser profile/network), reproduces the exact issue:
`<label>Internal category<select>...</select></label>` yields
getByLabel exact count0, partial count1 and combobox/exact-accessible-name count1.
Playwright's label text includes the nested option text. The form was present;
the locator was wrong. The browser E2E now uses role combobox and its exact
accessible name for category/purpose, preserving all actual save/conflict/security
assertions. No product source, permission or timeout change is needed for this
specific fix. The separate draft-refresh repair remains independently useful.
One additional standalone-component test passes locally (nine financial web cases).
Current full browser completion still awaits the corrected-source run; no pass
is inferred from this reproduction.

## Full database and current web evidence

Atd9c8c067913071600c41fa910fc79eb277452939, native
`python3 scripts/verify-backend.py --isolated-only`: exit0 for that stage;
375 pass,79 exact permitted broker-only skips/498.16s, strict454-case XML evidence;
clean installation1 pass/3.16s and protected recovery1 pass/1.38s, zero omissions.
Protected0006 dump/restore, restored0028 upgrade/idempotence, owner/table+view ACL
fidelity, stable IDs/history/nulls/exact per-currency totals and runtime RLS pass.
Database-loss readiness503/live200 and nonce-owned cleanup pass. Logs:
`/srv/fincopilot/deployment-records/p120-refresh-backend.log`.
The overall helper exits1 because it preserves the preceding wrong-locator browser
failure; the successful DB stage does not turn that failure green. Broker skips
are not passing worker executions; worker/source code is unchanged.

Native d9 full web passes105 Vitest plus8 Node contracts and production build;
the corrected-locator candidateb03bf21e6129617d93a1978bc58466adb95acd36
passes106/106 Vitest/35.92s, and explicitly verifies unchanged product/config/
dependency source versusd9 before reusing its fingerprinted API/web images. Source
API/domain/unit files are also unchanged from the verified645-unit source556e26d.
Actual corrected browser and preview runs are in progress; no result is inferred.

## Corrected real browser result and preview follow-up

Atb03bf21e6129617d93a1978bc58466adb95acd36, actual
`python3 scripts/verify-tenant-identity.py`: exit0. The source-bound, unconditional
P1-20 assertions now pass: account detail/null balance, bounded local merchant
filters,390px layout, exact huge Money, keyboard category confirmation,422 invalid
allocation/no effect then valid atomic purpose save, intervening correction409/
retained draft/cancel, foreign-tenant detail/history404, actual Mock connect and
verified account import, repair/disconnect, retained unrelated bank facts, explicit
consent-center withdrawal and source-history404/empty local list. Existing actual
OIDC/PKCE/registration/no implicit enrollment, A/B generation/CSRF/negative scope,
workspace/settings/draft, project portal, suspension, logout/replay and Redis TTL
assertions also pass; the unchanged final assertion requires zero browser API5xx.
Both API/web production fingerprints matchd9, and only disposable resources are
removed. Log: `/srv/fincopilot/deployment-records/p120-locator-identity.log`.

Separate preview:11/12 pass, one fails its unchanged forbidden-request assertion
because the old fake API lacks the new financial history/catalogue GET routes.
This is not a real-backend authorization failure or a passing preview. Update only
those two exact read-only fixture routes, with current tenant/generation checks and
bounded empty history; all financial writes/unknown routes remain forbidden.
Keep `state.forbidden == 0` and the outbound-request guard. The navigation test now
visits Transactions/Connections too. Corrected preview still needs execution.
No product/API/backend-source change is made to address this fixture mismatch.

## Final review checkpoint

At11b7c0de8b4c1c01ccf851282de44e22eb0bf8ab the corrected exact-read fixture
passes all12 actual Chromium preview scenarios/1.1min, including all16 current
navigation routes, responsive themes/keyboard, strict forbidden/outbound guards,
draft/scroll retention, late data, scope changes and expiry. Native command
`python3 scripts/verify-tenant-frontend.py`, exit0, fingerprinted production web
source unchanged fromd9 and owned cleanup verified. Log:
`/srv/fincopilot/deployment-records/p120-preview-final-preview.log`.

The final metadata change sets review solely for the pending maintainer decision:
ADR-021 says "Actual enrollment, UI, broader roles and real-data disclosure stay
separately gated." The requested extension is synthetic-only read-only recipient
presentation of the already authorized limited projection, retaining exact fields
and independent grant authority. No recipient endpoint/UI, new role, broad source
access or acceptance is implemented by assuming a reply. The existing internal
projection and its actual DB regression remain. API/UI approval/decline must be
recorded before affected work/closure; further ordinary code review is not imposed.

| Obligation | Actual result / handoff |
|---|---|
| Local Owner account/history/filter/review/readiness API/UI | Verified against actual canonical source and generated client; no provider acquisition or bank mutation |
| Exact Money, category/purpose fences, atomic allocations, drafts |645 units;106 web; nine focused HTTP/PG cases; actual OIDC browser keyboard/422/409/save/cancel assertions |
| Source/tenant/session/consent isolation |375 current PG cases, permitted79 broker skips; actual A/B and subset/revocation negatives; preserved non-bypass roles |
| Schema/data preservation and recovery | No migration change; all28 pins retained; clean/recovery/protected0028 restore and DB-loss checks pass |
| Browser connection/import/repair/disconnect/privacy and layout | Real OIDC flow passes atb03;12 independent strict preview cases pass at11b7 |
| Limited recipient public surface | Pending actual ADR-021 API/UI decision; no false HTTP/UI positive claim |
| Async export/erase/retention | P1-21 remains separate; not a simulated successful P1-20 operation |
| Security / CI / deployment | Task secret delta checked; unchanged detectors/thresholds; no full-history/dependency/image/hosted-CI pass or deployment inferred |

Current completed count remains19/26 visible, mandatory denominator/percentage
unknown. Independent phase closure remains P1-26. Source code stayed byte-identical
across the final test/fixture/documentation revisions as explicitly checked on the
VM; full test/implementation hashes and log locations above remain distinct.
Original root design/roadmap edits and main8aa5c96 are preserved. No push, new
Actions run or application rollout. Final source/metadata/secret checks are recorded
in the closing evidence below, without rewriting earlier failures.

## Closing committed-source evidence

Review metadata0e573238df436823be63bdc3af9233acb9790abd is verified natively:
`/srv/fincopilot/p015-verification/.venv/bin/python
/srv/fincopilot/deployment-records/p120-review-check.py`, exit0. Product/tests/
infrastructure/locks are byte-identical to verified11b7c0d; all-source task secret
delta8aa5c96..0e57323 has zero findings with unchanged scanner configuration.
`pytest tests/backend/unit/test_progress_snapshot.py
tests/repository/test_roadmap_publisher.py -q`:39 passes/12 subtests/4.33s, zero
omissions. Repository syntax/link/hygiene check passes687 text files. Committed
snapshot consistency passes:Phase1/checkpointP1-19,19 completed/26 visible, unknown
percentage, P1-20 review and P1-26 independent phase carrier. No hosted metadata
publication is performed for this unclosed step. This receipt-only addition does
not alter any tested product, fixture, task state, grant or dependency.

## ADR-022 implementation and first checks

Product candidate3d56f66724541e9f37486763d7a294b6bbfca5ed adds exactly the
approved read/list router, strict eight-field DTO/OpenAPI/client, tenant-only
recipient pages and read-only navigation. No migrations, roles, grants, provider
requests, dependencies, SQL/resource limits or scanner changes. Grant/revoke and
role enrollment remain internal; source Owner APIs stay unchanged.

Windows: targeted Vitest6/6 passes6.85s; full web typecheck exit0; lint exit0
with only the pre-existing review-profile.mjs unused-error warning. Full Ruff
check exit0; Linux-platform mypy124 modules exit0. Initial strict Literal field
configuration was corrected to an explicit before-validator after import failure;
17 DTO/API unit checks pass, no result inferred from failed import. Two prior
Testing Library-only exact:true options were removed because string role names
are already exact and that library does not support the Playwright option.
Playwright exact accessible-name selectors remain unchanged.

First native focused run at3d56f66: exit1,3 pass and1 failure before remaining
cases. Test tenant switch incorrectly sent the old X-Tenant-Id while its body
selected another tenant; existing BFF correctly returned404. Test-only fix34255f3e7aa44e38aa4c52c545c8fa1a4b2892b6
omits that optional old selector while retaining Origin/CSRF and generation; it
still asserts actual foreign-tenant-admin denial. Added the share landing to the
strict preview route inventory. Failure log retained at
/srv/fincopilot/deployment-records/p120-recipient-focused.log. New verification
uses separate p120-recipient2-* logs; no failed evidence is overwritten.

Actual OIDC harness now registers a fictional recipient without automatic
enrollment, explicitly enrolls only its synthetic maintenance fixture, creates
its grant through existing restricted functions as the real Owner, and verifies
only its business portion is readable. It retains the original Owner flows and
zero-API5xx assertion; recipient source denials and consent-withdrawal removal
must pass before closure. This fixture is not a product grant/enrollment endpoint.

## ADR-022 current verified source

At34255f3e7aa44e38aa4c52c545c8fa1a4b2892b6 on the existing native verification
checkout, the repeated focused recipient HTTP/PG harness exits0:8/8 actual tests,
zero skips,13.62s; strict exact-case XML validation, source hash verification,
DB-loss readiness503/live200 and owned cleanup pass. Full
`.venv/bin/python scripts/ci-check.py python` exits0:657 unit cases/19.31s,
zero omissions;124 typed modules;129 formatted files checked,107 unchanged legacy
debt files and all28 immutable migrations preserved; repository/infrastructure
checks and locked offline dependency checks pass. Full
`.venv/bin/python scripts/ci-check.py web` exits0:8 Node contracts,112 Vitest
cases/37.70s, lint/typecheck, actual OpenAPI/client generation equivalence and
production build including both business-shares routes pass. Existing lint warning
remains; no baseline/lock/threshold was relaxed. Exact generated-only Next env
declarations were archived privately and the tracked original restored before
runtime fingerprinting; no source reset or broad cleanup was used.

Logs: /srv/fincopilot/deployment-records/p120-recipient2-{focused,python,web,normalize}.log.
Actual OIDC/recipient browser and full current database checks are still pending
at this checkpoint. No passing result or task closure is inferred for them.

Documentation impact: accepted ADR-022 and ADR-021 delivery addendum, strict
OpenAPI/client, FINANCIAL_BROWSER/ATTRIBUTION_DISCLOSURE/ACCESS_CONTROL, API/web
readmes and task coordination/report are maintained. No new migration, retention
policy or real-data right is required by this read-only delivery boundary. P1-21
must include projection/authority records in scoped export/erasure and restore
suppression. Phase2/3 must preserve independent grant scopes and avoid adding a
business portion to its original source amount. PLAN-02-001/PLAN-03-001 remain
planning proposals: prepare/reconcile the Phase2 pack before phase handoff; no
numerical mandatory denominator, new phase or second task is authorized here.

## Actual ADR-022 recipient browser evidence

At34255f3e7aa44e38aa4c52c545c8fa1a4b2892b6,
`python3 scripts/verify-tenant-identity.py` exits0 on its fresh nonce-owned real
PG/Redis/Keycloak/API/web/gateway stack. New recipient assertions are unconditional
in apps/web/tests/tenant-identity.mjs before its passed=true return:

- A separately registered fictional user has no automatic tenant enrollment.
  The fixture explicitly grants only same-tenant Accountant membership; it creates
  no recipient-owned source workspace and exposes no enrollment/grant endpoint.
- Fixture imports the separate signed-120000 source, confirms expense and atomic
  mixed-84000 business/-36000 personal allocation, then issues an existing fixed
  grant as the actual source/business Owner, with current financial_data consent.
- Actual BFF recipient GET/list returns exactly the eight approved fields and
  signed-84000 USD2, no source amount/remainder/IDs. The recipient list/detail page
  displays exactly −840.00 USD and the synthetic merchant with no source-bank
  name, edit/save/export/connect controls or source navigation.
- Known Owner account, original transaction and bank-history reads return404 as
  the actual recipient. Membership never becomes source ownership.
- Owner consent withdrawal causes focus revalidation to remove the visible
  merchant/amount; direct grant404 and permitted list empty are verified.
- Existing Owner connect/import/repair/disconnect, local history/filters, huge
  exact Money, keyboard category save,422 invalid allocation/no effect, valid
  atomic save,409 preserved draft/cancel and A/B history negatives remain green.
  Existing OIDC/PKCE/registration/no implicit enrollment, tenant generation/CSRF,
  portal/drafts, revocation/suspension, logout/replay and actual TTL checks pass.
  The final existing assertion requires zero browser API5xx; no assertions were
  weakened or conditionalized. Only disposable fixture resources were removed.

Log: /srv/fincopilot/deployment-records/p120-recipient2-identity.log. The script's
printed summary retains its broad existing labels; the exact new unconditional
Node assertions above, source revision and successful exit identify recipient
coverage. Full current PostgreSQL and strict preview checks are still pending
at this checkpoint; no worker execution or shared runtime rollout is inferred.

## Repeated full current PostgreSQL result

At34255f3e7aa44e38aa4c52c545c8fa1a4b2892b6 the current profile in
`python3 scripts/verify-backend.py --isolated-only` passes383 cases and records
exactly79 expected dedicated-broker omissions/511.22s. Strict XML validates all462
cases, no additional omissions. New recipient tests run alongside the full prior
restricted financial/session/consent/identity/reset regression. The79 omissions
are not passing worker executions; worker implementation is unchanged and the
accepted P1-19 full445-case broker run remains historical evidence only.
Clean/recovery/protected restore, DB-loss and final cleanup still require the
remaining harness result at this checkpoint; preview is queued on the same lock.

## Final verified P1-20 completion

At34255f3e7aa44e38aa4c52c545c8fa1a4b2892b6,
`python3 scripts/verify-backend.py --isolated-only` exits0:383 pass/79 exact
broker-only omissions,462-case strict XML/511.22s; clean1/2.24s, recovery1/1.19s
without omissions. Protected0006 dump/restore then0028 upgrade/idempotence,
owner/table+view ACL fidelity, stable IDs/history/nulls/exact currency totals,
runtime RLS and source immutability pass. DB-loss readiness503/live200 and only
nonce-owned cleanup pass. Log p120-recipient2-backend.log under the native
/srv/fincopilot/deployment-records directory. No SQL timeout increase.

`verify-tenant-frontend.py` main under its existing exclusive resource lock,
using exact source34255f3, exits0:12/12 actual Chromium preview scenarios/1.1min.
The route inventory now includes17 routes, including business-shares landing.
Unchanged forbidden/outbound guards, two themes/responsive keyboard navigation,
late data, tab return, draft/scroll retention, actor/tenant changes and expiry pass.
Only disposable preview resources were removed. Log p120-recipient2-preview.log.

At the same source, the unchanged default Gitleaks detector plus adjacent-key
and synthetic canary checks pass; task delta8aa5c96..34255f3 exits0 with zero
findings in the private redacted report. No full-history/dependency/image-security
or hosted CI pass is claimed. Final committed metadata also requires the same
secret delta, repository hygiene and native progress/publisher validation below.

| Mandatory obligation | Final evidence |
|---|---|
| Bounded local history/account/quality/review API/UI and generation guards |657 native units;112 web/8 Node; generated OpenAPI/client exact; production build; full383 current PG |
| Exact Money, confirmed decisions, atomic allocations, source facts and drafts | Actual Owner OIDC keyboard save, invalid422/no effect, valid atomic save,409 draft/cancel and huge/null values |
| Limited recipient positive and source/subset/tenant negatives | Accepted ADR-022;8 real HTTP/PG cases; actual separately registered non-Owner recipient list/detail and source404 |
| Revocation / source / membership proof invalidation | HTTP grant/consent/source/role-change negatives; real consent withdrawal clears recipient UI and denies read/list |
| Connect/import/repair/disconnect/privacy, accessible navigation and stale context | Full actual OIDC flow, zero API5xx;12 strict preview cases including17 routes |
| Database preservation, migration and recovery | No migration change;28 pins immutable; clean/recovery/protected0028/ACL/data/RLS/DB-loss and owned cleanup |
| Documentation, rollback and downstream contracts | ADR-022/ADR-021 addendum; API/client, financial/attribution/security/UI/runbooks, readmes, task/report/manifest/public progress and P1-21 handoff maintained |
| Questions, review and next-phase boundary | Actual recipient decision resolved; delegated step closure,20 closed/26 visible, unknown denominator/percentage; P1-26 independent, no next task |

No missing mandatory P1-20 requirement or new plan departure remains. Async
export/erasure/retention and restore suppression stay P1-21; provider contracts,
costs and later analytics retain their separate owners. The79 dedicated-broker
omissions are not passes; unchanged worker code is not newly executed here.
Historical failures remain recorded. Original root user edits/main8aa5c96 are
preserved; no push, Actions, main integration or application deployment.

## Final committed-source validation and metadata publication

Completion source5d6ed79eef1a56772f83dc3c4a0eb6f8166f8cb5 is checked natively:
`.venv/bin/python /srv/fincopilot/deployment-records/p120-completion-check.py`,
exit0. Production code, tests, scripts, workers, infrastructure, generated
contracts, locks, scanner configuration and all migration/format baselines are
byte-identical to tested34255f3. Full task secret delta8aa5c96..5d6ed79 has zero
findings with unchanged detector configuration; adjacent generic-key/synthetic
canary negatives still work. Native pytest progress/publisher checks:39 pass,
12 subtests/4.27s, no omissions. Syntax/link/hygiene passes696 text files.
Snapshot consistency confirms Phase1/P1-20,20 completed/26 visible, unknown
mandatory denominator/percentage, P1-21 pending and P1-26 independent phase review.

Standing roadmap-only publication authority is applied through the existing
locked/archive/rollback procedure, using the already accepted unchanged exporter
and deployed model. First launching the helper with system python3 failed its
module import before any lock/write; using the repository .venv/bin/python fixes
that environment invocation. The actual venv publication exits0; no permission,
assertion, source data or timeout was changed to address the import error.


Progress-only publication2026-12-08T11:57:20.229673Z from
5d6ed79eef1a56772f83dc3c4a0eb6f8166f8cb5: actual deployed reader confirms
Phase1/P1-20,20 completed/26 visible, mandatory/percentage unknown, stale=false;
canonical HTTPS/roadmap200. Runtime release/deployment markers, six healthy
container IDs/images/start times are exactly unchanged. Application stays
review-20261207-p119-91255b1/schema p118_0028; P1-20 source is not deployed.
Protected prior metadata/receipt are archived at
/srv/fincopilot/deployment-records/p120-metadata-5d6ed79e-publication.

The deployed API validates the staged and installed snapshot, including all26
visible tasks and20 actual completion entries. Previous snapshot8aa5c96 is an
ancestor; no newer checkpoint is overwritten. Normal HTTPS200 and unchanged
runtime markers/images/start times are verified before success. No temporary
financial account/user, app rollout, push/main merge or Actions run is involved.
This receipt-only addition changes no tested product, acceptance state or public
projection fields; its source publication remains the verified5d6ed79 checkpoint.

## GitHub/main integration authorization

Maintainer explicitly requested «Запуш, слей в мейн» after the verified P1-20
completion. This authorizes branch/main publication, not application deployment,
phase acceptance or starting P1-21. GitHub preflight at2026-12-08T12:52Z confirms
remote main8aa5c965bb30a335d2cf25aa57c24abf14c154c2, matching the clean dedicated
main worktree; completed branch tip82dbfe142cf5b7693ee6f26d218001c05ce1912d is
its descendant. No existing open PR for this branch or branch-protection change.

Integration method is fast-forward of the verified source plus this authorization
receipt; no product/test/configuration change or conflict resolution. The previous
source-bound verification and full task secret delta through82dbfe1 remain valid;
this receipt has repository hygiene/link/syntax and diff checks. Existing workflow
on push to main runs CI automatically; no manual dispatch or new passing hosted
CI claim is made. Prior hosted security/history and preview follow-ups remain.
Remote refs and push output identify the actual publication revision; no app
rollout, provider activation, new infrastructure or unrelated root edits are included.
