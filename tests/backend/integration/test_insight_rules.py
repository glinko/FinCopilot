"""Actual scoped insight facts, suppression and revocation; no hosted/provider claim."""

import asyncio
from datetime import date, timedelta
from uuid import uuid4

import pytest
from financial_fixture import tenant_transaction
from fincopilot_api import (
    attribution,
    economic_contributions,
    economic_relationships,
    finance,
    income_cashflow,
    insight_rules,
    privacy,
)
from fincopilot_api.providers.contracts import ProviderTransaction
from fincopilot_api.providers.mock import MockDataset
from fincopilot_api.settings import load_migration_settings
from fincopilot_api.workspace_authorization import resolve_scope
from fincopilot_financial_domain.errors import FinancialAccessDenied, FinancialConflict
from fincopilot_financial_domain.insight_rules import (
    CurrencyThreshold,
    ObservationPolicy,
    RulePolicy,
)
from fincopilot_financial_domain.models import SourceFacts
from fincopilot_financial_domain.money import Money
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from test_analytics_history_proof import trusted_history_source as trusted_history_source
from test_analytics_races import run_fenced_read
from test_attribution import decide as decide_purpose
from test_economic_relationship_invariants import proposal as propose_relationship
from test_initial_sync import execute_page, start
from test_period_trends import DATASET as TREND_SOURCE
from test_period_trends import EVALUATED as TREND_EVALUATED
from test_period_trends import PAIR as TREND_PERIODS
from test_period_trends import PROFILE as TREND_PROFILE
from test_period_trends import acquire as acquire_trend_source
from test_period_trends import classify_acquired
from test_period_trends import query as trend_query
from test_planning_inputs import make_plan, occurrence_data, put_occurrence
from test_planning_inputs import planning_ledger as planning_ledger
from test_recurring_series import (
    END,
    EVALUATED,
    SOURCE_PROFILE,
    START,
    acquire_recurring_source,
)
from test_recurring_series import contribution_ledger as contribution_ledger
from test_recurring_series import economic_ledger as economic_ledger
from test_recurring_series import ledger as ledger
from test_recurring_series import recurring_ledger as recurring_ledger
from test_spending_analytics import category as confirm_category
from test_transfer_matching import account, bank_digest, manual_type, selection, write
from test_transfer_matching import review as review_relationship

pytestmark = pytest.mark.integration
TABLES = ("insight_requests", "insight_history", "insights")
POLICY = RulePolicy(
    "independent-real-price-rule",
    1,
    (CurrencyThreshold("USD", 2, 5000, 1, 5, 1500),),
)
PRICE_SOURCE = MockDataset(
    tuple(
        ProviderTransaction(
            "cash",
            f"independent-price-{month}",
            SourceFacts(
                Money(-minor, "USD", 2),
                "debit_negative",
                date(2026, month, 12),
                merchant_name="Independent price utility",
            ),
        )
        for month, minor in ((8, 6000), (9, 6000), (10, 7500))
    ),
    START,
    END,
    EVALUATED - timedelta(minutes=1),
)
ROBUST_SOURCE = MockDataset(
    tuple(
        ProviderTransaction(
            "cash",
            f"independent-robust-{kind}-{index}",
            SourceFacts(
                Money(minor, "USD", 2),
                "debit_negative",
                day,
                merchant_name="Independent weekly employer"
                if kind == "income"
                else "Independent utility",
            ),
        )
        for kind, index, minor, day in (
            ("expense", 1, -10000, date(2026, 8, 1)),
            ("expense", 2, -12000, date(2026, 8, 8)),
            ("expense", 3, -14000, date(2026, 8, 15)),
            ("expense", 4, -19000, date(2026, 8, 22)),
            ("income", 1, 100000, date(2026, 9, 1)),
            ("income", 2, 100000, date(2026, 9, 8)),
            ("income", 3, 100000, date(2026, 9, 15)),
        )
    ),
    START,
    END,
    EVALUATED - timedelta(minutes=1),
)


@pytest.fixture
async def insight_ledger(recurring_ledger, migration_engine):
    value = recurring_ledger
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
                db.scalar(text("SELECT slug FROM app.tenants WHERE id=:id"), {"id": tenant})
                == "finance-" + tenant.hex
            )
            for table in TABLES:
                db.execute(
                    text(f"DELETE FROM app.{table} WHERE tenant_id=:tenant"), {"tenant": tenant}
                )


