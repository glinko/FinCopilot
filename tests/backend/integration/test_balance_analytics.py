"""Actual Owner balances, selected provenance and historical observations in PostgreSQL."""

from datetime import datetime, timedelta, timezone
from decimal import Decimal
from uuid import uuid4

import pytest
from financial_fixture import tenant_transaction
from fincopilot_api import balance_analytics, balance_sync, finance, privacy, reconciliation
from fincopilot_api.providers.contracts import ProviderBalance
from fincopilot_api.providers.quiltt import Account
from fincopilot_api.settings import load_migration_settings
from fincopilot_api.workspace_authorization import resolve_scope
from fincopilot_financial_domain.errors import FinancialAccessDenied
from fincopilot_financial_domain.metric_readiness import ClockRule, MetricProfile, MetricRule
from fincopilot_financial_domain.models import BalanceInput
from fincopilot_financial_domain.money import Money
from sqlalchemy import text
from test_analytics_history_proof import complete as acquire_history
from test_analytics_history_proof import trusted_history_source as trusted_history_source
from test_analytics_races import run_fenced_read
from test_balance_sync import selected as selected
from test_balance_sync import sync_source as sync_source
from test_finance import ledger as ledger
from test_initial_sync import sandbox as sandbox
from test_initial_sync import source as source
from test_privacy import clear_financial_consent
from test_reconciliation import mock_binding as mock_binding
from test_reconciliation import recon_source as recon_source
from test_transfer_matching import account, bank_digest, selection

pytestmark = pytest.mark.integration
NOW = datetime(2026, 12, 1, 12, tzinfo=timezone.utc)
PROFILE = MetricProfile(
    "independent-current-balances",
    "fixture-v1",
    tuple(
        MetricRule(
            metric,
            balance=ClockRule(
                timedelta(hours=2),
                frozenset({"mock_balance_observation_v1", "provider_record_instant"}),
            ),
        )
        for metric in (
            "observed_cash_current",
            "observed_cash_available",
            "observed_liabilities",
            "observed_net_position",
        )
    ),
)


@pytest.fixture
async def comparable_balance_source(ledger, trusted_history_source, migration_engine):
    """Delete this test's balance children before the shared source parent ends."""
    selected_source = trusted_history_source
    tenant = ledger[3].tenant_id
    binding = selected_source[0][0]
    assert tenant == ledger[0].kw["info"]["tenant_id"]
    params = {
        "tenant": tenant,
        "binding": binding,
        "workspace": ledger[3].id,
        "namespace": ledger[0].kw["info"]["namespace_id"],
    }
    settings = load_migration_settings()
    try:
        yield selected_source
    finally:
        # Only this nonce's synthetic balance observations are owned here.
        # Parent cleanup must retain its FK until these children are gone.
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
                db.scalar(text("SELECT slug FROM app.tenants WHERE id=:tenant"), params)
                == "finance-" + tenant.hex
            )
            assert tuple(
                db.execute(
                    text(
                        "SELECT provider,environment FROM app.provider_namespaces "
                        "WHERE tenant_id=:tenant AND id=:namespace"
                    ),
                    params,
                ).one()
            ) == ("mock", "synthetic")
            assert tuple(
                db.execute(
                    text(
                        "SELECT c.adapter,c.environment,p.authorized_user_id FROM app.provider_source_bindings b "
                        "JOIN app.provider_configurations c ON c.tenant_id=b.tenant_id AND c.id=b.configuration_id "
                        "JOIN app.provider_profiles p ON p.tenant_id=b.tenant_id AND p.id=b.profile_id "
                        "WHERE b.tenant_id=:tenant AND b.id=:binding AND b.workspace_id=:workspace"
                    ),
                    params,
                ).one()
            ) == ("mock", "synthetic", ledger[1].id)
            db.execute(
                text(
                    "DELETE FROM app.balance_snapshots WHERE tenant_id=:tenant AND binding_id=:binding "
                    "AND source_workspace_id=:workspace"
                ),
                params,
            )


async def record(
    ledger, target, reference, current, available=None, *, at=NOW, credit=None, limit=None
):
    unit = target.details.currency

    def money(value):
        return None if value is None else Money(value, unit, 2)

    async with tenant_transaction(ledger[0], ledger[1]) as context:
        return await finance.record_balance(
            context,
            await resolve_scope(context, "unified", None),
            target.id,
            reference,
            BalanceInput(money(current), money(available), money(limit), money(credit), at),
        )


