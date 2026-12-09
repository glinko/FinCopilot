"""Real restricted recurrence lifecycle and privacy; no completeness flag fixtures."""

import json
from datetime import date, datetime, timedelta, timezone
from uuid import uuid4

import pytest
from financial_fixture import tenant_transaction
from fincopilot_api import enrichment, finance, privacy, recurring_series
from fincopilot_api.providers.contracts import ProviderTransaction
from fincopilot_api.providers.mock import MockDataset
from fincopilot_api.settings import load_migration_settings
from fincopilot_api.workspace_authorization import resolve_scope
from fincopilot_financial_domain.errors import FinancialAccessDenied, FinancialConflict
from fincopilot_financial_domain.metric_readiness import ClockRule, MetricProfile, MetricRule
from fincopilot_financial_domain.models import SourceFacts
from fincopilot_financial_domain.money import Money
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from test_analytics_history_proof import trusted_history_source as trusted_history_source
from test_analytics_races import run_fenced_read
from test_balance_sync import sync_source as sync_source
from test_economic_contributions import contribution_ledger as contribution_ledger
from test_economic_relationship_invariants import economic_ledger as economic_ledger
from test_enrichment import NOW as ENRICHMENT_TIME
from test_enrichment import complete as complete_enrichment
from test_enrichment import enriched as enriched
from test_enrichment import prepare as prepare_enrichment
from test_enrichment import store as store_enrichment
from test_finance import ledger as ledger
from test_initial_sync import execute_page, start
from test_initial_sync import sandbox as sandbox
from test_initial_sync import source as source
from test_privacy import clear_financial_consent
from test_privacy_lifecycle import action_for, claim, finish, request_job
from test_privacy_lifecycle import lifecycle_http as lifecycle_http
from test_privacy_lifecycle import lifecycle_worker as lifecycle_worker
from test_reconciliation import mock_binding as mock_binding
from test_reconciliation import recon_source as recon_source
from test_spending_analytics import category
from test_transfer_matching import account, bank_digest, manual_type, selection, write

pytestmark = pytest.mark.integration
EVALUATED = datetime(2026, 11, 1, 12, tzinfo=timezone.utc)
START, END = date(2026, 8, 1), date(2026, 11, 1)
TABLES = ("recurring_requests", "recurring_history", "recurring_series")
FINITE_SOURCE = MockDataset(
    tuple(
        ProviderTransaction(
            account_id="cash",
            external_id=f"independent-recurring-finite-{month}",
            facts=SourceFacts(
                Money(-1599, "USD", 2),
                "debit_negative",
                date(2026, month, 15),
                merchant_name="Independent acquired monthly subscription",
            ),
        )
        for month in (8, 9, 10)
    ),
    START,
    END,
    EVALUATED - timedelta(minutes=1),
)
SOURCE_PROFILE = MetricProfile(
    "independent-recurring-actual-acquisition",
    "fixture-v1",
    tuple(
        MetricRule(
            name,
            history=ClockRule(timedelta(hours=2), frozenset({"mock-bounded-snapshot-v1"})),
        )
        for name in ("gross_spending", "economic_income", "net_cash_movement")
    ),
)


@pytest.fixture
async def recurring_ledger(contribution_ledger, migration_engine):
    """Remove only this synthetic tenant's derived children before bank teardown."""
    value = contribution_ledger
    tenant = value[3].tenant_id
    assert tenant == value[0].kw["info"]["tenant_id"]
    settings = load_migration_settings()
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
            assert tuple(
                db.execute(
                    text(
                        "SELECT provider,environment FROM app.provider_namespaces "
                        "WHERE tenant_id=:tenant AND id=:namespace"
                    ),
                    {"tenant": tenant, "namespace": value[0].kw["info"]["namespace_id"]},
                ).one()
            ) == ("mock", "synthetic")
            for table in TABLES:
                db.execute(
                    text(f"DELETE FROM app.{table} WHERE tenant_id=:tenant"), {"tenant": tenant}
                )


