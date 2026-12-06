# P0-15 — Integration & Demo: accepted implementation with follow-ups
## Current acceptance — 2026-12-06

Status: completed; maintainer_accepted. The maintainer confirms the prior intended
acceptance of the existing implementation while asking why the roadmap still
shows in_progress. This clarification is recorded now, without inventing an
earlier acceptance date. Accepted implementation5d21a458cbe7e9e70162124f4db9ed36952fa0b6;
current reviewed repository4a6e3119bb30fb165c14e76a09d59c747178bb42.
See [scope and retained follow-ups](../P0-15_ACCEPTANCE.md).

F16-01/02 still require fresh setup and full populated demo browser evidence.
No missing test is claimed passed; no new product/migration/security change
is made here. Phase0 now16/16 task acceptances within their recorded scopes,
not a fully passing phase DoD or production-readiness claim. Earlier in_progress,
blocked and acceptance-pending statements below are source-bound history and are
superseded only as current coordination state.

## Historical maintainer decision — 2026-12-05

P0-14 is now accepted; dependency order no longer gates this task. P0-15 remains `in_progress` because its own new-demo E2E and clean setup evidence is incomplete. Explicitly assigned P0-16 will consolidate remaining evidence and follow-ups. See [effective decision](../../MAINTAINER_CONTINUATION_DECISION.md). Conflicting status/dispatch statements below are historical and superseded.


## Authorized implementation continuation — 2026-12-05

Maintainer explicitly assigned P0-15 despite the open P0-14 acceptance gate.
This authorizes implementation of independent synthetic integration work; it
does not accept P0-14 or waive its High scanner findings. Base revision
`81423d24dc9ebcb18472e9ffdd472118809fe98d`, branch
`codex/p0-15-demo-integration`; tracked tree clean, two unrelated untracked
transfer files preserved. Manifest is `in_progress` for explicitly assigned
preliminary integration; full review and acceptance remain gated by P0-14 and
all P0-15 evidence.

Plan: reuse existing owner/tenant scoped synthetic activation, finance reads,
privacy routes and generated client. Add a six-persona catalog from the existing
generator keys and wire a scoped demo activation/view through the frontend.
Preserve backend authority for money calculations; do not add UI totals without
a reviewed exact summary route. Validate source/unit/client/web and isolated
integration where available. No migration or package upgrade is planned; rollback
is source-only. Documentation impact: update this report, roadmap, API client and
demo runbook for actual behavior; retain security/phase gates. Phase0 accepted
progress13/16, Phase1 draft pack and Phase2 lookahead unchanged.

## Implementation checkpoint and evidence — 2026-12-05

Source revision `12d0402e2` introduced the first integration slice; follow-up
revisions `304d53a11`, `8ec9d9c0c`, `1d8438c3a`, `e0259fe11`,
`69e67a0`, `123b839` and `5d21a45` added contract, financial, stale-scope,
browser-fixture, onboarding and persistent reset-control checks. Implemented:
tenant-verified six-persona catalog; scoped Today
and Accounts client reads with bounded pagination, loading/empty/error states;
CSRF-protected activation/reset with a tenant-scoped active-dataset lookup;
backend-authoritative cash summary over unique canonical checking/savings
accounts with one latest observation each, grouped by legal ownership and
currency, exact integer arithmetic, explicit missing-balance and observation
coverage; typed OpenAPI client; local demo/API documentation. No migration,
dependency change, live banking, external AI or production data.
Onboarding now accepts Personal, Household, Business or Both; Both creates
Personal and Business with Owner memberships in one verified tenant transaction.
It then offers visit-only goals/interests and a profile from the authenticated
catalog, with optional demo activation or continuation. The profile may add
its own sample workspaces, which the UI states explicitly. An interrupted
second pair write rolls back the first in the PostgreSQL HTTP test.
`GET /api/v1/demo/current` returns only the active dataset ID for the verified
Owner and tenant, allowing reset after a page refresh without browser storage.
The HTTP test verifies absent/own/foreign/post-reset states; the UI unit test
verifies the recovered reset control.
The follow-up cash contract returns null, never zero, when no source current
balance exists for a group. Expanded integration assertions cover individual
versus joint ownership, USD versus EUR, a wholly unknown current balance,
duplicated workspace selectors and financial consent revocation.

