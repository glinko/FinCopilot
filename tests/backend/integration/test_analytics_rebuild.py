"""Current Owner generation fences and actual canonical derivation effects."""

import json
import os
from datetime import date, datetime, timedelta, timezone
from uuid import uuid4

import pytest
from financial_fixture import tenant_transaction
from fincopilot_api import analytics_invalidation as invalidation
from fincopilot_api import analytics_rebuild as rebuild
from fincopilot_api import (
    analytics_scope,
    attribution,
    economic_contributions,
    financial_history,
    insight_rules,
    privacy,
    recurring_series,
)
from fincopilot_api.presentation import PresentationChange, preference
from fincopilot_api.settings import load_migration_settings, load_settings
from fincopilot_api.worker.contracts import WorkerConfig
from fincopilot_api.worker.events import execute_hint
from fincopilot_api.worker.store import database
from fincopilot_api.workspace_authorization import resolve_scope
from fincopilot_financial_domain.errors import FinancialAccessDenied, FinancialConflict
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from test_analytics_history_proof import trusted_history_source as trusted_history_source
from test_analytics_races import run_fenced_read
from test_analytics_scope import PROJECTION_FIELDS, recipient_query
from test_analytics_scope import granted_parts as granted_parts
from test_attribution import reviewed as reviewed
from test_contribution_batches import bank_digest
from test_domain_events import dispatch
from test_domain_events import subscription as subscription
from test_economic_contributions import contribution_ledger as contribution_ledger
from test_economic_relationship_invariants import economic_ledger as economic_ledger
from test_finance import imported
from test_finance import ledger as ledger
from test_initial_sync import execute_page, start
from test_insight_rules import POLICY, PRICE_SOURCE, dismiss, get, of_rule
from test_insight_rules import insight_ledger as insight_ledger
from test_planning_inputs import calendar as planning_calendar
from test_planning_inputs import get_occurrence, make_plan, put_occurrence, settle
from test_planning_inputs import planning_ledger as planning_ledger
from test_privacy import clear_financial_consent
from test_privacy_lifecycle import action_for, claim, finish, request_job
from test_privacy_lifecycle import lifecycle_http as lifecycle_http
from test_privacy_lifecycle import lifecycle_worker as lifecycle_worker
from test_recurring_series import EVALUATED, SOURCE_PROFILE, acquire_recurring_source
from test_recurring_series import recurring_ledger as recurring_ledger
from test_recurring_series import review as review_series
from test_spending_analytics import category
from test_staff_analysis import BASE as STAFF_BASE
from test_staff_analysis import authorize_customer
from test_staff_analysis import read as staff_read
from test_staff_analysis import staff_http as staff_http
from test_transfer_matching import selection, write

pytestmark = pytest.mark.integration
TABLES = (
    "analytics_invalidation_configuration",
    "analytics_invalidation_workspaces",
    "analytics_invalidation_completions",
    "analytics_invalidation_notices",
)


def policy(**changes):
    return rebuild.TrustedRebuildPolicy(
        **{
            "evaluated_at": EVALUATED,
            "profile": SOURCE_PROFILE,
            "reporting_date": date(2026, 11, 1),
            "rules": POLICY,
            **changes,
        }
    )


async def prepare(ledger, query, *, identity=None, actor=None):
    async with tenant_transaction(ledger[0], actor or ledger[1]) as context:
        return await rebuild.prepare(context, query, identity or uuid4())


async def execute(ledger, request, *, trusted=None, actor=None):
    async with tenant_transaction(ledger[0], actor or ledger[1]) as context:
        return await rebuild.rebuild(context, request, policy=trusted or policy())


async def snapshot(ledger, *, actor=None):
    async with tenant_transaction(ledger[0], actor or ledger[1]) as context:
        return await invalidation.snapshot_owner(context, (ledger[3].id,))


def verify_target(db, ledger):
    settings = load_migration_settings()
    tenant = ledger[3].tenant_id
    assert tenant == ledger[0].kw["info"]["tenant_id"]
    assert tuple(
        db.execute(
            text("SELECT environment,data_mode,project,instance_id FROM infra.environment_guard")
        ).one()
    ) == ("development", "synthetic", "fincopilot-dev", settings.instance_id)
    assert tuple(
        db.execute(
            text(
                "SELECT current_user,rolsuper,rolcreatedb,rolcreaterole,rolreplication,rolbypassrls FROM pg_roles WHERE rolname=current_user"
            )
        ).one()
    ) == ("fincopilot_migrator", False, False, False, False, False)
    assert (
        db.scalar(text("SELECT slug FROM app.tenants WHERE id=:tenant"), {"tenant": tenant})
        == "finance-" + tenant.hex
    )
    assert (
        db.scalar(
            text(
                "SELECT owner_user_id FROM app.workspaces WHERE tenant_id=:tenant AND id=:workspace"
            ),
            {"tenant": tenant, "workspace": ledger[3].id},
        )
        == ledger[1].id
    )