async def seed(ledger, *, target=None, prefix="recurring-source"):
    records = []
    for month in (8, 9, 10):
        row = await write(
            ledger,
            f"{prefix}-{month}",
            -1599,
            target=target,
            transaction_date=date(2026, month, 12),
            merchant_name="Independent synthetic subscription",
        )
        await manual_type(ledger, row, "expense")
        records.append(row)
    return tuple(records)


async def selected(ledger, *, accounts=None, workspaces=None):
    return await selection(
        ledger,
        accounts=accounts or (ledger[8],),
        workspaces=workspaces,
        start=START,
        end_exclusive=END,
    )


async def acquire_recurring_source(ledger, source):
    worker_source, reader, accounts = source

    async def acquire():
        hint = await start(ledger, worker_source, kind="historical")
        for _ in range(10):
            outcome = await execute_page(worker_source[1], hint, worker_source[2], reader)
            if outcome == "complete":
                return
        raise AssertionError("Finite real source did not complete within its bounded pages")

    await acquire()
    choice = await selected(ledger, accounts=(accounts["cash"],))
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        scope = await resolve_scope(context, "workspace", [ledger[3].id])
        records = await finance.list_transactions(context, scope, limit=100)
    acquired = [row for row in records if row.account_id == accounts["cash"].id]
    assert len(acquired) == 3
    for row in acquired:
        await manual_type(ledger, row, "expense")
        await category(ledger, row, "expenses.utilities")
    # Real reacquisition refreshes the source head after manual decisions.
    await acquire()
    return choice, acquired


async def refresh(ledger, choice, *, actor=None):
    async with tenant_transaction(ledger[0], actor or ledger[1]) as context:
        return await recurring_series.refresh(context, choice, EVALUATED)


async def current(ledger, choice, identity, *, actor=None):
    async with tenant_transaction(ledger[0], actor or ledger[1]) as context:
        return await recurring_series.get(context, choice, identity)


async def review(ledger, choice, item, state="confirmed", *, request=None, **changes):
    decision = recurring_series.SeriesReview(
        expected_revision=item.revision,
        evidence_revision=item.current_evidence_revision,
        request_id=request or uuid4(),
        state=state,
        confirmed=True,
        **changes,
    )
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        return await recurring_series.review(context, choice, item.id, decision)


async def history(ledger, choice, identity):
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        return await recurring_series.history(context, choice, identity)


async def test_actual_monthly_detection_persists_once_without_rewriting_bank_facts(
    recurring_ledger,
):
    ledger = recurring_ledger
    rows = await seed(ledger)
    choice = await selected(ledger)
    before = await bank_digest(ledger)
    first, second = await refresh(ledger, choice), await refresh(ledger, choice)
    assert len(first.detection.candidates) == len(first.items) == len(second.items) == 1
    candidate = first.detection.candidates[0]
    assert candidate.cadence == "monthly"
    assert set(candidate.transaction_ids) == {row.id for row in rows}
    assert candidate.missing_requirements  # No fabricated multi-month coverage.
    assert candidate.evidence_level == "low"
    assert first.items[0].id == second.items[0].id
    assert first.items[0].revision == second.items[0].revision
    assert first.items[0].state != "confirmed"
    assert await bank_digest(ledger) == before


async def test_owner_confirmation_override_and_dismissal_survive_automatic_refresh(
    recurring_ledger,
):
    ledger = recurring_ledger
    await seed(ledger)
    choice = await selected(ledger)
    item = (await refresh(ledger, choice)).items[0]
    confirmed = await review(
        ledger,
        choice,
        item,
        amount_minor="1701",
        cadence="monthly",
        expected_start=date(2026, 11, 10),
        expected_end=date(2026, 11, 14),
    )
    assert confirmed.state == "confirmed"
    assert confirmed.override["amount_minor"] == "1701"
    repeated = (await refresh(ledger, choice)).items[0]
    assert repeated.id == confirmed.id and repeated.state == "confirmed"
    assert repeated.override == confirmed.override and repeated.revision == confirmed.revision
    dismissed = await review(ledger, choice, repeated, "dismissed")
    rerun = (await refresh(ledger, choice)).items[0]
    assert rerun.id == dismissed.id and rerun.state == "dismissed"
    assert rerun.override == confirmed.override
    assert len((await history(ledger, choice, item.id)).items) >= 3


