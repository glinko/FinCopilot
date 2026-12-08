# P1-20 — Financial API and Frontend

Resume2026-12-08: maintainer explicitly approved the pending read-only recipient
API/UI extension, «Да. Разрешить»; [ADR-022](../../../decisions/ADR-022-business-projection-read-surface.md)
records the bounded decision. Resuming exactly P1-20 from48fe5a5 on the same clean
codex/p1-20-financial-ui worktree; no other source claim or user edits touched.
New scope: strict eight-field read/list BFF and tenant-bound recipient pages over
existing grants, with actual HTTP/DB and UI negatives. No grant/role writer,
migration, provider call, new infrastructure, push or deployment. Prior review
and test records below remain historical; closure awaits new verification.

Status: review, pending a real ADR-021 API/UI decision. Closure is not recorded;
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
