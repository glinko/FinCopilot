"""Transport precision and minimization against actual producer result types."""

import json
from datetime import date, datetime, timezone
from uuid import UUID

import pytest
from fincopilot_api.analytics_contracts import (
    BalanceResponse,
    CashflowResponse,
    ExactRatioView,
    ReadinessResponse,
    RecipientEvidencePage,
    RecipientSummaryResponse,
    SpendingResponse,
    TrendsResponse,
)
from fincopilot_api.analytics_readiness import OwnerReadiness
from fincopilot_api.analytics_scope import AnalyticsQuery, EvidenceRef, RecipientSummary
from fincopilot_api.balance_analytics import OwnerBalances
from fincopilot_api.income_cashflow import OwnerCashflow
from fincopilot_api.period_trends import OwnerTrends
from fincopilot_api.spending_analytics import OwnerSpending
from fincopilot_financial_domain.balance_analytics import (
    AccountBalanceResult,
    BalanceObservation,
    BalanceReport,
    BalanceRequest,
)
from fincopilot_financial_domain.income_cashflow import (
    CashflowReport,
    CashRequest,
    ExactRational,
    IncomeGroup,
    IncomeReport,
    IncomeRequest,
    IncomeSource,
    MetricValue,
)
from fincopilot_financial_domain.metric_readiness import MetricReadiness
from fincopilot_financial_domain.money import Money
from fincopilot_financial_domain.period_trends import (
    DateWindow,
    ExactRatio,
    MetricComparison,
    PeriodPair,
    TrendGroup,
    TrendReport,
)
from fincopilot_financial_domain.spending_analytics import (
    ExactMedian,
    SpendingAmounts,
    SpendingGroup,
    SpendingReport,
    SpendingRequest,
)
from pydantic import ValidationError

START = date(2026, 11, 1)
END = date(2026, 12, 1)
NOW = datetime(2026, 12, 1, tzinfo=timezone.utc)
LARGE = 9007199254740993
MONEY = Money(LARGE, "USD", 2)
REV = "a" * 64


def test_nested_spending_and_half_minor_median_are_strings_without_precision_loss():
    amounts = SpendingAmounts(
        MONEY,
        Money(0, "USD", 2),
        MONEY,
        1,
        0,
        1,
        0,
        ExactMedian(LARGE, 2, "USD", 2),
        (UUID(int=1),),
    )
    group = SpendingGroup(
        "USD",
        2,
        "ready",
        amounts,
        amounts,
        (),
        None,
        None,
        (),
        (),
        True,
        "complete_selected_period",
    )
    result = SpendingResponse.from_domain(
        OwnerSpending(
            SpendingReport(SpendingRequest(START, END), (group,)), REV, REV, REV, REV, NOW
        )
    ).model_dump(mode="json")
    observed = result["report"]["groups"][0]["observed"]
    assert observed["gross"]["amount_minor"] == "9007199254740993"
    assert observed["typical_gross"]["numerator_minor"] == "9007199254740993"
    assert observed["typical_gross"]["denominator"] == "2"
    assert json.loads(json.dumps(result))["report"]["request"]["start"] == "2026-11-01"


def test_income_variance_may_exceed_64bit_and_stays_exact():
    metric = MetricValue(
        "economic_income", "account_activity", MONEY, None, "unknown", (), (), (), False
    )
    source = IncomeSource(
        "synthetic",
        UUID(int=1),
        UUID(int=2),
        None,
        "salary",
        "income",
        MONEY,
        1,
        0,
        (START,),
        (),
        MONEY,
        MONEY,
        ExactRational(LARGE, 1, "minor", "USD", 2),
        ExactRational(LARGE * LARGE, 1, "minor_squared", "USD", 2),
        False,
        False,
        (UUID(int=3),),
    )
    group = IncomeGroup("USD", 2, metric, metric, None, (source,), None, None, (), ())
    value = OwnerCashflow(
        IncomeReport(IncomeRequest(START, END), (group,)),
        CashflowReport(CashRequest(START, END), ()),
        REV,
        REV,
        REV,
        REV,
        NOW,
    )
    result = CashflowResponse.from_domain(value).model_dump(mode="json")
    assert (
        result["income"]["groups"][0]["sources"][0]["variance"]["numerator"]
        == "81129638414606699710187514626049"
    )
    assert result["income"]["groups"][0]["income"]["complete"] is None


def test_balance_excludes_internal_windows_and_preserves_missing_available():
    observation = BalanceObservation(UUID(int=3), MONEY, None, NOW, NOW)
    account = AccountBalanceResult(
        UUID(int=1),
        UUID(int=2),
        "checking",
        "USD",
        2,
        observation,
        (observation,),
        None,
        None,
        None,
        False,
        (),
    )
    value = OwnerBalances(
        BalanceReport(BalanceRequest(NOW), (), (), (account,)), REV, REV, REV, NOW, False
    )
    result = BalanceResponse.from_domain(value).model_dump(mode="json")
    assert "metric_windows" not in result
    assert result["report"]["accounts"][0]["latest"]["available"] is None
    assert result["report"]["accounts"][0]["latest"]["current"]["amount_minor"] == str(LARGE)