async def test_review_is_idempotent_and_stale_revision_cannot_overwrite_manual_state(
    recurring_ledger,
):
    ledger = recurring_ledger
    await seed(ledger)
    choice = await selected(ledger)
    initial = (await refresh(ledger, choice)).items[0]
    request = uuid4()
    confirmed = await review(ledger, choice, initial, request=request)
    retry = await review(ledger, choice, initial, request=request)
    assert retry.id == confirmed.id and retry.revision == confirmed.revision
    with pytest.raises(FinancialConflict):
        await review(ledger, choice, initial, "ended")
    actual = await current(ledger, choice, confirmed.id)
    assert actual.state == "confirmed" and actual.revision == confirmed.revision


async def test_source_correction_invalidates_candidate_evidence_without_losing_owner_override(
    recurring_ledger,
):
    ledger = recurring_ledger
    rows = await seed(ledger)
    choice = await selected(ledger)
    initial = (await refresh(ledger, choice)).items[0]
    confirmed = await review(ledger, choice, initial, amount_minor="1701")
    await write(
        ledger,
        "recurring-source-8",
        -2500,
        expected=rows[0].source_revision,
        transaction_date=date(2026, 8, 12),
        merchant_name="Independent synthetic subscription",
    )
    actual = await current(ledger, choice, confirmed.id)
    assert actual.current_evidence_revision != confirmed.current_evidence_revision
    assert actual.effective_state == "needs_review"
    assert actual.override == confirmed.override
    with pytest.raises(FinancialConflict):
        await review(ledger, choice, confirmed, "ended")


async def test_unknown_history_never_automatically_ends_a_missing_observation(recurring_ledger):
    ledger = recurring_ledger
    await seed(ledger)
    choice = await selected(ledger)
    initial = (await refresh(ledger, choice)).items[0]
    confirmed = await review(ledger, choice, initial)
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        later = await recurring_series.refresh(
            context, choice, datetime(2027, 2, 1, 12, tzinfo=timezone.utc)
        )
    actual = next(item for item in later.items if item.id == confirmed.id)
    assert actual.state == "confirmed"
    assert actual.effective_state not in {"possibly_inactive", "ended"}
    assert later.detection.candidates[0].missing_requirements


async def test_current_series_read_rechecks_owner_and_fences_consent_revocation(
    recurring_ledger, migration_engine
):
    ledger = recurring_ledger
    await seed(ledger)
    choice = await selected(ledger)
    initial = (await refresh(ledger, choice)).items[0]
    with pytest.raises(FinancialAccessDenied):
        await current(ledger, choice, initial.id, actor=ledger[2])
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        consent = next(
            row.id
            for row in await privacy.list_consents(context, limit=100)
            if row.workspace_id == ledger[3].id
            and row.purpose == "financial_data"
            and row.revoked_at is None
        )

    async def reader(captured, entered, release):
        async with tenant_transaction(ledger[0], ledger[1]) as context:
            captured["reader_pid"] = await context.session.scalar(text("SELECT pg_backend_pid()"))
            captured["value"] = await recurring_series.get(context, choice, initial.id)
            entered.set()
            await release.wait()

    async def revoker(captured, attempting):
        async with tenant_transaction(ledger[0], ledger[1]) as context:
            captured["waiting_pid"] = await context.session.scalar(text("SELECT pg_backend_pid()"))
            attempting.set()
            await privacy.revoke(context, consent)

    captured = await run_fenced_read(reader, revoker, migration_engine)
    assert captured["value"].id == initial.id
    with pytest.raises(FinancialAccessDenied):
        await current(ledger, choice, initial.id)
    with pytest.raises(FinancialAccessDenied):
        await refresh(ledger, choice)


