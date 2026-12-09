"""Bounded real derived-child reset/rollback regression, not a load benchmark."""

from datetime import date, datetime, timezone
from uuid import uuid4

import pytest
from financial_fixture import tenant_transaction
from fincopilot_api import analytics_scope, finance, recurring_series
from fincopilot_api.settings import load_migration_settings, load_settings
from fincopilot_api.synthetic.contracts import DatasetConfig
from fincopilot_api.synthetic.service import reset
from fincopilot_api.workspace_authorization import resolve_scope
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from test_recurring_series import contribution_ledger as contribution_ledger
from test_recurring_series import current, refresh, review, seed, selected
from test_recurring_series import economic_ledger as economic_ledger
from test_recurring_series import ledger as ledger
from test_recurring_series import recurring_ledger as recurring_ledger
from test_synthetic_demo import activations as activations
from test_transfer_matching import manual_type, write

pytestmark = pytest.mark.integration


async def test_demo_reset_drains_recurring_children_atomically_and_preserves_other_namespace(
    recurring_ledger, activations, migration_engine
):
    ledger = recurring_ledger
    tenant = ledger[3].tenant_id
    assert tenant == ledger[0].kw["info"]["tenant_id"]
    settings = load_migration_settings()
    instance = load_settings().instance_id
    keeper_rows = await seed(ledger, prefix="recurring-reset-retained")
    keeper_choice = await selected(ledger)
    keeper = (await refresh(ledger, keeper_choice)).items[0]
    keeper = await review(ledger, keeper_choice, keeper, amount_minor="1701")
    dataset = await activations.create(
        ledger[1], DatasetConfig("salaried", 1, 21038, date(2026, 12, 4))
    )
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        scope = await resolve_scope(context, "unified", list(dataset.workspace_ids))
        accounts = await finance.list_accounts(context, scope, limit=100)
    cash = next(
        row
        for row in accounts
        if row.details.currency == "USD" and row.details.account_type == "checking"
    )
    added = []
    for month in (8, 9, 10):
        row = await write(
            ledger,
            f"recurring-reset-demo-{month}",
            -1599,
            target=cash,
            transaction_date=date(2026, month, 12),
            merchant_name="Independent registered demo subscription",
        )
        await manual_type(ledger, row, "expense")
        added.append(row)
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        choice = await analytics_scope.select_owner(
            context,
            analytics_scope.AnalyticsQuery(
                view="unified",
                workspace_ids=(cash.source_workspace_id,),
                account_ids=(cash.id,),
                start=date(2026, 8, 1),
                end_exclusive=date(2026, 11, 1),
                currency="USD",
            ),
        )
        actual = await recurring_series.refresh(
            context,
            choice,
            datetime(2026, 11, 1, 12, tzinfo=timezone.utc),
            reporting_date=date(2026, 11, 1),
        )
    assert len(actual.items) == len(actual.detection.candidates) == 1
    assert actual.detection.candidates[0].cadence == "monthly"
    assert set(actual.detection.candidates[0].transaction_ids) == {row.id for row in added}
    series = await review(ledger, choice, actual.items[0])
    # Real explicit Owner requests cross the128-row batch bound. No fixture SQL
    # fabricates a candidate, immutable history record or request receipt.
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        for index in range(130):
            series = await recurring_series.review(
                context,
                choice,
                series.id,
                recurring_series.SeriesReview(
                    expected_revision=series.revision,
                    evidence_revision=series.current_evidence_revision,
                    request_id=uuid4(),
                    state="paused" if index % 2 == 0 else "confirmed",
                    confirmed=True,
                ),
            )

    def observe(identity):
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
                db.scalar(text("SELECT slug FROM app.tenants WHERE id=:tenant"), {"tenant": tenant})
                == "finance-" + tenant.hex
            )
            return tuple(
                db.scalar(
                    text(
                        f"SELECT count(*) FROM app.{table} WHERE tenant_id=:tenant AND {column}=:id"
                    ),
                    {"tenant": tenant, "id": identity},
                )
                for table, column in (
                    ("recurring_requests", "series_id"),
                    ("recurring_history", "series_id"),
                    ("recurring_series", "id"),
                )
            )

    assert observe(series.id) == (131, 132, 1)
    assert observe(keeper.id) == (1, 2, 1)
    with migration_engine.connect() as db:
        # Actual registered provenance distinguishes the same Owner's unrelated
        # source. Attribution or merely sharing an Owner cannot widen reset.
        demo_namespace = db.scalar(
            text(
                "SELECT namespace_id FROM app.demo_datasets WHERE tenant_id=:tenant AND id=:id AND owner_user_id=:owner"
            ),
            {"tenant": tenant, "id": dataset.dataset_id, "owner": ledger[1].id},
        )
        assert demo_namespace is not None and demo_namespace != ledger[0].kw["info"]["namespace_id"]
        assert (
            db.scalar(
                text(
                    "SELECT c.provider_namespace_id FROM app.accounts a JOIN app.connections c ON c.tenant_id=a.tenant_id AND c.id=a.connection_id WHERE a.tenant_id=:tenant AND a.id=:id"
                ),
                {"tenant": tenant, "id": cash.id},
            )
            == demo_namespace
        )
        assert (
            db.scalar(
                text(
                    "SELECT count(*) FROM app.demo_resources WHERE tenant_id=:tenant AND dataset_id=:dataset AND connection_id=:connection"
                ),
                {"tenant": tenant, "dataset": dataset.dataset_id, "connection": cash.connection_id},
            )
            == 1
        )
        before_sources = db.scalar(
            text(
                "SELECT count(*) FROM app.transactions WHERE tenant_id=:tenant AND source_workspace_id=ANY(CAST(:ids AS uuid[]))"
            ),
            {"tenant": tenant, "ids": list(dataset.workspace_ids)},
        )
        assert before_sources == dataset.transaction_count + 3
    with pytest.raises(DBAPIError) as failed:
        async with tenant_transaction(ledger[0], ledger[1]) as context:
            assert await context.session.scalar(text("SHOW statement_timeout")) == "1500ms"
            assert (
                await context.session.scalar(
                    text("SELECT app.demo_reset_batch(:id,:instance)"),
                    {"id": dataset.dataset_id, "instance": instance},
                )
                == 128
            )
            # Deliberately omit finalization: COMMIT must reject and roll back
            # the batch instead of leaving partially deleted recurring history.
    assert getattr(failed.value.orig, "sqlstate", None) == "23514"
    assert observe(series.id) == (131, 132, 1)
    assert observe(keeper.id) == (1, 2, 1)
    with migration_engine.connect() as db:
        assert (
            db.scalar(
                text(
                    "SELECT count(*) FROM app.demo_reset_batches WHERE tenant_id=:tenant AND dataset_id=:id"
                ),
                {"tenant": tenant, "id": dataset.dataset_id},
            )
            == 0
        )
        assert (
            db.scalar(
                text(
                    "SELECT count(*) FROM app.transactions WHERE tenant_id=:tenant AND source_workspace_id=ANY(CAST(:ids AS uuid[]))"
                ),
                {"tenant": tenant, "ids": list(dataset.workspace_ids)},
            )
            == before_sources
        )
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        await reset(context, dataset.dataset_id, instance)
    activations.pending.pop((tenant, ledger[1].id, dataset.dataset_id))
    assert observe(series.id) == (0, 0, 0)
    assert observe(keeper.id) == (1, 2, 1)
    retained = await current(ledger, keeper_choice, keeper.id)
    assert retained.state == "confirmed" and retained.override == keeper.override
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
                    "SELECT count(*) FROM app.transactions WHERE tenant_id=:tenant AND source_workspace_id=ANY(CAST(:ids AS uuid[]))"
                ),
                {"tenant": tenant, "ids": list(dataset.workspace_ids)},
            )
            == 0
        )
        for row in keeper_rows:
            assert (
                db.scalar(
                    text(
                        "SELECT amount_minor FROM app.transaction_versions WHERE tenant_id=:tenant AND transaction_id=:id"
                    ),
                    {"tenant": tenant, "id": row.id},
                )
                == -1599
            )
