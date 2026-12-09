"""Real Owner planning decisions, canonical settlement and concurrent review."""

import asyncio
import json
from contextlib import asynccontextmanager
from dataclasses import replace
from datetime import date, timedelta
from uuid import UUID, uuid4

import pytest
from financial_fixture import tenant_transaction
from fincopilot_api import finance, planning_inputs, privacy, reconciliation
from fincopilot_api.initial_sync import BankPage
from fincopilot_api.providers.contracts import ProviderTransaction
from fincopilot_api.settings import load_migration_settings
from fincopilot_api.workspace_authorization import resolve_scope
from fincopilot_financial_domain.errors import (
    FinancialAccessDenied,
    FinancialConflict,
    FinancialValidation,
)
from pydantic import ValidationError
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from test_analytics_history_proof import trusted_history_source as trusted_history_source
from test_analytics_races import run_fenced_read
from test_finance import facts
from test_finance import ledger as ledger
from test_initial_sync import execute_page, start
from test_reconciliation import apply as apply_reconciliation
from test_reconciliation import transactions
from test_transfer_matching import account, bank_digest, selection, write

pytestmark = pytest.mark.integration
DAY = date(2026, 11, 1)
TABLES = ("planning_requests", "planning_revisions", "planning_occurrences", "planning_plans")


async def ingest(ledger, selected, *values):
    """Acquire finite synthetic cash facts independent of authorized-account ordering."""

    @asynccontextmanager
    async def reader(claim):
        class Reader:
            async def fetch(self, scope, cursor):
                assert cursor is None and scope.adapter == "mock"
                assert any(account.external_id == "cash" for account in scope.accounts)
                rows = tuple(
                    ProviderTransaction(
                        "cash",
                        identity,
                        replace(
                            facts(int(amount)),
                            status=status,
                            transaction_date=date(2026, 12, 1),
                        ),
                    )
                    for identity, amount, status in values
                )
                return BankPage(rows, None)

        yield Reader()

    hint = await start(ledger, selected)
    assert await execute_page(selected[1], hint, selected[2], reader) == "complete"
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        return await reconciliation.candidates(context, selected[0], 100)


@pytest.fixture
async def planning_ledger(ledger, migration_engine):
    tenant = ledger[3].tenant_id
    assert tenant == ledger[0].kw["info"]["tenant_id"]
    settings = load_migration_settings()
    try:
        yield ledger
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


def money(minor, currency="USD"):
    return planning_inputs.MoneyInput(
        amount_minor=str(minor), currency=currency, currency_exponent=2
    )


def plan_data(ledger, *, accounts=None, workspace=None, reserves=(), start=DAY, **changes):
    return planning_inputs.PlanInput(
        **{
            "workspace_id": (workspace or ledger[3]).id,
            "account_ids": tuple(row.id for row in (accounts or (ledger[8],))),
            "currency": "USD",
            "currency_exponent": 2,
            "start": start,
            "end_exclusive": start + timedelta(days=30),
            "reserves": reserves,
            "coverage": planning_inputs.CoverageInput(
                accounts=True, obligations=True, essential_spending=True
            ),
            **changes,
        }
    )


def occurrence_data(ledger, *, account_id=None, identity=None, minor=5000, due=DAY, **changes):
    return planning_inputs.OccurrenceInput(
        **{
            "id": identity or uuid4(),
            "account_id": account_id or ledger[8].id,
            "kind": "bill",
            "amount": planning_inputs.AmountInput(minimum=money(minor), maximum=money(minor)),
            "due": None if due is None else planning_inputs.DueInput(start=due, end=due),
            "state": "confirmed",
            "origin": "manual",
            "series_id": None,
            **changes,
        }
    )


