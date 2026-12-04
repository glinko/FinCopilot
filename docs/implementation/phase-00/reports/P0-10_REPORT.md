# P0-10 — Synthetic Data Engine

## Status and review

Status: `completed`. Independent maintainer acceptance recorded below.
Implementation/test revision:53932d7cf695d4067e737233cd5862d19a1dd516.
Final report/coordination metadata follows that source pin; this report does not
invent a self-referential final commit hash.

## Git and environment

Base:db0f89c (roadmap/FinGoal configuration checkpoint separately recorded).
Branch:codex/p0-10-synthetic, existing checkout. Archive metadata preserved.
Windows/Python3.12.13 local; real PostgreSQL tests use isolated owned resources
on the authorized dev VM, not shared review/dev data. No deployment authorized.
Linux verification uses the frozen Python lock and disposable PostgreSQL/Redis;
web was rechecked with pinned Node24.22.3 and pnpm10.34.9. Earlier Windows
Node22.22.2/pnpm11.25.0 results are supplemental, not pinned-toolchain evidence.

## Pre-implementation audit / dependencies

P0-07 accepted canonical domain/current tenant writers present. P0-08 accepted
at da9e59ca7e4dcf8d6b78f15f0d9709373e1941e4, reconfirmed by maintainer. Its
runtime was absent in this checkout. Reused its exact4 provider modules, provider
contract/gateway tests, ADR-006 and ADAPTER_GUIDE (8 files), without a Git merge
or overwriting the current verification harness. Required finance namespace
interfaces are present. Baseline targeted domain/tenant/API/namespace tests80
passed; after provider reuse100 passed (exit0). No third-party/live data used.

Existing seed/reset Make targets deliberately unavailable. Existing administrator
review seed is not a safe P0-10 workflow. Current app financial access is SELECT
plus fixed writers; namespace creation and owned dataset deletion need narrow
new writers. Existing BFF tenant/generation/CSRF and environment guard are reused.
No new auth model, tenant enrollment or administrator bypass.

## Coordinated plan and ownership

- Contract-analysis agent: read-only dependency/schema/security reconciliation,
  delivered concrete constraints; no source edits.
- Generator agent: synthetic/{contracts,personas,generator,provider,__init__}.py
  and offline tests/evaluation/synthetic_truth.py only.
- Test agent: synthetic generator/claim unit tests, PostgreSQL demo integration,
  CLI repository tests and coordinated golden fingerprints; no shared fixtures
  or harness edits. Generator files remained separately owned and frozen.
- Main agent: source integration, service/routes, p010_0010 migration, CLI/Make,
  shared harness inclusion, typed client, docs/report/manifest/roadmap.
- Final-review agent: read-only review of pinned final source and actual evidence;
  implementing lanes must resolve findings before review submission.

Config: persona/months1–24/seed/explicit reference date/fixed generator version,
bounded income/expense minor units. Pure deterministic generator, no clock or
random UUID input. Six personas, exact posted-ledger balances, source facts vs
economic purpose, separate offline truth. Mock uses accepted provider protocols
and bounded snapshot import (<=1000 transactions/Connection), not a new adapter
abstraction or real provider simulation guarantee.

Activation/reset: authenticated verified tenant/Owner, exact synthetic instance,
one active owned dataset/config, atomic registry+namespace+financial import;
repeated activation returns same receipt without overwriting user edits. Reset
deletes only registered demo Connection descendants and namespace/registry;
exact registered empty workspace shells are removed; referenced shells remain,
preserving unrelated workspace data/allocations. No
tenant-wide/user-wide destructive reset or privileged runtime credentials.
CLI uses protected current BFF session inputs; a UUID is not authentication.

## Contracts, migration and rollback plan

New additive p010_0010 after p012_0009: RLS-protected owned demo registry/resources
and fixed SECURITY DEFINER writers with hardened paths, provenance/environment/
membership/Owner gates, row locks and bounded inputs. Existing financial writers
remain authoritative. Clean install, upgrade and protected restore validation
required. No shared migration/deploy; forward-fix/protected restore for rollback.

## Documentation impact and planning

Required updates: SYNTHETIC_DATA guide, README seed/reset instructions, scripts
index, generated API client, namespace/provider adapter guide where relevant,
task report/manifest and ROADMAP. Do not expose evaluation truth to API/frontend,
source categories or enrichment. Existing security/financial invariants apply.

Phase0 accepted10/16 (62.5%); P0-10 independent acceptance would project11/16
(68.75%), below75%. PLAN-01-001/PLAN-02-001 retain Phase1 baseline/pack and Phase2
coverage/currency/freshness reconciliation. Synthetic fixtures add evidence, not
future-phase functionality or approval. FinGoal Sandbox configured separately;
actual enrich/commercial and remaining P0-09 gaps remain; generator is offline.

