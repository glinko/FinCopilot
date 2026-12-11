# P2-20 — Future preview and planning explanations

Status: completed. Closure mode: implementer_verified; final evidence below.
Base: `3f22153`; integration branch `codex/p2-18-20-interface-integration`.
Own implementation tree `C:/Users/admin/.codex/worktrees/p220-future/FinCopilot`,
branch `codex/p2-20-future`.

## Authorization, audit and plan

The maintainer accepted P2-17/P2-27 and authorized continued parallel development.
P2-20 is the independent companion to P2-18. Reuse actual P2-11/12/15 planning,
calendar and liquidity APIs; these provide the required contracts. Root owns common
navigation/integration/docs and native-resource serialization; Future agent owns
new future-prefixed consumer/test files and its explicit route. Contract agent
audits and implements only the separate P2-18 evidence seam. Main, original user
work and hosted review/synthetic remain unchanged.

Show primary without future income and a separate confirmed-income conditional
result, dated assumptions, reserve, horizon and headroom. Expose explicit plan
inputs through existing confirmed prepare/CAS writers, with registered drafts and
current proof. Unified narrows to an explicit workspace for planning, never merged
spendable cash. Unknown critical inputs withhold estimates; reliable zero remains
zero. No client financial engine, new forecast, authority, payment or notification.
No migration is planned; rollback removes the additive consumer/navigation.

## Validation and acceptance

Shared baseline20 existing navigation/presentation tests pass on Windows at3f22153;
new feature checks pending. Exercise F2-036/037/038/041/056, LIQ-01/02/03 and
relevant UI-01/MOD-04 under exact matrix scopes. Report actual source-bound checks,
never relabel inherited producer results. Guard stale replies, context/session
changes, partial, denied, error and null/zero states in both shared presentations.
No completion or phase acceptance is claimed by this planning record.

## Documentation and rolling-wave assessment

Root process, task/matrix, roadmap and P2-12/P2-15 reports inspected; accepted
ADR-024 and current liquidity/presentation contracts govern implementation.
Update affected UI/planning contracts, report/manifest, README/ROADMAP and public
catalogue.19 of52 listed steps closed; mandatory denominator/percentage remain
null. Projected21 after this batch is not accepted progress. Phase3 broad authoring
and load/1M tests remain deferred; Phase4 predictive work is separate. No phase
transition, new service or infrastructure change.

## Initial planning handoff (historical)

Implemented/tested source, exact commands/results, criterion/story evidence,
documentation checks and implementer_verified closure pending.

## Implemented scope and criterion evidence

Shared `/future` presents exact server baseline, reserve, headroom date, shortfalls,
daily allowance, observation times, coverage and missing inputs. Primary excludes
every future inflow. Confirmed-income conditional result is explicit, separate and
dated. Calendar states/ranges remain distinct; missing trusted calendar stays
unavailable. Unified selects one actual workspace; business output is operating
cash, never personal money or distributable profit.
Explicit plan editor reuses current prepare/confirmed CAS writers for cash-account
selection,1..30day dates, currency, reserves and coverage. No source fact, payment
or notification is changed. Protected or unsupported reserve forms are preserved.
Failed writes retain drafts; presentation Save/Discard/Cancel and mask/version
checks prevent replay. Denial removes the entire plan/account/editor inventory;
recovery and successful saves acquire a NEW inventory read proof, keeping an old
response hidden while a fresh list is held or fails. Late scopes cannot return.

| Criterion / stories | Actual evidence in the complete run |
|---|---|
| F2-036/037/041/056; LIQ-01/02 | Existing exact liquidity PG vectors rerun; browser742/67.45 rendering, primary0/reserve shortfall200 vs separate400/ending900/dated1000 inflow, unknown/null withholding and calendar503. |
| F2-038 / LIQ-03 | Current liquidity source/ownership/reserve/coverage PG cases;45 new frontend tests cover strict available0/null, one workspace/currency,30day bounds, CAS/drafts/current proof and business semantics. |
| USR-16-AC1..3 | Server calendar distinguishes inferred/confirmed/settled and unknown ranges; explicit authorized plan edits only. Occurrence authoring/review remains P2-19; no external notification/payment or guaranteed forecast. |
| UI-01 / task-scoped MOD-04 | Current browser keyboard conditional control, identical mounted financial DOM across modes, small-screen/CSS200% captures and actual denial clearing. Physical Safari/native browser zoom/load performance are not claimed. |

Owned carriers8f26456/f14b468/374fbbe/d0998ce were integrated with disjoint files.
Cross-agent review found stale inventory recovery/after-save reappearance and
verified the correction with held-response regressions. No independent phase
acceptance is claimed. A configured trusted calendar and explicit metric policy,
and a reviewed source available-cash contract, remain prerequisites for numeric
readiness; this UI never manufactures those settings or bank capabilities.


## Final source-bound verification

Status: completed. Closure mode: implementer_verified under
[STEP_ACCEPTANCE_POLICY](../../STEP_ACCEPTANCE_POLICY.md), within the approved
plan and maintainer-authorized parallel batch. No unresolved decision or deviation.
Implemented/tested revision: `4f8919f5a1d1e97af3ced2f413f4fa1bd736e81b`; source digest
`70d25fe050e21fb334fe816bbc6b1c79987ebbc02d5d44a9843653bf606392bc`. The later documentation carrier does
not change runtime code; its separate validation is recorded after this section.
Machine-readable [native evidence](P2-18_20_NATIVE_EVIDENCE.json) preserves each
stage, duration, source binding and failed predecessor attempts.