async def refresh(ledger, choice, *, actor=None, evaluated_at=EVALUATED, profile=None, **options):
    async with tenant_transaction(ledger[0], actor or ledger[1]) as context:
        return await insight_rules.refresh(
            context,
            choice,
            evaluated_at,
            profile=profile,
            reporting_date=date(2026, 11, 1),
            **options,
        )


async def get(ledger, choice, identity, *, actor=None, **options):
    async with tenant_transaction(ledger[0], actor or ledger[1]) as context:
        return await insight_rules.get(context, choice, identity, **options)


def of_rule(result, rule):
    return next(item for item in result.items if item.rule_id == rule)


async def quality_source(ledger):
    row = await write(ledger, "independent-quality-source", -1200)
    await manual_type(ledger, row, "expense")
    choice = await selection(ledger, accounts=(ledger[8],))
    return choice, of_rule(await refresh(ledger, choice), "data_quality_issue")


async def dismiss(ledger, choice, item, *, decision=None, actor=None):
    decision = decision or insight_rules.InsightDismiss(
        expected_revision=item.revision,
        evidence_revision=item.current_evidence_revision,
        request_id=uuid4(),
        confirmed=True,
    )
    async with tenant_transaction(ledger[0], actor or ledger[1]) as context:
        return await insight_rules.dismiss(context, choice, item.id, decision)


@pytest.mark.parametrize("trusted_history_source", [PRICE_SOURCE], indirect=True)
async def test_actual_current_acquisition_produces_exact_price_facts_and_captured_reads_require_refresh(
    insight_ledger,
    trusted_history_source,
):
    ledger = insight_ledger
    choice, rows = await acquire_recurring_source(ledger, trusted_history_source)
    before = await bank_digest(ledger)
    result = await refresh(ledger, choice, profile=SOURCE_PROFILE, policy=POLICY)
    price = of_rule(result, "recurring_price_increase")
    facts = price.content["facts"]
    assert facts["old_amount_minor"] == "6000" and facts["new_amount_minor"] == "7500"
    assert facts["change_minor"] == "1500" and facts["currency"] == "USD"
    assert set(price.content["evidence_refs"]) == {str(row.id) for row in rows}
    assert price.state == price.effective_state == "active"
    captured = await get(ledger, choice, price.id)
    assert captured.effective_state == "invalidated" and captured.content == {}
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        history = await insight_rules.history(context, choice, price.id)
    assert history.items == [] and history.coverage == "captured_requires_refresh"
    assert await bank_digest(ledger) == before


async def test_actual_confirmed_planning_occurrence_updates_and_resolves_upcoming_insight(
    insight_ledger, planning_ledger
):
    ledger = insight_ledger
    assert ledger is planning_ledger
    choice, plan, _ = await make_plan(ledger)
    bill, _ = await put_occurrence(
        ledger,
        choice,
        plan,
        data=occurrence_data(ledger, due=date(2026, 11, 4)),
    )
    before = await bank_digest(ledger)
    first = of_rule(await refresh(ledger, choice, plan_id=plan.id), "upcoming_confirmed_commitment")
    assert first.content["facts"] == {
        "occurrence_id": str(bill.id),
        "kind": "bill",
        "minimum_minor": "5000",
        "maximum_minor": "5000",
        "currency": "USD",
        "currency_exponent": "2",
        "due_start": "2026-11-04",
        "due_end": "2026-11-04",
    }
    assert first.content["evidence_refs"] == [str(bill.id)]
    changed_bill, _ = await put_occurrence(
        ledger,
        choice,
        plan,
        data=occurrence_data(ledger, identity=bill.id, minor=7000, due=date(2026, 11, 4)),
        expected=bill.revision,
    )
    old = await get(ledger, choice, first.id)
    assert old.evidence_revision != old.current_evidence_revision
    assert old.effective_state == "invalidated" and old.content == {}
    changed = of_rule(
        await refresh(ledger, choice, plan_id=plan.id), "upcoming_confirmed_commitment"
    )
    assert changed.id == first.id and changed.facts_revision != first.facts_revision
    assert changed.content["facts"]["maximum_minor"] == "7000"
    await put_occurrence(
        ledger,
        choice,
        plan,
        data=occurrence_data(
            ledger, identity=bill.id, minor=7000, due=date(2026, 11, 4), state="dismissed"
        ),
        expected=changed_bill.revision,
    )
    refreshed = await refresh(ledger, choice, plan_id=plan.id)
    assert all(item.rule_id != "upcoming_confirmed_commitment" for item in refreshed.items)
    assert (await get(ledger, choice, first.id)).state == "resolved"
    assert await bank_digest(ledger) == before