async def report(
    ledger, selected, *, actor=None, evaluated_at=NOW + timedelta(minutes=1), **options
):
    async with tenant_transaction(ledger[0], actor or ledger[1]) as context:
        return await balance_analytics.owner(context, selected, evaluated_at, **options)


def group(value, currency="USD"):
    return next(item for item in value.report.groups if item.currency == currency)


async def test_actual_cash_zero_available_and_credit_capacity_have_separate_owner_groups(ledger):
    await record(ledger, ledger[8], "p208-cash-current", 1000, 0)
    await record(ledger, ledger[9], "p208-legacy-card", 75000, credit=900000, limit=1000000)
    business = await account(ledger, "p208-business-cash", workspace=ledger[4])
    await record(ledger, business, "p208-business-current", 1200000, 1190000)
    selected = await selection(ledger, workspaces=(ledger[3], ledger[4]))
    actual = await report(ledger, selected, profile=PROFILE)
    totals = group(actual)
    assert totals.cash_current.observed == Money(1201000, "USD", 2)
    assert totals.cash_available.observed == Money(1190000, "USD", 2)
    assert totals.liabilities.observed is None and totals.liabilities.complete is None
    owners = {item.workspace_id: item for item in actual.report.workspace_groups}
    assert owners[ledger[3].id].cash_available.observed == Money(0, "USD", 2)
    assert owners[ledger[4].id].cash_available.observed == Money(1190000, "USD", 2)
    assert not hasattr(actual, "spendable") and not hasattr(actual.report, "net_worth")
    personal = await report(ledger, await selection(ledger, accounts=(ledger[8],)), profile=PROFILE)
    assert group(personal).cash_available.complete == Money(0, "USD", 2)
    assert str(business.id) not in repr(personal)


async def test_actual_new_unknown_balance_does_not_backfill_but_untimed_arrival_keeps_timed_selection(
    ledger,
):
    await record(ledger, ledger[8], "p208-known", 1000, 900, at=NOW - timedelta(hours=1))
    await record(ledger, ledger[8], "p208-new-unknown", None, None, at=NOW)
    selected = await selection(ledger, accounts=(ledger[8],))
    missing = await report(ledger, selected, profile=PROFILE)
    assert group(missing).cash_current.observed is None
    assert group(missing).cash_available.complete is None
    await record(ledger, ledger[8], "p208-untimed-arrival", 2000, 1900, at=None)
    still = await report(ledger, selected, profile=PROFILE)
    assert group(still).cash_current.observed is None
    # Actual timed ordering chooses the known latest source clock, not arrival.
    await record(ledger, ledger[8], "p208-new-timed", 3000, 2900, at=NOW + timedelta(seconds=1))
    fresh = await report(ledger, selected, profile=PROFILE)
    assert group(fresh).cash_current.observed == Money(3000, "USD", 2)
    assert group(fresh).cash_available.complete == Money(2900, "USD", 2)
    assert fresh.revision != still.revision


async def test_actual_history_has_only_real_snapshots_exact_source_delta_and_no_interpolation(
    ledger,
):
    start = NOW - timedelta(days=3)
    end = NOW - timedelta(days=1)
    opening = await record(ledger, ledger[8], "p208-history-open", 1000, 900, at=start)
    closing = await record(ledger, ledger[8], "p208-history-close", 1300, 1200, at=end)
    selected = await selection(ledger, accounts=(ledger[8],))
    actual = await report(ledger, selected, history_start=start, history_end_exclusive=end)
    item = actual.report.accounts[0]
    assert item.opening.id == opening and item.closing.id == closing
    assert item.observed_delta == Money(300, "USD", 2)
    assert {point.id for point in item.history} <= {opening, closing}
    assert len(item.history) <= 2
    assert actual.reconciliation[0].status == "not_comparable"
    assert "reporting_calendar_unconfigured" in actual.reconciliation[0].warnings
    # Transaction period does not turn dated balance snapshots into movements.
    oldperiod = await selection(
        ledger,
        accounts=(ledger[8],),
        start=datetime(2020, 1, 1).date(),
        end_exclusive=datetime(2020, 2, 1).date(),
    )
    old = await report(ledger, oldperiod)
    assert group(old).cash_current.observed == group(actual).cash_current.observed


