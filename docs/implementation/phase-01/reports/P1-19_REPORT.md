# P1-19 — Data Quality Engine

Status: completed, maintainer_accepted at `17792b52a01ec1f5a0ec2709e95bf4f5327cd5ee`; tested source dccfa6c. Explicit assignment 2026-12-07 after maintainer acceptance
of P1-18 tipd31c8d4. Accepted code/test/history was pushed on
`codex/p1-18-domain-events` and fast-forwarded/pushed to main at
`c7b98a8ed2829d19376314608cb410c0b90dfe55`; main and origin/main agree.
Automatic push CI: https://github.com/glinko/FinCopilot/actions/runs/47910135669
(in_progress at startup; final failure recorded below). No manual workflow dispatch or
application deployment. Root checkout's unrelated design/roadmap edits preserved.

## Audit, baseline and reconciliation

Base: c7b98a8; clean integrated worktree
`C:/Users/admin/.codex/worktrees/p116-history-integration/FinCopilot`, new branch
`codex/p1-19-data-quality`. One assigned task, no agents. Read current AGENTS0.5,
execution/documentation/planning and delegated step policies, vision/roadmap,
Phase1 §§1.16/1.19/1.32, task/addendum, manifest, accepted CR-0001 closure,
P1-13/14 reports and actual canonical exclusion/balance-selection interfaces,
P1-15/16/17 enrichment/category/purpose projections and P1-18 events.

Actual Windows baseline with API/domain on PYTHONPATH:
`C:/Users/admin/FinCopilot/.venv/Scripts/python.exe -m pytest -q
tests/backend/unit/test_financial_domain.py tests/backend/unit/test_taxonomy.py
tests/backend/unit/test_attribution.py tests/backend/unit/test_domain_events.py`:
exit0,80 passed,1.57s. P1-18's613-unit/421-PG-broker native matrix is historical
dependency evidence, not a newly executed P1-19 check.

Reuse: source-owner/RLS financial reads, canonical alias exclusions, selected
balance_history, category/attribution projectors, immutable observations and
existing verified tenant transactions. Adapt: one narrow fixed source-lock
function, without direct app table UPDATE grants, plus bounded database-first
quality collection and pure versioned readiness rules. Missing trustworthy
coverage or source time remains unknown: source_readiness lacks generation-bound
coverage proof and is not evidence that a successful run covered all bank data.
Local write/retrieval times cannot stand in for source observation timestamps.

## Plan and bounded scope

1. Add additive0027 containing a source-Owner/financial_data authorization lock
   for bounded, explicitly selected accounts. Preserve all26 accepted migrations;
   no financial rewrite, new role, network call or persistent quality cache.
2. Read only authorized canonical accounts/current transactions and selected
   balances from PostgreSQL, with strict account/record/period bounds. Carry
   truncation and distinguish source/ingestion/last-transaction timestamps.
3. Evaluate independent freshness, coverage, consistency/uniqueness,
   categorization/enrichment/attribution and authorization dimensions. Ratios have
   explicit eligible-record denominators/currency/period; zero is not100%.
4. Return capability/scope/financial_data-purpose readiness; missing future
   obligations/methodology/tax evidence stay unknown. No advanced analytics,
   deductible conclusions, new HTTP/UI, provider refresh or paid enrichment.
5. Unit boundary matrix and actual restricted PostgreSQL integration negatives:
   missing/stale/future timestamps, grouped currencies, empty/truncated samples,
   revoke/delete/cross-tenant/admin/Accountant restrictions, in-flight source
   authorization and no-write/no-network behavior. Native existing harnesses,
   unchanged SQL/600s/900s limits, clean/upgrade/protected restore as applicable.

## Documentation and rolling-wave assessment

Create DATA_QUALITY/readiness contract and Phase2 handoff; update relevant
balance/provider/future-consumer documentation and task/report/manifest/roadmap.
No OpenAPI/client/env change planned. Independent P1-26 gate remains.
18 closed steps/26 visible; approved mandatory denominator/percentage unknown.
PLAN-P1-HISTORY-001/HIST-03/04 inform this database-first, no-extra-call work;
HIST-01/02 acquisition rights/range, P1-21 retention/storage/export/erase and
P1-22 usage/cost remain separate proposals/owners. PLAN-02/03 are proposals,
not next-phase implementation approval. No new provider capability/cadence
or production-readiness claim.

