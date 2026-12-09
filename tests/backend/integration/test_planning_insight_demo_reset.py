"""Actual owned-demo reset preserves mixed manual decisions and suppression state."""

from datetime import date

import pytest
from financial_fixture import tenant_transaction
from fincopilot_api import analytics_scope, finance, insight_rules, planning_inputs
from fincopilot_api.settings import load_migration_settings, load_settings
from fincopilot_api.synthetic.contracts import DatasetConfig
from fincopilot_api.synthetic.service import reset
from fincopilot_api.workspace_authorization import resolve_scope
from fincopilot_financial_domain.models import AccountInput
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from test_insight_rules import contribution_ledger as contribution_ledger
from test_insight_rules import dismiss, of_rule
from test_insight_rules import economic_ledger as economic_ledger
from test_insight_rules import insight_ledger as insight_ledger
from test_insight_rules import ledger as ledger
from test_insight_rules import recurring_ledger as recurring_ledger
from test_insight_rules import refresh as refresh_insights
from test_planning_inputs import DAY, make_plan, occurrence_data, put_occurrence
from test_planning_inputs import planning_ledger as planning_ledger
from test_synthetic_demo import activations as activations
from test_transfer_matching import bank_digest, write

pytestmark = pytest.mark.integration


@pytest.fixture
async def reset_environment(activations, insight_ledger, planning_ledger):
    # Set up the tracker first. Derived-state fixtures then tear down before
    # its fallback reset, even when the central assertion fails mid-test.
    assert insight_ledger is planning_ledger
    yield planning_ledger, activations


