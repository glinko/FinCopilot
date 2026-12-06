"""Synthetic bridge to actual canonical writers; not a Quiltt ingestion service."""

from dataclasses import replace
from datetime import datetime, timezone
from uuid import uuid4

import pytest
from financial_fixture import tenant_transaction
from fincopilot_api import connection_lifecycle, finance, privacy
from fincopilot_api.tenancy import TenantAccessDenied
from fincopilot_api.workspace_authorization import resolve_scope
from fincopilot_financial_domain.errors import FinancialAccessDenied, FinancialConflict
from fincopilot_financial_domain.models import AccountInput, Allocation, ClassificationInput
from fincopilot_financial_domain.normalization import (
    NormalizationContext,
    RawTransaction,
    SourceScope,
    normalize_page,
)
from sqlalchemy import text
from test_finance import ledger as ledger
from test_financial_tenants import second_tenant as second_tenant

pytestmark = pytest.mark.integration


def input_record(identity="normalized_synthetic", amount="-9007199254740993.01", **changes):
    return RawTransaction(
        **{
            "external_id": identity,
            "external_account_id": "cash",
            "amount": amount,
            "currency": "USD",
            "transaction_date": "2026-11-28",
            "status": "posted",
            "source_sign": "debit_negative",
            "amount_unit": "major",
            "schema_version": "synthetic/common-major-v1",
            **changes,
        }
    )


def source_context(ledger):
    factory, _, _, workspace, _, _, _, connection, account, *_ = ledger
    return NormalizationContext(
        SourceScope(
            workspace.tenant_id,
            workspace.id,
            factory.kw["info"]["namespace_id"],
            connection.id,
            account.id,
            "mock",
            "synthetic",
            "reviewed_fixture",
            "cash",
        ),
        "USD",
        2,
        datetime(2026, 12, 6, 12, tzinfo=timezone.utc),
    )


async def test_exact_correction_keeps_source_history_user_classification_and_allocations(ledger):
    factory, actor, _, personal, *_ = ledger
    (normalized,) = normalize_page(source_context(ledger), [input_record()]).accepted
    async with tenant_transaction(factory, actor) as context:
        scope = await resolve_scope(context, "unified", None)
        first = await finance.import_transaction(
            context, scope, normalized.source.account_id, normalized.external_id, normalized.facts
        )
        await finance.classify(
            context,
            scope,
            first.id,
            1,
            0,
            ClassificationInput("business", "User reviewed", "expense"),
        )
        await finance.finalize_allocations(
            context,
            scope,
            first.id,
            1,
            0,
            (Allocation(personal.id, normalized.facts.normalized(), "personal"),),
        )
    (corrected,) = normalize_page(
        source_context(ledger), [input_record(amount="-9007199254740993.02")]
    ).accepted
    async with tenant_transaction(factory, actor) as context:
        scope = await resolve_scope(context, "unified", None)
        current = await finance.import_transaction(
            context, scope, corrected.source.account_id, corrected.external_id, corrected.facts, 1
        )
        assert current.id == first.id and current.source_revision == 2
        assert current.allocation_state == "needs_review"
        assert current.facts.normalized().amount_minor == -900719925474099302
        assert (
            await context.session.execute(
                text(
                    "SELECT amount_minor FROM app.transaction_versions WHERE transaction_id=:id ORDER BY revision"
                ),
                {"id": first.id},
            )
        ).scalars().all() == [-900719925474099301, -900719925474099302]
        rows = (
            await context.session.execute(
                text(
                    "SELECT category,provenance FROM app.classifications WHERE transaction_id=:id"
                ),
                {"id": first.id},
            )
        ).all()
        assert [tuple(r) for r in rows] == [("User reviewed", "user_confirmed")]
        assert (
            await context.session.execute(
                text("SELECT count(*) FROM app.allocation_sets WHERE transaction_id=:id"),
                {"id": first.id},
            )
        ).scalar_one() == 1
    with pytest.raises(FinancialConflict):
        async with tenant_transaction(factory, actor) as context:
            scope = await resolve_scope(context, "unified", None)
            await finance.import_transaction(
                context,
                scope,
                normalized.source.account_id,
                normalized.external_id,
                normalized.facts,
                1,
            )


