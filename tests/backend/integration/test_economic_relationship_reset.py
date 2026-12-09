"""Finite regression for the existing atomic demo reset, not a load benchmark."""

from datetime import date
from uuid import uuid4

import pytest
from financial_fixture import tenant_transaction
from fincopilot_api import economic_relationships as economic
from fincopilot_api import finance
from fincopilot_api.settings import load_settings
from fincopilot_api.synthetic.contracts import DatasetConfig
from fincopilot_api.synthetic.service import reset
from fincopilot_api.workspace_authorization import resolve_scope
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from test_economic_relationship_invariants import economic_ledger as economic_ledger
from test_economic_relationship_invariants import proposal
from test_finance import imported
from test_finance import ledger as ledger
from test_synthetic_demo import activations as activations

pytestmark = pytest.mark.integration


async def test_demo_reset_batches_economic_children_atomically_and_preserves_other_provenance(
    economic_ledger, activations, migration_engine
):
    ledger = economic_ledger
    keeper_purchase = await imported(ledger, "economic-reset-surviving-purchase", -7777)
    keeper_refund = await imported(ledger, "economic-reset-surviving-refund", 777)
    keeper = await proposal(ledger, keeper_purchase, keeper_refund, 777)
    dataset = await activations.create(
        ledger[1], DatasetConfig("salaried", 1, 20413, date(2026, 12, 4))
    )
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        scope = await resolve_scope(context, "unified", list(dataset.workspace_ids))
        assert dataset.transaction_count <= 100
        records = await finance.list_transactions(context, scope, limit=100)
        assert len(records) == dataset.transaction_count
        # UUID order is random. This reset test requires a compatible posted
        # pair, never an explicitly removed scenario or a different currency.
        purchase = next(
            row
            for row in records
            if row.facts.status == "posted"
            and row.facts.normalized().amount_minor < 0
            and row.facts.normalized().currency == "USD"
        )
        credit = next(
            row
            for row in records
            if row.facts.status == "posted"
            and row.facts.normalized().amount_minor > 0
            and row.facts.normalized().currency == purchase.facts.normalized().currency
        )
        proof = await economic.snapshot(context, scope, purchase.id, credit.id)
        draft = economic.RelationshipDraft(
            kind="owner_transfer_candidate",
            source_id=purchase.id,
            target_id=credit.id,
            matched_amount_minor="1",
            currency=purchase.facts.normalized().currency,
            evidence_revision=proof.evidence_revision,
        )
        relationships = [await economic.propose(context, scope, draft, uuid4()) for _ in range(130)]
        assert len({row.id for row in relationships}) == 1
        selected = relationships[0]

    def counts():
        with migration_engine.connect() as db:
            return tuple(
                db.scalar(
                    text(f"SELECT count(*) FROM app.{table} WHERE relationship_id=:id"),
                    {"id": selected.id},
                )
                for table in ("economic_relationship_requests", "economic_relationship_history")
            )

    assert counts() == (130, 1)
    with pytest.raises(DBAPIError) as failure:
        async with tenant_transaction(ledger[0], ledger[1]) as context:
            assert await context.session.scalar(text("SHOW statement_timeout")) == "1500ms"
            assert (
                await context.session.scalar(
                    text("SELECT app.demo_reset_batch(:id,:instance)"),
                    {"id": dataset.dataset_id, "instance": load_settings().instance_id},
                )
                == 128
            )
            # No finalizer: the existing deferred guard must reject COMMIT and
            # restore the real child receipts alongside the original dataset.
    assert getattr(failure.value.orig, "sqlstate", None) == "23514"
    assert counts() == (130, 1)
    with migration_engine.connect() as db:
        assert db.scalar(text("SELECT count(*) FROM app.demo_reset_batches")) == 0
        assert (
            db.scalar(
                text(
                    "SELECT count(*) FROM app.transactions WHERE source_workspace_id=ANY(CAST(:ids AS uuid[]))"
                ),
                {"ids": list(dataset.workspace_ids)},
            )
            == dataset.transaction_count
        )
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        parameters = {"id": dataset.dataset_id, "instance": load_settings().instance_id}
        assert (
            await context.session.scalar(
                text("SELECT app.demo_reset_batch(:id,:instance)"), parameters
            )
            == 128
        )
        assert (
            await context.session.scalar(
                text("SELECT app.demo_reset_batch(:id,:instance)"), parameters
            )
            == 2
        )
        await reset(context, dataset.dataset_id, load_settings().instance_id)
    activations.pending.pop((ledger[3].tenant_id, ledger[1].id, dataset.dataset_id))
    assert counts() == (0, 0)
    with migration_engine.connect() as db:
        assert db.scalar(text("SELECT count(*) FROM app.demo_reset_batches")) == 0
        assert (
            db.scalar(
                text("SELECT count(*) FROM app.demo_datasets WHERE id=:id"),
                {"id": dataset.dataset_id},
            )
            == 0
        )
        assert (
            db.scalar(
                text("SELECT count(*) FROM app.economic_relationships WHERE id=:id"),
                {"id": selected.id},
            )
            == 0
        )
        assert (
            db.scalar(
                text("SELECT count(*) FROM app.economic_relationships WHERE id=:id"),
                {"id": keeper.id},
            )
            == 1
        )
        for survivor in (keeper_purchase, keeper_refund):
            assert (
                db.scalar(
                    text(
                        "SELECT amount_minor FROM app.transaction_versions WHERE transaction_id=:id"
                    ),
                    {"id": survivor.id},
                )
                == survivor.facts.normalized().amount_minor
            )
