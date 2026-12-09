# P2-09/P2-10 — Authorized parallel execution

Status: in_progress. The maintainer accepted P2-08 and explicitly requested
parallel P2-09/P2-10 if technically compatible. Both depend on accepted current
P2-05/06/07/08/13 interfaces, not on each other. This authorizes only this bounded
pair; ordinary verified step closure follows STEP_ACCEPTANCE_POLICY. No phase
acceptance, push/main merge, Actions, application rollout or load testing.

Base: a108500711f529af8a604d43b23f01939bd4371d. Root checkout:
C:/Users/admin/.codex/worktrees/p20910-integration/FinCopilot,
branch codex/p2-09-10-trends-recurrence, clean at entry. Original dirty checkout
untouched; mainccbeb12, runtimeb055940/schema0032 review/synthetic unchanged.
Actual accepted P208 tested22094aa:1139units/240PG-broker, all37 migrations unchanged.
Published metadata c4b54abd, Phase2/P208,9 closed of52listed, no approved percentage.

## Ownership, audit and baseline

- P209 agent: ONLY new period_trends domain/API, own unit/PG tests and architecture
  contract, isolated p209-trends worktree.
- P210 agent: ONLY new recurring_series pure detector, own unit tests and contract,
  isolated p210-recurrence worktree.
- Independent test agent: ONLY new period/recurrence invariant units and recurrence
  PG tests, isolated p20910-tests worktree.
- Root: shared interfaces, durable recurrence service/migration0038/privacy,
  finite synthetic source support, harness/evidence identities, all shared docs,
  manifest and sole native SSH operator. Integrate commits serially; no shared
  migration/client/lockfile writes. All worktrees pinned to the same base.

Read effective AGENTS, advisory/step/execution/documentation/planning/infra rules,
vision/roadmap, current phase/specs/matrix and relevant scope/history/privacy ADRs.
Closed CR-0001 remains closed; tenant/source/consent invariants remain mandatory.
Root actual Windows baseline with explicit current PYTHONPATH:
`python -m pytest -q tests/backend/unit/test_income_cashflow_invariants.py tests/backend/unit/test_balance_analytics_invariants.py tests/backend/unit/test_spending_analytics_invariants.py tests/backend/unit/test_metric_readiness_invariants.py`:
109passed/1.54s, exit0. No new native test evidence yet.

## Reconciliation, plan and documentation impact

Reuse exact Money, current canonical Owner scope, P206 economic facts, P207 spending,
P208 income/cash and P213 trusted source coverage. P209 adds equal-period exact
comparisons and contributors, qualifying missing/new/stale/changed evidence. P210
adds deterministic candidate cadence and durable explicit Owner review; no inferred
pattern becomes a confirmed obligation or cancellation. Root reserves additive
0038 for derived candidates/review history/receipts with existing forced RLS and
least-privilege fixed functions, current source evidence, privacy export/erase/
restore/reset behavior. No old migration edits, new roles/retention or external flow.

Default Mock covers only one day. Compatible missing test prerequisite: an explicit
immutable <=100-row synthetic source dataset with declared interval and source
clock in the existing exact MockProvider. The same genuine acquisition/attestation
path must verify every page/current source. This does not grant a new hosted
provider capability or accept client completeness flags; default Mock unchanged.

Create focused period/recurrence contracts, update affected source/history/privacy
docs and task reports/manifest/README/ROADMAP/reconciliation/public metadata.
Pin actual rules, bounds and rollback/forward-fix; independent literal/race/negative
tests, real PG/broker and clean/upgrade/privacy-restore required for new state,
plus full units/types/style/OpenAPI/repository/secrets. No collection-as-pass.

## Planning, known limits and stop

Actual9/52listed at entry; projected11 if both verify. Mandatory denominator and
percentage remain unapproved; no50/75% assertion. Phase3 broad authoring stays
deferred and Phase4 remains a proposal. API-EXT-01 remains maintainer/P215 planning,
not external application auth permission. Operational ages/calendar stay explicit
server inputs, not silently chosen defaults. Load/1M remains deferred, not passed.
Stop after this pair or a real decision/blocker; do not start P211/P212.

## Integrated pre-native checkpoint

P209's five owned files integrated froma3aeb4d; P210 pure/test/docs from9ec1a20,
ee7a60f,15b1464,934190c. Independent unitscb096b5/9394086 and PG63cba9c/6823ed6/
e479632 integrated serially. Root implements durable Owner service and0038,
first-consumer privacy/reset/restore and finite Mock support. Actual new units94
passed/9.99s; provider/source29passed/1.51s, targeted3sourcefilesmypy and Ruff pass.
Exact collected22newPG cases (6trends/16recurrence) extend static150task/262worker
sets without omissions/deadline changes. Validator16/0.930s and exporter12/1.063s
pass; hygiene954textfiles pass. No native execution claimed at this checkpoint.

Retained local corrections: first source-unit referred to accounts rather than
HistoryAttestation.account_counts (28pass/1fail; fixed test field only). Initial
single-module mypy resolved an older editable package; including actual domain
targets corrected discovery without ignores. Actual new service typing errors
(Any return and reused proof variable) fixed before freeze. Peer pure regression
found alternating variable monthly bills being split into unsupported price lanes;
detector now requires cadence-supported lanes and two independent literal tests
cover the original variable monthly stream. Test-only helper/oracle corrections
are recorded in individual final reports; no failure is called passing evidence.

Read-only cross-reviews found and corrected SQL state-name ambiguity, NULL JSON
validation and duplicate evidence IDs, single-current-hint persistence minimum,
removed-source review access and stale captured inference. Revoked/foreign/source
authority remains denied. Incompatible source delivery is minimized; current
automatic output is available only after fresh evaluation. Trusted reporting_date
is explicit; no operational timezone or numeric freshness default is adopted.

