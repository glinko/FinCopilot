# P1-16 — Internal Financial Taxonomy

Status: in_progress. Continuation after maintainer acceptance of P1-15 at1774b74.
Base1774b74, branchcodex/p1-16-financial-taxonomy; exactly one implementation task.
No subagents, push, merge to main, Actions, deployment or provider activation.

## Audit, selection and baseline

Verified approved Phase1 execution/CR-0001 closure and accepted P1-08/09/15
interfaces. Reuse exact immutable bank facts, separate classification/allocations,
fixed Owner/tenant/consent writers, canonical identity and source-version guards,
and P1-15 immutable enrichment observations. Current runtime8e9ca1c/schema0022 is
separate from accepted P1-15 source/schema0023. All23 predecessor migrations stay
immutable; append0024 only. Existing two transfer artifacts are preserved.

Windows baseline: `.venv/Scripts/python.exe -m pytest -q
tests/backend/unit/test_enrichment.py tests/backend/unit/test_financial_domain.py`:
exit0,63 passed. Prior accepted aggregate evidence568 units/97 web/357 actual
PG-worker cases is historical, not a new run. Real SQL validation will use the
existing isolated native harnesses, unchanged600/900s budgets and resource locks.

The maintainer answered the actual P1-DEC-04 choice: «Подтверждения защищены;
конфликт решает владелец». Provider data remains a suggestion; no automatic
manual overwrite or accountant-first rule. Record ADR-020. Accountant writer/
access remains unavailable; no new role or consent purpose is authorized.

## Corrections and relative priority

Reviewed supplied PLAN-P1-HISTORY-001 at its statedb106f1b baseline and current
source. Its HIST-01–07 are proposed sections/follow-ups, not new manifest tasks,
implementation approval or dependency edges. P1-15 already retains/reuses local
immutable observations and performs no direct FinGoal submission. P1-16 consumes
those records locally without network calls. Date-filter/change completeness,
call/cost baselines and bounded sweep remain provider/sync research; no guessed
filter or cadence. HIST-03 joins P1-19/20; HIST-05/06 join P1-21/25; HIST-07 joins
P1-22. Storage/key/retention/deletion proof is higher priority before real data,
not a reason to stop this independent synthetic task. No more urgent eligible
task was found under current Sandbox-only scope. Existing security/hosted-CI
follow-ups remain visible, with no waived tests or lowered scanner thresholds.

## Implementation plan and compatibility

Versioned stable hierarchical category catalogue and exact, source/schema-scoped
mapping releases; unknown fallback with preserved raw labels/provenance. Derive
effective category from existing local observations, independently of purpose,
economic type, allocations and tax state. Late/tied/multi-source ambiguity is
explicit, not an invented precedence/confidence. Manual category-only decisions
have their own source/version CAS/history: never reconfirm other dimensions by
copying them to a new source revision. Legacy confirmed choices stay protected;
owner resolves conflicts explicitly. Preserve source corrections for re-review.

Maintain FINANCIAL_TAXONOMY, provider/storage/domain/security/lifecycle handoffs,
traceability and planning register. PLAN-02-001/03-001 remain: analytics consumes
qualified categories/currencies/coverage; category is not business purpose or tax
deductibility. Fifteen closed steps; no numerical denominator/phase acceptance.

## Validation and closure

Implementation, meaningful unit/actual PostgreSQL authorization/concurrency/
mapping-version/manual-correction tests, restore and final documentation checks
pending. No completion or new vendor verification claimed.
