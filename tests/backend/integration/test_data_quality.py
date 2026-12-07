"""Actual restricted DB quality reads, source locking and no provider requests."""

import asyncio
from dataclasses import replace
from datetime import date, datetime, timedelta, timezone
from uuid import uuid4

import pytest
from fastapi import HTTPException
from financial_fixture import tenant_transaction
from fincopilot_api import data_quality, finance, privacy, taxonomy
from fincopilot_api.workspace_authorization import resolve_scope
from fincopilot_financial_domain.errors import FinancialAccessDenied, FinancialConflict
from fincopilot_financial_domain.models import (
    AccountInput,
    Allocation,
    BalanceInput,
    ClassificationInput,
)
from fincopilot_financial_domain.money import Money
from fincopilot_financial_domain.quality import Policy, Request
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from test_balance_sync import sync_source as sync_source
from test_connection_lifecycle import source as source
from test_enrichment import complete, prepare, store
from test_enrichment import enriched as enriched
from test_finance import facts, imported
from test_finance import ledger as ledger
from test_financial_tenants import second_tenant as second_tenant
from test_reconciliation import mock_binding as mock_binding
from test_reconciliation import recon_source as recon_source
from test_sandbox_connector import sandbox as sandbox
from test_workers import service as service

pytestmark = pytest.mark.integration
NOW = datetime(2026, 12, 7, 12, tzinfo=timezone.utc)
POLICY = Policy("synthetic-quality-1", timedelta(hours=24), timedelta(hours=48))
REQUEST = Request(date(2026, 11, 1), date(2026, 12, 7), NOW, "spending_breakdown")


async def evaluate(ledger, request=REQUEST, policy=POLICY, factory=None, actor=None):
    async with tenant_transaction(factory or ledger[0], actor or ledger[1]) as context:
        scope = await resolve_scope(context, "unified", None)
        return await data_quality.evaluate(context, scope, request, policy)


async def balance(ledger, when=NOW, amount=0, reference=None, account=None):
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        await finance.record_balance(
            context,
            await resolve_scope(context, "unified", None),
            account or ledger[8].id,
            reference or uuid4().hex,
            BalanceInput(
                None if amount is None else Money(amount, "USD", 2), None, observed_at=when
            ),
        )


async def test_local_success_and_empty_history_are_not_bank_completeness(ledger):
    await imported(ledger)
    await balance(ledger)
    result = await evaluate(ledger)
    assert result.status == "unknown"
    assert len(result.accounts) == 2 and len(result.groups) == 1
    metrics = dict(result.groups[0].metrics)
    assert metrics["canonical_records"].denominator == 1
    assert metrics["enrichment_aligned"].ratio is None
    account = next(a for a in result.accounts if a.account_id == ledger[8].id)
    assert account.evidence.local_ingestion_at is not None
    assert account.evidence.last_transaction_date == date(2026, 11, 25)
    assert (
        account.evidence.source_synced_at is None and account.evidence.history_status == "unknown"
    )
    assert account.evidence.balance_present  # A real zero remains known, not absent.
    empty = await evaluate(ledger, replace(REQUEST, start=date(2026, 12, 1)))
    assert (
        empty.status == "unknown"
        and dict(empty.groups[0].metrics)["canonical_records"].ratio is None
    )


@pytest.mark.parametrize("when", [None, NOW - timedelta(days=3), NOW + timedelta(days=1)])
async def test_missing_stale_future_balance_never_uses_local_recording_time(ledger, when):
    await balance(ledger, when)
    result = await evaluate(ledger, replace(REQUEST, capability="safe_to_spend"))
    assert result.status in {"unknown", "not_ready"}
    assert dict(result.groups[0].metrics)["recent_balances"].numerator == 0
    assert "fresh_known_balances" in result.groups[0].missing_requirements


async def test_newer_unknown_balance_never_backfills_old_value(ledger):
    await balance(ledger, NOW - timedelta(hours=1), 999)
    await balance(ledger, NOW, None)
    result = await evaluate(ledger, replace(REQUEST, capability="account_overview"))
    account = next(a for a in result.accounts if a.account_id == ledger[8].id)
    assert account.evidence.balance_as_of == NOW and account.evidence.balance_present is False


async def test_zero_available_is_known_and_credit_capacity_is_never_cash(ledger):
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        scope = await resolve_scope(context, "unified", None)
        await finance.record_balance(
            context,
            scope,
            ledger[8].id,
            "zero-cash",
            BalanceInput(
                Money(0, "USD", 2), Money(0, "USD", 2), observed_at=NOW - timedelta(seconds=1)
            ),
        )
        await finance.record_balance(
            context,
            scope,
            ledger[9].id,
            "credit",
            BalanceInput(
                Money(2500, "USD", 2),
                None,
                Money(100000, "USD", 2),
                Money(97500, "USD", 2),
                observed_at=NOW,
            ),
        )
    result = await evaluate(ledger, replace(REQUEST, capability="account_overview"))
    accounts = {row.account_id: row.evidence for row in result.accounts}
    assert (
        accounts[ledger[8].id].available_cash_present
        and accounts[ledger[8].id].balance_kind == "cash"
    )
    assert (
        not accounts[ledger[9].id].available_cash_present
        and accounts[ledger[9].id].balance_kind == "debt"
    )
    assert dict(result.groups[0].metrics)["known_available_cash"].denominator == 1
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        await finance.record_balance(
            context,
            await resolve_scope(context, "unified", None),
            ledger[8].id,
            "unknown-cash",
            BalanceInput(Money(1, "USD", 2), None, observed_at=NOW),
        )
    result = await evaluate(ledger, replace(REQUEST, capability="safe_to_spend"))
    assert (
        result.status == "not_ready"
        and "known_available_cash_not_credit" in result.groups[0].missing_requirements
    )