def counts(ledger, migration_engine):
    """Read-only synthetic audit, not application authorization evidence."""
    tenant = ledger[3].tenant_id
    assert tenant == ledger[0].kw["info"]["tenant_id"]
    with migration_engine.begin() as db:
        db.execute(text("SET TRANSACTION READ ONLY"))
        db.execute(text("SET LOCAL statement_timeout='1500ms'"))
        verify_target(db, ledger)
        return {
            table: db.scalar(
                text(f"SELECT count(*) FROM app.{table} WHERE tenant_id=:tenant"),
                {"tenant": tenant},
            )
            for table in ("recurring_series", "insights", "analytics_invalidation_completions")
        }


@pytest.mark.parametrize("trusted_history_source", [PRICE_SOURCE], indirect=True)
async def test_actual_rebuild_persists_ready_insights_then_duplicate_is_metadata_only(
    insight_ledger, trusted_history_source, migration_engine
):
    ledger = insight_ledger
    selected, rows = await acquire_recurring_source(ledger, trusted_history_source)
    accounts, ids = (trusted_history_source[2]["cash"].id,), tuple(row.id for row in rows)
    before = await bank_digest(ledger, migration_engine, accounts, ids)
    assert counts(ledger, migration_engine) == {
        "recurring_series": 0,
        "insights": 0,
        "analytics_invalidation_completions": 0,
    }
    request = await prepare(ledger, selected.query)
    result = await execute(ledger, request)
    assert result.status == "completed" and result.insights is not None
    price = of_rule(result.insights, "recurring_price_increase")
    assert price.state == price.effective_state == "active"
    assert price.content["facts"]["old_amount_minor"] == "6000"
    assert price.content["facts"]["new_amount_minor"] == "7500"
    assert price.content["facts"]["change_minor"] == "1500"
    assert price.content["facts"]["currency"] == "USD"
    assert set(price.content["evidence_refs"]) == {str(row.id) for row in rows}
    current = counts(ledger, migration_engine)
    assert current["recurring_series"] >= 1 and current["insights"] >= 1
    assert current["analytics_invalidation_completions"] == 1
    assert result.generation == request.expected_generation == (await snapshot(ledger)).revision
    duplicate = await execute(ledger, request)
    assert duplicate.status == "duplicate" and duplicate.insights is None
    assert duplicate.revision == result.revision and counts(ledger, migration_engine) == current
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        recomputed = await insight_rules.refresh(
            context,
            selected,
            EVALUATED,
            profile=SOURCE_PROFILE,
            reporting_date=date(2026, 11, 1),
            policy=POLICY,
        )
    actual = of_rule(recomputed, "recurring_price_increase")
    assert actual.id == price.id and actual.content["facts"] == price.content["facts"]
    assert actual.evidence_revision == price.evidence_revision
    assert await bank_digest(ledger, migration_engine, accounts, ids) == before


@pytest.mark.parametrize("mutation", ["corrected", "removed"])
@pytest.mark.parametrize("trusted_history_source", [PRICE_SOURCE], indirect=True)
async def test_actual_source_change_denies_old_rebuild_and_resolves_stale_insight(
    insight_ledger, trusted_history_source, migration_engine, mutation
):
    ledger = insight_ledger
    selected, rows = await acquire_recurring_source(ledger, trusted_history_source)
    old_request = await prepare(ledger, selected.query)
    first = await execute(ledger, old_request)
    assert first.insights is not None
    price = of_rule(first.insights, "recurring_price_increase")
    latest = max(rows, key=lambda row: row.facts.transaction_date)
    changed = await write(
        ledger,
        "independent-price-10",
        -9000 if mutation == "corrected" else -7500,
        target=trusted_history_source[2]["cash"],
        expected=latest.source_revision,
        transaction_date=date(2026, 10, 12),
        merchant_name="Independent price utility",
        status="removed" if mutation == "removed" else "posted",
    )
    assert changed.id == latest.id and changed.source_revision == latest.source_revision + 1
    accounts, ids = (trusted_history_source[2]["cash"].id,), tuple(row.id for row in rows)
    source_after_change = await bank_digest(ledger, migration_engine, accounts, ids)
    assert (await snapshot(ledger)).revision != old_request.expected_generation
    captured = await get(ledger, selected, price.id, evaluated_at=EVALUATED, profile=SOURCE_PROFILE)
    assert captured.effective_state == "invalidated" and captured.content == {}
    with pytest.raises(FinancialConflict):
        await execute(ledger, old_request)
    result = await execute(ledger, await prepare(ledger, selected.query))
    assert result.status == "completed" and result.insights is not None
    assert all(item.rule_id != "recurring_price_increase" for item in result.insights.items)
    assert (await get(ledger, selected, price.id)).state == "resolved"
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        current_selection = await analytics_scope.select_owner(context, selected.query)
        window = await economic_contributions.contributions(context, current_selection)
        recomputed = await insight_rules.refresh(
            context,
            current_selection,
            EVALUATED,
            profile=SOURCE_PROFILE,
            reporting_date=date(2026, 11, 1),
            policy=POLICY,
        )
    amounts = {
        item.record.posting.id: item.record.posting.amount.amount_minor for item in window.items
    }
    if mutation == "corrected":
        assert amounts[latest.id] == -9000 and sum(amounts.values()) == -21000
    else:
        assert latest.id not in amounts and sum(amounts.values()) == -12000
    assert all(
        sum(part.amount.amount_minor for part in item.parts)
        == item.record.posting.amount.amount_minor
        for item in window.items
    )
    assert all(item.rule_id != "recurring_price_increase" for item in recomputed.items)
    assert await bank_digest(ledger, migration_engine, accounts, ids) == source_after_change