async def test_partial_page_does_not_persist_rejected_values_or_claim_complete_history(ledger):
    factory, actor, *_ = ledger
    batch = normalize_page(
        source_context(ledger),
        [
            input_record("valid", "-1.00"),
            input_record("fraction", "-1.001"),
            input_record("unknown_currency", "-1.00", currency=None),
        ],
    )
    assert batch.has_coverage_gap and batch.history_coverage == "unknown"
    assert len(batch.accepted) == 1 and len(batch.quarantine) == 2
    async with tenant_transaction(factory, actor) as context:
        scope = await resolve_scope(context, "unified", None)
        for item in batch.accepted:
            await finance.import_transaction(
                context, scope, item.source.account_id, item.external_id, item.facts
            )
        rows = (
            (
                await context.session.execute(
                    text("SELECT external_id FROM app.transactions WHERE account_id=:id"),
                    {"id": batch.context.source.account_id},
                )
            )
            .scalars()
            .all()
        )
        assert rows == ["valid"]
    # No durable quarantine/checkpoint writer is introduced by this bridge test.


async def test_separate_eur_account_never_becomes_usd_and_no_balance_is_invented(ledger):
    factory, actor, _, workspace, _, _, _, connection, *_ = ledger
    async with tenant_transaction(factory, actor) as context:
        scope = await resolve_scope(context, "unified", None)
        euro = await finance.create_account(
            context,
            scope,
            workspace.id,
            connection.id,
            AccountInput("euro", "Synthetic euro", "EUR", 2),
        )
    source = replace(
        source_context(ledger),
        source=replace(
            source_context(ledger).source, account_id=euro.id, external_account_id="euro"
        ),
        account_currency="EUR",
    )
    (item,) = normalize_page(
        source, [input_record("eur", "-19.95", currency="EUR", external_account_id="euro")]
    ).accepted
    async with tenant_transaction(factory, actor) as context:
        scope = await resolve_scope(context, "unified", None)
        stored = await finance.import_transaction(
            context, scope, item.source.account_id, item.external_id, item.facts
        )
        assert stored.facts.normalized().currency == "EUR"
        assert stored.facts.normalized().amount_minor == -1995
        assert not (
            await context.session.execute(
                text("SELECT id FROM app.balance_snapshots WHERE account_id=:id"), {"id": euro.id}
            )
        ).all()


@pytest.mark.parametrize("change", ["actor", "tenant", "consent", "disconnect", "stale_scope"])
async def test_a_normalized_result_never_grants_access_after_scope_changes(
    ledger, second_tenant, migration_engine, change
):
    factory, actor, stranger, workspace, _, _, _, connection, *_ = ledger
    (item,) = normalize_page(source_context(ledger), [input_record()]).accepted
    async with tenant_transaction(factory, actor) as context:
        original_scope = await resolve_scope(context, "unified", None)
    if change in {"consent", "disconnect"}:
        async with tenant_transaction(factory, actor) as context:
            if change == "consent":
                for consent in await privacy.list_consents(context, limit=100):
                    if consent.workspace_id == workspace.id and consent.purpose == "financial_data":
                        await privacy.revoke(context, consent.id)
            else:
                await connection_lifecycle.disconnect(
                    context,
                    connection.id,
                    connection_lifecycle.LifecycleAction(expected_revision=0, request_id=uuid4()),
                )
    if change == "stale_scope":
        with migration_engine.begin() as db:
            db.execute(
                text(
                    "UPDATE app.tenant_memberships SET version=version+1 WHERE tenant_id=:tenant AND user_id=:actor"
                ),
                {"tenant": workspace.tenant_id, "actor": actor.id},
            )
    selected = second_tenant[0] if change == "tenant" else factory
    user = stranger if change == "actor" else actor
    with pytest.raises((FinancialAccessDenied, TenantAccessDenied)):
        async with tenant_transaction(selected, user) as context:
            scope = (
                original_scope
                if change == "stale_scope"
                else await resolve_scope(context, "unified", None)
            )
            await finance.import_transaction(
                context, scope, item.source.account_id, item.external_id, item.facts
            )
