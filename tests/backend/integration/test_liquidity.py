"""Actual restricted PostgreSQL plan/balance/rights producers, synthetic only."""

from datetime import date, timedelta, timezone
from uuid import uuid4

import pytest
from financial_fixture import tenant_transaction
from fincopilot_api import finance, liquidity, planning_inputs, privacy
from fincopilot_api.balance_analytics import ReportingCalendar
from fincopilot_api.workspace_authorization import resolve_scope
from fincopilot_financial_domain.errors import FinancialAccessDenied
from fincopilot_financial_domain.metric_readiness import ClockRule, MetricProfile, MetricRule
from fincopilot_financial_domain.models import AccountInput
from sqlalchemy import text
from test_analytics_races import run_fenced_read
from test_balance_analytics import NOW, record
from test_balance_analytics import PROFILE as BALANCE_PROFILE
from test_finance import ledger as ledger
from test_planning_inputs import make_plan, money, occurrence_data, plan_data, put_occurrence
from test_planning_inputs import planning_ledger as planning_ledger
from test_privacy import clear_financial_consent
from test_transfer_matching import account, selection

pytestmark = pytest.mark.integration
DAY = date(2026, 12, 1)
PROFILE = MetricProfile(
    "p212-explicit-planning",
    "fixture-v1",
    (
        *BALANCE_PROFILE.rules,
        *(
            MetricRule(
                metric,
                balance=ClockRule(timedelta(hours=2), frozenset({"mock_balance_observation_v1"})),
            )
            for metric in ("safe_to_spend_estimate", "business_unallocated_cash")
        ),
    ),
)


async def setup(ledger, *, available=285000, reserve=50000, amount=160800):
    await record(ledger, ledger[8], "p212-current", 285000, available)
    selected = await selection(ledger, accounts=(ledger[8],))
    data = plan_data(
        ledger,
        start=DAY,
        end_exclusive=DAY + timedelta(days=11),
        reserves=(
            planning_inputs.ReserveInput(id=uuid4(), amount=money(reserve), mode="minimum_floor"),
        ),
    )
    selected, plan, _ = await make_plan(ledger, choice=selected, data=data)
    if amount is not None:
        await put_occurrence(
            ledger,
            selected,
            plan,
            data=occurrence_data(ledger, minor=amount, due=DAY + timedelta(days=1)),
        )
    return selected, plan


async def read(
    ledger, selected, plan, *, actor=None, evaluated_at=NOW + timedelta(minutes=1), **options
):
    async with tenant_transaction(ledger[0], actor or ledger[1]) as context:
        return await liquidity.owner(
            context,
            selected,
            plan.id,
            evaluated_at,
            **{
                "profile": PROFILE,
                "calendar": ReportingCalendar("synthetic-utc-v1", timezone.utc, (ledger[3].id,)),
                **options,
            },
        )


async def test_actual_example_a_and_dated_observation(planning_ledger):
    selected, plan = await setup(planning_ledger)
    result = await read(planning_ledger, selected, plan)
    assert result.report.readiness == "ready"
    assert result.report.primary.estimate.amount_minor == 74200
    assert result.report.primary.daily_allowance.amount_minor == 6745
    assert result.balance_observed_at == ((planning_ledger[8].id, NOW),)
    assert result.report.primary.income_assumptions == ()


@pytest.mark.parametrize("available,expected", [(None, None), (0, 0), (90000, 90000)])
async def test_actual_available_null_zero_and_reflected_hold(planning_ledger, available, expected):
    selected, plan = await setup(planning_ledger, available=available, reserve=0, amount=None)
    result = await read(planning_ledger, selected, plan)
    assert (
        result.report.primary.estimate.amount_minor if result.report.primary else None
    ) == expected


