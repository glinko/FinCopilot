# P0-15 — Integration & Demo: preliminary readiness report

## Authorized implementation continuation — 2026-12-05

Maintainer explicitly assigned P0-15 despite the open P0-14 acceptance gate.
This authorizes implementation of independent synthetic integration work; it
does not accept P0-14 or waive its High scanner findings. Base revision
`81423d24dc9ebcb18472e9ffdd472118809fe98d`, branch
`codex/p0-15-demo-integration`; tracked tree clean, two unrelated untracked
transfer files preserved. Manifest remains `blocked` for full acceptance until
hard dependency and all P0-15 evidence are satisfied.

Plan: reuse existing owner/tenant scoped synthetic activation, finance reads,
privacy routes and generated client. Add a six-persona catalog from the existing
generator keys and wire a scoped demo activation/view through the frontend.
Preserve backend authority for money calculations; do not add UI totals without
a reviewed exact summary route. Validate source/unit/client/web and isolated
integration where available. No migration or package upgrade is planned; rollback
is source-only. Documentation impact: update this report, roadmap, API client and
demo runbook for actual behavior; retain security/phase gates. Phase0 accepted
progress13/16, Phase1 draft pack and Phase2 lookahead unchanged.

## Prerequisite update — 2026-12-04

The maintainer subsequently accepted P0-09's existing Sandbox result at535422e
and explicitly deferred further research under FOLLOWUP-P009-01. The provider
prerequisite is now accepted within that Phase0 scope; the historical audit below
is preserved. P0-14's mandatory API security gate still blocks full P0-15 readiness.
Current accepted Phase0 progress13/16 (81.25%); no P0-15 implementation or acceptance
is added by this prerequisite update.

## Status and review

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

## Proposed implementation sequence after gates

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
