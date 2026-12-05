# Phase 1 handoff from the synthetic foundation

## Current audit handoff update — 2026-12-05

P0-16 accepted at `bfc08ae`; [P1-01 audit authorized](../P0-16_ACCEPTANCE.md).
The [source extension map](../../../architecture/PHASE_01_EXTENSION_MAP.md)
clarifies that existing worker idempotence/execution tables are demo-specific,
not an implemented generic webhook inbox/financial outbox. The existing cash
summary groups ownership/currency, not each business/workspace. Historical reuse
wording below must be read with these limits; new contract work belongs to its
owning Phase 1 task. No existing failed CI result or P0-15 follow-up was removed.


Prepared 2026-12-05 at `1deb6ce`. Status: ready for planning review, not Phase 1
execution approval. [Completion evidence](PHASE_00_COMPLETION_REPORT.md) and
[maintainer coordination decision](../../MAINTAINER_CONTINUATION_DECISION.md)
govern task status and follow-ups. P0-09/P0-14 are accepted; residual research and
security work are visible attention items, not automatic dependency blockers.

## Reuse and contracts

- Preserve modular FastAPI/SQLAlchemy/Alembic application, Next.js UI and generated
  TypeScript client. Actual modules live under `fincopilot_api`, not illustrative
  specification paths. Migrations end at `p011_0011`; never rewrite accepted DDL.
- Tenant identity, workspace membership, source grants and consent are separate.
  Preserve runtime RLS/non-bypass roles and server checks in HTTP/worker paths;
  no financial admin bypass, inferred enrollment or cross-tenant references.
- Reuse exact Money, canonical accounts/transactions/revisions, scoped external
  IDs and atomic allocations. Preserve source facts; never aggregate currencies,
  duplicate canonical accounts or treat an absent balance as zero.
- Reuse provider context/registry, Mock Provider and deterministic six-persona
  fixtures; catalog/current dataset/activation/reset, financial reads/cash summary
  and atomic Personal+Business creation are integrated. Goals/interests are
  visit-only UI choices. Household collaboration remains unavailable.
- Reuse worker inbox/outbox, scoped idempotence/retries, consent locking and private
  telemetry. Financial data must not enter public logs, metric labels or external AI.

## Planning assets and decisions

[Phase 1 reconciliation](../../../phases/PHASE_01_RECONCILIATION.md) and
[26-task draft pack](../../phase-01/README.md) exist. Refresh their `65043aa`
baseline against current main, onboarding/API additions, advisory dependency policy
and this assessment. Phase 2/3 specifications are provisional; future analytics
must preserve ownership, provenance, currency and readiness contracts.

Confirm provider selection and permitted data rights, event/lifecycle contracts,
retention/deletion scope, FinGoal enrichment (separate from source facts), consent
and sandbox callback/signature behavior before implementing affected integrations.
ADR-013 is reserved; ADR-014/015 are accepted; other Proposed statuses are listed
in the completion assessment for maintainer reconciliation.

## Verification and outstanding attention

Use `scripts/ci-check.py python`, `web`, `integration`, `browser`, `build`, `scans`
on supported Linux with pinned tools. Disposable DB/identity/broker harnesses create
their own labelled resources. See the P0-16 report for fresh CI/native results;
do not replace a failed scanner or missing E2E with a prior passing unit test.

Carry FOLLOWUP-P009-01 (provider research), FOLLOWUP-P014-01 (runtime findings and
operator/hosted compatibility), F16-01/02 (fresh demo setup and full populated browser
journey), F16-03 (ADR status review), F16-04 (operational exposure/backup capacity) and
F16-05 (current hosted tenant-switch TypeError).
Owners and revisit conditions are in the completion assessment and risk register.
No provider credential is required for further Mock/synthetic work. Request sandbox
credentials only when an approved provider task actually requires them; use approved
secret storage and never request bank login credentials or paste tokens into reports.

Foundation acceptance does not authorize live customer records, money movement,
production banking, external LLM finance processing or deployment. Next action is
maintainer review of the closure recommendation and Phase 1 scope/reconciliation.