async def test_feedback_replay_cas_and_review_never_resurrect_dismissed_financial_facts(
    insight_ledger, migration_engine
):
    ledger = insight_ledger
    choice, original = await quality_source(ledger)
    item = await dismiss(ledger, choice, original)
    before = await bank_digest(ledger)

    async def financial_decisions():
        async with tenant_transaction(ledger[0], ledger[1]) as context:
            scope = await resolve_scope(context, "workspace", [ledger[3].id])
            rows = await finance.list_transactions(context, scope)
            purposes = [await attribution.assessment(context, row.id) for row in rows]
            classifications = (
                await context.session.execute(
                    text(
                        "SELECT to_jsonb(c)::text FROM app.classifications c ORDER BY transaction_id"
                    )
                )
            ).all()
            return purposes, classifications

    decisions_before = await financial_decisions()

    async def send(current, action, *, request=None, actor=None):
        decision = insight_rules.InsightFeedback(
            expected_revision=current.revision,
            evidence_revision=current.current_evidence_revision,
            request_id=request or uuid4(),
            confirmed=True,
            action=action,
        )
        async with tenant_transaction(ledger[0], actor or ledger[1]) as context:
            return await insight_rules.feedback(context, choice, item.id, decision)

    request = uuid4()
    helpful = await send(item, "helpful", request=request)
    replay = await send(item, "helpful", request=request)
    assert helpful.revision == replay.revision == item.revision + 1
    assert helpful.state == replay.state == "dismissed"
    assert helpful.feedback == replay.feedback == "helpful" and not helpful.reviewed
    with pytest.raises(FinancialConflict):
        await send(item, "not_helpful")
    results = await asyncio.gather(
        send(helpful, "not_helpful"), send(helpful, "not_helpful"), return_exceptions=True
    )
    winners = [value for value in results if isinstance(value, insight_rules.InsightView)]
    assert len(winners) == 1
    assert sum(isinstance(value, FinancialConflict) for value in results) == 1
    current = winners[0]
    assert current.revision == helpful.revision + 1 and current.state == "dismissed"
    assert current.feedback == "not_helpful"
    reviewed = await send(current, "reviewed")
    assert reviewed.state == "dismissed" and reviewed.revision == current.revision + 1
    assert reviewed.feedback == "not_helpful" and reviewed.reviewed
    with pytest.raises(FinancialAccessDenied):
        await send(reviewed, "helpful", actor=ledger[2])
    with migration_engine.connect() as db:
        assert (
            db.scalar(
                text(
                    "SELECT count(*) FROM app.insight_history WHERE tenant_id=:tenant "
                    "AND insight_id=:id AND reason='feedback'"
                ),
                {"tenant": ledger[3].tenant_id, "id": item.id},
            )
            == 3
        )
        assert (
            db.scalar(
                text(
                    "SELECT count(*) FROM app.insight_requests WHERE tenant_id=:tenant "
                    "AND request_id=:request"
                ),
                {"tenant": ledger[3].tenant_id, "request": request},
            )
            == 1
        )
    assert await bank_digest(ledger) == before
    assert await financial_decisions() == decisions_before
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        consent = next(
            row.id
            for row in await privacy.list_consents(context, limit=100)
            if row.workspace_id == ledger[3].id
            and row.purpose == "financial_data"
            and row.revoked_at is None
        )
        await privacy.revoke(context, consent)
    with pytest.raises(FinancialAccessDenied):
        await send(reviewed, "helpful")