async def test_date_correction_invalidates_both_previously_completed_periods(insight_ledger):
    ledger = insight_ledger
    row = await write(ledger, "rebuild-moved-period", -4200, transaction_date=date(2026, 11, 25))
    earlier = await selection(
        ledger, accounts=(ledger[8],), start=date(2026, 11, 1), end_exclusive=date(2026, 12, 1)
    )
    later = await selection(
        ledger, accounts=(ledger[8],), start=date(2026, 12, 1), end_exclusive=date(2027, 1, 1)
    )
    trusted = rebuild.TrustedRebuildPolicy(
        datetime(2026, 12, 3, 12, tzinfo=timezone.utc), reporting_date=date(2026, 12, 3)
    )
    old = [await prepare(ledger, choice.query) for choice in (earlier, later)]
    for request in old:
        assert (await execute(ledger, request, trusted=trusted)).status == "completed"
    changed = await write(
        ledger,
        "rebuild-moved-period",
        -4200,
        expected=row.source_revision,
        transaction_date=date(2026, 12, 2),
    )
    assert changed.id == row.id
    for choice, request in zip((earlier, later), old):
        with pytest.raises(FinancialConflict):
            await execute(ledger, request, trusted=trusted)
        current = await execute(ledger, await prepare(ledger, choice.query), trusted=trusted)
        assert current.status == "completed" and current.generation != request.expected_generation
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        first = await economic_contributions.contributions(
            context, await analytics_scope.select_owner(context, earlier.query)
        )
        second = await economic_contributions.contributions(
            context, await analytics_scope.select_owner(context, later.query)
        )
    assert first.items == ()
    assert len(second.items) == 1 and second.items[0].record.posting.id == row.id
    assert second.items[0].record.posting.amount.amount_minor == -4200


@pytest.mark.parametrize("trusted_history_source", [PRICE_SOURCE], indirect=True)
async def test_rebuild_preserves_manual_category_series_override_and_dismissal(
    insight_ledger, trusted_history_source, migration_engine
):
    ledger = insight_ledger
    selected, rows = await acquire_recurring_source(ledger, trusted_history_source)
    first = await execute(ledger, await prepare(ledger, selected.query))
    assert first.insights is not None
    price = of_rule(first.insights, "recurring_price_increase")
    await dismiss(ledger, selected, price)
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        recurring = await recurring_series.refresh(
            context, selected, EVALUATED, profile=SOURCE_PROFILE
        )
    assert recurring.items
    confirmed = await review_series(ledger, selected, recurring.items[0], amount_minor="1701")
    await category(ledger, rows[0], "expenses.equipment")
    accounts, ids = (trusted_history_source[2]["cash"].id,), tuple(row.id for row in rows)
    before = await bank_digest(ledger, migration_engine, accounts, ids)
    result = await execute(ledger, await prepare(ledger, selected.query))
    assert result.status == "completed" and result.insights is not None
    assert not any(
        item.id == price.id and item.effective_state == "active" for item in result.insights.items
    )
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        current = await recurring_series.get(context, selected, confirmed.id)
        record = await financial_history.record(
            context, await resolve_scope(context, "workspace", [ledger[3].id]), rows[0].id
        )
    assert current.state == "confirmed" and current.override == confirmed.override
    assert record.category.confirmed and record.category.code == "expenses.equipment"
    assert await bank_digest(ledger, migration_engine, accounts, ids) == before


@pytest.mark.parametrize("trusted_history_source", [PRICE_SOURCE], indirect=True)
async def test_late_checkpoint_failure_rolls_back_all_actual_derived_writes(
    insight_ledger, trusted_history_source, migration_engine, monkeypatch
):
    ledger = insight_ledger
    selected, _ = await acquire_recurring_source(ledger, trusted_history_source)
    request = await prepare(ledger, selected.query)
    before, observed = counts(ledger, migration_engine), []

    async def fail_after_refresh(*_args):
        observed.append(True)
        raise FinancialConflict("synthetic late generation conflict")

    with monkeypatch.context() as patch:
        patch.setattr(rebuild.invalidation, "complete_owner", fail_after_refresh)
        with pytest.raises(FinancialConflict):
            await execute(ledger, request)
    assert observed == [True] and counts(ledger, migration_engine) == before
    assert (await execute(ledger, request)).status == "completed"