async def test_app_role_cannot_write_or_read_private_candidate_payload_tables(recurring_ledger):
    ledger = recurring_ledger
    await seed(ledger)
    choice = await selected(ledger)
    initial = (await refresh(ledger, choice)).items[0]
    for statement in (
        "SELECT candidate FROM app.recurring_series WHERE id=:id",
        "UPDATE app.recurring_series SET state='confirmed' WHERE id=:id",
        "DELETE FROM app.recurring_history WHERE series_id=:id",
    ):
        with pytest.raises(DBAPIError) as denied:
            async with tenant_transaction(ledger[0], ledger[1]) as context:
                await context.session.execute(text(statement), {"id": initial.id})
        assert getattr(denied.value.orig, "sqlstate", None) == "42501"


async def test_other_tenant_cannot_use_a_saved_selection_or_series_identity(
    recurring_ledger, migration_engine
):
    source = recurring_ledger
    await seed(source)
    choice = await selected(source)
    item = (await refresh(source, choice)).items[0]
    # Use a second real nonce-isolated ledger, not a forged tenant identifier.
    isolated = ledger.__wrapped__(migration_engine)
    foreign = await anext(isolated)
    try:
        assert foreign[3].tenant_id != source[3].tenant_id
        with pytest.raises(FinancialAccessDenied):
            async with tenant_transaction(foreign[0], foreign[1]) as context:
                await recurring_series.get(context, choice, item.id)
        foreign_choice = await selected(foreign)
        with pytest.raises(FinancialAccessDenied):
            async with tenant_transaction(foreign[0], foreign[1]) as context:
                await recurring_series.get(context, foreign_choice, item.id)
    finally:
        await isolated.aclose()


async def test_owner_privacy_export_contains_minimized_series_and_manual_revision_history(
    recurring_ledger, lifecycle_http, lifecycle_worker, lifecycle_control
):
    ledger = recurring_ledger
    await seed(ledger)
    choice = await selected(ledger)
    initial = (await refresh(ledger, choice)).items[0]
    confirmed = await review(ledger, choice, initial, amount_minor="1701")
    expected = {initial.revision, confirmed.revision}
    latest = confirmed
    # More than25 real immutable revisions exercise the merged section7 cursor.
    for index in range(28):
        latest = await review(
            ledger, choice, latest, "dismissed" if index % 2 == 0 else "confirmed"
        )
        expected.add(latest.revision)
    headers, job, _ = await request_job(lifecycle_http, ledger)
    hint = await claim(ledger, job["id"])
    assert await finish(lifecycle_worker, lifecycle_control, hint) == "ready"
    client, *_ = lifecycle_http
    response = await client.get(f"/api/v1/privacy/jobs/{job['id']}/download", headers=headers)
    assert response.status_code == 200
    rows = [json.loads(line) for line in response.text.splitlines()]
    revisions = [row for row in rows if row["record_type"] == "recurring_series_revision"]
    assert len(revisions) == 30 and {row["series_id"] for row in revisions} == {str(initial.id)}
    assert {row["revision"] for row in revisions} == expected
    assert len({row["id"] for row in revisions}) == 30
    exported_latest = max(revisions, key=lambda row: row["revision"])
    assert exported_latest["state"] == "confirmed"
    assert exported_latest["override"]["amount_minor"] == "1701"
    assert all(
        not (
            {"evidence_revision", "authority_revision", "source_families", "external_id"} & set(row)
        )
        for row in revisions
    )


