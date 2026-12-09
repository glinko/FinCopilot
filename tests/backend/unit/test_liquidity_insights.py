"""Shortfall rules consume the actual deterministic liquidity calculator."""

from uuid import uuid4

import pytest
from fincopilot_financial_domain.errors import FinancialValidation
from fincopilot_financial_domain.insight_rules import RULES, evaluate, render
from fincopilot_financial_domain.recurring_series import DetectionReport
from test_liquidity import inputs, occurrence, run

EMPTY = DetectionReport((), (), ())
SCOPE = "b" * 64


def test_tenth_family_uses_actual_primary_not_positive_conditional_ending():
    report = run(
        50000,
        (occurrence(100000, 1, "expected_income"), occurrence(60000, 3)),
        inputs(reserve=10000),
        include_confirmed_income=True,
    )
    plan = uuid4()
    (item,) = evaluate(SCOPE, EMPTY, (), liquidity=report, liquidity_plan_id=plan).items
    assert len(RULES) == 10
    assert item.rule_id == "potential_cash_shortfall" and item.priority == "cash_shortfall"
    assert dict(item.facts)["reserve_shortfall_minor"] == "20000"
    assert dict(item.facts)["nominal_cash_shortfall_minor"] == "10000"
    assert dict(item.facts)["minimum_cash_minor"] == "-10000"
    assert plan in item.evidence_refs and set(report.observation_ids) <= set(item.evidence_refs)
    assert set(report.included_commitments) <= set(item.evidence_refs)
    assert "not an overdraft prediction" in render(item)[1]


@pytest.mark.parametrize("report", [run(), run(events=(occurrence(amount=None),))])
def test_healthy_or_unready_plan_never_becomes_a_shortfall_warning(report):
    assert evaluate(SCOPE, EMPTY, (), liquidity=report, liquidity_plan_id=uuid4()).items == ()


def test_missing_plan_identity_cannot_become_authorized_evidence():
    with pytest.raises(FinancialValidation):
        evaluate(SCOPE, EMPTY, (), liquidity=run())
