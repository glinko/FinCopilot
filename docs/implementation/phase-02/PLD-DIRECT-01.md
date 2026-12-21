# PLD-DIRECT-01 — Direct Plaid Sandbox integration

Status: assigned to Phase 3 provider integration by the maintainer on 2026-12-21,
outside the 52 listed Phase 2 steps. Resume only on explicit assignment.
[Accepted P2-25 scope](reports/P2-25_REPORT.md) covers the managed route.

## Before new direct activity

1. Reconcile the single uncertain synthetic Item from the earlier diagnostic
   against the owned Sandbox and its protected journal. Require evidence
   of absence or authorized removal of that exact Item. Keep the creation
   hold on any ambiguity. Never delete unrelated Items or retry blindly.
2. Replace previously disclosed direct secrets with the provider. Use only
   protected Sandbox configuration for testing. Confirm isolation and
   no additional spend. Never put credentials or identifiers in evidence.
3. Recheck [ADR-030](../../decisions/ADR-030-sandbox-plaid-item-custody.md),
   [workflow state](../../../PLAID_PLAN.md) and [original requirements](P2-25_PLAID_SANDBOX_INTEGRATION.md).

## Acceptance

Verify scoped read-only login, exchange, credential custody, account and
balance reads, exact transaction import, replay, correction and removal,
revocation, repair, recovery and confirmed cleanup using synthetic data.
Exercise authorization and consent failures, delivery and restored-state
checks. Record the original PLD and QMF cases individually, including
provider limitations and remaining persona and recovery UI checks.
Resolve supplied-key compatibility separately under PLD-03/09. Unknown
or unavailable access cannot substantiate unsupported status.

Record revision, commands, sanitized results and cleanup in
`reports/PLD-DIRECT-01_REPORT.md` when resumed. Keep the direct route off
until separately authorized. No portal activation, live data or load test.
Independent phase review must retain this deferral and any open evidence.