| Check and environment | Exit | Actual result |
|---|---:|---|
| Windows `.venv/Scripts/python.exe -m pytest -q tests/backend/unit/test_api.py tests/backend/unit/test_synthetic_data.py` with local PYTHONPATH | 0 | 40 passed |
| Windows `.venv/Scripts/python.exe -m pytest -q tests/backend/unit` | 1 | 294 passed, 1 skipped; two pre-existing Linux-only failures (`os.O_NOFOLLOW`, `fcntl`) |
| Windows `pnpm --filter @fincopilot/web test` | 0 | 73 passed after stale-scope, Both-onboarding and reset-after-refresh tests |
| Windows `pnpm --filter @fincopilot/web typecheck`, `lint`, `build` | 0 each | TypeScript clean; ESLint one existing warning in `review-profile.mjs`; optimized build complete |
| Windows `pnpm --filter @fincopilot/api-client run typecheck`, `scripts/export-openapi.py --check`, client `check:generated` | 0 each | Actual API/client contract matches |
| Windows `scripts/check_repository.py`; targeted Ruff | 0 each | Hygiene/secret heuristic and changed Python lint passed |
| Windows `.venv/Scripts/python.exe -m mypy` | 1 | 13 existing POSIX attribute errors in portal/telemetry modules; no changed-file error |
| Isolated Linux `/srv/fincopilot/p015-verification`, source `5d21a45`: `python3 scripts/verify-backend.py --isolated-only` | 0 | 108 passed, 20 permitted broker skips in current PostgreSQL profile; includes pair success/validation/rollback and active dataset isolation/reset; clean and recovery profiles 1 passed each; guarded pg_dump/restore and DB-loss readiness passed; run-owned containers/network removed |
| Linux `PYTHONPATH=apps/api/src:packages/financial-domain/src /srv/fincopilot/p010-verification/.venv/bin/python -m pytest -q tests/backend/unit` | 0 | 297 passed, including current OpenAPI contract and progress snapshot |
| Linux `/srv/fincopilot/p010-verification/.venv/bin/python -m mypy` from P0-15 worktree | 0 | 69 source files checked |
| Linux `python3 scripts/verify-rabbitmq-health.py` at `123b839` | 0 | Cold broker readiness and diagnostics passed without shared volume/ports |
| Linux `python3 scripts/verify-workers.py` at `123b839` | 0 | 128/128 PostgreSQL/broker/worker integration tests passed without skips; run-owned resources removed |
| Linux `python3 scripts/verify-tenant-frontend.py` at `5d21a45` plus onboarding browser spec `123b839` | 0 | 9/9 isolated Chromium cases passed in59.7s on final API/UI source; run-owned preview removed |
| Linux `uv run --frozen --no-sync mypy` at `5d21a45` | 0 | 69 source files checked with native POSIX types |

The first native unit attempt lacked the checkout PYTHONPATH and included a
temporary `.venv` symlink, so it loaded an older installed API and tripped the
snapshot exporter. We removed the symlink, set PYTHONPATH, and reran cleanly;
the failed attempt is not counted as source evidence. The first isolated
tenant-preview Playwright run at `1d8438c3a` passed 8/9; the old delayed-settings
fixture reset session generation while trying to change only response delay.
`e0259fe11` separates the fixture delay update from session reset. Its
`python3 scripts/verify-tenant-frontend.py` rerun passed 9/9 in58.3s on the
isolated Linux loopback preview; run-owned resources were removed. This fixture
is synthetic UI evidence, not proof of hosted OIDC/database authorization.
The separate `python3 scripts/verify-tenant-identity.py` passed at
`e0259fe11`: actual disposable Keycloak OIDC/PKCE and registration, two
users/organizations, Owner workspace and Unified UI, stale proof/CSRF,
cross-tenant and admin denial, consent/revocation, exact large money and null
balance, roadmap feedback, logout/replay and Redis expiry. Its disposable
services and private credentials were removed. This is existing hosted contract
coverage; the new six-persona UI activation was not part of that harness.
The first hosted attempt exited before any resources because this new checkout
had no Python dependencies for `review-sync.py`; `uv sync --frozen
--all-packages --offline` installed the locked packages from local cache and
the clean rerun passed.
After onboarding changed the form labels, the first new-source preview passed
8/9 and timed out waiting for the removed `Workspace type` field in the
historical draft-retention test. Revision `123b839` made that test use the
actual Both form while retaining its two real polling rounds, DOM/scroll
and tab-return assertions; its rerun passed 9/9. The final `/demo/current`
preview at `5d21a45` also passed 9/9. No security assertion was removed.

