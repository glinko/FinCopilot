# P2-19 — Review inbox and recurring/commitment UI

## Status and authorization

Status: in_progress. Continuation selected one approved Phase2 task after the
maintainer accepted P2-18/P2-20. Base913d12a7283572aed3a8f717a8267a08249a881c;
branch codex/p2-19-review-inbox, worktree
C:/Users/admin/.codex/worktrees/p219-review/FinCopilot. Clean initial Git status.
No push, merge, deployment, new infrastructure, load/1M testing or phase acceptance
is authorized by this continuation. Original dirty checkout and main preserved.

## Pre-implementation audit and plan

Read effective AGENTS/advisory/step rules, execution/documentation/planning
protocols, vision, current roadmap, phase pack/reconciliation, P2-19/matrix/story
map, accepted predecessor reports and actual interfaces. P2-04/10/11/15 are
completed; verify their current code rather than relying only on manifest flags.
Reuse FinancialBrowser(review)/TransactionInspector for protected category,
purpose and exact mixed allocations; shared presentation/draft and Owner scope
contracts; recurring series lifecycle and plans/calendar/occurrence HTTP APIs.
Gap: economic relationships have an internal protected lifecycle but no HTTP
consumer. Add a bounded closed DTO/Owner transport adapter without changing its
financial semantics, stored data, accepted authority or sealed migrations.

Extend the incumbent Review surface with relationships, recurring evidence and
planning commitments. Candidates and confirmed decisions stay distinct; explicit
confirmation, current evidence, CAS revisions and idempotent request identities
remain mandatory. Keep uncertain saves unconfirmed, preserve drafts, fence old
scope/denial/masking responses and reread canonical results after mutation.
Reuse existing exact Money helpers and server calculations. No payment,
notification, source-fact mutation, taxonomy replacement or client financial engine.

Root owns integration, commitments consumer/tests, generated clients, source-bound
checks and documentation. Contract agent owns new relationship adapter/tests.
Interface agent owns disjoint review-inbox files/tests. Shared files and heavy
native checks are serialized. No predecessor task is reopened and no other Phase2
step is implemented. Impeccable Operate guidance applies within current identity.

## Contracts, migrations and rollback

Preserve45 sealed migration bodies and p216_0043. No schema/data migration planned.
Adapter/client and UI additions can be rolled back together; existing confirmed
decisions and original facts remain in the canonical stores. New browser controls
only invoke already-approved internal or HTTP decision contracts.

## Test evidence

Baseline pinned Windows Node Vitest command:
`node apps/web/node_modules/vitest/vitest.mjs run --root apps/web tests/future-planning.test.ts tests/financial.test.ts`.
Result pending. Required acceptance IDs F2-011/016/019/020/021/030/035/055,
REL-01/OCC-01/UI-01 and scoped MOD-04 plus USR-12/13/14/16 criteria are not yet
verified for this task. Plan unit/component, real PostgreSQL/access/races and
authenticated browser/rendered checks; exact commands/source/results follow.

## Documentation impact assessment

Update review presentation/API contracts, report, manifest, README/ROADMAP and
public source catalogue with actual final behavior/evidence. Relevant access,
privacy/retention and financial contracts assessed; no new rights, retention,
external provider or financial policy is planned. Document any compatible API
adapter explicitly; do not change accepted ADRs silently. No secrets/customer data.

## Rolling-wave assessment

21/52 listed steps closed,28pending,3partial at base. P2-19 completion would yield
22closed/27pending/3partial; this is projected, not current completion. Mandatory
denominator/percentage remains unapproved/null. Phase3 broad authoring and load/1M
remain maintainer-deferred; retained provisional Phase3/Phase4 forecasting scope
is unchanged. Independent Phase2 closure and next-phase authorization remain.

## Continuation checkpoint

Implementation, actual checks, rendered review and final documentation pending.
Normal eligible closure is implementer_verified under STEP_ACCEPTANCE_POLICY,
only after current evidence with no unresolved plan questions/deviations.