async def test_scoped_erasure_removes_series_history_and_receipts_preserving_other_workspace(
    recurring_ledger, lifecycle_http, lifecycle_worker, lifecycle_control, migration_engine
):
    ledger = recurring_ledger
    personal_rows = await seed(ledger)
    personal = await selected(ledger)
    removed = (await refresh(ledger, personal)).items[0]
    await review(ledger, personal, removed)
    business_account = await account(ledger, "recurring-retained-business", workspace=ledger[4])
    business_rows = await seed(ledger, target=business_account, prefix="retained-recurring-source")
    business = await selected(ledger, accounts=(business_account,), workspaces=(ledger[4],))
    retained = (await refresh(ledger, business)).items[0]
    await clear_financial_consent(ledger[0], ledger[1], ledger[3].id)
    _, job, _ = await request_job(lifecycle_http, ledger, action_for(ledger, "delete"))
    hint = await claim(ledger, job["id"])
    assert await finish(lifecycle_worker, lifecycle_control, hint) == "waiting_backup"
    with migration_engine.connect() as db:
        for table in TABLES:
            column = "id" if table == "recurring_series" else "series_id"
            assert (
                db.scalar(
                    text(f"SELECT count(*) FROM app.{table} WHERE {column}=:id"), {"id": removed.id}
                )
                == 0
            )
        assert (
            db.scalar(
                text("SELECT count(*) FROM app.recurring_series WHERE id=:id"), {"id": retained.id}
            )
            == 1
        )
        assert (
            db.scalar(
                text("SELECT count(*) FROM app.transactions WHERE id=ANY(CAST(:ids AS uuid[]))"),
                {"ids": [row.id for row in personal_rows]},
            )
            == 0
        )
        for row in business_rows:
            assert (
                db.scalar(
                    text(
                        "SELECT amount_minor FROM app.transaction_versions WHERE transaction_id=:id"
                    ),
                    {"id": row.id},
                )
                == -1599
            )
    assert (await current(ledger, business, retained.id)).id == retained.id


@pytest.mark.parametrize("trusted_history_source", [FINITE_SOURCE], indirect=True)
async def test_actual_finite_mock_acquisition_proves_only_its_fresh_monthly_interval(
    recurring_ledger, trusted_history_source
):
    ledger = recurring_ledger
    choice, acquired = await acquire_recurring_source(ledger, trusted_history_source)
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        actual = await recurring_series.refresh(context, choice, EVALUATED, profile=SOURCE_PROFILE)
    assert len(actual.detection.candidates) == len(actual.items) == 1
    candidate = actual.detection.candidates[0]
    assert candidate.cadence == "monthly" and candidate.evidence_level == "moderate"
    assert candidate.status == "inferred" and candidate.missing_requirements == ()
    assert set(candidate.transaction_ids) == {row.id for row in acquired}
    assert candidate.typical_amount == Money(1599, "USD", 2)
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        stale = await recurring_series.refresh(
            context, choice, EVALUATED + timedelta(days=40), profile=SOURCE_PROFILE
        )
    stale_candidate = stale.detection.candidates[0]
    assert stale_candidate.evidence_level == "low"
    assert stale_candidate.status not in {"possibly_inactive", "ended"}
    assert stale_candidate.missing_requirements
    await clear_financial_consent(ledger[0], ledger[1], ledger[3].id)
    with pytest.raises(FinancialAccessDenied):
        await current(ledger, choice, actual.items[0].id)