@pytest.mark.parametrize("trusted_history_source", [PRICE_SOURCE], indirect=True)
async def test_revocation_denies_completed_metadata_and_late_owner_work_immediately(
    insight_ledger, trusted_history_source
):
    ledger = insight_ledger
    selected, _ = await acquire_recurring_source(ledger, trusted_history_source)
    request = await prepare(ledger, selected.query)
    assert (await execute(ledger, request)).status == "completed"
    await clear_financial_consent(ledger[0], ledger[1], ledger[3].id)
    with pytest.raises(FinancialAccessDenied):
        await execute(ledger, request)
    with pytest.raises(FinancialAccessDenied):
        await snapshot(ledger)
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        await privacy.grant(context, ledger[3].id, "financial_data", privacy.POLICY_VERSION)
    with pytest.raises(FinancialConflict):
        await execute(ledger, request)


@pytest.mark.parametrize("trusted_history_source", [PRICE_SOURCE], indirect=True)
async def test_current_rebuild_serializes_before_revocation_then_cannot_be_replayed(
    insight_ledger, trusted_history_source, migration_engine, monkeypatch
):
    ledger = insight_ledger
    selected, _ = await acquire_recurring_source(ledger, trusted_history_source)
    request = await prepare(ledger, selected.query)
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        consent = next(
            row.id
            for row in await privacy.list_consents(context, limit=100)
            if row.workspace_id == ledger[3].id
            and row.purpose == "financial_data"
            and row.revoked_at is None
        )
    original = rebuild.insight_rules.refresh

    async def reader(captured, entered, release):
        async with tenant_transaction(ledger[0], ledger[1]) as context:
            captured["reader_pid"] = await context.session.scalar(text("SELECT pg_backend_pid()"))

            async def paused(*args, **kwargs):
                result = await original(*args, **kwargs)
                entered.set()
                await release.wait()
                return result

            with monkeypatch.context() as patch:
                patch.setattr(rebuild.insight_rules, "refresh", paused)
                captured["result"] = await rebuild.rebuild(context, request, policy=policy())

    async def revoker(captured, attempting):
        async with tenant_transaction(ledger[0], ledger[1]) as context:
            captured["waiting_pid"] = await context.session.scalar(text("SELECT pg_backend_pid()"))
            attempting.set()
            await privacy.revoke(context, consent)

    captured = await run_fenced_read(reader, revoker, migration_engine)
    assert captured["result"].status == "completed"
    with pytest.raises(FinancialAccessDenied):
        await execute(ledger, request)


