# Future baseline planning — P2-20

The authenticated `/future` route uses the same consumer in CLASSIC and MODERN.
Planning is always one explicit Owner Personal/Household/Business workspace and
one currency, including when entered from Unified. An internal workspace picker
does not override a later explicit global selection. Recipient contributions do
not establish source cash or planning permission.

The consumer reads current saved plans, permitted accounts, plan details, server
liquidity and calendar. It compares current plan/evidence and scope/authority
proofs; malformed, incompatible or denied results cannot retain the prior plan,
cash assumptions or editor. An unavailable trusted calendar remains explicitly
unavailable. It does not imply an empty commitments list or authorize an estimate.

Primary excludes every future inflow. An opt-in conditional result remains
separate with dated confirmed-income assumptions. Display exact server estimate,
daily allowance, reserve, shortfalls, earliest minimum headroom, starting cash,
horizon and missing requirements. Reliable zero differs from null; unknown cash
is never replaced with current balance. Business output is unallocated operating
cash and is not distributable profit or personal spending money. Phase4 prediction
and statistical forecasts remain separate.

The explicit input editor reuses current prepare/CAS/confirmed plan writes for
eligible accounts, currency,1–30day horizon, reserve semantics and coverage.
Current proof and request identity accompany writes; invalid/conflicting saves
retain drafts. Existing incompatible reserve forms are preserved rather than
silently flattened. Registered presentation drafts support Save/Discard/Cancel;
source proof changes or verification masking prevent preference replay. No bank
fact, payment, notification, new permission or retention contract is changed.

No migration or durable estimate is added. Rollback removes the UI and navigation
while existing plans remain compatible. Server financial behavior is defined by
[baseline liquidity](BASELINE_LIQUIDITY.md), [planning inputs](PLANNING_INPUTS.md),
and [browser contracts](ANALYTICS_API.md); current verification is recorded in the
[task report](../implementation/phase-02/reports/P2-20_REPORT.md).

## Review authoring handoff

P2-19 adds the separate [Review](REVIEW_PRESENTATION.md) commitment editor using
the existing occurrence and settlement APIs. Confirming a recurring pattern does
not implicitly create a bill. Confirmed local planning edits invalidate the
Review calendar; opening Future recollects its current canonical inputs/results.
The primary estimate still excludes future income, source facts remain immutable
and the server alone determines settlement/cash-reflection treatment.