async def make_plan(ledger, *, choice=None, data=None, identity=None, expected=0, request=None):
    data = data or plan_data(ledger)
    choice = choice or await selection(ledger, accounts=(ledger[8],))
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        proof = await planning_inputs.scope_revision(context, choice, data)
        decision = planning_inputs.PlanDecision(
            id=identity or uuid4(),
            expected_revision=expected,
            request_id=request or uuid4(),
            evidence_revision=proof,
            confirmed=True,
        )
        result = await planning_inputs.put_plan(context, choice, data, decision)
    return choice, result, decision


async def put_occurrence(ledger, choice, plan, *, data=None, expected=0, request=None):
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        current = await planning_inputs.get_plan(context, choice, plan.id)
        decision = planning_inputs.WriteDecision(
            expected_revision=expected,
            request_id=request or uuid4(),
            evidence_revision=current.current_evidence_revision,
            confirmed=True,
        )
        item = await planning_inputs.put_occurrence(
            context,
            choice,
            plan.id,
            data or occurrence_data(ledger),
            decision,
        )
    return item, decision


async def get_occurrence(ledger, choice, identity, *, actor=None):
    async with tenant_transaction(ledger[0], actor or ledger[1]) as context:
        return await planning_inputs.get_occurrence(context, choice, identity)


async def calendar(ledger, choice, plan, *, actor=None, day=DAY):
    async with tenant_transaction(ledger[0], actor or ledger[1]) as context:
        return await planning_inputs.calendar(context, choice, plan.id, day)


async def settle(ledger, choice, item, posting, *, request=None, expected=None):
    decision = planning_inputs.SettlementDecision(
        expected_revision=item.revision if expected is None else expected,
        request_id=request or uuid4(),
        evidence_revision=item.current_evidence_revision,
        transaction_id=posting.id if posting else None,
        source_revision=posting.source_revision if posting else None,
        confirmed=True,
    )
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        value = await planning_inputs.settle(context, choice, item.id, decision)
    return value, decision


async def test_plan_and_occurrence_replay_preserve_single_stable_identity_and_bank_facts(
    planning_ledger,
):
    ledger = planning_ledger
    before = await bank_digest(ledger)
    choice, plan, decision = await make_plan(ledger)
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        replay = await planning_inputs.put_plan(context, choice, plan.inputs, decision)
    assert replay.id == plan.id and replay.revision == plan.revision
    payload = occurrence_data(ledger)
    first, request = await put_occurrence(ledger, choice, plan, data=payload)
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        repeated = await planning_inputs.put_occurrence(context, choice, plan.id, payload, request)
    assert repeated.id == first.id and repeated.revision == first.revision
    result = await calendar(ledger, choice, plan)
    assert len(result.items) == len(result.prepared["outflows"]) == 1
    assert result.prepared["readiness"] == "ready" and result.prepared["estimate"] is None
    assert await bank_digest(ledger) == before


async def test_real_reserve_overlap_is_removed_once_and_expected_income_is_separate(
    planning_ledger,
):
    ledger = planning_ledger
    bill, payday = (
        occurrence_data(ledger),
        occurrence_data(ledger, kind="expected_income", minor=100000),
    )
    reserve = planning_inputs.ReserveInput(
        id=uuid4(), amount=money(10000), mode="incremental", covers=(bill.id,)
    )
    choice, plan, _ = await make_plan(ledger, data=plan_data(ledger, reserves=(reserve,)))
    await put_occurrence(ledger, choice, plan, data=bill)
    await put_occurrence(ledger, choice, plan, data=payday)
    result = await calendar(ledger, choice, plan)
    assert result.prepared["incremental_reserve"]["amount_minor"] == "5000"
    assert [row["id"] for row in result.prepared["outflows"]] == [str(bill.id)]
    assert [row["id"] for row in result.prepared["conditional_income"]] == [str(payday.id)]
    assert result.prepared["estimate"] is None