@pytest.mark.parametrize("change", ["latest_false", "route_off", "source_revision"])
async def test_actual_current_enrichment_hint_is_low_evidence_and_never_backfilled_after_change(
    recurring_ledger, enriched, change
):
    ledger = recurring_ledger
    await manual_type(ledger, enriched[1], "expense")
    scope = await prepare_enrichment(ledger, enriched)
    positive = complete_enrichment().model_copy(update={"recurring": True})
    await store_enrichment(ledger, scope, positive)
    choice = await selection(
        ledger,
        accounts=(ledger[8],),
        start=date(2026, 11, 1),
        end_exclusive=date(2026, 12, 1),
    )
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        actual = await recurring_series.refresh(context, choice, ENRICHMENT_TIME)
    assert len(actual.detection.candidates) == len(actual.items) == 1
    candidate = actual.detection.candidates[0]
    assert candidate.transaction_ids == (enriched[1].id,)
    assert candidate.evidence_level == "low" and candidate.status == "needs_review"
    assert candidate.cadence == "ambiguous" and candidate.next_expected is None
    assert actual.items[0].state != "confirmed"
    if change == "latest_false":
        await store_enrichment(
            ledger,
            scope,
            complete_enrichment(ENRICHMENT_TIME + timedelta(minutes=1)),
        )
    elif change == "route_off":
        async with tenant_transaction(ledger[0], ledger[1]) as context:
            await enrichment.configure(
                context, enriched[0], ledger[8].id, scope.route_revision, False, uuid4()
            )
    else:
        await write(ledger, "synthetic-enrichment", -1200, expected=enriched[1].source_revision)
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        after = await recurring_series.refresh(
            context, choice, ENRICHMENT_TIME + timedelta(minutes=2)
        )
    assert after.detection.candidates == ()
    assert after.items == ()


async def test_removed_source_returns_only_minimal_review_state_and_preserves_owner_override(
    recurring_ledger,
):
    ledger = recurring_ledger
    rows = await seed(ledger)
    choice = await selected(ledger)
    initial = (await refresh(ledger, choice)).items[0]
    confirmed = await review(ledger, choice, initial, amount_minor="1701")
    removed = await write(
        ledger,
        "recurring-source-8",
        -1599,
        expected=rows[0].source_revision,
        status="removed",
        transaction_date=date(2026, 8, 12),
        merchant_name="Independent synthetic subscription",
    )
    assert removed.id == rows[0].id and removed.source_revision == 2
    actual = await current(ledger, choice, confirmed.id)
    assert actual.effective_state == "needs_review"
    assert actual.candidate == {"evidence_status": "incompatible", "requires_refresh": True}
    assert actual.override == confirmed.override
    assert (await history(ledger, choice, confirmed.id)).items == []
    with pytest.raises(FinancialConflict):
        await review(ledger, choice, actual, "confirmed")
    before = await bank_digest(ledger)
    ended = await review(ledger, choice, actual, "ended")
    assert ended.state == ended.effective_state == "ended"
    assert ended.override == confirmed.override
    assert ended.candidate == actual.candidate
    assert await bank_digest(ledger) == before
    await clear_financial_consent(ledger[0], ledger[1], ledger[3].id)
    with pytest.raises(FinancialAccessDenied):
        await current(ledger, choice, ended.id)


@pytest.mark.parametrize("trusted_history_source", [FINITE_SOURCE], indirect=True)
async def test_saved_automatic_candidate_requires_new_evaluation_on_get_and_list(
    recurring_ledger, trusted_history_source
):
    ledger = recurring_ledger
    choice, _ = await acquire_recurring_source(ledger, trusted_history_source)

    async def fresh():
        async with tenant_transaction(ledger[0], ledger[1]) as context:
            return await recurring_series.refresh(
                context,
                choice,
                EVALUATED,
                profile=SOURCE_PROFILE,
                reporting_date=date(2026, 11, 1),
            )

    actual = (await fresh()).items[0]
    assert actual.state == actual.effective_state == "inferred"
    captured = await current(ledger, choice, actual.id)
    assert captured.state == "inferred" and captured.effective_state == "needs_review"
    assert captured.candidate["delivery"] == "captured_requires_refresh"
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        listed = await recurring_series.list_series(context, choice)
    assert len(listed.items) == 1 and listed.items[0].id == actual.id
    assert listed.items[0].effective_state == "needs_review"
    assert listed.items[0].candidate["delivery"] == "captured_requires_refresh"
    reevaluated = (await fresh()).items[0]
    assert reevaluated.id == actual.id and reevaluated.effective_state == "inferred"
