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

| Supplied correction | Current assessment and handoff |
|---|---|
| HIST-01 provider date/range/change contract | Proposed provider-owner research; verify pagination, changed/removed semantics and rights before optimizing requests |
| HIST-02 bounded changed-range sync | Proposed after HIST-01 evidence; retain reconciliation fallback, never infer deletion from an incomplete snapshot or invent a cadence |
| HIST-03 database-first history/freshness | P1-19/20 handoff; categories already use local stored observations, no network on read |
| HIST-04 reuse paid enrichment | P1-15/19/22 handoff; reading existing selected fields differs from new direct paid submission; P1-16 adds none |
| HIST-05 storage/TLS/keys/restore | P1-21/25 documentary/readiness priority before real data; no new infrastructure authority |
| HIST-06 retention/export/erasure/restore suppression | P1-21 priority before real data; category derivatives explicitly included, no premature deletion promise |
| HIST-07 call/budget/cost baseline | Proposed provider/P1-22 research before expanded usage; no paid experiment or new timer authorized |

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

Financial implementationfdb814b adds a pure39-code catalogue/projection, internal
taxonomy service and additivep116_0024. Four private forced-RLS tables retain exact
mapping releases and category-only decisions. Fixed functions use Owner/tenant/
consent/source checks and CAS/idempotency. Reconciliation preserves manual category
decisions on would-be shadows. No HTTP/OpenAPI/UI/worker/acquisition surface changes.

Native Python quality at6b9236b: `scripts/ci-check.py python`, exit0,585 unit cases,
zero omissions; format107 checked/108 unchanged debt, mypy and repository/infra
checks pass. Windows selected taxonomy/evidence regressions:27 tests plus12
subtests, exit0. Repository syntax/hygiene:641 text files, exit0/no findings;
this is hygiene, not a security certification.

First native backend candidatefdb814b failed during migration compilation:
PL/pgSQL's IF/CASE parsing required parentheses around the schema CASE expression.
Fixed in6b9236bb5921a27f3767e7a806d810a82f3b29f3 without changing checks or scope.
A local commit initially lacked identity and therefore did not advance the bundle;
the second dispatch ran the same oldfdb814b and failed identically. This duplicate
is not a new-source check. The corrected dispatch explicitly verified6b9236b;
actual PostgreSQL, clean/recovery and full broker checks remain pending.

Candidate6b9236b then compiled SQL but correctly failed PostgreSQL DDL ordering:
seed insertion queued deferred self-FK events, so later ALTER TABLE RLS was denied
as ObjectInUse. Fix8fb771d seeds after security DDL; constraints/RLS stay intact.
The failure is retained, not counted as a passing integration result. Corrected
native quality/backend/workers dispatch is bound to8fb771d.

At8fb771d the repeated native quality exits0 again:585 units/zero omissions and
the unchanged lint/type/repository/format gates. Windows
`scripts/export-openapi.py --check` exits0; actual public schema is unchanged.
`git diff1774b74` confirms existing finance/app/client, lockfile and runtime base
image paths are unchanged. Final PG/worker and committed progress checks remain
pending; the implemented precedence decision is already supplied by the maintainer.

Documentation created: FINANCIAL_TAXONOMY and accepted ADR-020. Updated domain,
provider storage/FinGoal handoff, access/classification/consent/retention/threat,
phase precedence amendment/reconciliation and traceability. ROADMAP registers
PLAN-P1-HISTORY-001 with owner/revisit conditions; supplied proposed plan and two
unrelated transfer artifacts remain unmodified/untracked. No plan section becomes
a new task, hard dependency or numerical denominator. No completion or new vendor
verification claimed while required native checks are pending.

## Corrected native checkpoint —8fb771d

`python3 scripts/verify-backend.py --isolated-only` current profile:303 passed,
70 exactly enumerated broker omissions,375.93s; evidence validator verifies373
collected cases. All15 new taxonomy cases pass against restricted PostgreSQL,
including actual concurrent Owner CAS/replay, wrong Owner/tenant/revoked consent,
direct table denial, exact mapping revisions/retraction, late observations,
101 newer pending observations, manual conflict/Owner correction, source re-review
and scoped synthetic reset. Clean profile:1 pass,1.90s,zero omissions. Recovery,
protected restore and the full373-case broker run remain pending; no task closure.

Backend harness subsequently exits0: recovery1/zero omissions,1.19s; protected
pg_dump/restore at0006 upgrades/idempotently reachesp116_0024 with owner/ACL,
stable IDs/history/nulls/exact currency totals and runtime RLS intact. Owned
database-loss probe returns sanitized readiness503/liveness200. Its nonce-owned
resources were removed; live application services untouched. Full broker profile
is now running at the same8fb771d; no source checkout/change between stages.