Reviewed old DDL regression guards against actual0038: it adds separate derived
objects/wrappers without changing owned0033/0036/0037 function/index definitions.
Guards now recognize0038 while retaining the exact before/after whole-schema
definition/ACL/state comparisons, all financial assertions and original deadlines.
All37 applied migration files remain unchanged.0038 is unsealed until current
native clean/0006upgrade/privacyrestore plus realPG checks pass. Restore fixture
now creates actual monthly candidates/explicit overrides in both workspaces;
after suppression replay all erased derived rows must be gone, other scope intact.
No old-provider/source receipt is reused as new evidence.

## First actual native run and bounded repair

At90fbb4f04a3b788bea41d762782a194dffae9625, actual clean1/3.86s,
protected0006-to0038 upgrade1/1.49s and privacy restore1/8.96s passed, including
real recurring candidates/overrides, erased-scope suppression, retained other
workspace and bounded readiness503/liveness200. These are actual results at that
source, not final-source receipts.

Worker profile exited1:261passed,1failed and1teardownerror/554.71s. All22 new
P209/P210 cases passed, but no passing262 receipt was issued. Retained private
`p20910-worker-90fbb4f.log`. Existing economic demo-reset test failed before reset
in economic_propose with23514: its unfiltered first negative/positive rows depend
on random UUID order and may select removed or currency-incompatible synthetic
scenarios. Select explicitly posted/same-currency rows for this batch/reset test;
all original financial/count/rollback/timeout assertions remain. Source removed
and currency negatives remain covered by their dedicated cases.

Fixture cleanup independently hit actual42702 in new reset: local array accounts
collided with the table row name in an unqualified SQL expression. Rename it
v_accounts; no validation/ACL/FK/deferred guard weakened. Secondary ledger cleanup
correctly rejected the still-registered demo resources. Add one meaningful actual
new-reset branch case:131 real requests/132 revisions, bare batch128 cannot commit,
full reset drains derived children and Demo source while preserving another
namespace/confirmed override. Exact sets become151task/263worker; no skip or
deadline change. This is finite functional regression, not load evidence.
New source must repeat clean/upgrade/privacy restore and the complete checks;
earlier failures remain failures, not a hardware-only diagnosis or acceptance.

The intermediate8c59faa verification was deliberately interrupted with SIGINT
to its exact owned Python migration harness (normal cleanup), exit-2, before a
complete profile result. A Windows operator helper decoded one repository test
with the system's cp1252 default and stopped part-way through synchronizing new
case counts; the exporter test consequently still expected262 instead of263.
Use explicit UTF-8 and update that exact expectation, retaining the stronger
263-case producer set. Corrected validator16/1.063s and exporter12/1.043s pass.
No canceled/partial receipt is reused or labeled passed. Final source repeats all
selected checks with original budgets and fresh isolated resources.

## Current schema verification and remaining fixture repair

At9c3eb085a44681da8900a09853dc669a7ce8a1c8, repeated actual clean1/3.01s,
0006upgrade1/1.41s and privacy restore1/8.46s passed. Exact receipts independently
verify_saved checked at clean EXACT9c3eb08 before checkout changes. No new schema
or application code change follows this source; retain these actual schema receipts,
do not relabel them as a later Git revision. Current full worker run exited1:
262passed/610.94s, one existing fixture failed in credit selection with StopIteration.
All23 new cases, including actual131-request/132-revision reset rollback/drain,
passed. No passing263 receipt issued; failed log retained.

The fixture selected its first posted negative across both USD and EUR. The
generator's EUR stream has only a monthly fee, so a matching EUR credit does not
exist. Explicitly select posted USD purchase/credit, and assert the complete
fixture fits100 and every declared record was read. No financial assertion,
removed/currency negative, deadline, source logic or migration is weakened.
The final test-only fix repeats the complete263 worker and full Python/API/secret
checks. Reuse9c schema/recovery evidence only after byte-comparing all app/domain/
migrations/infrastructure/harness and migration/restore test inputs against9c;
those inputs are identical. A second schema run after only this fixture change
would not test a new schema behavior. Any later relevant byte change requires
fresh migration/recovery evidence. No canceled or failed worker receipt is reused.

## Ordered-index capability repair (test-only)

At304cee1f14c14f82e4921cb74a8e013d7bca8dec, worker exited1:
261passed/632.73s, two legacy EXPLAIN assertions failed. Both reset cases and all23
new cases passed. The tiny unordered0036/0037 probes selected existingcr7_parent_4
rather than the expected composite index. That is a valid cost choice, not proof
of a missing index or failed bounded financial lookup. Retain failed private log;
no passing263 receipt or query performance result is claimed.

Keep the exact expected IndexName assertions and all real functional query,
DDL/function/ACL/RLS/whole-row preservation tests. Refine only the capability
probes: ORDER BY the remaining composite suffix after equality predicates;
LOCAL enable_seqscan/sort/incremental_sort off; assert no Sort node. This proves
the actual index supports those predicates plus that ordering without changing
application settings, schema/data or deadlines. Production candidate queries
keyset-order by t.id: this separate probe does NOT prove their default planner
choice/cost, latency, representative data distribution or load readiness.
Independent read-only P209 review checked both real index definitions and the
probe suffixes; no weakened financial test or new permission requirement found.
No new source/domain/migration/harness or migration/restore-test input changes;
9c schema receipts remain separately source-bound and byte-identical in scope.
Repeat full263/current Python/API/secrets at the final test-only revision.