async def test_actual_conditional_income_cannot_replace_primary(planning_ledger):
    ledger = planning_ledger
    selected, plan = await setup(ledger, available=50000, reserve=10000, amount=None)
    await put_occurrence(
        ledger,
        selected,
        plan,
        data=occurrence_data(ledger, minor=60000, due=DAY + timedelta(days=3)),
    )
    await put_occurrence(
        ledger,
        selected,
        plan,
        data=occurrence_data(
            ledger, minor=100000, kind="expected_income", due=DAY + timedelta(days=1)
        ),
    )
    result = await read(ledger, selected, plan, include_confirmed_income=True)
    assert result.report.primary.reserve_shortfall.amount_minor == 20000
    assert result.report.primary.estimate.amount_minor == 0
    assert result.report.conditional.estimate.amount_minor == 40000


@pytest.mark.parametrize(
    "options,reason",
    [
        ({"calendar": None}, "reporting_calendar_unconfigured"),
        ({"profile": None}, "metric_policy_unconfigured"),
        ({"evaluated_at": NOW + timedelta(hours=3)}, "fresh_balance_required"),
    ],
)
async def test_current_clock_policy_is_required_not_a_new_default(planning_ledger, options, reason):
    selected, plan = await setup(planning_ledger)
    result = await read(planning_ledger, selected, plan, **options)
    assert result.report.primary is None and reason in result.report.missing_requirements


async def test_current_consent_and_foreign_actor_deny_cash(planning_ledger):
    ledger = planning_ledger
    selected, plan = await setup(ledger)
    with pytest.raises(FinancialAccessDenied):
        await read(ledger, selected, plan, actor=ledger[2])
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        consent = next(
            value
            for value in await privacy.list_consents(context, limit=100)
            if value.workspace_id == ledger[3].id and value.purpose == "financial_data"
        )
        await privacy.revoke(context, consent.id)
    try:
        with pytest.raises(FinancialAccessDenied):
            await read(ledger, selected, plan)
    finally:
        await clear_financial_consent(ledger[0], ledger[1], ledger[3].id)


async def test_other_business_cash_not_in_personal_plan(planning_ledger):
    ledger = planning_ledger
    business = await account(ledger, "p212-business", workspace=ledger[4])
    await record(ledger, business, "p212-business-cash", 1200000, 1200000)
    selected, plan = await setup(ledger, available=50000, reserve=0, amount=None)
    result = await read(ledger, selected, plan)
    assert result.report.starting_cash.amount_minor == 50000
    assert result.report.inputs.account_ids == (ledger[8].id,)


async def test_unproven_ownership_withholds_even_when_user_can_read_account(planning_ledger):
    ledger = planning_ledger
    unknown = await account(ledger, "p212-unknown")
    await record(ledger, unknown, "p212-unknown-cash", 50000, 50000)
    choice = await selection(ledger, accounts=(unknown,))
    selected, plan, _ = await make_plan(
        ledger, choice=choice, data=plan_data(ledger, accounts=(unknown,), start=DAY)
    )
    result = await read(ledger, selected, plan)
    assert result.report.primary is None
    assert "eligible_economic_ownership_required" in result.report.missing_requirements


async def test_liquidity_delivery_serializes_concurrent_consent_revocation(
    planning_ledger, migration_engine
):
    ledger = planning_ledger
    selected, plan = await setup(ledger)
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        consent = next(
            value.id
            for value in await privacy.list_consents(context, limit=100)
            if value.workspace_id == ledger[3].id
            and value.purpose == "financial_data"
            and value.revoked_at is None
        )

    async def reader(captured, entered, release):
        async with tenant_transaction(ledger[0], ledger[1]) as context:
            captured["reader_pid"] = await context.session.scalar(text("SELECT pg_backend_pid()"))
            captured["value"] = await liquidity.owner(
                context,
                selected,
                plan.id,
                NOW + timedelta(minutes=1),
                profile=PROFILE,
                calendar=ReportingCalendar("synthetic-utc-v1", timezone.utc, (ledger[3].id,)),
            )
            assert captured["value"].report.primary.estimate.amount_minor == 74200
            entered.set()
            await release.wait()

    async def revoker(captured, attempting):
        async with tenant_transaction(ledger[0], ledger[1]) as context:
            captured["waiting_pid"] = await context.session.scalar(text("SELECT pg_backend_pid()"))
            attempting.set()
            await privacy.revoke(context, consent)

    await run_fenced_read(reader, revoker, migration_engine)
    with pytest.raises(FinancialAccessDenied):
        await read(ledger, selected, plan)