async def test_mixed_demo_plan_blocks_reset_before_child_changes_then_explicit_revision_preserves_manual_scope(
    reset_environment,
    migration_engine,
):
    ledger, tracker = reset_environment
    tenant, actor = ledger[3].tenant_id, ledger[1]
    settings = load_migration_settings()
    instance = load_settings().instance_id
    dataset = await tracker.create(actor, DatasetConfig("salaried", 1, 21114, date(2026, 12, 4)))
    async with tenant_transaction(ledger[0], actor) as context:
        demo_scope = await resolve_scope(context, "unified", list(dataset.workspace_ids))
        accounts = await finance.list_accounts(context, demo_scope, limit=100)
        cash = next(
            row
            for row in accounts
            if row.details.currency == "USD" and row.details.account_type == "checking"
        )
        scope = await resolve_scope(context, "workspace", [cash.source_workspace_id])
        connection = await finance.create_connection(
            context,
            scope,
            cash.source_workspace_id,
            "independent-manual-reset-retained",
            namespace_id=ledger[0].kw["info"]["namespace_id"],
        )
        manual = await finance.create_account(
            context,
            scope,
            cash.source_workspace_id,
            connection.id,
            AccountInput(
                "independent-manual-reset-cash", "Independent retained cash", "USD", 2, "checking"
            ),
        )
    manual_row = await write(
        ledger, "independent-reset-retained-posting", -1234, target=manual, transaction_date=DAY
    )

    async def choose(*selected):
        async with tenant_transaction(ledger[0], actor) as context:
            return await analytics_scope.select_owner(
                context,
                analytics_scope.AnalyticsQuery(
                    view="unified",
                    workspace_ids=(cash.source_workspace_id,),
                    account_ids=tuple(row.id for row in selected),
                    start=DAY,
                    end_exclusive=date(2026, 12, 1),
                    currency="USD",
                ),
            )

    def inputs(*selected):
        return planning_inputs.PlanInput(
            workspace_id=cash.source_workspace_id,
            account_ids=tuple(row.id for row in selected),
            currency="USD",
            currency_exponent=2,
            start=DAY,
            end_exclusive=date(2026, 12, 1),
            reserves=(),
            coverage=planning_inputs.CoverageInput(
                accounts=True, obligations=True, essential_spending=True
            ),
        )

    mixed_choice = await choose(cash, manual)
    _, mixed, _ = await make_plan(ledger, choice=mixed_choice, data=inputs(cash, manual))
    manual_bill, _ = await put_occurrence(
        ledger,
        mixed_choice,
        mixed,
        data=occurrence_data(ledger, account_id=manual.id),
    )
    demo_choice = await choose(cash)
    _, doomed, _ = await make_plan(ledger, choice=demo_choice, data=inputs(cash))
    doomed_bill, _ = await put_occurrence(
        ledger,
        demo_choice,
        doomed,
        data=occurrence_data(ledger, account_id=cash.id),
    )
    manual_choice = await choose(manual)
    kept_insight = of_rule(await refresh_insights(ledger, manual_choice), "data_quality_issue")
    kept_insight = await dismiss(ledger, manual_choice, kept_insight)
    doomed_insight = of_rule(await refresh_insights(ledger, demo_choice), "data_quality_issue")
    doomed_insight = await dismiss(ledger, demo_choice, doomed_insight)

    def observe(*, plan=None, insight=None):
        with migration_engine.connect() as db:
            assert tuple(
                db.execute(
                    text(
                        "SELECT environment,data_mode,project,instance_id FROM infra.environment_guard"
                    )
                ).one()
            ) == ("development", "synthetic", "fincopilot-dev", settings.instance_id)
            assert tuple(
                db.execute(
                    text(
                        "SELECT current_user,rolsuper,rolcreatedb,rolcreaterole,rolreplication,rolbypassrls "
                        "FROM pg_roles WHERE rolname=current_user"
                    )
                ).one()
            ) == ("fincopilot_migrator", False, False, False, False, False)
            assert (
                db.scalar(text("SELECT slug FROM app.tenants WHERE id=:id"), {"id": tenant})
                == "finance-" + tenant.hex
            )
            tables = (
                ("planning_plans", "id", plan),
                ("planning_occurrences", "plan_id", plan),
                ("planning_revisions", "plan_id", plan),
                ("planning_requests", "plan_id", plan),
                ("insights", "id", insight),
                ("insight_history", "insight_id", insight),
                ("insight_requests", "insight_id", insight),
            )
            result = {}
            for table, key, identity in tables:
                where = "tenant_id=:tenant" + (f" AND {key}=:id" if identity is not None else "")
                result[table] = db.scalar(
                    text(
                        "SELECT count(*)||':'||encode(sha256(convert_to(coalesce(jsonb_agg(to_jsonb(x) "
                        "ORDER BY to_jsonb(x)::text)::text,'[]'),'UTF8')),'hex') FROM app."
                        + table
                        + " x WHERE "
                        + where
                    ),
                    {"tenant": tenant, "id": identity},
                )
            return result

    before = observe()
    before_bank = await bank_digest(ledger)
    with pytest.raises(DBAPIError) as rejected:
        async with tenant_transaction(ledger[0], actor) as context:
            assert await context.session.scalar(text("SHOW statement_timeout")) == "1500ms"
            await context.session.scalar(
                text("SELECT app.demo_reset_batch(:id,:instance)"),
                {
                    "id": dataset.dataset_id,
                    "instance": instance,
                },
            )
    assert getattr(rejected.value.orig, "sqlstate", None) == "23514"
    assert observe() == before and await bank_digest(ledger) == before_bank

    # Actual explicit Owner revision removes only the demo account from the
    # mixed plan. Its manual occurrence and full decision history remain.
    _, revised, _ = await make_plan(
        ledger,
        choice=mixed_choice,
        data=inputs(manual),
        identity=mixed.id,
        expected=mixed.revision,
    )
    assert revised.account_ids == (manual.id,) and revised.revision == mixed.revision + 1
    kept = observe(plan=mixed.id, insight=kept_insight.id)
    async with tenant_transaction(ledger[0], actor) as context:
        await reset(context, dataset.dataset_id, instance)
    tracker.pending.pop((tenant, actor.id, dataset.dataset_id))
    assert observe(plan=mixed.id, insight=kept_insight.id) == kept
    removed = observe(plan=doomed.id, insight=doomed_insight.id)
    assert all(value.startswith("0:") for value in removed.values())

    current_choice = await choose(manual)
    async with tenant_transaction(ledger[0], actor) as context:
        current_plan = await planning_inputs.get_plan(context, current_choice, mixed.id)
        current_bill = await planning_inputs.get_occurrence(context, current_choice, manual_bill.id)
        current_insight = await insight_rules.get(context, current_choice, kept_insight.id)
        source = await finance.get_transaction(
            context,
            await resolve_scope(context, "workspace", [cash.source_workspace_id]),
            manual_row.id,
        )
    assert current_plan.account_ids == (manual.id,) and current_bill.id == manual_bill.id
    assert current_insight.state == "dismissed"
    assert source.source_revision == manual_row.source_revision
    assert source.facts.normalized().amount_minor == -1234
    with migration_engine.connect() as db:
        assert (
            db.scalar(
                text("SELECT count(*) FROM app.demo_datasets WHERE tenant_id=:tenant AND id=:id"),
                {"tenant": tenant, "id": dataset.dataset_id},
            )
            == 0
        )
        assert (
            db.scalar(
                text(
                    "SELECT count(*) FROM app.planning_occurrences WHERE tenant_id=:tenant AND id=:id"
                ),
                {"tenant": tenant, "id": doomed_bill.id},
            )
            == 0
        )
        assert (
            db.scalar(
                text("SELECT count(*) FROM app.accounts WHERE tenant_id=:tenant AND id=:id"),
                {"tenant": tenant, "id": cash.id},
            )
            == 0
        )
        assert (
            db.scalar(
                text("SELECT count(*) FROM app.accounts WHERE tenant_id=:tenant AND id=:id"),
                {"tenant": tenant, "id": manual.id},
            )
            == 1
        )