| P0-15 scenario | Current evidence | Remaining check |
|---|---|---|
| 001 fresh registration/setup | Existing hosted sign-in, local build and Both-onboarding unit flow | Fresh clone/bootstrap/up through demo journey |
| 002 six personas | Catalog, six parametrized PostgreSQL generator/activation regressions; UI catalog test | Browser activation of all six |
| 003 scopes and exact cash | PostgreSQL HTTP test: individual/joint, USD/EUR, null, duplicate workspace selector | Business/unified browser totals with two tenant histories |
| 004 cross-user guesses | PostgreSQL HTTP 404 plus hosted two-user/tenant negative cases | Direct new summary browser negative case |
| 005 revoke | PostgreSQL HTTP test masks summary/accounts after consent revoke | Browser refresh and unrelated permitted workspace |
| 006 repeat/reset | P0-10 lifecycle regressions, current dataset HTTP isolation and UI reset-after-refresh unit passed | Repeated activation and reset in new browser flow |
| 007 restart/worker | Clean/recovery and DB-loss checks, cold broker and 128/128 real worker tests | New demo browser restart continuity |
| 008 future/AI | Synthetic browser shell confirms unavailable future route; hosted shell smoke passed | New demo route final smoke |

Security and financial checks: API endpoints use the existing active browser
tenant transaction and resolved Owner workspace scope; an inaccessible
workspace returns 404 in the integration test. The cash query is bounded at
10,000 accounts and rejects overflow with 422. It excludes debt/available
credit and never coalesces currencies, ownership classes, unknown current
values or timestamp gaps into a guaranteed balance. Frontend money formatting
uses BigInt, never Number. Activation/reset retain the accepted synthetic
consent and scoped lifecycle. No P0-14 scanner policy or finding changed.

Remaining P0-15 work: new demo browser two-user/six-persona and consent/restart
E2E evidence, clean bootstrap/up instruction validation and screenshots. The
user-requested independent local implementation does not supersede P0-14's
open hard dependency. This checkpoint is `in_progress`, not `review` or
`completed`; independent acceptance is pending. Rollback is source-only;
there is no data migration or deployed artifact.

## Prerequisite update — 2026-12-04

The maintainer subsequently accepted P0-09's existing Sandbox result at535422e
and explicitly deferred further research under FOLLOWUP-P009-01. The provider
prerequisite is now accepted within that Phase0 scope; the historical audit below
is preserved. P0-14's mandatory API security gate still blocks full P0-15 readiness.
Current accepted Phase0 progress13/16 (81.25%); no P0-15 implementation or acceptance
is added by this prerequisite update.

## Historical status and review — 2026-12-04

Status: **blocked for full implementation**. This checkpoint performs only the
explicitly requested preliminary interface audit and integration plan. No product
implementation, acceptance, phase promotion or deployment is claimed.
Maintainer request2026-12-04: push existing work, continue and assess P0-15.
This is not acceptance of P0-14 or a provider/security exception.
Independent task review/acceptance: pending; mandatory dependencies remain open.

## Git, environment and ownership