async def test_unknown_inputs_are_persisted_for_review_and_never_default_to_known_zero(
    planning_ledger,
):
    ledger = planning_ledger
    unknown = planning_inputs.CoverageInput(
        accounts=None, obligations=False, essential_spending=True
    )
    choice, plan, _ = await make_plan(
        ledger, data=plan_data(ledger, reserves=None, coverage=unknown)
    )
    await put_occurrence(ledger, choice, plan, data=occurrence_data(ledger, amount=None, due=None))
    result = await calendar(ledger, choice, plan)
    assert result.prepared["readiness"] == "not_ready"
    assert (
        result.prepared["reserve_floor"] is None and result.prepared["incremental_reserve"] is None
    )
    assert result.prepared["estimate"] is None and result.items[0].amount is None
    assert {
        "accounts_coverage_unconfirmed",
        "obligations_coverage_unconfirmed",
        "reserve_semantics_unknown",
        "occurrence_amount_unknown",
        "occurrence_date_unknown",
    } <= set(result.prepared["missing_requirements"])


async def test_card_currency_and_multi_context_accounts_do_not_become_personal_eligible_cash(
    planning_ledger,
):
    ledger = planning_ledger
    card = await selection(ledger, accounts=(ledger[9],))
    with pytest.raises(FinancialAccessDenied):
        await make_plan(ledger, choice=card, data=plan_data(ledger, accounts=(ledger[9],)))
    euro = await account(ledger, "independent-planning-euro", currency="EUR")
    selected = await selection(ledger, accounts=(euro,), currency="EUR")
    with pytest.raises(FinancialAccessDenied):
        await make_plan(ledger, choice=selected, data=plan_data(ledger, accounts=(euro,)))
    business = await account(ledger, "independent-planning-business", workspace=ledger[4])
    mixed = await selection(
        ledger, workspaces=(ledger[3], ledger[4]), accounts=(ledger[8], business)
    )
    with pytest.raises(FinancialValidation):
        await make_plan(ledger, choice=mixed)


async def test_pending_to_posted_same_canonical_source_is_one_occurrence_without_double_future_deduction(
    planning_ledger,
):
    ledger = planning_ledger
    pending = await write(
        ledger, "independent-planning-pending", -5000, status="pending", transaction_date=DAY
    )
    choice, plan, _ = await make_plan(ledger)
    item, _ = await put_occurrence(ledger, choice, plan)
    linked, decision = await settle(ledger, choice, item, pending)
    assert linked.effective_state == "matched_pending" and linked.settlement_id == pending.id
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        replay = await planning_inputs.settle(context, choice, item.id, decision)
    assert replay.revision == linked.revision
    posted = await write(
        ledger,
        "independent-planning-pending",
        -5000,
        expected=pending.source_revision,
        transaction_date=DAY,
    )
    assert posted.id == pending.id and posted.source_revision == 2
    actual = await get_occurrence(ledger, choice, item.id)
    assert actual.id == item.id and actual.settlement_id == pending.id
    assert actual.effective_state == "settled" and actual.settlement["source_revision"] == 2
    result = await calendar(ledger, choice, plan)
    assert result.prepared["outflows"] == []
    assert "cash_reflection_unverified" in result.prepared["missing_requirements"]
    assert result.prepared["readiness"] == "not_ready" and result.prepared["estimate"] is None


async def test_amount_correction_requires_review_and_explicit_manual_unmatch_preserves_history(
    planning_ledger,
):
    ledger = planning_ledger
    original = await write(ledger, "independent-planning-corrected", -5000, transaction_date=DAY)
    choice, plan, _ = await make_plan(ledger)
    item, _ = await put_occurrence(ledger, choice, plan)
    linked, _ = await settle(ledger, choice, item, original)
    changed = await write(
        ledger, "independent-planning-corrected", -7000, expected=1, transaction_date=DAY
    )
    review = await get_occurrence(ledger, choice, item.id)
    assert review.id == linked.id and review.effective_state == "needs_review"
    assert review.reason == "settlement_source_changed" and review.settlement is None
    with pytest.raises(FinancialConflict):
        await settle(ledger, choice, review, original)
    unlinked, _ = await settle(ledger, choice, review, None)
    assert unlinked.effective_state == "confirmed" and unlinked.settlement_id is None
    result = await calendar(ledger, choice, plan)
    assert len(result.prepared["outflows"]) == 1
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        source = await finance.get_transaction(
            context, await resolve_scope(context, "unified", None), changed.id
        )
    assert source.facts.normalized().amount_minor == -7000 and source.source_revision == 2