async def test_actual_phase1_purpose_flag_requires_review_and_confirmation_resolves_it(
    insight_ledger,
):
    ledger = insight_ledger
    source = await write(ledger, "independent-insight-purpose", -9000, target=ledger[9])
    await manual_type(ledger, source, "expense")
    await confirm_category(ledger, source, "expenses.software")
    choice = await selection(ledger, accounts=(ledger[9],))
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        actual = await attribution.assessment(context, source.id)
    assert actual.review_state == "candidate" and "possible_business_use" in actual.reasons
    before = await bank_digest(ledger)
    item = of_rule(await refresh(ledger, choice), "account_usage_mismatch")
    assert item.content["facts"] == {"reason": "possible_business_use", "purpose": "unknown"}
    assert item.content["evidence_refs"] == [str(source.id)]
    await decide_purpose(ledger, source, "personal")
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        actual = await attribution.assessment(context, source.id)
    assert actual.review_state == "confirmed" and actual.confirmed
    refreshed = await refresh(ledger, choice)
    assert all(value.rule_id != "account_usage_mismatch" for value in refreshed.items)
    assert (await get(ledger, choice, item.id)).state == "resolved"
    assert await bank_digest(ledger) == before


async def test_actual_relationship_candidate_is_review_only_and_rejection_resolves_insight(
    insight_ledger,
):
    ledger = insight_ledger
    cash = await account(ledger, "independent-insight-transfer-target")
    debit = await write(ledger, "independent-insight-transfer-out", -20000)
    credit = await write(ledger, "independent-insight-transfer-in", 20000, target=cash)
    relation = await propose_relationship(ledger, debit, credit, 20000, kind="internal_transfer")
    assert relation.state == "candidate" and relation.auto_confirm_eligible is False
    choice = await selection(ledger, accounts=(ledger[8], cash))
    before = await bank_digest(ledger)
    result = await refresh(ledger, choice)
    movements = [value for value in result.items if value.rule_id == "unresolved_money_movement"]
    assert movements
    refs = set()
    for value in movements:
        assert value.content["facts"] == {"reason": "unresolved_relationship"}
        refs.update(value.content["evidence_refs"])
    assert refs == {str(debit.id), str(credit.id)}
    assert len(movements) == 1
    assert await bank_digest(ledger) == before
    corrected = await write(
        ledger,
        "independent-insight-transfer-in",
        20000,
        target=cash,
        expected=credit.source_revision,
        merchant_name="Independent corrected transfer counterpart",
    )
    assert corrected.id == credit.id and corrected.source_revision == credit.source_revision + 1
    assert corrected.facts.normalized().amount_minor == 20000
    after_correction = await bank_digest(ledger)
    for value in movements:
        stale = await get(ledger, choice, value.id)
        assert stale.evidence_revision != stale.current_evidence_revision
        assert stale.effective_state == "invalidated" and stale.content == {}
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        relation = await economic_relationships.get(
            context, await resolve_scope(context, "workspace", [ledger[3].id]), relation.id
        )
    assert relation.evidence_revision != relation.current_evidence_revision
    rejected = await review_relationship(ledger, relation, "rejected")
    assert rejected.state == "rejected"
    refreshed = await refresh(ledger, choice)
    assert all(value.rule_id != "unresolved_money_movement" for value in refreshed.items)
    final = [await get(ledger, choice, value.id) for value in movements]
    assert all(value.state == "resolved" for value in final)
    assert await bank_digest(ledger) == after_correction


