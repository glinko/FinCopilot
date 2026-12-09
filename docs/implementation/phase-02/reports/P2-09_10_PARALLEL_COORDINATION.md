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