## Validation and handoff

### Independent pre-submission findings and verification recovery

Source snapshot7c7e66b was sealed for first isolated PG verification. Migration
failed before tests: demo namespace FK used a pair, while accepted parent key is
tenant/id/provider. Corrected only the new migration to its existing triple with
fixed mock provider; no predecessor DDL rewritten. The harness now retains the
first exception/last summary within its existing sanitized diagnostic budget.
Extended bounded pytest profile budget600s to cover all six24-month imports;
runtime SQL/request limits and assertions are unchanged.

Independent review identified large savings reserves in the financial-stress
persona and empty-workspace accumulation across reset/reseed. Stress openings/
flow now preserve low reserve across the full horizon with independent currency
checks; only that version's unaccepted golden changed. Reset now deletes only
exact registered empty shells; retains manual sources, incoming allocations,
other members and subsystem-referenced shells. Metadata/member cleanup rolls
back together on a blocking FK. New regressions cover cycles and retention.
Family now has exactly two external household salaries, matched transfers to
private sources, private spending and an explicit vehicle expense. Its unaccepted
versioned golden fingerprint was updated together with independent assertions.

The CLI now validates the exact allowlisted session/target again at the request
boundary; offline export uses exclusive creation, preventing overwrite races.
Windows ACL protection of supplied session files remains an explicit operator
prerequisite; POSIX privacy/symlink/size/shape checks are enforced. Test lane
added guarded CLI negatives and a deterministic output-race sentinel case.

Initial full Windows backend run:255 passed,1 skipped,3 failed. Two failures are
existing POSIX-only fcntl/O_NOFOLLOW limitations; the other was the route inventory
not yet including the two new endpoints and is corrected without relaxing the
exact inventory assertion. Linux-platform mypy passed66 source files. Actual
Actual Linux unit and PG current/clean/upgrade/restore results are recorded in
the final successful receipts below.

Further recovery evidence:5e58722 reached60 passed/2 skipped, then demo reset
failed; new-migration local array names were disambiguated from whole-row
relations.94e0144 then reached the concurrent-activation scenario and failed:
waiting on the claim exceeded the existing short lock policy. The claim now
uses try-lock plus at most50 pre-write-only savepoint attempts with0.2s backoff.
This is an attempt/backoff bound, not a hard10s operation deadline. Imports,
provider calls and completed activations are never retried by this wrapper;
unrelated DB errors propagate. Eight dedicated claim tests cover these limits.

2c7264c reached69 passed/2 skipped, including reset/claim/retention scenarios,
then its new maximum-history projection assertion failed with SQLAlchemy
OperationalError (e3q8). The trimmed original trace did not retain the underlying
PostgreSQL state; a statement-timeout cause is not established by that receipt.
The test used an unbounded three-RLS-table join.1da46fd uses account-scoped
100-row keyset pages, complete ID/fact comparison and bounded balance reads;
no assertions, RLS, statement/lock limits or application behavior were weakened.
Safe closed exception-class/SQLSTATE diagnostics were added for future failures.
All failed attempts were nonce-owned, cleaned up and never reported as passing.

1da46fd repeated69 passed/2 skipped, then the bounded projection join emitted
the newly retained SQLSTATE57014 (query cancellation). The remaining plausible
mechanism is expanded RLS/join work; no query plan was captured, so that is not
a proven planner root cause.53932d7 separates bounded transaction headers from
exact requested current versions, with both normal RLS policies still applied.
It additionally exercises the actual application transaction list first for
every24-month persona, so a test-only read change cannot hide an API list failure.
Final run at53932d7 passed both ordinary application pagination and every exact
persisted projection. This establishes the tested API path at the six supported
maximum fixtures; it does not establish a general query-planner root cause or
unbounded production-scale performance. No finance runtime query/RLS/limit was
changed to make the oracle pass.

### Actual commands and results

Commands below ran from the checkout root; Windows uses the existing local venv.
Application/runtime, unit and frontend sources are identical from2c7264c through
53932d7; later source commits modify only the integration oracle and test harness.
Linux commands run only from `/srv/fincopilot/p010-verification`, a detached
Git-bundle snapshot; no live source/env/database is loaded. Owned harness logs
are under `/srv/fincopilot/deployment-records/`, outside published artifacts.