async def test_metadata_tables_are_private_and_snapshot_cannot_cross_owner_scope(
    insight_ledger, migration_engine
):
    ledger = insight_ledger
    value = await snapshot(ledger)
    assert value.tenant_id == ledger[3].tenant_id and value.actor_id == ledger[1].id
    assert len(value.revision) == 64 and len(value.authority_revision) == 64
    assert tuple(item.workspace_id for item in value.workspaces) == (ledger[3].id,)
    for table in TABLES:
        async with tenant_transaction(ledger[0], ledger[1]) as context:
            with pytest.raises(DBAPIError) as denied:
                await context.session.execute(text(f"SELECT * FROM app.{table} LIMIT 1"))
        assert getattr(denied.value.orig, "sqlstate", None) == "42501"
    with pytest.raises(FinancialAccessDenied):
        await snapshot(ledger, actor=ledger[2])

    # Current operator configuration hooks, independently of any future
    # statistics publisher: a completed request cannot cross a real change.
    selected = await selection(ledger)
    request = await prepare(ledger, selected.query)
    assert (await execute(ledger, request)).status == "completed"
    with migration_engine.begin() as db:
        verify_target(db, ledger)
        saved_rollout = dict(
            db.execute(text("SELECT * FROM app.presentation_rollout WHERE singleton"))
            .mappings()
            .one()
        )
    try:
        before = await snapshot(ledger)
        with migration_engine.begin() as db:
            verify_target(db, ledger)
            db.execute(
                text(
                    "INSERT INTO app.tenant_settings(tenant_id,display_name) VALUES(:tenant,'Synthetic configured tenant')"
                ),
                {"tenant": ledger[3].tenant_id},
            )
        configured = await snapshot(ledger)
        assert configured.configuration_revision == before.configuration_revision + 1
        assert configured.revision != request.expected_generation
        with pytest.raises(FinancialConflict):
            await execute(ledger, request)
        request = await prepare(ledger, selected.query)
        assert (await execute(ledger, request)).status == "completed"
        with migration_engine.begin() as db:
            verify_target(db, ledger)
            db.execute(
                text(
                    "UPDATE app.tenant_settings SET display_name='Synthetic revised tenant',version=version+1 WHERE tenant_id=:tenant"
                ),
                {"tenant": ledger[3].tenant_id},
            )
        revised = await snapshot(ledger)
        assert revised.configuration_revision == configured.configuration_revision + 1
        with pytest.raises(FinancialConflict):
            await execute(ledger, request)

        with migration_engine.begin() as db:
            verify_target(db, ledger)
            db.execute(text("SELECT app.presentation_set_availability(true)"))
        classic = await preference(
            ledger[0], ledger[1], PresentationChange(choice="CLASSIC", expected_revision=0)
        )
        modern = await preference(
            ledger[0], ledger[2], PresentationChange(choice="MODERN", expected_revision=0)
        )
        assert classic.effective_mode == "CLASSIC" and modern.effective_mode == "MODERN"
        request = await prepare(ledger, selected.query)
        assert (await execute(ledger, request)).status == "completed"
        before = await snapshot(ledger)
        with migration_engine.begin() as db:
            verify_target(db, ledger)
            db.execute(text("SELECT app.presentation_set_availability(false)"))
        disabled = await snapshot(ledger)
        assert disabled.configuration_revision == before.configuration_revision + 1
        assert disabled.revision != request.expected_generation
        with pytest.raises(FinancialConflict):
            await execute(ledger, request)
        current_classic = await preference(ledger[0], ledger[1])
        current_modern = await preference(ledger[0], ledger[2])
        assert current_classic.choice == "CLASSIC" and current_classic.effective_mode == "CLASSIC"
        assert current_modern.choice == "MODERN" and current_modern.effective_mode == "CLASSIC"
        assert (current_classic.revision, current_classic.updated_at) == (
            classic.revision,
            classic.updated_at,
        )
        assert (current_modern.revision, current_modern.updated_at) == (
            modern.revision,
            modern.updated_at,
        )
        request = await prepare(ledger, selected.query)
        with migration_engine.begin() as db:
            verify_target(db, ledger)
            db.execute(text("SELECT app.presentation_set_availability(true)"))
        enabled = await snapshot(ledger)
        assert enabled.configuration_revision == disabled.configuration_revision + 1
        with pytest.raises(FinancialConflict):
            await execute(ledger, request)
        restored = await preference(ledger[0], ledger[2])
        assert restored.choice == restored.effective_mode == "MODERN"
        assert (restored.revision, restored.updated_at) == (modern.revision, modern.updated_at)
    finally:
        with migration_engine.begin() as db:
            verify_target(db, ledger)
            db.execute(
                text("DELETE FROM app.tenant_settings WHERE tenant_id=:tenant"),
                {"tenant": ledger[3].tenant_id},
            )
            db.execute(
                text(
                    "UPDATE app.presentation_rollout SET modern_available=:modern_available,first_available_at=:first_available_at,revision=:revision WHERE singleton"
                ),
                saved_rollout,
            )


@pytest.mark.parametrize("trusted_history_source", [PRICE_SOURCE], indirect=True)
async def test_partial_backfill_invalidates_ready_rebuild_without_rewriting_existing_bank_facts(
    insight_ledger, trusted_history_source, migration_engine
):
    ledger = insight_ledger
    selected, rows = await acquire_recurring_source(ledger, trusted_history_source)
    request = await prepare(ledger, selected.query)
    first = await execute(ledger, request)
    assert first.insights is not None
    assert of_rule(first.insights, "recurring_price_increase").effective_state == "active"
    source, reader, accounts = trusted_history_source
    before = await bank_digest(
        ledger, migration_engine, (accounts["cash"].id,), tuple(row.id for row in rows)
    )
    hint = await start(ledger, source, kind="historical")
    assert (await snapshot(ledger)).revision != request.expected_generation
    assert await execute_page(source[1], hint, source[2], reader) == "more"
    with pytest.raises(FinancialConflict):
        await execute(ledger, request)
    current = await execute(ledger, await prepare(ledger, selected.query))
    assert current.insights is not None
    assert all(item.rule_id != "recurring_price_increase" for item in current.insights.items)
    assert (
        await bank_digest(
            ledger, migration_engine, (accounts["cash"].id,), tuple(row.id for row in rows)
        )
        == before
    )


