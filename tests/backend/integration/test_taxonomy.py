"""Actual non-bypass category policies/decisions; no provider calls or bank writes."""

import asyncio
import json
from datetime import timedelta
from uuid import UUID, uuid4

import pytest
from financial_fixture import tenant_transaction
from fincopilot_api import enrichment, finance, privacy, taxonomy
from fincopilot_api.enrichment import EnrichmentResult
from fincopilot_api.workspace_authorization import resolve_scope
from fincopilot_financial_domain.models import ClassificationInput
from fincopilot_financial_domain.taxonomy import V1
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from test_balance_sync import sync_source as sync_source
from test_enrichment import NOW, complete, prepare, store
from test_enrichment import enriched as enriched
from test_finance import facts
from test_initial_sync import ledger as ledger
from test_initial_sync import sandbox as sandbox
from test_initial_sync import second_tenant as second_tenant
from test_initial_sync import source as source
from test_reconciliation import mock_binding as mock_binding
from test_reconciliation import recon_source as recon_source
from test_synthetic_demo import activations as activations
from test_synthetic_demo import config

pytestmark = pytest.mark.integration
SCHEMA = "mock/enrichment-v1"
LABEL = "Synthetic provider category"


@pytest.fixture
async def categorized(enriched, ledger, migration_engine):
    try:
        yield enriched
    finally:
        with migration_engine.begin() as db:
            for table in (
                "category_decisions",
                "category_mapping_entries",
                "category_mapping_releases",
            ):
                db.execute(
                    text(f"DELETE FROM app.{table} WHERE tenant_id=:tenant"),
                    {"tenant": ledger[3].tenant_id},
                )


async def read(ledger, selected):
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        return await taxonomy.effective(context, selected[1].id)


async def confirm(
    ledger, selected, source=1, legacy=0, revision=0, code="expenses.food.dining", key=None
):
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        return await taxonomy.confirm(
            context, selected[1].id, source, legacy, revision, code, key or uuid4()
        )


async def test_catalogue_and_local_projection_never_contact_provider(
    categorized, ledger, monkeypatch
):
    from fincopilot_api.providers.quiltt import QuilttClient

    def forbidden(*args, **kwargs):
        raise AssertionError("Local category read must not contact provider")

    monkeypatch.setattr(QuilttClient, "__init__", forbidden)
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        catalog = await taxonomy.catalogue(context)
        assert {c["code"] for c in catalog["categories"]} == {c.code for c in V1}
    assert (await read(ledger, categorized)).state == "unknown"
    assert (await read(ledger, categorized)).category_code == "uncategorized"


async def test_mapping_releases_exact_unknown_late_and_explicit_retraction(
    categorized, ledger, migration_engine
):
    scope = await prepare(ledger, categorized)
    await store(ledger, scope, complete())
    assert (await read(ledger, categorized)).state == "unmapped"
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        key = uuid4()
        release = await taxonomy.publish_mapping(
            context, categorized[0], SCHEMA, 0, {LABEL: "expenses.food.dining"}, key
        )
        assert (
            await taxonomy.publish_mapping(
                context, categorized[0], SCHEMA, 0, {LABEL: "expenses.food.dining"}, key
            )
            == release
        )
    assert (await read(ledger, categorized)).category_code == "expenses.food.dining"
    await store(
        ledger,
        scope,
        EnrichmentResult(
            status="partial", category="Older late result", observed_at=NOW - timedelta(days=1)
        ),
    )
    assert (await read(ledger, categorized)).category_code == "expenses.food.dining"
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        await taxonomy.publish_mapping(
            context, categorized[0], SCHEMA, 1, {LABEL: "expenses.software"}, uuid4()
        )
    assert (await read(ledger, categorized)).category_code == "expenses.software"
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        await taxonomy.publish_mapping(context, categorized[0], SCHEMA, 2, {}, uuid4())
    assert (await read(ledger, categorized)).state == "unmapped"
    with migration_engine.connect() as db:
        assert (
            db.execute(
                text("SELECT count(*) FROM app.category_mapping_releases WHERE binding_id=:id"),
                {"id": categorized[0]},
            ).scalar_one()
            == 3
        )
        assert (
            db.execute(
                text("SELECT count(*) FROM app.category_mapping_entries WHERE binding_id=:id"),
                {"id": categorized[0]},
            ).scalar_one()
            == 2
        )