| Check | Exact command / receipt | Exit / actual result |
|---|---|---|
| Full Linux unit regressions | `.venv/bin/python -m pytest -q tests/backend/unit` at2c7264c; `p010-linux-unit.log` |0;271 passed |
| New generator/claim tests | `.venv/Scripts/python.exe -m pytest -q tests/backend/unit/test_synthetic_claim.py tests/backend/unit/test_synthetic_data.py` |0;43 passed; independently repeated by reviewer |
| Python lint | `.venv/Scripts/python.exe -m ruff check apps/api/src packages/financial-domain/src tests/backend scripts/seed-demo.py` |0; passed |
| Strict source typing | `.venv/Scripts/python.exe -m mypy --platform linux --no-incremental` |0;66 source files |
| Repository/client CLI tests | `.venv/Scripts/python.exe -m unittest discover -s tests/repository -q` |0;51 tests run,1 pre-existing skip; includes14 CLI cases |
| Actual OpenAPI consistency | `.venv/Scripts/python.exe scripts/export-openapi.py --check` |0; matches actual backend schema |
| Frozen pinned web install | `pnpm install --frozen-lockfile --ignore-scripts` |0; isolated clone, lock unchanged |
| API generated client | `pnpm --filter @fincopilot/api-client run check:generated`; `pnpm --filter @fincopilot/api-client run typecheck` |0 each |
| Web typing and regressions | `pnpm --filter @fincopilot/web run typecheck`; `pnpm --filter @fincopilot/web run test` |0 each;66 tests/9 files passed |
| Web lint | `pnpm --filter @fincopilot/web run lint`; `p010-pinned-web-lint.log` |0; no errors,1 pre-existing unused-variable warning in review-profile.mjs |
| Pinned production web build | `NEXT_TELEMETRY_DISABLED=1 NODE_OPTIONS=--max-old-space-size=768 pnpm --filter @fincopilot/web run build`; `p010-pinned-web-build.log` |0; compiled/typechecked,17 static pages |
| Hygiene and syntax | `.venv/Scripts/python.exe scripts/check_repository.py --syntax` |0;400 text files, no findings before final metadata |
| Current/clean/protected restore/database loss | `sudo -n python3 scripts/verify-backend.py --isolated-only` at53932d7; `p010-backend-final5.log` |0; current95 passed/15 skipped (116.45s), clean1 passed, recovery1 passed; restore/upgrade and database-loss scripts passed |

Default Windows mypy reports13 existing POSIX-platform source errors; the explicit
Linux platform check and actual Linux unit run are recorded rather than changing
those source contracts or pretending Windows provides POSIX behavior.

The15 current-profile skips are13 dedicated worker cases plus2 worker-observability
cases, all requiring the existing `verify-workers.py` broker/worker environment.
They are not successful worker checks and none of the16 P0-10 integration cases
was skipped. This task does not change worker execution/transport; no new worker
certification is claimed. All six24-month demos imported real multi-page source
data, exercised ordinary application pagination, compared complete persisted
source/current facts and balances per currency, then reset to their baseline.

Recovery used only this nonce-owned tmpfs database: protected pg_dump/restore at
0006, restored upgrade/idempotence to p010_0010, Owner/ACL fidelity, stable IDs,
history/nulls/exact USD/EUR values and runtime RLS passed; original source DB
unchanged. Stopping only test PostgreSQL produced sanitized readiness503 while
liveness stayed200. Harness confirmed owned container/network cleanup. Existing
review deployment, backup/scan schedules, source and financial data were untouched.

## Implemented components and modified files

- `apps/api/src/fincopilot_api/synthetic/`: typed deterministic config, six
  personas, pure generator, accepted MockProvider specialization and atomic
  activation/reset service. `synthetic_routes.py` and app registration add only
  authenticated POST activate/reset endpoints.
- `apps/api/src/fincopilot_api/migrations/versions/p010_0010_demo.py`: additive demo
  registry/resources, RLS and narrow hardened fixed writers. Existing financial
  canonical IDs, facts, writers and namespace contract are reused.
- `scripts/seed-demo.py`, `Makefile`: offline exclusive export and authenticated
  seed/reset client. No privileged DB seeding and no external provider calls.
- `tests/evaluation/`: offline truth and versioned fingerprints; backend unit,
  integration and repository tests supply independent assertions. Test image
  includes evaluation files only in its test stage; runtime never imports them.
- OpenAPI/schema and generated TypeScript client include the actual new routes.
  Existing exact route inventory is extended, not relaxed. Verification harness
  audits test/evaluation hashes and keeps bounded sanitized failure context.

## Security, privacy and financial integrity review

Only fictional source facts; no provider/customer data, financial AI, bank keys,
money movement, enrollment or tenant membership changes. Tenant/source/Owner and
active membership checks remain server-side; reset also verifies synthetic mode,
project, exact instance, registered namespace and Connection provenance. General
runtime INSERT/DELETE grants are not expanded. Savepoints preserve prior valid
state on validation failure; exact source membership/ownership is rechecked even
for cached activation. A foreign or revoked tenant/member fails closed.