@pytest.mark.parametrize("trusted_history_source", [PRICE_SOURCE], indirect=True)
async def test_clock_policy_rebinding_conflicts_and_stale_history_never_reuses_a_ready_result(
    insight_ledger, trusted_history_source
):
    ledger = insight_ledger
    selected, _ = await acquire_recurring_source(ledger, trusted_history_source)
    request = await prepare(ledger, selected.query)
    first = await execute(ledger, request)
    assert first.insights is not None
    assert of_rule(first.insights, "recurring_price_increase").effective_state == "active"
    aged = policy(evaluated_at=EVALUATED + timedelta(hours=3))
    with pytest.raises(FinancialConflict):
        await execute(ledger, request, trusted=aged)
    later = await execute(ledger, await prepare(ledger, selected.query), trusted=aged)
    assert later.insights is not None and later.query_key != first.query_key
    assert all(item.rule_id != "recurring_price_increase" for item in later.insights.items)


async def test_planning_settlement_generation_rebuild_preserves_one_canonical_occurrence(
    insight_ledger, planning_ledger
):
    ledger = insight_ledger
    assert ledger is planning_ledger
    pending = await write(
        ledger,
        "rebuild-planning-pending",
        -5000,
        status="pending",
        transaction_date=date(2026, 11, 1),
    )
    selected, plan, _ = await make_plan(ledger)
    bill, _ = await put_occurrence(ledger, selected, plan)
    trusted = rebuild.TrustedRebuildPolicy(
        EVALUATED, reporting_date=date(2026, 11, 1), plan_id=plan.id
    )
    initial_request = await prepare(ledger, selected.query)
    assert (await execute(ledger, initial_request, trusted=trusted)).status == "completed"
    linked, _ = await settle(ledger, selected, bill, pending)
    assert linked.effective_state == "matched_pending" and linked.settlement_id == pending.id
    assert (await snapshot(ledger)).revision != initial_request.expected_generation
    with pytest.raises(FinancialConflict):
        await execute(ledger, initial_request, trusted=trusted)
    pending_request = await prepare(ledger, selected.query)
    assert (await execute(ledger, pending_request, trusted=trusted)).status == "completed"
    posted = await write(
        ledger,
        "rebuild-planning-pending",
        -5000,
        expected=pending.source_revision,
        transaction_date=date(2026, 11, 1),
    )
    assert posted.id == pending.id and posted.source_revision == 2
    with pytest.raises(FinancialConflict):
        await execute(ledger, pending_request, trusted=trusted)
    current = await execute(ledger, await prepare(ledger, selected.query), trusted=trusted)
    assert current.status == "completed"
    actual = await get_occurrence(ledger, selected, bill.id)
    assert actual.id == bill.id and actual.settlement_id == posted.id
    assert actual.effective_state == "settled" and actual.settlement["source_revision"] == 2
    calendar = await planning_calendar(ledger, selected, plan)
    assert calendar.prepared["outflows"] == []
    assert "cash_reflection_unverified" in calendar.prepared["missing_requirements"]
    assert calendar.prepared["estimate"] is None


async def test_recipient_overlap_and_revoke_invalidate_old_owner_checkpoint_and_recipient_reads(
    insight_ledger, granted_parts
):
    ledger = insight_ledger
    first, second, duplicate, *_ = granted_parts
    selected = await selection(ledger)
    request = await prepare(ledger, selected.query)
    assert (await execute(ledger, request)).status == "completed"
    async with tenant_transaction(ledger[0], ledger[2]) as context:
        recipient = await analytics_scope.select_recipient(
            context, recipient_query(ledger, first, second, duplicate)
        )
        saved = await analytics_scope.recipient_summary(context, recipient)
    assert saved.data["status"] == "ready" and saved.data["totals"][0]["amount_minor"] == "15000"
    assert len(saved.data["items"]) == 2
    assert all(set(item) == PROJECTION_FIELDS for item in saved.data["items"])
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        await attribution.revoke(context, first)
    assert (await snapshot(ledger)).revision != request.expected_generation
    with pytest.raises(FinancialConflict):
        await execute(ledger, request)
    async with tenant_transaction(ledger[0], ledger[2]) as context:
        with pytest.raises(FinancialAccessDenied):
            await analytics_scope.validate_recipient_cache(context, recipient, saved)


async def test_staff_source_right_withdrawal_invalidates_checkpoint_without_granting_financial_access(
    insight_ledger, staff_http
):
    fixture, ledger = staff_http, insight_ledger
    assert fixture.ledger is ledger
    transaction = await imported(ledger)
    owner_headers, _, _, rights, permitted = await authorize_customer(
        fixture, fixture.owner_a, ledger[3]
    )
    staff_headers = await fixture.login(fixture.administrator)
    assert (
        await staff_read(fixture, staff_headers, object_id=str(transaction.id))
    ).status_code == 200
    selected = await selection(ledger)
    request = await prepare(ledger, selected.query)
    assert (await execute(ledger, request)).status == "completed"
    revoked = await fixture.client.post(
        STAFF_BASE + "/source-rights",
        headers=owner_headers,
        json={
            **rights,
            "active": False,
            "expected_revision": permitted["revision"],
            "request_id": str(uuid4()),
        },
    )
    assert revoked.status_code == 200
    assert (await snapshot(ledger)).revision != request.expected_generation
    with pytest.raises(FinancialConflict):
        await execute(ledger, request)
    denied = await staff_read(fixture, staff_headers, object_id=str(transaction.id))
    assert denied.status_code == 404 and "amount_minor" not in denied.text
    owner = await fixture.client.get(
        "/api/v1/transactions/" + str(transaction.id),
        headers=owner_headers,
        params={"mode": "unified"},
    )
    assert owner.status_code == 200