@pytest.mark.parametrize("trusted_history_source", [ROBUST_SOURCE], indirect=True)
async def test_actual_finite_history_supports_robust_purchase_and_covered_income_timing(
    insight_ledger, trusted_history_source
):
    ledger = insight_ledger
    worker, reader, accounts = trusted_history_source

    async def acquire():
        hint = await start(ledger, worker, kind="historical")
        for _ in range(10):
            if await execute_page(worker[1], hint, worker[2], reader) == "complete":
                return
        raise AssertionError("Finite independent Mock history did not complete")

    await acquire()
    cash = accounts["cash"]
    choice = await selection(ledger, accounts=(cash,), start=START, end_exclusive=END)
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        rows = await finance.list_transactions(
            context, await resolve_scope(context, "workspace", [ledger[3].id]), limit=100
        )
    rows = [row for row in rows if row.account_id == cash.id]
    assert len(rows) == 7
    for row in rows:
        kind = "income" if row.facts.normalized().amount_minor > 0 else "expense"
        await manual_type(ledger, row, kind)
        await confirm_category(
            ledger, row, "income.salary" if kind == "income" else "expenses.utilities"
        )
    await acquire()
    before = await bank_digest(ledger)
    config = RulePolicy(
        "independent-real-robust-observations",
        1,
        POLICY.thresholds,
        observation=ObservationPolicy(3, 7000, 3, 1, 2),
    )
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        current = await economic_contributions.contributions(context, choice)
        assert len(current.items) == 7 and not current.truncated
        expenses = [
            value for value in current.items if value.record.posting.economic_type == "expense"
        ]
        assert len(expenses) == 4
        assert all(
            value.record.category.category_code == "expenses.utilities"
            and value.record.category.confirmed
            and not value.record.category.needs_review
            and tuple(part.kind for part in value.parts) == ("expense",)
            for value in expenses
        )
        assert sorted(-value.record.posting.amount.amount_minor for value in expenses) == [
            10000,
            12000,
            14000,
            19000,
        ]
        # Bind readiness through the real P208 producer to these actual current
        # canonical contributions. Standalone P213 proof cannot attest economics.
        proof, _ = await income_cashflow._readiness(
            context,
            choice,
            EVALUATED,
            SOURCE_PROFILE,
            current.items,
            current.truncated,
            ("gross_spending", "economic_income"),
        )
        assert {value.metric_id for value in proof} == {"gross_spending", "economic_income"}
        for value in proof:
            assert value.comparison_eligible and not value.missing_requirements, (
                value.metric_id,
                value.status,
                value.missing_requirements,
                value.warnings,
            )
        result = await insight_rules.refresh(
            context,
            choice,
            EVALUATED,
            profile=SOURCE_PROFILE,
            reporting_date=date(2026, 10, 31),
            policy=config,
        )
    unusual = of_rule(result, "unusual_transaction")
    facts = unusual.content["facts"]
    assert facts["amount_minor"] == "19000" and facts["baseline_numerator"] == "12000"
    assert facts["baseline_denominator"] == facts["mad_denominator"] == "1"
    assert facts["mad_numerator"] == "2000"
    assert set(unusual.content["evidence_refs"]) == {
        str(row.id) for row in rows if row.facts.normalized().amount_minor < 0
    }
    delayed = of_rule(result, "income_pattern_changed")
    assert delayed.content["facts"]["last_date"] == "2026-09-15"
    assert delayed.content["facts"]["expected_date"] == "2026-09-22"
    assert "observed_through" not in delayed.content["facts"]
    assert delayed.content["facts"]["interval_days"] == "7"
    assert set(delayed.content["evidence_refs"]) == {
        str(row.id) for row in rows if row.facts.normalized().amount_minor > 0
    }
    assert await bank_digest(ledger) == before


@pytest.mark.parametrize("trusted_history_source", [PRICE_SOURCE], indirect=True)
async def test_price_dismissal_replay_and_clock_only_refresh_never_resurface_same_facts(
    insight_ledger,
    trusted_history_source,
    migration_engine,
):
    ledger = insight_ledger
    choice, _ = await acquire_recurring_source(ledger, trusted_history_source)
    first = of_rule(
        await refresh(ledger, choice, profile=SOURCE_PROFILE, policy=POLICY),
        "recurring_price_increase",
    )
    repeated = of_rule(
        await refresh(ledger, choice, profile=SOURCE_PROFILE, policy=POLICY),
        "recurring_price_increase",
    )
    assert repeated.id == first.id and repeated.revision == first.revision
    decision = insight_rules.InsightDismiss(
        expected_revision=first.revision,
        evidence_revision=first.current_evidence_revision,
        request_id=uuid4(),
        confirmed=True,
    )
    hidden = await dismiss(ledger, choice, first, decision=decision)
    retry = await dismiss(ledger, choice, first, decision=decision)
    assert retry.id == first.id and retry.revision == hidden.revision
    assert hidden.state == retry.state == "dismissed"
    later = of_rule(
        await refresh(
            ledger,
            choice,
            profile=SOURCE_PROFILE,
            policy=POLICY,
            evaluated_at=EVALUATED + timedelta(seconds=30),
        ),
        "recurring_price_increase",
    )
    assert later.id == first.id and later.state == "dismissed"
    assert later.facts_revision == first.facts_revision
    with migration_engine.connect() as db:
        assert (
            db.scalar(
                text(
                    "SELECT count(*) FROM app.insights WHERE tenant_id=:tenant AND rule_id='recurring_price_increase'"
                ),
                {"tenant": ledger[3].tenant_id},
            )
            == 1
        )
        assert (
            db.scalar(
                text(
                    "SELECT count(*) FROM app.insight_requests WHERE tenant_id=:tenant AND request_id=:request"
                ),
                {"tenant": ledger[3].tenant_id, "request": decision.request_id},
            )
            == 1
        )