async def test_current_confirmed_categories_and_purposes_use_posted_period_denominator(
    ledger, migration_engine
):
    tx = await imported(ledger)
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        scope = await resolve_scope(context, "unified", None)
        await finance.classify(
            context, scope, tx.id, 1, 0, ClassificationInput("personal", None, "expense")
        )
        await finance.finalize_allocations(
            context, scope, tx.id, 1, 0, (Allocation(ledger[3].id, Money(-120000, "USD", 2)),)
        )
        await taxonomy.confirm(context, tx.id, 1, 1, 0, "expenses.food", uuid4())
        for status in ("pending", "removed"):
            await finance.import_transaction(
                context, scope, ledger[8].id, status, replace(facts(), status=status), 0
            )
    before = state(migration_engine, ledger)
    result = await evaluate(ledger)
    m = dict(result.groups[0].metrics)
    assert m["canonical_records"].denominator == 1
    assert m["categorized"].numerator == m["attributed"].numerator == m["allocated"].numerator == 1
    assert state(migration_engine, ledger) == before


def state(engine, ledger):
    with engine.connect() as db:
        return {
            table: db.execute(
                text(
                    f"SELECT COALESCE(jsonb_agg(to_jsonb(x) ORDER BY id),'[]') FROM app.{table} x WHERE tenant_id=:tenant"
                ),
                {"tenant": ledger[3].tenant_id},
            ).scalar_one()
            for table in (
                "transactions",
                "transaction_versions",
                "balance_snapshots",
                "classifications",
                "event_outbox",
            )
        }


async def test_currencies_are_separate_and_never_aggregated(ledger):
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        scope = await resolve_scope(context, "unified", None)
        eur = await finance.create_account(
            context,
            scope,
            ledger[3].id,
            ledger[7].id,
            AccountInput("eur", "Synthetic euro", "EUR", 2),
        )
        await finance.import_transaction(context, scope, eur.id, "eur-tx", facts(currency="EUR"), 0)
    await imported(ledger)
    result = await evaluate(ledger)
    assert {(g.currency, g.exponent) for g in result.groups} == {("USD", 2), ("EUR", 2)}
    assert all(dict(g.metrics)["canonical_records"].denominator == 1 for g in result.groups)
    assert result.warnings == ("separate_currency_groups",)


async def test_scope_bounds_are_sample_flags_not_fabricated_complete_denominators(ledger):
    for i in range(102):
        await imported(ledger, external="quality-sample-" + str(i))
    result = await evaluate(ledger)
    assert result.records_truncated and result.status == "unknown"
    assert dict(result.groups[0].metrics)["canonical_records"].denominator == 100
    assert "complete_selected_scope" in result.groups[0].missing_requirements


async def test_hidden_same_tenant_accounts_are_filtered_before_limits_and_counts(ledger):
    before = await evaluate(ledger)
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        consent = await privacy.grant(
            context, ledger[4].id, "financial_data", privacy.POLICY_VERSION
        )
        scope = await resolve_scope(context, "unified", None)
        connection = await finance.create_connection(
            context,
            scope,
            ledger[4].id,
            "hidden",
            namespace_id=ledger[0].kw["info"]["namespace_id"],
        )
        for i in range(27):
            await finance.create_account(
                context,
                scope,
                ledger[4].id,
                connection.id,
                AccountInput("hidden-" + str(i), "Synthetic hidden", "USD", 2),
            )
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        await privacy.revoke(context, consent.id)
    after = await evaluate(ledger)
    assert after == before and not after.accounts_truncated


async def test_authorized_account_overflow_is_explicit_not_a_total_bank_count(ledger):
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        scope = await resolve_scope(context, "unified", None)
        for i in range(25):
            await finance.create_account(
                context,
                scope,
                ledger[3].id,
                ledger[7].id,
                AccountInput("scope-" + str(i), "Synthetic visible", "USD", 2),
            )
    result = await evaluate(ledger)
    assert len(result.accounts) == 25 and result.accounts_truncated and result.status == "unknown"


async def test_foreign_tenant_admin_and_no_consent_never_leak_account_references(
    ledger, second_tenant, migration_engine
):
    result = await evaluate(ledger, factory=second_tenant[0])
    assert {a.account_id for a in result.accounts} == {second_tenant[3].id}
    assert ledger[8].id not in {a.account_id for a in result.accounts}
    async with tenant_transaction(second_tenant[0], ledger[1]) as context:
        with pytest.raises(DBAPIError):
            async with context.session.begin_nested():
                await context.session.execute(
                    text("SELECT app.quality_lock(CAST(:ids AS uuid[]))"), {"ids": [ledger[8].id]}
                )