def event_config(subscription):
    url = os.environ.get("FINCOPILOT_SCENARIO_WORKER_DATABASE_URL") or os.environ.get(
        "FINCOPILOT_WORKER_DATABASE_URL"
    )
    assert url, "Restricted scenario worker URL required; no silent broker-fixture omission"
    return WorkerConfig(
        "amqp://fincopilot:" + "a" * 64 + "@127.0.0.1/fincopilot_demo",
        url,
        subscription[3],
        load_settings().instance_id,
    )


def notices(ledger, subscription, migration_engine):
    with migration_engine.begin() as db:
        db.execute(text("SET TRANSACTION READ ONLY"))
        db.execute(text("SET LOCAL statement_timeout='1500ms'"))
        verify_target(db, ledger)
        return (
            db.execute(
                text(
                    "SELECT to_jsonb(n) FROM app.analytics_invalidation_notices n WHERE tenant_id=:tenant AND subscription_id=:subscription ORDER BY event_id"
                ),
                {"tenant": ledger[3].tenant_id, "subscription": subscription[2]},
            )
            .scalars()
            .all()
        )


async def test_actual_restricted_event_consumer_writes_one_opaque_notice_for_repeated_delivery(
    ledger, subscription, migration_engine
):
    await imported(ledger)
    count, captured = await dispatch(subscription)
    assert count == 1 and len(captured.hints) == 1
    hint, config = captured.hints[0], event_config(subscription)
    assert execute_hint(config, hint) == "completed"
    first = notices(ledger, subscription, migration_engine)
    assert len(first) == 1
    assert set(first[0]) == {
        "tenant_id",
        "subscription_id",
        "event_id",
        "workspace_id",
        "configuration_revision",
        "workspace_revision",
        "restore_epoch",
        "recorded_at",
    }
    assert first[0]["event_id"] == str(hint.event_id)
    assert execute_hint(config, hint) == "duplicate"
    assert notices(ledger, subscription, migration_engine) == first
    worker = database(config)
    try:
        for table in TABLES:
            with worker.begin() as db, pytest.raises(DBAPIError) as denied:
                db.execute(text(f"SELECT * FROM app.{table} LIMIT 1"))
            assert getattr(denied.value.orig, "sqlstate", None) == "42501"
    finally:
        worker.dispose()


async def test_restore_cutoff_quarantines_old_event_notice_even_when_privacy_head_is_equal(
    ledger, subscription, migration_engine
):
    await imported(ledger)
    _, captured = await dispatch(subscription)
    hint, config = captured.hints[0], event_config(subscription)
    assert execute_hint(config, hint) == "completed"
    before = await snapshot(ledger)
    assert len(notices(ledger, subscription, migration_engine)) == 1
    with migration_engine.begin() as db:
        verify_target(db, ledger)
        head = db.execute(text("SELECT seq,mac FROM app.privacy_authority WHERE singleton")).one()
        db.execute(text("SELECT app.analytics_restore_quarantine()"))
        assert (
            db.execute(text("SELECT seq,mac FROM app.privacy_authority WHERE singleton")).one()
            == head
        )
    after = await snapshot(ledger)
    assert after.restore_epoch != before.restore_epoch and after.revision != before.revision
    assert notices(ledger, subscription, migration_engine) == []
    assert execute_hint(config, hint) == "suppressed"
    assert notices(ledger, subscription, migration_engine) == []
    # A genuinely new current event remains processable after quarantine.
    await imported(ledger, amount=-125000, expected=1)
    count, newer = await dispatch(subscription)
    assert count == 1 and newer.hints[0].event_id != hint.event_id
    assert execute_hint(config, newer.hints[0]) == "completed"
    assert len(notices(ledger, subscription, migration_engine)) == 1