async def test_actual_pending_posted_link_cannot_settle_an_alias_as_a_second_obligation(
    planning_ledger,
    trusted_history_source,
):
    """Actual acquisition/reconciliation, not matching amount/date/merchant guesses."""
    ledger = planning_ledger
    source = trusted_history_source[0]
    cash = trusted_history_source[2]["cash"]
    day = date(2026, 12, 1)
    await ingest(ledger, source, ("independent-plan-pending-auth", "-5000", "pending"))
    pending = next(row for row in await transactions(ledger) if row.account_id == cash.id)
    choice = await selection(
        ledger,
        accounts=(cash,),
        start=day,
        end_exclusive=day + timedelta(days=30),
        include_pending=True,
    )
    _, plan, _ = await make_plan(
        ledger, choice=choice, data=plan_data(ledger, accounts=(cash,), start=day)
    )
    item, _ = await put_occurrence(
        ledger, choice, plan, data=occurrence_data(ledger, account_id=cash.id, due=day)
    )
    linked, _ = await settle(ledger, choice, item, pending)
    assert linked.effective_state == "matched_pending"
    observations = await ingest(ledger, source, ("independent-plan-posted-bank", "-5000", "posted"))
    alias = next(
        row
        for row in await transactions(ledger)
        if row.account_id == cash.id and row.id != pending.id
    )
    await apply_reconciliation(ledger, source, observations[-1], pending.id, 1, "pending_posted")
    current = await get_occurrence(ledger, choice, item.id)
    assert current.id == item.id and current.revision == linked.revision
    assert current.settlement_id == pending.id and current.effective_state == "settled"
    assert current.settlement["transaction_id"] == str(pending.id)
    assert current.settlement["source_revision"] == 2
    second, _ = await put_occurrence(
        ledger, choice, plan, data=occurrence_data(ledger, account_id=cash.id, due=day)
    )
    decision = planning_inputs.SettlementDecision(
        expected_revision=second.revision,
        request_id=uuid4(),
        evidence_revision=second.current_evidence_revision,
        transaction_id=alias.id,
        source_revision=2,
        confirmed=True,
    )
    with pytest.raises(FinancialValidation):
        async with tenant_transaction(ledger[0], ledger[1]) as context:
            await planning_inputs.settle(context, choice, second.id, decision)
    assert (await get_occurrence(ledger, choice, second.id)).settlement_id is None
    visible = [row for row in await transactions(ledger) if row.account_id == cash.id]
    assert len(visible) == 1 and visible[0].id == pending.id


async def test_one_bank_posting_cannot_settle_two_occurrences_across_plans(planning_ledger):
    ledger = planning_ledger
    source = await write(
        ledger, "independent-planning-unique-settlement", -5000, transaction_date=DAY
    )
    choice, first_plan, _ = await make_plan(ledger)
    _, second_plan, _ = await make_plan(ledger, choice=choice)
    first, _ = await put_occurrence(ledger, choice, first_plan)
    second, _ = await put_occurrence(ledger, choice, second_plan)
    await settle(ledger, choice, first, source)
    with pytest.raises(FinancialValidation):
        await settle(ledger, choice, second, source)
    unchanged = await get_occurrence(ledger, choice, second.id)
    assert unchanged.revision == second.revision and unchanged.settlement_id is None