## Validation, acceptance and handoff

Actual task-focused evidence and full-suite failures are recorded below. No completion or acceptance claimed.

Implementation checkpoint: explicit-policy pure evaluator, bounded source-RLS
collector and additive0027 fixed authorization lock. No source-time/completeness
proof is fabricated. Accepted provider enrichment access is not weakened: a
denied category observation becomes unknown through a read savepoint while
authorized stored bank/purpose facts remain available. No cache or provider call.

Windows new-domain checks: `python -m pytest -q tests/backend/unit/test_data_quality.py`,
exit0,24 passes,0.22s; full configured mypy `--platform linux`, exit0,120 modules.
Compact initial code needed formatting before Ruff; no rule or baseline weakened.
Native integration/restore remains pending; no pass inferred from unit checks.

Main handoff CI47910135669 completed failure: quality and PostgreSQL/worker jobs
success; security/dependency/image scan and hosted identity/browser jobs failure,
aggregate gate failure. No new workflow dispatch/retry or unrelated repair. This
is not an all-green-main claim. Scope remains the assigned P1-19; source/runtime
and existing P0-14/security/hosted follow-ups stay explicit.

Failed candidatec1964e5: native python1 exit0/637 units,120 typed modules;
backend1 exit1/120 passes at the102-header sample scenario (QueryCanceled57014).
The combined current-version/enrichment query incurred excessive RLS planning/
execution before LIMIT. Reused the accepted finance-page pattern: materialized
bounded canonical headers, indexed lateral current versions with OFFSET0, then
posted/period filtering and separately bounded enrichment lookup. Header overflow
is explicit even for sparse/empty period samples. No timeout, assertion, sample
fixture or authorization is relaxed. Explicit available-cash versus current/debt
presence is also required for F1-027; unknown availability is never zero/cash.

Candidate118cf97f4398289535d26d1118630de8f379f1ed: native python2 exit0,
639 units/17.57s,120 typed modules,119 formatted files and108 unchanged debt files.
Backend2 exit1:215 pass/44 broker skips before fail-fast,206.98s. All new
non-broker quality tests passed, including the102-header bound and outage cases.
The later existing maximum24-month demo pagination test failed during reset with
SQL57014; accepted reset/event writer migrations are unchanged. This is not a
passing integration profile. A bounded fresh isolated backend3/worker3 repeat
uses the exact same source/fixtures/timeouts; evidence is recorded separately.

Backend3 also exited1 on the unchanged118cf97 source:306 pass/65 exact broker
skips before fail-fast,415.82s. The earlier pagination/reset case passed this
time; `test_maximum_24_month_demo_imports_and_resets_for_each_persona[multiple_businesses]`
then timed out57014 during reset. No quality case failed. Stopped repeating the
full current run and compared the full accepted-main c7b98a8 baseline
under the same harness, collect sanitized SQL function context on failure, then
run the full current-source worker profile independently. Status remains
in_progress; the unexecuted closure plan is not completion or test evidence.

Final source inspection found that status/timestamp lookup preceded the accepted
enrichment-history authority check. Moved that lookup after successful category
snapshot/source-route locking; denial now makes the observation metric and both
timestamps unknown too. Strengthened the outage negative accordingly; no accepted
history/RLS function or grant changed. Windows Ruff check/format and full mypy
pass/120 modules. This refinement needs fresh native source-bound evidence;
118cf97 quality/PG results are not silently attributed to the newer code.


## Final source, actual focused validation and review

Source dccfa6c5077028a2719ff721847cd89a685efa24; branch codex/p1-19-data-quality. The implementation is ready for
the concrete regression decision below; no source closure or new migration pin
is claimed. Native CPython3.12/PostgreSQL/Redis/RabbitMQ, existing isolated tmpfs
harnesses, actual restricted app/worker roles, synthetic-only fixtures and common
resource lock. No statement/600s/900s deadline, fixture, assertion or full CI
validator was weakened. The final driver explicitly selects task cases; it is
not a full-suite success and is not substituted for the failed full profiles.

Final protected driver/log:
`/srv/fincopilot/deployment-records/p119-focused.py` / `p119-focused.log`.
The driver delegates original resource creation/ownership/cleanup and clean/
recovery/restore/database-loss checks to the existing harnesses. Only its declared
current/worker test selection and its separate17-case identity validator differ;
original committed full-profile collection validators remain unchanged.