Base `06aa473f827f6ec2b7e85db3fed04ea69c2cd912`, branch
`codex/p0-15-integration`, existing Windows checkout. No tracked user changes at
start; two unrelated archive files remain untracked/preserved.
The base was pushed normally to `origin/codex/p0-14-ci` and the remote ref was
verified at that exact SHA. Main remained65043aa87804d7a9e775bf255a5e557f29fd82f5.
Current CI triggers push only on main; no PR was opened. Read-only
`gh api repos/glinko/FinCopilot/actions/runs?branch=codex%2Fp0-14-ci&per_page=5`
returned total_count0. No Actions, main merge or deployment was requested here.

A separate dirty `codex/p0-09-provider-comparison` worktree exists at base65043aa.
Its provider/report/roadmap work was inspected read-only for ownership, not copied,
overwritten, committed or treated as accepted. This branch owns only the P0-15
readiness report and its coordination/public projection. Future integration must
reconcile the other branch's actual accepted revision, not unpublished claims.

## Selection and dependency evidence

Invocation: explicit P0-15 request, **preliminary audit only** under start
dependencies. AGENTS section5 and EXECUTION_PROTOCOL section7.3 distinguish this
from full execution. CR-0001 foundational closure remains accepted and unchanged.

| Gate | Verified evidence | Result |
|---|---|---|
| Start dependencies P0-02/P0-03/P0-04 | Maintainer decisions and immutable reviewed manifests in their accepted reports; accepted setup/API/web contracts present | Preliminary audit permitted |
| Canonical finance/provider/synthetic/consent | Accepted P0-07/08/10/11 reports and actual service/routes/generated schema; tenant ADR-014 retained | Reuse interfaces; no reimplementation or implicit admin access |
| Worker/observability | Accepted P0-12/13; current P0-14 isolated regressions and source-only readiness fix documented | Reuse contracts; shared worker enablement remains separately gated |
| P0-09 | Current manifest/roadmap still blocked; provider comparison, FinGoal/business/webhook/costs/rights and independent acceptance incomplete | Hard prerequisite unmet; no approved P0-15 sandbox exception found |
| P0-14 | Source06aa473 and fresh report: API0 Critical/82 High across24 CVEs; web0 Critical/High; full security command failed | Hard prerequisite unmet; functional tests do not waive the security gate |

P0-08's actual acceptance is current; older P0-09 prose saying it needs review is
historical and is not a new abstraction blocker. No accepted dependency is reopened.

## Interface reconciliation

| Requirement | Actual source inspected | Classification / integration delta |
|---|---|---|
| Hosted registration/session and tenant boundary | Existing register/login, tenant provider, OIDC/PKCE harness; ADR-014 | Reuse; preserve explicit first tenant/membership creation and generation/CSRF checks, never infer enrollment from identity |
| Personal/Business/Both onboarding | `apps/web/src/app/(workspace)/onboarding/page.tsx`, `components/workspace-forms.tsx` | Compatible adaptation: workspace form exists; complete mode/goals/persona flow is missing; no bank/identity credential collection |
| Six synthetic personas and scoped lifecycle | `synthetic/personas.py`, `synthetic/service.py`, `synthetic_routes.py`, P0-10 report | Reuse six generators and POST `/api/v1/demo/activate`/`reset`; missing GET `/api/v1/demo/profiles` catalog, including its generated client operation |
| Account/transaction views | `finance_routes.py`, `finance.py`, `finance_contracts.py`, generated `schema.d.ts` | Reuse canonical authorized reads, including account balances; existing limit1–100/offset0–10000 contract; UI integration/pagination/error states missing |
| Today and Accounts | `apps/web/src/components/section-page.tsx` | Missing: current routes intentionally show preview/empty placeholders; existing hosted financial API tests are not evidence of these screens being implemented |
| Exact summary | No financial summary route/service found in inspected API; MoneyValue serializes minor units as strings | Missing: define backend-authoritative bounded summary over unique authorized canonical account IDs, per currency/ownership, with null/coverage/freshness retained; no JS float aggregation or spendability forecast |
| Privacy/reset/worker | Existing privacy routes/page, synthetic reset and worker service/tests | Compatible adaptation: connect demo UI and lifecycle; retain consent at read/write time and reset's separate cleanup authority; no live worker enablement |
| Future/AI and two-tenant theme behavior | Existing unavailable-feature shell and hosted tenant tests | Reuse; add end-to-end demo coverage without activating analytics, external AI or live banking |