async def test_explicit_reconciliation_after_two_settlements_withholds_both_colliding_occurrences(
    planning_ledger,
    trusted_history_source,
):
    """A later canonical merge cannot turn one cash posting into two settlements."""
    ledger = planning_ledger
    source = trusted_history_source[0]
    cash = trusted_history_source[2]["cash"]
    day = date(2026, 12, 1)
    observed = await ingest(
        ledger,
        source,
        ("independent-plan-family-a", "-5000", "posted"),
        ("independent-plan-family-b", "-5000", "posted"),
    )
    postings = [row for row in await transactions(ledger) if row.account_id == cash.id]
    assert len(postings) == 2
    first_source, second_source = postings
    choice = await selection(
        ledger, accounts=(cash,), start=day, end_exclusive=day + timedelta(days=30)
    )
    _, plan, _ = await make_plan(
        ledger, choice=choice, data=plan_data(ledger, accounts=(cash,), start=day)
    )
    first, _ = await put_occurrence(
        ledger, choice, plan, data=occurrence_data(ledger, account_id=cash.id, due=day)
    )
    second, _ = await put_occurrence(
        ledger, choice, plan, data=occurrence_data(ledger, account_id=cash.id, due=day)
    )
    first, _ = await settle(ledger, choice, first, first_source)
    second, _ = await settle(ledger, choice, second, second_source)
    assert first.effective_state == second.effective_state == "settled"
    observation = next(row for row in observed if UUID(row["transaction_id"]) == second_source.id)
    await apply_reconciliation(ledger, source, observation, first_source.id, 1, "same_transaction")
    after_merge = await bank_digest(ledger)
    current = [await get_occurrence(ledger, choice, item.id) for item in (first, second)]
    assert len({item.id for item in current}) == 2
    assert all(item.effective_state == "needs_review" for item in current)
    assert all(item.reason == "settlement_family_conflict" for item in current)
    assert all(item.amount.maximum.amount_minor == "5000" for item in current)
    result = await calendar(ledger, choice, plan, day=day)
    assert result.prepared["readiness"] == "not_ready" and result.prepared["estimate"] is None
    assert "occurrence_requires_review" in result.prepared["missing_requirements"]
    assert await bank_digest(ledger) == after_merge


async def test_simultaneous_explicit_settlement_review_has_one_cas_winner_and_one_effect(
    planning_ledger, migration_engine
):
    ledger = planning_ledger
    source = await write(ledger, "independent-planning-race", -5000, transaction_date=DAY)
    choice, plan, _ = await make_plan(ledger)
    item, _ = await put_occurrence(ledger, choice, plan)
    before = await bank_digest(ledger)
    results = await asyncio.gather(
        settle(ledger, choice, item, source),
        settle(ledger, choice, item, source),
        return_exceptions=True,
    )
    assert sum(isinstance(value, tuple) for value in results) == 1
    assert sum(isinstance(value, FinancialConflict) for value in results) == 1
    actual = await get_occurrence(ledger, choice, item.id)
    assert actual.revision == item.revision + 1 and actual.effective_state == "settled"
    with migration_engine.connect() as db:
        assert (
            db.scalar(
                text(
                    "SELECT count(*) FROM app.planning_revisions WHERE tenant_id=:tenant AND resource_id=:id AND reason='matched'"
                ),
                {"tenant": ledger[3].tenant_id, "id": item.id},
            )
            == 1
        )
    assert await bank_digest(ledger) == before


@pytest.mark.parametrize("state", ["settled", "matched_pending"])
async def test_api_and_fixed_sql_cannot_forge_settlement_state_without_a_canonical_posting(
    planning_ledger, state
):
    ledger = planning_ledger
    choice, plan, _ = await make_plan(ledger)
    data = occurrence_data(ledger)
    raw = data.model_dump(mode="json") | {"state": state}
    with pytest.raises(ValidationError):
        planning_inputs.OccurrenceInput.model_validate(raw)
    decision = planning_inputs.WriteDecision(
        expected_revision=0,
        request_id=uuid4(),
        evidence_revision=plan.current_evidence_revision,
        confirmed=True,
    )
    with pytest.raises(DBAPIError) as denied:
        async with tenant_transaction(ledger[0], ledger[1]) as context:
            await context.session.scalar(
                text(
                    "SELECT app.planning_occurrence_put(:workspace,:plan,CAST(:data AS jsonb),CAST(:decision AS jsonb))"
                ),
                {
                    "workspace": ledger[3].id,
                    "plan": plan.id,
                    "data": json.dumps(raw),
                    "decision": decision.model_dump_json(),
                },
            )
    assert getattr(denied.value.orig, "sqlstate", None) == "23514"
    assert (await calendar(ledger, choice, plan)).items == []


