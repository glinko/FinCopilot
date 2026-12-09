"""Real cash-shortfall producer, SQL lifecycle and current evidence invalidation."""

from datetime import timedelta, timezone
from uuid import uuid4

import pytest
from financial_fixture import tenant_transaction
from fincopilot_api import insight_rules, planning_inputs
from fincopilot_api.balance_analytics import ReportingCalendar
from fincopilot_api.settings import load_migration_settings
from fincopilot_financial_domain.errors import FinancialAccessDenied
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from test_balance_analytics import NOW, PROFILE, record
from test_finance import ledger as ledger
from test_liquidity import DAY, setup
from test_planning_inputs import money
from test_planning_inputs import planning_ledger as planning_ledger

pytestmark = pytest.mark.integration


@pytest.fixture
async def cash_insights(planning_ledger, migration_engine):
    value = planning_ledger
    tenant = value[3].tenant_id
    try:
        yield value
    finally:
        with migration_engine.begin() as db:
            assert tuple(
                db.execute(
                    text(
                        "SELECT environment,data_mode,project,instance_id FROM infra.environment_guard"
                    )
                ).one()
            ) == (
                "development",
                "synthetic",
                "fincopilot-dev",
                load_migration_settings().instance_id,
            )
            assert (
                db.scalar(text("SELECT slug FROM app.tenants WHERE id=:tenant"), {"tenant": tenant})
                == "finance-" + tenant.hex
            )
            for table in ("insight_requests", "insight_history", "insights"):
                db.execute(
                    text(f"DELETE FROM app.{table} WHERE tenant_id=:tenant"), {"tenant": tenant}
                )


async def refresh(ledger, selected, plan, **options):
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        return await insight_rules.refresh(
            context,
            selected,
            NOW + timedelta(minutes=1),
            **{
                "profile": PROFILE,
                "reporting_date": DAY,
                "plan_id": plan.id,
                "liquidity_calendar": ReportingCalendar(
                    "p214-synthetic-utc", timezone.utc, (ledger[3].id,)
                ),
                **options,
            },
        )


def shortfall(result):
    return [item for item in result.items if item.rule_id == "potential_cash_shortfall"]


async def test_actual_shortfall_facts_refs_and_priority_are_from_current_plan(cash_insights):
    ledger = cash_insights
    selected, plan = await setup(ledger, available=50000, reserve=10000, amount=60000)
    (item,) = shortfall(await refresh(ledger, selected, plan))
    assert item.effective_state == "active"
    assert item.content["priority"] == "cash_shortfall"
    assert item.content["facts"]["reserve_shortfall_minor"] == "20000"
    assert item.content["facts"]["minimum_headroom_date"] == (DAY + timedelta(days=1)).isoformat()
    assert str(plan.id) in item.content["evidence_refs"]


async def test_balance_correction_invalidates_saved_shortfall_then_resolves(cash_insights):
    ledger = cash_insights
    selected, plan = await setup(ledger, available=50000, reserve=10000, amount=60000)
    (item,) = shortfall(await refresh(ledger, selected, plan))
    await record(
        ledger, ledger[8], "p214-corrected-cash", 200000, 200000, at=NOW + timedelta(seconds=1)
    )
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        raw = await context.session.scalar(
            text("SELECT app.insight_read(CAST(:w AS uuid[]),CAST(:a AS uuid[]),:id)"),
            {
                "w": list(selected.query.workspace_ids),
                "a": list(selected.account_ids),
                "id": item.id,
            },
        )
        assert raw["effective_state"] == "invalidated" and raw["content"] == {}
    assert shortfall(await refresh(ledger, selected, plan)) == []


async def test_shortfall_dismissal_is_stable_until_actual_facts_change(cash_insights):
    ledger = cash_insights
    selected, plan = await setup(ledger, available=50000, reserve=10000, amount=60000)
    (item,) = shortfall(await refresh(ledger, selected, plan))
    decision = insight_rules.InsightDismiss(
        expected_revision=item.revision,
        evidence_revision=item.current_evidence_revision,
        request_id=uuid4(),
    )
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        await insight_rules.dismiss(context, selected, item.id, decision)
    (again,) = shortfall(await refresh(ledger, selected, plan))
    assert again.id == item.id and again.state == "dismissed"
    await record(
        ledger,
        ledger[8],
        "p214-unchanged-shortfall",
        50000,
        50000,
        at=NOW + timedelta(microseconds=1),
    )
    (same_cash,) = shortfall(await refresh(ledger, selected, plan))
    assert same_cash.id == item.id and same_cash.state == "dismissed"
    assert same_cash.content["evidence_refs"] != again.content["evidence_refs"]
    await record(
        ledger, ledger[8], "p214-changed-shortfall", 40000, 40000, at=NOW + timedelta(seconds=1)
    )
    (changed,) = shortfall(await refresh(ledger, selected, plan))
    assert changed.id == item.id and changed.state == "active"
    assert changed.content["facts"]["reserve_shortfall_minor"] == "30000"


async def test_no_fabricated_ready_or_foreign_saved_cash_insight(cash_insights):
    ledger = cash_insights
    selected, plan = await setup(ledger, available=None, reserve=10000, amount=60000)
    assert shortfall(await refresh(ledger, selected, plan)) == []
    await record(ledger, ledger[8], "p214-ready-cash", 50000, 50000, at=NOW + timedelta(seconds=1))
    (item,) = shortfall(await refresh(ledger, selected, plan))
    async with tenant_transaction(ledger[0], ledger[2]) as context:
        with pytest.raises(FinancialAccessDenied):
            await insight_rules.get(context, selected, item.id)
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        assert (await insight_rules.get(context, selected, item.id)).content == {}
        with pytest.raises(DBAPIError):
            async with context.session.begin_nested():
                await context.session.execute(
                    text(
                        "SELECT app.insight_scope_pre_liquidity(CAST(:w AS uuid[]),CAST(:a AS uuid[]),:s,:e)"
                    ),
                    {
                        "w": list(selected.query.workspace_ids),
                        "a": list(selected.account_ids),
                        "s": selected.query.start,
                        "e": selected.query.end_exclusive,
                    },
                )


async def test_plan_revision_invalidates_current_cash_warning(cash_insights):
    ledger = cash_insights
    selected, plan = await setup(ledger, available=50000, reserve=10000, amount=60000)
    (item,) = shortfall(await refresh(ledger, selected, plan))
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        current = await planning_inputs.get_plan(context, selected, plan.id)
        updated = current.inputs.model_copy(
            update={
                "reserves": (
                    planning_inputs.ReserveInput(
                        id=uuid4(), amount=money(20000), mode="minimum_floor"
                    ),
                )
            }
        )
        proof = await planning_inputs.scope_revision(context, selected, updated)
        await planning_inputs.put_plan(
            context,
            selected,
            updated,
            planning_inputs.PlanDecision(
                id=plan.id,
                expected_revision=current.revision,
                request_id=uuid4(),
                evidence_revision=proof,
            ),
        )
    (changed,) = shortfall(await refresh(ledger, selected, plan))
    assert changed.id == item.id and changed.facts_revision != item.facts_revision
    assert changed.content["facts"]["reserve_shortfall_minor"] == "30000"