async def test_category_only_confirmation_conflict_and_owner_correction_preserve_dimensions(
    categorized, ledger
):
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        await finance.classify(
            context,
            await resolve_scope(context, "unified", None),
            categorized[1].id,
            1,
            0,
            ClassificationInput("business", "Original label", "expense", "candidate"),
        )
    choice = await confirm(ledger, categorized, legacy=1, code="expenses.equipment")
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        snapshot = await taxonomy.snapshot(context, categorized[1].id)
        assert snapshot["classification_revision"] == 1 and snapshot["category_revision"] == 1
        assert (
            await taxonomy.effective(context, categorized[1].id)
        ).category_code == "expenses.equipment"
        row = (
            await context.session.execute(
                text(
                    "SELECT purpose,category,economic_type,tax_review_status,source_revision FROM app.classifications WHERE transaction_id=:id"
                ),
                {"id": categorized[1].id},
            )
        ).one()
        assert row == ("business", "Original label", "expense", "candidate", 1)
        await finance.classify(
            context,
            await resolve_scope(context, "unified", None),
            categorized[1].id,
            1,
            1,
            ClassificationInput("business", "Original label", "expense", "candidate"),
        )
    assert (await read(ledger, categorized)).state == "conflict"
    await confirm(ledger, categorized, legacy=2, revision=1, code="expenses.office")
    assert (await read(ledger, categorized)).category_code == "expenses.office"
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        history = await taxonomy.history(context, categorized[1].id)
        assert len(history) == 2 and UUID(history[1]["id"]) == choice
        bank = await finance.get_transaction(
            context, await resolve_scope(context, "unified", None), categorized[1].id
        )
        assert bank.facts == categorized[1].facts and bank.classification_revision == 2


async def test_bank_change_requires_category_review_without_reconfirming_other_dimensions(
    categorized, ledger
):
    await confirm(ledger, categorized)
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        await finance.import_transaction(
            context,
            await resolve_scope(context, "unified", None),
            ledger[8].id,
            "synthetic-enrichment",
            facts(-2000),
            expected_source_revision=1,
        )
    result = await read(ledger, categorized)
    assert (
        result.confirmed
        and result.needs_review
        and result.decision_source_revision == 1
        and result.source_revision == 2
    )
    with pytest.raises(DBAPIError) as error:
        await confirm(ledger, categorized, revision=1)
    assert error.value.orig.sqlstate == "40001"
    await confirm(ledger, categorized, source=2, revision=1)
    assert not (await read(ledger, categorized)).needs_review


async def test_concurrent_replay_and_competing_owner_decisions(categorized, ledger):
    key = uuid4()
    a, b = await asyncio.gather(
        confirm(ledger, categorized, key=key), confirm(ledger, categorized, key=key)
    )
    assert a == b
    values = await asyncio.gather(
        confirm(ledger, categorized, revision=1),
        confirm(ledger, categorized, revision=1, code="expenses.office"),
        return_exceptions=True,
    )
    assert sum(isinstance(v, UUID) for v in values) == 1
    errors = [v for v in values if isinstance(v, DBAPIError)]
    assert len(errors) == 1 and errors[0].orig.sqlstate == "40001"


@pytest.mark.parametrize("operation", ["snapshot", "history", "confirm", "mapping"])
async def test_owner_cross_tenant_and_consent_denials(
    categorized, ledger, second_tenant, operation
):
    async def run(factory, actor):
        async with tenant_transaction(factory, actor) as context:
            if operation == "snapshot":
                await taxonomy.snapshot(context, categorized[1].id)
            elif operation == "history":
                await taxonomy.history(context, categorized[1].id)
            elif operation == "confirm":
                await taxonomy.confirm(
                    context, categorized[1].id, 1, 0, 0, "expenses.office", uuid4()
                )
            else:
                await taxonomy.publish_mapping(context, categorized[0], SCHEMA, 0, {}, uuid4())

    for factory, actor in [(ledger[0], ledger[2]), (second_tenant[0], ledger[1])]:
        with pytest.raises(DBAPIError) as error:
            await run(factory, actor)
        assert error.value.orig.sqlstate == "42501"
    scope = await prepare(ledger, categorized)
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        await privacy.revoke(context, UUID(str(scope.proof["source"]["consent"])))
    with pytest.raises(DBAPIError) as error:
        await run(ledger[0], ledger[1])
    assert error.value.orig.sqlstate == "42501"