async def test_actual_bound_normalizer_establishes_debt_sign_without_credit_as_cash(
    selected, ledger, migration_engine
):
    settings = load_migration_settings()
    with migration_engine.begin() as db:
        assert tuple(
            db.execute(
                text(
                    "SELECT environment,data_mode,project,instance_id FROM infra.environment_guard"
                )
            ).one()
        ) == ("development", "synthetic", "fincopilot-dev", settings.instance_id)
        assert (
            db.scalar(
                text("SELECT slug FROM app.tenants WHERE id=:tenant"),
                {"tenant": ledger[3].tenant_id},
            )
            == "finance-" + ledger[3].tenant_id.hex
        )
        db.execute(
            text(
                "INSERT INTO app.account_external_refs(tenant_id,workspace_id,connection_id,binding_id,account_id,external_id,proof_digest) VALUES(:tenant,:workspace,:connection,:binding,:account,'card',repeat('f',64))"
            ),
            {
                "tenant": ledger[3].tenant_id,
                "workspace": ledger[3].id,
                "connection": ledger[7].id,
                "binding": selected,
                "account": ledger[9].id,
            },
        )
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        scope = await balance_sync.prepare(context, selected)
        cash = next(item for item in scope.accounts if item.id == ledger[8].id)
        card = next(item for item in scope.accounts if item.id == ledger[9].id)
        await balance_sync.commit(
            context,
            scope,
            (
                ProviderBalance(
                    cash.external_id,
                    "p208-bound-cash",
                    BalanceInput(Money(285000, "USD", 2), Money(280000, "USD", 2), observed_at=NOW),
                ),
                ProviderBalance(
                    card.external_id,
                    "p208-bound-debt",
                    BalanceInput(
                        Money(75000, "USD", 2),
                        None,
                        Money(1000000, "USD", 2),
                        Money(900000, "USD", 2),
                        NOW,
                    ),
                ),
            ),
            NOW + timedelta(seconds=1),
        )
    selected_owner = await selection(ledger, accounts=(ledger[8], ledger[9]))
    actual = await report(ledger, selected_owner, profile=PROFILE)
    totals = group(actual)
    assert totals.cash_current.observed == Money(285000, "USD", 2)
    assert totals.cash_available.observed == Money(280000, "USD", 2)
    assert totals.liabilities.observed == Money(75000, "USD", 2)
    assert totals.net_position.observed == Money(210000, "USD", 2)
    assert totals.liabilities.complete == Money(75000, "USD", 2)
    assert totals.net_position.complete == Money(210000, "USD", 2)
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        scope = await balance_sync.prepare(context, selected)
        await balance_sync.commit(
            context,
            scope,
            (
                ProviderBalance(
                    card.external_id,
                    "p208-bound-credit-balance",
                    BalanceInput(
                        Money(-750, "USD", 2),
                        None,
                        Money(1000000, "USD", 2),
                        Money(900000, "USD", 2),
                        NOW + timedelta(seconds=2),
                    ),
                ),
            ),
            NOW + timedelta(seconds=3),
        )
    credit = await report(ledger, selected_owner, profile=PROFILE)
    assert group(credit).liabilities.observed == Money(0, "USD", 2)
    assert group(credit).debt_overpayment == Money(750, "USD", 2)
    assert group(credit).cash_current.observed == Money(285000, "USD", 2)
    assert group(credit).net_position.complete is None


async def test_actual_balance_inventory_keeps_unknown_accounts_and_currency_precision(ledger):
    await record(ledger, ledger[8], "p208-large-cash", 9007199254740993, 9007199254740992)
    missing = await account(ledger, "p208-missing-cash")
    euro = await account(ledger, "p208-euro-cash", currency="EUR")
    await record(ledger, euro, "p208-euro-current", 10000, 9000)
    actual = await report(ledger, await selection(ledger, currency=None), profile=PROFILE)
    assert {item.currency for item in actual.report.groups} == {"USD", "EUR"}
    assert group(actual).cash_current.observed.to_json()["amount_minor"] == "9007199254740993"
    assert group(actual).cash_current.complete is None
    assert missing.id in group(actual).cash_current.missing_account_ids
    assert group(actual, "EUR").cash_current.observed == Money(10000, "EUR", 2)