def test_signed_relative_ratio_components_are_exact_strings():
    pair = PeriodPair(DateWindow(START, END), DateWindow(date(2026, 10, 2), START))
    metric = MetricComparison(
        "net_spending",
        MONEY,
        MONEY,
        Money(0, "USD", 2),
        None,
        ExactRatio(-LARGE, LARGE + 2),
        True,
        (),
        (),
        (),
    )
    value = OwnerTrends(
        TrendReport(pair, (TrendGroup("USD", 2, (metric,), (), ()),), ()),
        REV,
        REV,
        REV,
        REV,
        REV,
        NOW,
        "c" * 64,
        "d" * 64,
        "e" * 64,
        AnalyticsQuery(
            view="personal",
            workspace_ids=(UUID(int=9),),
            account_ids=(UUID(int=10),),
            start=pair.previous.start,
            end_exclusive=pair.previous.end_exclusive,
        ),
    )
    result = TrendsResponse.from_domain(value).model_dump(mode="json")
    assert result["current_source_revision"] == "c" * 64
    assert result["previous_source_revision"] == "d" * 64
    assert result["previous_scope_key"] == "e" * 64
    assert result["current_revision"] == result["previous_revision"] == REV
    assert result["previous_query"]["account_ids"] == [str(UUID(int=10))]
    assert result["previous_query"]["start"] == "2026-10-02"
    assert result["previous_query"]["end_exclusive"] == "2026-11-01"
    assert result["report"]["groups"][0]["metrics"][0]["relative_change"] == {
        "numerator": "-9007199254740993",
        "denominator": "9007199254740995",
    }


def test_readiness_only_unknown_result_has_no_invented_value():
    group = MetricReadiness(
        "net_spending",
        "1",
        "account_activity",
        "USD",
        2,
        "unknown",
        ("metric_policy_unconfigured",),
        (),
        None,
        True,
        False,
        None,
        None,
        None,
    )
    value = OwnerReadiness("net_spending", "unknown", (group,), REV, REV, REV, NOW)
    result = ReadinessResponse.from_domain(value)
    assert result.value is None
    assert result.groups[0].value is None
    assert result.groups[0].missing_requirements == ("metric_policy_unconfigured",)


def recipient_summary():
    items = [
        {
            "id": str(UUID(int=index)),
            "business_id": str(UUID(int=8)),
            "amount_minor": str(-amount),
            "currency": "USD",
            "currency_exponent": 2,
            "date": "2026-11-30",
            "merchant": "Synthetic",
            "purpose": "business",
        }
        for index, amount in ((1, 12000), (2, 3000))
    ]
    data = {
        "status": "ready",
        "reason": None,
        "metric": "granted_business_expenses_v1",
        "coverage": "selected_grants_only",
        "items": items,
        "totals": [
            {
                "business_id": str(UUID(int=8)),
                "currency": "USD",
                "currency_exponent": 2,
                "amount_minor": "15000",
                "count": 2,
            }
        ],
        "groups": [],
        "revision": REV,
    }
    refs = tuple(
        EvidenceRef(kind="recipient", object_id=UUID(item["id"]), scope_key=REV, revision=REV)
        for item in items
    )
    return RecipientSummary(data, refs, REV, REV)


def test_recipient_exact_minimized_totals_and_paging_share_grants():
    summary = recipient_summary()
    result = RecipientSummaryResponse.from_domain(summary)
    assert result.data.totals[0].amount_minor == "15000"
    page = RecipientEvidencePage.from_domain(summary, offset=0, limit=1)
    assert page.next_offset == 1
    assert page.evidence[0].object_id == page.items[0].id == UUID(int=1)
    assert RecipientEvidencePage.from_domain(summary, offset=1, limit=1).next_offset is None
    assert set(page.items[0].model_dump()) == {
        "id",
        "business_id",
        "amount_minor",
        "currency",
        "currency_exponent",
        "date",
        "merchant",
        "purpose",
    }


@pytest.mark.parametrize("offset,limit", [(-1, 1), (101, 1), (0, 0), (0, 101), (True, 1)])
def test_recipient_evidence_bounds_are_not_coerced(offset, limit):
    with pytest.raises(ValueError):
        RecipientEvidencePage.from_domain(recipient_summary(), offset=offset, limit=limit)


def test_closed_recipient_schema_rejects_hidden_fields_and_withheld_totals():
    summary = recipient_summary()
    summary.data["items"][0]["account_id"] = str(UUID(int=7))
    with pytest.raises(ValidationError):
        RecipientSummaryResponse.from_domain(summary)
    summary = recipient_summary()
    summary.data.update(status="withheld", reason="unproven_overlap")
    with pytest.raises(ValidationError):
        RecipientSummaryResponse.from_domain(summary)


@pytest.mark.parametrize("numerator", [9007199254740993, 1.5, True, "01", "1e9"])
def test_exact_components_reject_numeric_json_and_noncanonical_decimal_strings(numerator):
    with pytest.raises(ValidationError):
        ExactRatioView(numerator=numerator, denominator="1")


def test_public_nested_object_schemas_are_closed():
    for model in (
        SpendingResponse,
        CashflowResponse,
        BalanceResponse,
        TrendsResponse,
        ReadinessResponse,
        RecipientSummaryResponse,
        RecipientEvidencePage,
    ):
        schema = model.model_json_schema()
        for definition in (schema, *schema.get("$defs", {}).values()):
            if definition.get("type") == "object":
                assert definition["additionalProperties"] is False