@pytest.mark.parametrize("trusted_history_source", [PRICE_SOURCE], indirect=True)
async def test_equal_head_restore_rotates_epoch_and_rejects_an_old_completed_rebuild(
    insight_ledger, trusted_history_source, migration_engine
):
    ledger = insight_ledger
    selected, rows = await acquire_recurring_source(ledger, trusted_history_source)
    request = await prepare(ledger, selected.query)
    assert (await execute(ledger, request)).status == "completed"
    before = await snapshot(ledger)
    accounts, ids = (trusted_history_source[2]["cash"].id,), tuple(row.id for row in rows)
    bank = await bank_digest(ledger, migration_engine, accounts, ids)
    with migration_engine.begin() as db:
        verify_target(db, ledger)
        head = db.execute(text("SELECT seq,mac FROM app.privacy_authority WHERE singleton")).one()
        db.execute(text("SELECT app.analytics_restore_quarantine()"))
        assert (
            db.execute(text("SELECT seq,mac FROM app.privacy_authority WHERE singleton")).one()
            == head
        )
    after = await snapshot(ledger)
    assert after.restore_epoch != before.restore_epoch and after.revision != before.revision
    assert after.authority_revision == before.authority_revision
    assert counts(ledger, migration_engine)["analytics_invalidation_completions"] == 0
    with pytest.raises(FinancialConflict):
        await execute(ledger, request)
    assert await bank_digest(ledger, migration_engine, accounts, ids) == bank
    fresh = await execute(ledger, await prepare(ledger, selected.query))
    assert fresh.status == "completed" and fresh.insights is not None
    assert of_rule(fresh.insights, "recurring_price_increase").effective_state == "active"


async def empty_completion(ledger, workspace):
    """Exercise the fixed metadata API even when no financial source exists."""
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        await privacy.grant(context, workspace.id, "financial_data", privacy.POLICY_VERSION)
        current = await invalidation.snapshot_owner(context, (workspace.id,))
        return await invalidation.complete_owner(
            context, (workspace.id,), "a" * 64, current.revision, "b" * 64, uuid4()
        )


async def test_empty_workspace_erasure_purges_completed_analytics_metadata(
    ledger, lifecycle_http, lifecycle_worker, lifecycle_control, migration_engine
):
    empty, surviving = ledger[4], ledger[5]
    erased = await empty_completion(ledger, empty)
    retained = await empty_completion(ledger, surviving)
    with migration_engine.begin() as db:
        db.execute(text("SET TRANSACTION READ ONLY"))
        verify_target(db, ledger)
        assert (
            db.scalar(
                text(
                    "SELECT count(*) FROM app.accounts WHERE tenant_id=:tenant AND source_workspace_id=:workspace"
                ),
                {"tenant": empty.tenant_id, "workspace": empty.id},
            )
            == 0
        )
        assert (
            db.scalar(
                text(
                    "SELECT count(*) FROM app.analytics_invalidation_completions WHERE tenant_id=:tenant AND request_id=:request"
                ),
                {"tenant": empty.tenant_id, "request": erased.request_id},
            )
            == 1
        )
    action = action_for(ledger, "delete", {"kind": "workspace", "workspace_id": str(empty.id)})
    _, job, _ = await request_job(lifecycle_http, ledger, action)
    hint = await claim(ledger, job["id"])
    assert await finish(lifecycle_worker, lifecycle_control, hint) == "waiting_backup"
    with migration_engine.begin() as db:
        db.execute(text("SET TRANSACTION READ ONLY"))
        verify_target(db, ledger)
        remaining = (
            db.execute(
                text(
                    "SELECT request_id FROM app.analytics_invalidation_completions WHERE tenant_id=:tenant"
                ),
                {"tenant": empty.tenant_id},
            )
            .scalars()
            .all()
        )
        assert erased.request_id not in remaining and retained.request_id in remaining
        assert (
            db.scalar(
                text(
                    "SELECT count(*) FROM app.analytics_invalidation_notices WHERE tenant_id=:tenant AND workspace_id=:workspace"
                ),
                {"tenant": empty.tenant_id, "workspace": empty.id},
            )
            == 0
        )


async def test_export_contains_only_current_owners_minimized_completion_metadata(
    insight_ledger, lifecycle_http, lifecycle_worker, lifecycle_control
):
    ledger = insight_ledger
    selected = await selection(ledger)
    result = await execute(ledger, await prepare(ledger, selected.query))
    unrelated = await empty_completion(ledger, ledger[4])
    headers, job, _ = await request_job(lifecycle_http, ledger)
    hint = await claim(ledger, job["id"])
    assert await finish(lifecycle_worker, lifecycle_control, hint) == "ready"
    client, *_ = lifecycle_http
    response = await client.get(f"/api/v1/privacy/jobs/{job['id']}/download", headers=headers)
    assert response.status_code == 200
    rows = [json.loads(line) for line in response.text.splitlines()]
    receipts = [row for row in rows if row.get("record_type") == "analytics_rebuild_completion"]
    assert len(receipts) == 1
    assert set(receipts[0]) == {"record_type", "request_id", "workspace_id", "completed_at"}
    assert receipts[0]["request_id"] == str(result.request_id)
    assert receipts[0]["workspace_id"] == str(ledger[3].id)
    assert (
        datetime.fromisoformat(receipts[0]["completed_at"].replace("Z", "+00:00"))
        == result.receipt.completed_at
    )
    assert str(unrelated.request_id) not in response.text
    for proof in (result.query_key, result.generation, result.revision, result.authority_revision):
        assert proof not in response.text