async def test_current_balance_read_fences_revocation_and_saved_selection_never_bypasses(
    ledger, migration_engine
):
    await record(ledger, ledger[8], "p208-fenced-balance", 1000, 900)
    selected = await selection(ledger, accounts=(ledger[8],))
    with pytest.raises(FinancialAccessDenied):
        await report(ledger, selected, actor=ledger[2])
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        consent = next(
            item.id
            for item in await privacy.list_consents(context, limit=100)
            if item.workspace_id == ledger[3].id
            and item.purpose == "financial_data"
            and item.revoked_at is None
        )

    async def reader(captured, entered, release):
        async with tenant_transaction(ledger[0], ledger[1]) as context:
            captured["reader_pid"] = await context.session.scalar(text("SELECT pg_backend_pid()"))
            captured["value"] = await balance_analytics.owner(
                context, selected, NOW + timedelta(minutes=1), profile=PROFILE
            )
            assert group(captured["value"]).cash_current.observed == Money(1000, "USD", 2)
            entered.set()
            await release.wait()

    async def revoker(captured, attempting):
        async with tenant_transaction(ledger[0], ledger[1]) as context:
            captured["waiting_pid"] = await context.session.scalar(text("SELECT pg_backend_pid()"))
            attempting.set()
            await privacy.revoke(context, consent)

    await run_fenced_read(reader, revoker, migration_engine)
    with pytest.raises(FinancialAccessDenied):
        await report(ledger, selected)


async def test_actual_comparable_snapshot_delta_warns_on_cash_mismatch_without_balancing_records(
    ledger, comparable_balance_source
):
    from fincopilot_api.providers.mock import DAY
    from test_income_cashflow import METRICS
    from test_income_cashflow import PROFILE as income_profile

    _, _, accounts = comparable_balance_source
    await acquire_history(ledger, comparable_balance_source)
    start = datetime.combine(DAY, datetime.min.time(), timezone.utc)
    end = start + timedelta(days=1)
    evaluated = end + timedelta(minutes=1)
    # Same real source binding for dated transaction acquisition and normalized
    # balance observations. A legacy local row is not a fabricated source match.
    binding = comparable_balance_source[0][0]
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        scope = await balance_sync.prepare(context, binding)
        account = next(item for item in scope.accounts if item.id == accounts["cash"].id)
        for reference, at in (("p208-anchor-open", start), ("p208-anchor-close", end)):
            await balance_sync.commit(
                context,
                scope,
                (
                    ProviderBalance(
                        account.external_id,
                        reference,
                        BalanceInput(
                            Money(100000, "USD", 2), Money(90000, "USD", 2), observed_at=at
                        ),
                    ),
                ),
                evaluated,
            )
    # Refresh a genuine current bank-history head after the balance observations;
    # never replace acquisition with a hand-written completeness or rights flag.
    await acquire_history(ledger, comparable_balance_source)
    selected = await selection(
        ledger, accounts=(accounts["cash"],), start=DAY, end_exclusive=DAY + timedelta(days=1)
    )
    # Fixture-only clocks, not a production freshness decision or a client proof.
    rules = tuple(
        MetricRule(
            metric, history=ClockRule(timedelta(days=2), frozenset({"mock-bounded-snapshot-v1"}))
        )
        for metric in METRICS
    )
    policy = MetricProfile(
        income_profile.profile_id,
        "comparable-fixture-v1",
        rules
        + tuple(
            MetricRule(
                metric,
                balance=ClockRule(
                    timedelta(days=2),
                    frozenset({"mock_balance_observation_v1", "provider_record_instant"}),
                ),
            )
            for metric in (
                "observed_cash_current",
                "observed_cash_available",
                "observed_liabilities",
                "observed_net_position",
            )
        ),
    )
    calendar = balance_analytics.ReportingCalendar("fixture-utc-v1", timezone.utc, (ledger[3].id,))
    before = await bank_digest(ledger)
    actual = await report(
        ledger,
        selected,
        evaluated_at=evaluated,
        profile=policy,
        history_start=start,
        history_end_exclusive=end,
        calendar=calendar,
    )
    assert len(actual.reconciliation) == 1
    comparison = actual.reconciliation[0]
    assert comparison.status == "mismatch"
    assert comparison.observed_delta == Money(0, "USD", 2)
    assert comparison.cash_movement == Money(-118500, "USD", 2)
    assert comparison.opening_id != comparison.closing_id
    assert comparison.warnings
    assert await bank_digest(ledger) == before
    partial = await report(
        ledger,
        selected,
        evaluated_at=evaluated,
        history_start=start,
        history_end_exclusive=end,
        calendar=calendar,
    )
    assert partial.reconciliation[0].status == "not_comparable"
    assert await bank_digest(ledger) == before