## Historical proposed implementation sequence — 2026-12-04

1. Reconcile accepted P0-09 evidence or an explicitly approved permitted external
   sandbox exception; resolve P0-14's mandatory gate and obtain independent
   acceptance. No exception is manufactured by a green UI or this report.
2. Add the missing demo catalog around existing persona definitions; wire typed
   onboarding activation/reset with explicit synthetic consent and current tenant
   proofs. Reuse deterministic config/receipt semantics and scoped registries.
3. Connect Accounts/transactions with existing pagination and safe scope changes;
   implement basic authorized backend summaries and Today rendering together.
   Keep cash, liabilities and available credit distinct; no unknown-as-zero,
   cross-currency totals, permission from ownership or inferred duplicate merges.
4. Integrate privacy/revoke/reset states and the existing isolated worker example;
   add the eight task scenarios plus CR-0001/WL-27 to real browser/security checks.
5. Validate clean owned startup and document demo/runbook/screenshots using only
   generated records. CI source additions do not authorize a hosted Actions run.

This is a proposed order, not execution approval for a changed prerequisite graph.
Only independent preliminary work can proceed before hard gates; this run stops
at the concrete dependency blocker rather than implementing the whole task early.

## Contracts, migrations and rollback

No API, schema, package lock, source-fact, consent or runtime change in this run.
Any later API addition must regenerate the actual typed client and test server-side
scope/financial semantics; do not edit accepted migration history. This checkpoint
can be reverted as ordinary reviewed documentation/coordination commits, preserving
the historical audit. No infrastructure/data rollback or reset is involved.

## Baseline and validation evidence

| Command / scenario | Actual result | Scope |
|---|---|---|
| Windows `.venv/Scripts/python.exe scripts/check_repository.py --syntax` before edits |0;473 text files, no errors | Repository hygiene only |
| Windows `python -m pytest -q tests/backend/unit/test_progress_snapshot.py` before edits |1;4 passed/1 failed: Linux-only `fcntl` in operator synchronization | Preserve actual platform failure; do not weaken the synchronization test or claim Windows support |
| Existing Linux verification checkout, same base, `flock -n .../backend-verification.lock .venv/bin/python -m pytest -q tests/backend/unit/test_progress_snapshot.py` |0;5 passed in0.70s | Native target covers the Windows-unavailable operator lock |
| P0-15-TEST-001–008 | Not run as new P0-15 evidence | New full integration, clean startup and six-persona UI scenarios still required |
| Existing P0-14 DB/worker/browser tests | Historical source-bound receipts reused for interface assessment only | Do not label them completed P0-15 UI/test deliverables |

Final changed-document checks are recorded in the final checkpoint below.

### Changed-document checkpoint

Windows `scripts/check_repository.py --syntax` exited0 after edits:474 text files
(includes this new report and the two unrelated preserved archive files).
`python artifacts/p015-readiness-check.py` exited0: safe-loaded16 unique tasks,
allowed states/existing specs/references, acyclic dependency graph and actual
public generator result P0-15 blocked/unaccepted, Phase0=12/16=75%, Phase1
denominator unknown. `git diff --check` exited0. The initial inline validator
command had a shell-quoting SyntaxError before any validation; it was replaced
with the explicit disposable helper, without changing product/test assertions.

