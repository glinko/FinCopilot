# ADR-024 — Baseline planning in Phase 2, predictive planning in Phase 4

Status: **Accepted maintainer scope decision.** Date: 2026-12-08 (America/New_York).
Decision owner: maintainer, in this chat's documentation audit.
Reviewed basis: Phase 2 section 2.0.3 and PROJECT_VISION phase inventory at
`07db87630be2d47eb0d2116a649b949fd7582f2e`.

## Context

PROJECT_VISION placed Safe to Spend in Phase 4, while the provisional Phase 2
specification proposed a baseline conservative estimate using known cash,
commitments and reserves. The audit asked the maintainer to choose between that
staged boundary and deferring the entire estimate to Phase 4. The maintainer
selected: baseline calculation in Phase 2, forecasts and scenarios in Phase 4.

ADR-023 is already used by the privacy implementation branch; do not overwrite it
because it is not yet in the inspected main. ADR-024 was unused in main and the
inspected active implementation branches when this decision was recorded.

## Alternatives

1. Phase 2 provides a deterministic baseline; Phase 4 extends it with predictive
   forecasts and scenarios. **Selected by the maintainer.**
2. Defer the entire available-spending estimate until Phase 4. Not selected.

## Decision

Phase 2 includes a baseline conservative Safe to Spend calculation from eligible
authorized cash, known/confirmed commitments and an explicit reserve and horizon.
It must expose assumptions, freshness, currency, coverage and missing information,
and withhold or qualify an estimate when the required inputs are insufficient.
Business cash, credit limits and unconfirmed inflows are not personal spending
money. The result is planning support, not a spending guarantee or money movement.

Phase 4 owns predictive income/expense and cash-flow forecasts, advanced bill
prediction, uncertainty/scenario simulation and the Financial Digital Twin.
It extends the existing financial calculation contracts rather than introducing
a competing financial engine. Observed recurrence and confirmed commitments in
the existing Phase 2 draft remain subject to their own reconciled contracts;
this decision does not approve an arbitrary prediction or freshness threshold.

This accepts the **phase placement**, not the complete Phase 2 specification,
formula/parameter implementation, task pack, phase transition or deployment.
P2-12 remains a proposed implementation task pending reconciliation and execution
authorization. Financial/access/consent and independent phase-acceptance gates
remain unchanged. No provider, paid call, real customer data or LLM processing
is enabled by this decision.

## Consequences and verification

Align PROJECT_VISION, Phase 2 section 2.0.3 and the roadmap with this decision;
do not keep asking the resolved placement question. Phase 2 reconciliation must
validate eligible balance semantics, pending/commitment double-counting, exact
Money, per-currency scope, time ordering, reserves and stale/partial data handling.
Implementers must provide the approved task's real financial/security evidence.
Phase 4 consumes that verified baseline and adds its separately approved models.

This documentation change requires no migration or runtime change. No new
calculation test is claimed; future formulas and UI must be verified at their
intended implementation revision. Revert or supersede documentation normally if
the maintainer later changes phase placement; preserve this decision history.

## Reconsideration

Revisit if predecessor evidence shows the baseline cannot be supported safely,
the maintainer changes phase scope, or proposed predictive behavior would alter
financial, privacy or authorization semantics. Do not silently remove the baseline
from Phase 2 or present an unsupported estimate to satisfy a dashboard mockup.