@pytest.mark.parametrize("mode", ["observed_only", "planning_only", "stricter_planning"])
async def test_planning_uses_only_its_own_explicit_balance_age_rule(planning_ledger, mode):
    ledger = planning_ledger
    selected, plan = await setup(ledger)
    age = timedelta(seconds=10) if mode == "stricter_planning" else timedelta(hours=2)
    rule = MetricRule(
        "safe_to_spend_estimate", balance=ClockRule(age, frozenset({"mock_balance_observation_v1"}))
    )
    configured = (
        BALANCE_PROFILE
        if mode == "observed_only"
        else MetricProfile(
            "p212-own-clock",
            "v1",
            (rule,) if mode == "planning_only" else (*BALANCE_PROFILE.rules, rule),
        )
    )
    result = await read(ledger, selected, plan, profile=configured)
    assert result.metric_readiness.metric_id == "safe_to_spend_estimate"
    if mode == "planning_only":
        assert result.report.primary.estimate.amount_minor == 74200
        assert result.metric_readiness.status in {"ready", "ready_with_warnings"}
    else:
        assert result.report.primary is None
        assert (
            "metric_policy_unconfigured" if mode == "observed_only" else "fresh_balance_required"
        ) in result.report.missing_requirements


async def test_business_uses_operating_cash_policy_without_personal_or_observed_default(
    planning_ledger,
):
    ledger = planning_ledger
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        scope = await resolve_scope(context, "unified", None)
        await privacy.grant(context, ledger[4].id, "financial_data", privacy.POLICY_VERSION)
        connection = await finance.create_connection(
            context,
            scope,
            ledger[4].id,
            "p212-operating",
            namespace_id=ledger[0].kw["info"]["namespace_id"],
        )
        business = await finance.create_account(
            context,
            scope,
            ledger[4].id,
            connection.id,
            AccountInput(
                "operating",
                "Synthetic operating cash",
                "USD",
                2,
                "checking",
                "business",
                "business",
            ),
        )
    await record(ledger, business, "p212-operating-balance", 550000, 550000)
    chosen = await selection(ledger, workspaces=(ledger[4],), accounts=(business,), view="business")
    chosen, plan, _ = await make_plan(
        ledger,
        choice=chosen,
        data=plan_data(
            ledger,
            workspace=ledger[4],
            accounts=(business,),
            start=DAY,
            reserves=(
                planning_inputs.ReserveInput(
                    id=uuid4(), amount=money(100000), mode="minimum_floor"
                ),
            ),
        ),
    )
    await put_occurrence(
        ledger,
        chosen,
        plan,
        data=occurrence_data(
            ledger, account_id=business.id, minor=50000, due=DAY + timedelta(days=1)
        ),
    )
    policy = MetricProfile(
        "p212-business-own-clock",
        "v1",
        (
            MetricRule(
                "business_unallocated_cash",
                balance=ClockRule(timedelta(hours=2), frozenset({"mock_balance_observation_v1"})),
            ),
        ),
    )
    actual = await read(
        ledger,
        chosen,
        plan,
        profile=policy,
        calendar=ReportingCalendar("business-synthetic-utc", timezone.utc, (ledger[4].id,)),
    )
    assert (
        actual.report.metric_id == actual.metric_readiness.metric_id == "business_unallocated_cash"
    )
    assert actual.report.primary.estimate.amount_minor == 400000