At source8004702ac1e8abc1c5b86fb1a78927019a7d353a the existing Linux checkout was
verified clean, pinned to the expected bundle under its verification lock and
checked with `/srv/fincopilot/deployment-records/p015-checkpoint.py`:
repository syntax/hygiene472 tracked text files, all5 progress tests (0.74s) and
full fetched Git-history Gitleaks all exited0, zero secret findings. Receipt
`p015-readiness-final.log`; restricted raw secret report remains outside Git.
Product/API/frontend/scripts/CI/lock inputs were verified unchanged from06aa473;
no application/infrastructure operation ran. This final handoff adds evidence only;
its final commit identity and branch push receipt are reported externally.

## Acceptance and blockers

None of P0-15's full acceptance criteria is newly claimed satisfied. Registration,
canonical services and synthetic generator are reusable accepted prerequisites;
they do not establish the missing integrated user journey. Full task review and
completion remain unavailable until hard gates and actual task checks pass.

| Blocker | Owner / next action | Reopening condition |
|---|---|---|
| P0-09 feasibility/rights evidence | Provider owner/maintainer; reconcile current comparison branch and remaining experiments/decisions | Accepted actual evidence or a narrowly recorded permitted external sandbox exception; never a fictional provider pass |
| P0-14 API High matches | Security/maintainer; follow concrete current container triage and actual rescan | Mandatory security gate resolved and P0-14 independently accepted; no convenience waiver |
| Integrated demo gaps | P0-15 implementer after eligible assignment/gates | Implement and independently review the actual new UI/API/E2E revision |

No new credential is required for this audit or offline synthetic UI work. Live
bank access, provider tokens, infrastructure provisioning and deployment remain
outside this checkpoint.

## Documentation and rolling-wave assessment

Required in-scope changes: this report, P0-15 factual manifest state, roadmap row
and public summary. Future implementation must update demo/API/setup runbooks and
test matrix with actual behavior; those deliverables are deferred with the full
task, not reported complete. AGENTS, accepted ADRs and phase scope remain unchanged.

Actual Phase0 accepted progress remains12/16 (75%). A standalone P0-15 acceptance
projection is not eligible with its dependencies blocked; hypothetical acceptance
of P0-09/P0-14/P0-15 would be15/16, still requiring P0-16 closure. PLAN-01-001's
provisional26-task Phase1 pack and PLAN-02-001's Phase2 questions remain unchanged.
No new phase approval or extra mandatory denominator is inferred. Refresh the
provider/runtime delta at the actual accepted prerequisite revisions before coding.

## Handoff and review outcome

Stop at **blocked**, with concrete reusable interfaces, gaps and next sequence
recorded. No source implementation or new provider experiment was started; no
shared service, existing deployment, Actions setting, branch protection or billing
changed. A subsequent eligible/explicitly bounded assignment is required to
implement beyond this preliminary checkpoint. This report does not accept itself
or any prerequisite.

## Acceptance-metadata verification, 2026-12-06

This bounded correction also records explicit P1-11 maintainer confirmation and
the requested Quiltt provider assessment. No P1-12 or new provider implementation.
Initial Windows progress tests exposed three obsolete expected15/16 counts and
the existing Linux-only fcntl case; actual result1 passed/4 failed, not a passing
suite. Updated expected count to16/16 and reopened count to15/16, retaining the
invalid-counter rejection and independent-predecessor acceptance assertions.
Four platform-compatible cases then passed; the fcntl case is verified natively
below rather than made a Windows passing test. No validator was relaxed.

Windows repository hygiene602 text files and repository unittest120 (21 existing
tool/platform skips) passed. Targeted test lint/format and git diff checks passed.
Native committed projection/count/manifest checks follow in the final receipt.

Native receipt2f2fc71f, clean `/srv/fincopilot/p015-verification`: five existing
progress tests passed in1.39s, exit0, including actual POSIX snapshot failure/
preservation. `review-sync.generate` and `ProgressSnapshot.validate_consistency`
passed committed16/16, completed P0-15 with retained limitations and unknown
Phase1 percentages. Formatter88 files/110 unchanged debt/all19 migration pins
passed; default Gitleaks4a6e311..2f2fc71 delta had zero findings. Application,
schema, publisher, infrastructure and lock source equal the accepted baseline.
No runtime snapshot was published; the existing timer consumes main only.