async def test_actual_alias_balance_source_choice_is_unique_and_noop_selection_changes_revision(
    selected, recon_source, ledger, migration_engine
):
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        canonical = await balance_sync.prepare(context, selected)
        unobserved = await balance_sync.prepare(context, recon_source[0])
    source_account = unobserved.accounts[0].id
    settings = load_migration_settings()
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
                    "SELECT current_user,rolsuper,rolcreatedb,rolcreaterole,rolreplication,rolbypassrls FROM pg_roles WHERE rolname=current_user"
                )
            ).one()
        ) == ("fincopilot_migrator", False, False, False, False, False)
        assert (
            db.scalar(
                text("SELECT slug FROM app.tenants WHERE id=:tenant"),
                {"tenant": ledger[3].tenant_id},
            )
            == "finance-" + ledger[3].tenant_id.hex
        )
        assert (
            db.scalar(
                text(
                    "SELECT count(*) FROM app.balance_snapshots WHERE tenant_id=:tenant AND account_id=:account"
                ),
                {"tenant": ledger[3].tenant_id, "account": source_account},
            )
            == 0
        )
        # Declare this fictional fixture's checking subtype before any balance
        # exists, exactly as the accepted P114 alias golden. No canonical link,
        # choice, source proof, observation or financial grant is manufactured.
        changed = db.execute(
            text(
                "UPDATE app.accounts SET account_type='checking' WHERE tenant_id=:tenant AND id=:account AND source_workspace_id=:workspace"
            ),
            {"tenant": ledger[3].tenant_id, "account": source_account, "workspace": ledger[3].id},
        )
        assert changed.rowcount == 1
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        incoming = await balance_sync.prepare(context, recon_source[0])
        canonical_ids = await balance_sync.commit(
            context,
            canonical,
            (
                ProviderBalance(
                    canonical.accounts[0].external_id,
                    "p208-canonical-balance",
                    BalanceInput(Money(11100, "USD", 2), Money(11000, "USD", 2), observed_at=NOW),
                ),
            ),
            NOW,
        )
        alias_ids = await balance_sync.commit(
            context,
            incoming,
            (
                Account.model_validate(
                    {
                        "id": incoming.accounts[0].external_id,
                        "kind": "DEPOSITORY",
                        "currencyCode": "USD",
                        "provider": "MOCK",
                        "balance": {
                            "id": "p208-alias-balance",
                            "at": NOW,
                            "source": "SYNC",
                            "current": Decimal("222.00"),
                            "available": Decimal("221.00"),
                            "limit": None,
                        },
                    }
                ),
            ),
            NOW,
        )
        await reconciliation.link_accounts(
            context,
            incoming.binding,
            incoming.accounts[0].id,
            canonical.binding,
            canonical.accounts[0].id,
            uuid4(),
        )
        await reconciliation.choose_source(
            context, canonical.binding, canonical.accounts[0].id, 0, uuid4()
        )
        await balance_sync.choose_source(
            context, canonical.accounts[0].id, incoming.binding, 0, uuid4()
        )
    owner = await selection(ledger, accounts=(ledger[8],))
    options = {
        "history_start": NOW - timedelta(days=1),
        "history_end_exclusive": NOW + timedelta(seconds=1),
    }
    actual = await report(ledger, owner, **options)
    assert len(actual.report.accounts) == 1
    assert actual.report.accounts[0].account_id == canonical.accounts[0].id
    assert actual.report.accounts[0].latest.id == alias_ids[0]
    assert group(actual).cash_current.observed == Money(22200, "USD", 2)
    assert group(actual).cash_available.observed == Money(22100, "USD", 2)
    assert group(actual).cash_current.known_accounts == 1
    assert {point.id for point in actual.report.accounts[0].history} == set(alias_ids)
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        await balance_sync.choose_source(
            context, canonical.accounts[0].id, incoming.binding, 1, uuid4()
        )
    repeated = await report(ledger, owner, **options)
    assert group(repeated).cash_current.observed == Money(22200, "USD", 2)
    assert repeated.report.accounts[0].latest.id == actual.report.accounts[0].latest.id
    assert (
        repeated.scope_key == actual.scope_key
        and repeated.authority_revision == actual.authority_revision
    )
    assert repeated.revision != actual.revision
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        await balance_sync.choose_source(
            context, canonical.accounts[0].id, canonical.binding, 2, uuid4()
        )
    restored = await report(ledger, owner, **options)
    assert group(restored).cash_current.observed == Money(11100, "USD", 2)
    assert restored.report.accounts[0].latest.id == canonical_ids[0]
    assert {point.id for point in restored.report.accounts[0].history} == set(canonical_ids)
    await clear_financial_consent(ledger[0], ledger[1], ledger[3].id)
    with pytest.raises(FinancialAccessDenied):
        await report(ledger, owner, **options)