Balances reconcile by account and currency using integer minor units. Unknown
balance observations stay null; debt is signed, credit availability stays separate.
Pending/removed sources do not affect posted closing balances. Source facts never
receive expected purpose/tax labels. Mixed-purchase evaluation splits reconcile
exactly but are not installed as user-confirmed allocations/classifications.
Public/API fixtures do not expose truth or pretend future algorithms exist.

## Acceptance evidence

| Criterion / test | Evidence | State |
|---|---|---|
| Six coherent personas | independent stress/family semantics, six1/24-month histories and all six maximum PG imports | verified |
| Reproducibility / TEST-001,002 | canonical bytes, fixed-version golden, leap/boundary/reference-date cases | passed |
| Financial conservation / TEST-003,004 | per-account/currency ledger, exact split truth, source/purpose separation and complete persisted PG projection | passed |
| Mock delivery | exact accepted provider context/page contract, delay/error negatives | passed |
| Repeat/reset isolation / TEST-005,006 | actual tenant/Owner/concurrency/membership/instance/registered-source/cycle/retention cases | passed |
| Truth isolation / TEST-007 | runtime import/package checks, route inventory and actual HTTP negatives | passed |
| Report/docs/migration | guide, commands, API schema, current report; clean/upgrade/restore checks | ready for independent review |
| Independent acceptance | read-only subagent review is pre-submission feedback; maintainer acceptance required | pending |

## Known limitations and handoff

Final source projection is imported once; separate pending→posted/correction/
removal/retry deliveries are fixtures, not a claim of replayed ingestion history.
Namespace fixtures represent first-party/independent tenants, multi-membership
and coincident IDs without automatically enrolling users or granting access.
P0-15 receives the authenticated workflow; Phases1–5 receive offline truth for
later algorithms. No forecasting, deductibility or provider coverage is claimed.

Windows session-file ACL protection is an operator prerequisite. The Windows
POSIX-only regression failures are not waived: real Linux unit checks substitute
the required platform evidence. Worker integration tests require their separate
existing harness; P0-10 does not change worker logic/transport or deploy it.
FinGoal actual enrichment/insights and broader P0-09 comparison/rights remain
unverified separately; Sandbox enablement is configuration, not task acceptance.

## Documentation lifecycle assessment

| Trigger | Documents | Action / owner |
|---|---|---|
| New dataset/version/ledger/truth contract | `docs/development/SYNTHETIC_DATA.md` | created; P0-10 review |
| Authenticated CLI and seed/reset behavior | `README.md`, `scripts/README.md`, `Makefile` | updated; operator follows protected-session guide |
| New provider specialization and routes | `docs/providers/ADAPTER_GUIDE.md`, OpenAPI/client | cross-reference guide / generated from actual API |
| Task coordination/evidence | this report, Phase0 README/manifest, ROADMAP | factual state; no independent acceptance inferred |
| Tenant/financial/security accepted ADRs | ADR-007/014 and existing financial/source contracts | reused; no semantic relaxation or supersession |
| Future planning triggers | existing PLAN-01-001 / PLAN-02-001 | retained; separate planning approval remains required |

No new architecture ADR is needed for this compatible specialization of accepted
provider/financial contracts. No speculative implementation pack is created.
Migration application, acceptance, deployment and next-phase execution remain
separate gates. Final handoff stops on review with maintainer decision pending.

## Independent pre-submission review outcome

Read-only review agent `/root/p010_review` reviewed source53932d7 and the five
final metadata files, independently ran43 synthetic and14 CLI cases, and read
the pinned remote PostgreSQL/restore and Linux unit receipts. No unresolved P1/P2
findings remained. Stress/family semantics and workspace accumulation findings
were resolved before submission. This feedback establishes readiness for
maintainer review; it is not independent maintainer acceptance, deployment
authorization or permission to execute another task. No push/merge/deployment.

## Maintainer acceptance — 2026-12-04

The maintainer explicitly stated: «P0-10 принимаю. Зафиксируй приёмку.
Запушь на github, слей ветки в main». This accepts the submitted handoff
835894f (implementation/test source53932d7cf695d4067e737233cd5862d19a1dd516),
including its disclosed test results and limitations. Manifest review→completed
records this human decision, not implementing-agent self-acceptance. Accepted
Phase0 progress becomes11/16 (68.75%);75% and phase closure are not reached.
Push/merge is separately authorized by the same instruction; deployment is not.
The original review-stage evidence above remains historical and is preserved.