@pytest.mark.parametrize("invalid", ["code", "schema", "shape"])
async def test_actual_fixed_mapping_writer_rejects_invalid_input_atomically(
    categorized, ledger, migration_engine, invalid
):
    entries = {LABEL: "invalid"} if invalid == "code" else [] if invalid == "shape" else {}
    with pytest.raises(DBAPIError) as error:
        async with tenant_transaction(ledger[0], ledger[1]) as context:
            await context.session.scalar(
                text(
                    "SELECT app.taxonomy_publish_mapping(:binding,:schema,0,CAST(:entries AS jsonb),:key)"
                ),
                {
                    "binding": categorized[0],
                    "schema": "unknown-schema" if invalid == "schema" else SCHEMA,
                    "entries": json.dumps(entries),
                    "key": uuid4(),
                },
            )
    assert error.value.orig.sqlstate == "23514"
    with migration_engine.connect() as db:
        assert (
            db.execute(
                text("SELECT count(*) FROM app.category_mapping_releases WHERE binding_id=:id"),
                {"id": categorized[0]},
            ).scalar_one()
            == 0
        )


async def test_private_tables_and_stale_mapping_cas(categorized, ledger):
    for table in (
        "category_taxonomy",
        "category_mapping_releases",
        "category_mapping_entries",
        "category_decisions",
    ):
        for command in ("SELECT * FROM", "DELETE FROM"):
            with pytest.raises(DBAPIError) as error:
                async with tenant_transaction(ledger[0], ledger[1]) as context:
                    await context.session.execute(text(f"{command} app.{table}"))
            assert error.value.orig.sqlstate == "42501"
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        await taxonomy.publish_mapping(context, categorized[0], SCHEMA, 0, {}, uuid4())
    with pytest.raises(DBAPIError) as error:
        async with tenant_transaction(ledger[0], ledger[1]) as context:
            await taxonomy.publish_mapping(context, categorized[0], SCHEMA, 0, {}, uuid4())
    assert error.value.orig.sqlstate == "40001"


async def test_authorized_synthetic_reset_erases_only_its_category_derivatives(
    ledger, activations, migration_engine
):
    receipt = await activations.create(ledger[1], config())
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        row = (
            await context.session.execute(
                text(
                    "SELECT t.id,t.source_revision,t.classification_revision FROM app.transactions t JOIN app.accounts a ON a.tenant_id=t.tenant_id AND a.id=t.account_id JOIN app.demo_resources r ON r.tenant_id=a.tenant_id AND r.connection_id=a.connection_id WHERE r.dataset_id=:id ORDER BY t.id LIMIT 1"
                ),
                {"id": receipt.dataset_id},
            )
        ).one()
        await taxonomy.confirm(
            context,
            row.id,
            row.source_revision,
            row.classification_revision,
            0,
            "uncategorized",
            uuid4(),
        )
    await activations.remove(ledger[1], receipt)
    with migration_engine.connect() as db:
        assert (
            db.execute(
                text("SELECT count(*) FROM app.category_decisions WHERE transaction_id=:id"),
                {"id": row.id},
            ).scalar_one()
            == 0
        )
        assert (
            db.execute(
                text("SELECT count(*) FROM app.accounts WHERE id=:id"), {"id": ledger[8].id}
            ).scalar_one()
            == 1
        )


async def test_newest_usable_observation_is_not_hidden_by_more_than_one_history_page(
    categorized, ledger
):
    scope = await prepare(ledger, categorized)
    await store(ledger, scope, complete())
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        await taxonomy.publish_mapping(
            context, categorized[0], SCHEMA, 0, {LABEL: "expenses.food.dining"}, uuid4()
        )
        for index in range(101):
            await enrichment.commit(
                context,
                scope,
                EnrichmentResult(status="pending", observed_at=NOW + timedelta(seconds=index)),
                NOW,
            )
    assert (await read(ledger, categorized)).category_code == "expenses.food.dining"