| Command / check | Actual result |
|---|---|
| `.venv/bin/python scripts/ci-check.py python` at final source | Exit0;639 units,120 typed modules, lint/format/repository guards;108 old debt files unchanged |
| Task-only current PostgreSQL `tests/backend/integration/test_data_quality.py` | Exit0;16 pass/one exact broker-only omission;17 unique identities verified, no unexpected failure/skip |
| Original clean/recovery/pg_dump/restore/database-loss stages in the task-focused backend driver | Exit0; clean migration/idempotence, protected0006→0027 upgrade/restore/owner/ACL/stable IDs/history/nulls/exact currency totals/runtime RLS; isolated readiness503/liveness200 |
| Task-only real worker/broker profile, same test module | Exit0;17 pass/zero skips, all unique identities verified; installed worker/API/domain source hashes match |
| Full backend2/backend3 at118cf97 | FAIL, preserved above; new quality cases pass, existing maximum-demo reset times out57014 |
| Full accepted-main c7b98a8 baseline | FAIL;290 pass/64 broker skips,398.98s, same multiple_businesses24-month reset test/57014; no P1-19 source present |
| Full actual worker profile at118cf97 | FAIL;371 pass/zero skips before fail-fast,562.48s, same maximum24-month reset/57014; protected log p119-workers4-0.log |

Final focused durations: current16/one exact omission26.65s; clean2.86s;
recovery1.31s; real broker/worker17 cases27.61s. Native units639/17.57s.
The whole explicit focused driver exited0 and cleaned its own resources.

Accepted-main comparison used the original full harness with read-only sanitized
SQL-context collection only: `p119-diagnose.py` / `p119-baseline-main.log`.
The failure reproduces without0027/new quality modules/tests, proving it is an
existing baseline issue. It does not establish the precise slow statement or a
fix; no repeat success, source acceptance or full-suite pass is fabricated.

## Acceptance mapping and security/financial review

| Requirement | Actual evidence / outstanding item |
|---|---|
| P1-19-TEST-001/F1-040 | Source clocks versus local writes; missing/stale/future timestamps; unknown history completeness; explicit age policy and per-capability status |
| P1-19-TEST-002/F1-028/F1-032 | Separate currencies, Decimal ratios, zero/unknown denominator, canonical header/account limits, pending/removed exclusion, hidden scope filtered before counts and provider-outage stored-fact availability |
| F1-027 | Current presence separate from known available cash, real available zero versus NULL and credit/debt capacity |
| P1-19-TEST-003 | Actual tenant/Owner/consent/source checks, foreign/Accountant/direct-worker denial; in-flight consent serialization, expired context, changed revision conflict and no hidden references/counts |
| Provider authority | Enrichment status/timestamps queried only after accepted history source/route locks; denied category/observation evidence unknown, no bypass |
| Financial facts | Existing taxonomy/attribution projectors preserve confirmations; exact before/after source/history/classification/outbox unchanged; no financial amounts/sums/FX or analytics calculation returned |
| Migration/rollback |0027 adds one fixed bounded app EXECUTE function only; no table UPDATE or worker grant,26 accepted migrations unchanged. Downgrade drops only its function without CASCADE/data loss; no deployment performed |
| Full regression | Still red on an existing main reset timeout. This criterion and final closure remain unchecked; no auto-acceptance or P1-18 reopening |

## Documentation impact and planning handoff

Created architecture/DATA_QUALITY.md; updated BALANCE_SYNCHRONIZATION.md,
FUTURE_FINANCIAL_CONTRACTS.md and security/ACCESS_CONTROL.md for clocks, cash,
explicit source/route locks, unknown metadata and qualified future consumers.
Maintained task/report/manifest, README/ROADMAP and curated public metadata.
No HTTP/OpenAPI/client/env/dependency/role/retained quality record change; no ADR
or retention-duration decision needed for this compatible internal contract.

Implementation files: domain `quality.py`, API `data_quality.py`, additive
`p119_0027_quality.py`, unit/integration `test_data_quality.py`. Existing
`scripts/ci-pytest-evidence.py` now requires three core quality identities and
enumerates exactly one new broker-only case; its repository fixture changes
78→79 permitted broker identities without reducing collection minimums.
`scripts/verify-workers.py` audits installed API/domain quality module hashes.

