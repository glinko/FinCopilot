# P1-19 — Data Quality Engine

Status: in_progress. Explicit assignment 2026-12-07 after maintainer acceptance
of P1-18 tipd31c8d4. Accepted code/test/history was pushed on
`codex/p1-18-domain-events` and fast-forwarded/pushed to main at
`c7b98a8ed2829d19376314608cb410c0b90dfe55`; main and origin/main agree.
Automatic push CI: https://github.com/glinko/FinCopilot/actions/runs/47910135669
(in_progress at startup; no success inferred). No manual workflow dispatch or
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

Pending implementation and required actual P1-19 evidence. No closure claimed.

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
then timed out57014 during reset. No quality case failed. No further blind retry
is authorized by this evidence: compare the full accepted-main c7b98a8 baseline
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