@pytest.mark.parametrize("mutation", ["corrected", "removed"])
@pytest.mark.parametrize("trusted_history_source", [PRICE_SOURCE], indirect=True)
async def test_actual_source_correction_or_removal_withholds_old_price_and_resolves_generation(
    insight_ledger,
    trusted_history_source,
    mutation,
):
    ledger = insight_ledger
    choice, rows = await acquire_recurring_source(ledger, trusted_history_source)
    price = of_rule(
        await refresh(ledger, choice, profile=SOURCE_PROFILE, policy=POLICY),
        "recurring_price_increase",
    )
    latest = max(rows, key=lambda row: row.facts.transaction_date)
    await write(
        ledger,
        "independent-price-10",
        -9000 if mutation == "corrected" else -7500,
        target=trusted_history_source[2]["cash"],
        expected=latest.source_revision,
        transaction_date=date(2026, 10, 12),
        merchant_name="Independent price utility",
        status="removed" if mutation == "removed" else "posted",
    )
    changed = await bank_digest(ledger)
    old = await get(ledger, choice, price.id, evaluated_at=EVALUATED, profile=SOURCE_PROFILE)
    assert old.evidence_revision != old.current_evidence_revision
    assert old.effective_state == "invalidated" and old.content == {}
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        history = await insight_rules.history(
            context, choice, price.id, evaluated_at=EVALUATED, profile=SOURCE_PROFILE
        )
    assert history.items == [] and history.coverage == "source_incompatible"
    refreshed = await refresh(ledger, choice, profile=SOURCE_PROFILE, policy=POLICY)
    assert all(item.rule_id != "recurring_price_increase" for item in refreshed.items)
    resolved = await get(ledger, choice, price.id)
    assert resolved.state == "resolved" and resolved.content == {}
    assert await bank_digest(ledger) == changed


async def test_quality_read_requires_actual_evaluation_and_rechecks_current_owner(insight_ledger):
    ledger = insight_ledger
    choice, item = await quality_source(ledger)
    assert item.content["facts"]["status"] in {"unknown", "not_ready"}
    assert (await get(ledger, choice, item.id)).content == {}
    assert (await get(ledger, choice, item.id, evaluated_at=EVALUATED)).content == item.content
    earlier = await get(ledger, choice, item.id, evaluated_at=EVALUATED - timedelta(seconds=1))
    assert earlier.content == {} and earlier.effective_state == "invalidated"
    with pytest.raises(FinancialAccessDenied):
        await get(ledger, choice, item.id, actor=ledger[2], evaluated_at=EVALUATED)
    with pytest.raises(FinancialAccessDenied):
        await dismiss(ledger, choice, item, actor=ledger[2])


async def test_stale_dismiss_revision_cannot_overwrite_new_suppression(insight_ledger):
    ledger = insight_ledger
    choice, item = await quality_source(ledger)
    hidden = await dismiss(ledger, choice, item)
    with pytest.raises(FinancialConflict):
        await dismiss(ledger, choice, item)
    current = await get(ledger, choice, item.id)
    assert current.state == "dismissed" and current.revision == hidden.revision


async def test_current_insight_read_serializes_consent_revocation_and_saved_dismissal_is_denied(
    insight_ledger,
    migration_engine,
):
    ledger = insight_ledger
    choice, item = await quality_source(ledger)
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
            captured["item"] = await insight_rules.get(
                context, choice, item.id, evaluated_at=EVALUATED
            )
            entered.set()
            await release.wait()

    async def revoker(captured, attempting):
        async with tenant_transaction(ledger[0], ledger[1]) as context:
            captured["waiting_pid"] = await context.session.scalar(text("SELECT pg_backend_pid()"))
            attempting.set()
            await privacy.revoke(context, consent)

    captured = await run_fenced_read(reader, revoker, migration_engine)
    assert captured["item"].content
    with pytest.raises(FinancialAccessDenied):
        await get(ledger, choice, item.id, evaluated_at=EVALUATED)
    with pytest.raises(FinancialAccessDenied):
        await dismiss(ledger, choice, item)