18 steps remain closed,26 visible; P1-19 review, no denominator/percentage or
phase acceptance. All proposed HIST-01–07 and PLAN-02/03 remain intact. HIST-03/04
are addressed only at the qualified local-read boundary; HIST-01/02 own trustworthy
acquisition/coverage proof. P1-20 owns transport/UI and local-history zero-call
reads, P1-21 privacy/export/erase/restore, P1-22 measured paid usage. No future
obligations, recurrence, tax/health, Safe-to-Spend/forecast algorithm or complete
bank uniqueness/reconciliation is inferred. No new phase implementation authority.

The higher-priority follow-up before a future0026+ rollout is bounded profiling
and repair of the existing maximum-demo reset within unchanged SQL limits. Owner:
maintainer/assigned repair; revisit before rollout and P1-25/P1-26 integration.
Accepted P1-18 remains completed with attention needed; no manifest dependency
block is introduced. P1-19 is review because of this actual failed regression,
not blanket criticality or independent acceptance of every normal step.

P1-18 acceptance/history was pushed and main fast-forwarded to c7b98a8. Automatic
main CI47910135669 failed security/hosted jobs, quality/PostgreSQL/worker passed;
no threshold change, unrelated repair or retry. P1-19 is local source only.
Financial app remains8e9ca1c/schema p114_0022 review/synthetic;0027 is not deployed.
Standing progress-only refresh, if performed, is recorded separately. No new
infrastructure, provider/paid/network call, worker/subscription activation,
application deployment or next task. Independent P1-26 phase gate remains.

## Final metadata checks and actual progress publication

Committed review metadata85455ba67ae02683ed24883f48fa8b13080c28b2 is executable/
migration/test-equivalent to tested dccfa6c (exact git diff over apps/packages/
scripts/tests/infrastructure/locks is empty). Native final checker exited0:
39 progress/publisher tests plus12 subtests/6.96s, schema1/unique IDs/paths/acyclic
manifests,18 closed/P1-19 review/P1-20 pending and independent P1-26 gate verified.
All26 accepted migration hashes and108 debt entries unchanged;0027 remains
unpinned pending review. HIST plan/proposals preserved. Unchanged pinned scanner
and adjacent-key/canary controls pass; Gitleaks eef4c36..85455ba finds zero new
secrets. This is task-delta evidence, not an all-history/security CI pass.
Windows repository hygiene exit0,663 text files, no link/syntax/heuristic findings.

Standing progress-only refresh completed2026-12-07T21:46:23.856095Z from85455ba,
previous4dac044c. Actual deployed API parses the snapshot and reports Phase1,
checkpointP1-18,18 closed/26 visible, P1-19 review, mandatory/progress null and
stale=false. Canonical HTTPS roadmap200. All six service IDs/images/start times
and release/deployment markers are exactly unchanged. Protected prior snapshot/
state and publication receipt:
`/srv/fincopilot/deployment-records/p119-85455ba6-publication/`.
Only progress metadata changed; no application/schema/provider activation.
The local review branch remains unpushed; origin/main stays accepted c7b98a8.


## Maintainer acceptance and separate repair assignment

2026-12-07: maintainer explicitly accepts 17792b52a01ec1f5a0ec2709e95bf4f5327cd5ee and assigns repair of the
large-demo reset timeout plus full regression without increasing SQL deadlines.
Original failed profiles and focused successful evidence remain unchanged.
0027 is pinned after this actual acceptance;19 closed/26 visible, no denominator,
phase acceptance or application rollout. The review exception is resolved by the
maintainer. Current repair evidence is in [P1-18_DEMO_RESET_REPAIR.md](P1-18_DEMO_RESET_REPAIR.md).
No P1-20 implementation is started. No new full-profile pass is inferred here.

Subsequent assigned reset repair now has combined source-bound full regression:
core52fb932 current361/79 broker omissions and test2d24079 full worker440/zero
skips pass, including all P1-19 cases. This is new integrated-source evidence,
not a rewrite of the historical main/reset failures. Separate hosted OIDC E2E
still fails at enrollment/A/B selection; see the reset repair report. P1-19's
maintainer acceptance is retained; phase acceptance/deployment remain separate.
