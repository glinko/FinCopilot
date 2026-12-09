# P2-09 — Comparable periods and merchant trends

## Status and review

Status: completed. Closure mode: implementer_verified under
[STEP_ACCEPTANCE_POLICY](../../STEP_ACCEPTANCE_POLICY.md). Actual current unit,
PostgreSQL/broker and quality revision:
`10668cfab6c062f9b87b25f34ddfc9ea3aceee03`.
The maintainer accepted P208 and explicitly authorized parallel P209/P210 where
compatible; both were independent within the approved Phase2 plan. No unresolved
P209 question/deviation remains. This is not independent phase acceptance.

## Git, environment and audit

Base `a108500711f529af8a604d43b23f01939bd4371d`; branch
`codex/p2-09-10-trends-recurrence`, isolated
`C:/Users/admin/.codex/worktrees/p20910-integration/FinCopilot`.
Original dirty checkout and mainccbeb12 untouched. Root actual Windows baseline109
passed/1.54s; peer83/1.73s. Dependency behavior was inspected, not inferred from
manifest flags: current P207 spending, P208 income/cash, P213 acquisition/readiness,
P202 Owner scope and P206 protected economic meanings. Effective AGENTS, closed
CR0001, execution/advisory/step/documentation/planning rules, phase§2.8.1/2.9.2,
task/matrix and accepted scope/privacy ADRs reconciled before implementation.
[Coordination/evidence](P2-09_10_PARALLEL_COORDINATION.md) records ownership and
exact checks, retained failures and source fidelity.

## Implemented components and contracts

New financial-domain and API `period_trends.py`, two independent unit files, six
real database cases and [PERIOD_TRENDS](../../../architecture/PERIOD_TRENDS.md).
Equivalent half-open date-only periods support equal elapsed MTD, full months and
explicit custom windows. A shorter previous month clips common elapsed days with
an explicit warning; unequal full-month length is disclosed. Dates are never
shifted through midnight UTC. Invalid/unequal custom comparison stays qualified.

Use actual P208 income/cash and its P207 spending results once per window. Money,
currency/exponent and current accounting basis remain exact. Absolute changes,
count changes and same-policy merchant/category contributions reconcile. Relative
changes use exact reduced ratios only for a positive baseline; zero/negative
baselines are explicitly undefined. Observed partial differences are separate
from a definitive comparable trend; missing buckets do not invent complete zero.

Both windows use the same actual current canonical inventory and authority.
Current source/meaning/taxonomy/history/profile revisions bind results. Actual
complete compatible acquisition and explicit per-metric policy are needed for
definitive results. New/missing accounts, partial/stale/future/unknown clocks,
generation/source changes, incompatible classification policy or truncated inputs
qualify/withhold comparison. A category correction recalculates current evidence
and contributors without rewriting bank facts. Saved results are not grants.

## Test and acceptance evidence

Actual Linux on existing isolated synthetic dev resources:1233units/74.02s and
263restricted PostgreSQL/RabbitMQ cases/616.85s, zero mandatory skips; mypy170
source files, Ruff/format, repository/infrastructure, OpenAPI and secret checks
pass. Includes27 new P209 units (8producer/19independent), six real P209 cases;
shared source support has nine independent units. Exact commands, SHA256 receipts,
platform-only repository omission and all failed attempts are in coordination.

| Criterion | Actual evidence |
|---|---|
| F2-026 | literal date-only boundary/leap/year tests and real two-day postings remain on their original source dates |
| F2-027 | independent MTD oracles cover31/30/28/29-day months, equal common elapsed windows, clipping and explicit full-month length difference |
| F2-028 | exact0/negative baseline gives undefined relative change, exact absolute still shown; positive29500→46000 yields16500 and33/59 |
| F2-029 | actual added account with no trusted history withholds definitive comparison; observed data remains qualified rather than pretending spending decreased |
| HIST-01 | real exact MockProvider with immutable declared two-period dataset goes through actual bounded acquisition/normalization/checkpoints/SQL history, not caller flags |
| HIST-02 | actual acquisition reset/source generation and stale clock invalidate comparability; current category correction changes revision/contributors without bank hash change; revocation fence denies old selection |

No new P209 schema or persisted report. Batch0038 is P210 state; its clean/0006
upgrade/privacy restore passed at9c3eb08, then exact source/schema/harness/recovery
input fidelity was verified through10668cf. Those receipts keep9c as their actual
source, never relabeled. All37 predecessor migrations unchanged. No new transport,
provider, role, retention, active cache or source writer; rollback removes the new
read consumers without altering source facts. Actual OpenAPI/client unchanged.

## Documentation, limits and handoff

Required documentation gate passed: focused contract, shared readiness/source
notes, report/manifest/README/ROADMAP/phaseREADME/reconciliation and public
projection updated together. Batch security docs cover actual new P210 state;
P209 adds no external destination, private logging or access expansion. No ADR is
silently superseded. Explicit finite Mock support preserves the default one-day
source and closed origin, not a hosted-provider capability.

Phase2 now11of52listed steps closed,41pending. Mandatory denominator/percentage and
independent phase acceptance remain separate. Phase3 broad authoring stays deferred,
Phase4 remains a proposal; API-EXT-01 stays maintainer/P215 planning, not new app
authorization. Operational numeric ages remain unset; named fixture policies are
not production defaults. Hosted provider proof and load/1M remain unverified/deferred.

P215/P218 can expose these internal results with their own current scoped evidence
and exact string Money. P211/12 planning and P214 insights retain their own scope;
no next task starts here. No push, main merge, Actions or application rollout.
Runtime remains the existingb055940/schema0032 review/synthetic release. Metadata-only
roadmap publication follows its standing authorization; receipt is appended to
coordination. No extra step acceptance is required by financial criticality alone.
