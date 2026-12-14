"""Actual fixed-budget reset, deferred completion and whole-savepoint rollback."""

from datetime import date

import pytest
from financial_fixture import tenant_transaction
from fincopilot_api.settings import load_settings
from fincopilot_api.synthetic.contracts import DatasetConfig
from fincopilot_api.synthetic.service import reset
from fincopilot_financial_domain.errors import FinancialValidation
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from test_finance import ledger as ledger
from test_synthetic_demo import activations as activations

pytestmark = pytest.mark.integration


def fingerprints(engine, tenant):
    with engine.connect() as db:
        return {
            table: db.scalar(
                text(
                    f"SELECT md5(coalesce(jsonb_agg(to_jsonb(x) ORDER BY {order})::text,'[]')) FROM app.{table} x WHERE tenant_id=:tenant"
                ),
                {"tenant": tenant},
            )
            for table, order in (
                ("transactions", "id"),
                ("transaction_versions", "id"),
                ("event_outbox", "id"),
                ("demo_datasets", "id"),
                ("event_streams", "aggregate_type,aggregate_id"),
            )
        }


async def test_batch_cannot_commit_partial_reset_and_cannot_read_private_marker(
    ledger, activations, migration_engine
):
    receipt = await activations.create(
        ledger[1], DatasetConfig("multiple_businesses", 12, 18011, date(2026, 12, 4))
    )
    assert receipt.transaction_count > 256
    before = fingerprints(migration_engine, ledger[3].tenant_id)
    with pytest.raises(DBAPIError) as failure:
        async with tenant_transaction(ledger[0], ledger[1]) as context:
            assert await context.session.scalar(text("SHOW statement_timeout")) == "1500ms"
            assert (
                await context.session.scalar(
                    text(
                        "SELECT has_table_privilege(current_user,'app.demo_reset_batches','SELECT,DELETE,UPDATE,INSERT')"
                    )
                )
                is False
            )
            assert (
                await context.session.scalar(
                    text(
                        "SELECT has_function_privilege(current_user,'app.demo_reset_batch_pre_economic(uuid,text)','EXECUTE')"
                    )
                )
                is False
            )
            assert (
                await context.session.scalar(
                    text("SELECT app.demo_reset_batch(:id,:instance)"),
                    {"id": receipt.dataset_id, "instance": load_settings().instance_id},
                )
                == 32
            )
            # No finalizer: the deferred database constraint must reject COMMIT.
    assert failure.value.orig.sqlstate == "23514"
    assert fingerprints(migration_engine, ledger[3].tenant_id) == before
    with migration_engine.connect() as db:
        assert db.scalar(text("SELECT count(*) FROM app.demo_reset_batches")) == 0


async def test_finalizer_sql_failure_rolls_back_all_batches_inside_live_outer_transaction(
    ledger, activations, migration_engine, monkeypatch
):
    receipt = await activations.create(
        ledger[1], DatasetConfig("multiple_businesses", 12, 18012, date(2026, 12, 4))
    )
    assert receipt.transaction_count > 256
    before = fingerprints(migration_engine, ledger[3].tenant_id)
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        original = context.session.execute
        batches = []

        async def injected(statement, *args, **kwargs):
            sql = str(statement)
            if sql.startswith("SELECT app.demo_reset_batch("):
                batches.append(1)
            if sql.startswith("SELECT app.demo_reset("):
                assert len(batches) >= 3
                # A real SQL failure after completed deletes; not a mocked result.
                return await original(text("SELECT CAST('synthetic-invalid-integer' AS integer)"))
            return await original(statement, *args, **kwargs)

        with monkeypatch.context() as patch:
            patch.setattr(context.session, "execute", injected)
            with pytest.raises(FinancialValidation):
                await reset(context, receipt.dataset_id, load_settings().instance_id)
        # Catching the service failure must still permit this outer COMMIT.
        assert (await context.session.execute(text("SELECT 1"))).scalar_one() == 1
        assert (
            await context.session.scalar(
                text(
                    "SELECT count(*) FROM app.transactions WHERE source_workspace_id=ANY(CAST(:ids AS uuid[]))"
                ),
                {"ids": list(receipt.workspace_ids)},
            )
            == receipt.transaction_count
        )
    assert fingerprints(migration_engine, ledger[3].tenant_id) == before
    await activations.remove(ledger[1], receipt)
    with migration_engine.connect() as db:
        assert db.scalar(text("SELECT count(*) FROM app.demo_reset_batches")) == 0