async def test_accountant_and_stranger_cannot_use_source_readiness_as_access_grant(
    ledger, migration_engine
):
    with migration_engine.begin() as db:
        db.execute(
            text(
                "INSERT INTO app.memberships(id,tenant_id,workspace_id,user_id,role) VALUES(:id,:tenant,:ws,:user,'Accountant')"
            ),
            {
                "id": uuid4(),
                "tenant": ledger[3].tenant_id,
                "ws": ledger[3].id,
                "user": ledger[2].id,
            },
        )
    assert not (await evaluate(ledger, actor=ledger[2])).accounts
    async with tenant_transaction(ledger[0], ledger[2]) as context:
        with pytest.raises(HTTPException):
            await resolve_scope(context, "workspace", [ledger[3].id])
        with pytest.raises(DBAPIError):
            async with context.session.begin_nested():
                await context.session.execute(
                    text("SELECT app.quality_lock(CAST(:ids AS uuid[]))"), {"ids": [ledger[8].id]}
                )


async def test_quality_locks_authorization_through_commit_and_revoke_removes_all_counts(ledger):
    await imported(ledger)
    pending = None

    async def revoke(identity):
        async with tenant_transaction(ledger[0], ledger[1]) as ctx:
            await privacy.revoke(ctx, identity)

    try:
        async with tenant_transaction(ledger[0], ledger[1]) as context:
            scope = await resolve_scope(context, "unified", None)
            result = await data_quality.evaluate(context, scope, REQUEST, POLICY)
            assert result.accounts
            consent = await context.session.scalar(
                text(
                    "SELECT id FROM app.consents WHERE workspace_id=:id AND purpose='financial_data' AND revoked_at IS NULL"
                ),
                {"id": ledger[3].id},
            )
            pending = asyncio.create_task(revoke(consent))
            await asyncio.sleep(0.1)
            assert not pending.done()
        await asyncio.wait_for(pending, 5)
        result = await evaluate(ledger)
        assert result.accounts == result.groups == () and result.status == "not_ready"
        with pytest.raises(FinancialAccessDenied):
            await data_quality.evaluate(context, scope, REQUEST, POLICY)
    finally:
        if pending is not None and not pending.done():
            await asyncio.wait_for(pending, 5)


async def test_source_revision_mismatch_refuses_a_false_ready_report(ledger, monkeypatch):
    await imported(ledger)
    original = data_quality.attribution.snapshot

    async def changed(context, target):
        result = await original(context, target)
        return {**result, "source_revision": result["source_revision"] + 1}

    monkeypatch.setattr(data_quality.attribution, "snapshot", changed)
    with pytest.raises(FinancialConflict):
        await evaluate(ledger)


async def test_upstream_outage_preserves_bank_facts_without_bypassing_enrichment_authority(
    ledger, enriched, migration_engine
):
    scope = await prepare(ledger, enriched)
    await store(ledger, scope, complete())
    before = state(migration_engine, ledger)
    result = await evaluate(ledger)
    assert dict(result.groups[0].metrics)["enrichment_observed"].numerator == 1
    assert dict(result.groups[0].metrics)["enrichment_aligned"].ratio is None
    with migration_engine.begin() as db:
        db.execute(
            text(
                "UPDATE app.provider_configurations SET status='disabled',generation=generation+1 WHERE tenant_id=:tenant"
            ),
            {"tenant": ledger[3].tenant_id},
        )
    result = await evaluate(ledger)
    assert result.accounts and dict(result.groups[0].metrics)["canonical_records"].denominator == 1
    assert dict(result.groups[0].metrics)["categorized"].ratio is None
    assert dict(result.groups[0].metrics)["enrichment_observed"].ratio is None
    assert dict(result.groups[0].metrics)["enrichment_aligned"].ratio is None
    assert all(a.last_enrichment_observed_at_in_sample is None for a in result.accounts)
    assert all(a.last_enrichment_received_at_in_sample is None for a in result.accounts)
    assert state(migration_engine, ledger) == before


def test_worker_cannot_execute_human_quality_authorization(service, ledger):
    from fincopilot_api.worker.store import database

    engine = database(service[0])
    try:
        with engine.connect() as db:
            assert db.execute(
                text(
                    "SELECT has_function_privilege(current_user,'app.quality_lock(uuid[])','EXECUTE'),"
                    "has_function_privilege(current_user,'app.demo_reset_batch(uuid,text)','EXECUTE'),"
                    "has_function_privilege(current_user,'app.demo_reset_complete()','EXECUTE')"
                )
            ).one() == (False, False, False)
        with engine.begin() as db, pytest.raises(DBAPIError):
            db.execute(
                text("SELECT app.quality_lock(CAST(:ids AS uuid[]))"), {"ids": [ledger[8].id]}
            )
    finally:
        engine.dispose()