async def test_current_calendar_fences_consent_revocation_and_old_requests_cannot_restore_access(
    planning_ledger, migration_engine
):
    ledger = planning_ledger
    choice, plan, decision = await make_plan(ledger)
    item, _ = await put_occurrence(ledger, choice, plan)
    with pytest.raises(FinancialAccessDenied):
        await calendar(ledger, choice, plan, actor=ledger[2])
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
            captured["calendar"] = await planning_inputs.calendar(context, choice, plan.id, DAY)
            entered.set()
            await release.wait()

    async def revoker(captured, attempting):
        async with tenant_transaction(ledger[0], ledger[1]) as context:
            captured["waiting_pid"] = await context.session.scalar(text("SELECT pg_backend_pid()"))
            attempting.set()
            await privacy.revoke(context, consent)

    captured = await run_fenced_read(reader, revoker, migration_engine)
    assert captured["calendar"].items[0].id == item.id
    with pytest.raises(FinancialAccessDenied):
        await calendar(ledger, choice, plan)
    with pytest.raises(FinancialAccessDenied):
        async with tenant_transaction(ledger[0], ledger[1]) as context:
            await planning_inputs.put_plan(context, choice, plan.inputs, decision)


async def test_other_tenant_cannot_use_saved_plan_or_occurrence(planning_ledger, migration_engine):
    owned = planning_ledger
    choice, plan, _ = await make_plan(owned)
    item, _ = await put_occurrence(owned, choice, plan)
    isolated = ledger.__wrapped__(migration_engine)
    foreign = await anext(isolated)
    try:
        with pytest.raises(FinancialAccessDenied):
            async with tenant_transaction(foreign[0], foreign[1]) as context:
                await planning_inputs.get_plan(context, choice, plan.id)
        foreign_choice = await selection(foreign, accounts=(foreign[8],))
        with pytest.raises(FinancialAccessDenied):
            await get_occurrence(foreign, foreign_choice, item.id)
    finally:
        await isolated.aclose()


async def test_private_planning_state_has_no_direct_app_dml_or_public_helper_authority(
    planning_ledger, migration_engine
):
    ledger = planning_ledger
    choice, plan, _ = await make_plan(ledger)
    for statement in (
        "SELECT * FROM app.planning_plans WHERE id=:id",
        "UPDATE app.planning_plans SET revision=revision+1 WHERE id=:id",
        "DELETE FROM app.planning_revisions WHERE plan_id=:id",
        "DELETE FROM app.planning_requests WHERE plan_id=:id",
    ):
        with pytest.raises(DBAPIError) as denied:
            async with tenant_transaction(ledger[0], ledger[1]) as context:
                await context.session.execute(text(statement), {"id": plan.id})
        assert getattr(denied.value.orig, "sqlstate", None) == "42501"
    with migration_engine.connect() as db:
        row = db.execute(
            text(
                "SELECT p.prosecdef,p.proconfig,has_function_privilege('fincopilot_app',p.oid,'EXECUTE'),"
                "EXISTS(SELECT 1 FROM aclexplode(coalesce(p.proacl,acldefault('f',p.proowner))) a "
                "WHERE a.grantee=0 AND a.privilege_type='EXECUTE') FROM pg_proc p "
                "JOIN pg_namespace n ON n.oid=p.pronamespace WHERE n.nspname='app' AND p.proname='planning_source'"
            )
        ).one()
    assert tuple(row) == (True, ["search_path=pg_catalog, pg_temp"], False, False)