| Check / exact command | Exit | Actual result |
|---|---|---|
| `python scripts/ci-check.py python` |0|1615 backend units; strict evidence guard, no backend skips; Ruff/format/Mypy, lock, repository and infrastructure gates pass. Repository168 includes its one existing platform omission; it is not a passing omitted test. |
| `python scripts/ci-check.py web` |0|389 frontend tests; lint, types, OpenAPI/client drift and production build pass. |
| `python scripts/verify-tenant-frontend.py` |0|50 actual Chromium scenarios against the owned synthetic contract preview. This is UI evidence, not real API/RLS/provider proof. |
| `python scripts/verify-tenant-identity.py` |0|Actual isolated Keycloak/OIDC/session/tenant and synthetic financial flow regression; source application images, no live configuration change. |
| `python scripts/verify-backend.py --isolated-only --task-checks --evidence-dir <owned0700>` |0|265 actual restricted PostgreSQL task cases, exact identities with no skips/substitutions; source-bound XML/receipt verified by `pytest-evidence-export.verify_saved`. DB-loss readiness503 is bounded while liveness stays200; owned resources cleaned. |
| `ci-check.verify_secret_scanner`, pinned Gitleaks `git --redact=100 --log-opts=3f22153..HEAD`, `check_repository.py` |0|Scanner controls pass; findings[]; repository hygiene pass, not a security certification. |

Environment: existing Linux test VM, pinned Python3.12/Node24.22.3/pnpm10.34.9,
nonce-owned isolated synthetic services. Frozen checkout
`/srv/fincopilot/p21820-r6-verification`; protected logs/receipts use prefix
`/srv/fincopilot/deployment-records/p21820-r6`. No credentials or raw records enter
this report. SQL/lock/pool and browser/financial request deadlines are unchanged.
The expanded future worker inventory is377, not a claim that377 worker/broker
cases ran. Workers/events/transport, domain formulas, sealed45 migration bodies
and dependency locks are byte-identical to3f22153; prior worker/recovery evidence
stays historical. No schema or recovery-state change requires a migration here.

Local initial disk exhaustion interrupted formatting of three new owned backend
files and generated client output. They were reconstructed/regenerated and tested
again; pre-interruption passes were not used for closure. Only verified ignored
old build output was removed. A later transient staging failure preserved source;
serial commits and native checks followed. Original dirty checkout is preserved.
Prior native failures remain in the evidence record; none is relabeled a
successful run. Required gates are fresh or explicitly retained after checking
unchanged relevant code and scenario inputs, as detailed in the machine-readable
record. Original receipt/source identities are preserved; retained checks are
never called reruns.

## Documentation, planning and handoff

| Trigger | Paths / action | Disposition |
|---|---|---|
| New browser interfaces | `UNDERSTAND_PRESENTATION.md`, `FUTURE_PRESENTATION.md`, presentation/liquidity contracts | Updated to actual scope and lifecycle. |
| Compatible evidence transport | Analytics API/period contract, actual OpenAPI and generated TypeScript | Same-source replay and pinned previous query documented; no new grant or formula. |
| Verified step closure | Reports, manifest, README, ROADMAP, public progress metadata | Synchronized; separate Linux catalogue validation follows. |
| Authorization/privacy/retention | Existing ADR-021/022/023/024/027 and security boundaries assessed | No new role, source right, retention, external processing or provider activation. |
| Downstream planning | Existing Phase3/Phase4 roadmap proposals | Broad Phase3 authoring and load/1M remain maintainer-deferred; no phase transition. |

Phase2 now has21 of52 listed closed steps,28pending and3partial. The numerical
mandatory denominator/progress remains unapproved/null; no50/75% mandatory
milestone is invented. Phase2 acceptance remains independent. P2-19 is the next
ordinary UI candidate and must revalidate current contracts. This bounded batch
stops here: no push, main merge, runtime rollout, hosted MODERN enablement or
new provider experiment. The live review/synthetic release is unchanged.


## Component evidence provenance for the last layout-only correction

Actual backend265, Python1615 and OIDC runs belong to `p21820-r5` at
`0ac2897001f9efd0df9ab4b17462eb2eeb11d790`. Their original receipts and logs retain that source. The final
candidate changes only `understand-dashboard.css` and the existing browser layout
assertions: API/domain/Python code, fixtures, schemas, authorization/identity
implementation and scenarios, configuration, locks and sealed migrations are
byte-identical. The final verifier checks the exact two-path diff, revalidates the
saved R5 XML/receipt against its unchanged frozen checkout and records log hashes.
Web389, browser50 (including financial tokens on one line and keyboard table
scroll), current screenshots, scanner controls and hygiene are fresh for `4f8919f5a1d1e97af3ced2f413f4fa1bd736e81b`.
These retained component results are not falsely called final-candidate reruns.


## Documentation closure verification

Documentation candidate 834d74fdafe4e7d2ad428282c8c91826bd919dce passed29 native Linux progress-snapshot
tests, actual atomic catalogue generation, repository syntax/hygiene and Gitleaks
(findings[]). Catalogue: Phase2, checkpointP2-20,21completed/28pending/3partial,
mandatory/progress null. Runtime, API/domain and all test scenario bytes match
verified source4f8919f; this final annotation changes only reports/evidence.
Native record: /srv/fincopilot/deployment-records/p21820-doc-status.json.
The final annotated catalogue receives a fresh generation/hygiene/secret check.


## Maintainer acceptance — 2026-12-11

The maintainer explicitly accepted all delivered work and requested continued
development. This records acceptance of the completed P2-20 scope carried by
913d12a, retaining the original source-bound implementation/test evidence above.
No independent Phase2 acceptance, publication, deployment or load-test result
is inferred. P2-19 is selected separately under the continuation policy.