async def test_different_current_workspace_and_other_tenant_cannot_open_saved_insight(
    insight_ledger, migration_engine
):
    ledger_value = insight_ledger
    choice, item = await quality_source(ledger_value)
    business = await account(
        ledger_value, "independent-insight-business", workspace=ledger_value[4]
    )
    other = await selection(ledger_value, accounts=(business,), workspaces=(ledger_value[4],))
    with pytest.raises(FinancialAccessDenied):
        await get(ledger_value, other, item.id)
    isolated = ledger.__wrapped__(migration_engine)
    foreign = await anext(isolated)
    try:
        with pytest.raises(FinancialAccessDenied):
            await get(foreign, choice, item.id)
        foreign_choice = await selection(foreign, accounts=(foreign[8],))
        with pytest.raises(FinancialAccessDenied):
            await get(foreign, foreign_choice, item.id)
    finally:
        await isolated.aclose()


async def test_private_insight_tables_and_fixed_function_acl_are_not_app_write_authority(
    insight_ledger, migration_engine
):
    ledger = insight_ledger
    choice, item = await quality_source(ledger)
    for statement in (
        "SELECT * FROM app.insights WHERE id=:id",
        "UPDATE app.insights SET state='dismissed' WHERE id=:id",
        "DELETE FROM app.insight_history WHERE insight_id=:id",
        "DELETE FROM app.insight_requests WHERE insight_id=:id",
    ):
        with pytest.raises(DBAPIError) as denied:
            async with tenant_transaction(ledger[0], ledger[1]) as context:
                await context.session.execute(text(statement), {"id": item.id})
        assert getattr(denied.value.orig, "sqlstate", None) == "42501"
    with migration_engine.connect() as db:
        row = db.execute(
            text(
                "SELECT p.prosecdef,p.proconfig,has_function_privilege('fincopilot_app',p.oid,'EXECUTE'),"
                "EXISTS(SELECT 1 FROM aclexplode(coalesce(p.proacl,acldefault('f',p.proowner))) a "
                "WHERE a.grantee=0 AND a.privilege_type='EXECUTE') "
                "FROM pg_proc p JOIN pg_namespace n ON n.oid=p.pronamespace "
                "WHERE n.nspname='app' AND p.proname='insight_record'"
            )
        ).one()
    assert tuple(row) == (True, ["search_path=pg_catalog, pg_temp"], False, False)


@pytest.mark.parametrize("trusted_history_source", [TREND_SOURCE], indirect=True)
async def test_category_rule_reuses_actual_two_period_contributors_and_requires_both_thresholds(
    insight_ledger,
    trusted_history_source,
):
    ledger = insight_ledger
    await acquire_trend_source(ledger, trusted_history_source)
    cash = trusted_history_source[2]["cash"]
    rows = await classify_acquired(ledger, cash)
    choice = await trend_query(ledger, accounts=(cash,))
    before = await bank_digest(ledger)

    async def actual(policy):
        async with tenant_transaction(ledger[0], ledger[1]) as context:
            return await insight_rules.refresh(
                context,
                choice,
                TREND_EVALUATED,
                profile=TREND_PROFILE,
                reporting_date=TREND_PERIODS.current.start,
                policy=policy,
                periods=TREND_PERIODS,
            )

    boundary = RulePolicy(
        "independent-category-both-boundaries",
        1,
        (CurrencyThreshold("USD", 2, 16500, 33, 59, 1500),),
    )
    result = await actual(boundary)
    category = of_rule(result, "category_spend_increase")
    facts = category.content["facts"]
    assert facts["old_amount_minor"] == "29500"
    assert facts["new_amount_minor"] == "46000" and facts["change_minor"] == "16500"
    assert facts["currency"] == "USD" and facts["category"].startswith("expenses.food")
    assert set(category.content["evidence_refs"]) == {str(row.id) for row in rows}
    assert category.period_start == TREND_PERIODS.previous.start
    assert category.period_end_exclusive == TREND_PERIODS.current.end_exclusive
    for name, version, threshold in (
        (
            "independent-category-stricter-absolute",
            2,
            CurrencyThreshold("USD", 2, 16501, 33, 59, 1500),
        ),
        (
            "independent-category-stricter-relative",
            3,
            CurrencyThreshold("USD", 2, 16500, 34, 59, 1500),
        ),
    ):
        suppressed = await actual(RulePolicy(name, version, (threshold,)))
        assert all(item.rule_id != "category_spend_increase" for item in suppressed.items)
    assert await bank_digest(ledger) == before
