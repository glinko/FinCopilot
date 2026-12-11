"""Actual restricted SQL parity and fences for bounded economic hydration."""

import json
import re
import time
from contextlib import asynccontextmanager
from dataclasses import asdict, replace
from datetime import date
from uuid import UUID, uuid4

import pytest
from financial_fixture import tenant_transaction
from fincopilot_api import economic_contributions as api
from fincopilot_api import finance, privacy, reconciliation
from fincopilot_api.analytics_scope import digest
from fincopilot_api.initial_sync import BankPage
from fincopilot_api.providers.contracts import ProviderTransaction
from fincopilot_api.settings import load_migration_settings
from fincopilot_api.workspace_authorization import resolve_scope
from fincopilot_financial_domain.errors import FinancialConflict, FinancialValidation
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from test_analytics_history_proof import trusted_history_source as trusted_history_source
from test_analytics_races import run_fenced_read
from test_economic_contributions import contribution_ledger as contribution_ledger
from test_economic_relationship_invariants import decision, proposal
from test_economic_relationship_invariants import economic_ledger as economic_ledger
from test_finance import facts
from test_finance import ledger as ledger
from test_initial_sync import execute_page, start
from test_privacy import clear_financial_consent
from test_reconciliation import apply as reconcile
from test_transfer_matching import account, selection, write

pytestmark = pytest.mark.integration
SIGNATURE = "app.contribution_batch_inputs(uuid[],uuid[],uuid[],uuid[],date,date,text)"
SQL = "SELECT app.contribution_batch_inputs(CAST(:workspaces AS uuid[]),CAST(:accounts AS uuid[]),CAST(:selected AS uuid[]),CAST(:transactions AS uuid[]),:start,:end,:currency)"
LEGACY = "SELECT app.contribution_inputs(CAST(:workspaces AS uuid[]),CAST(:accounts AS uuid[]),CAST(:transactions AS uuid[]),:start,:end,:currency)"


@pytest.fixture
async def recon_source(trusted_history_source):
    """Use the existing restricted DB-only source in either native harness."""
    return trusted_history_source[0]


async def bank_digest(ledger, migration_engine, accounts, expected_ids):
    """Guarded immutable-fact audit; application RLS is tested independently."""
    tenant = ledger[3].tenant_id
    assert tenant == ledger[0].kw["info"]["tenant_id"]
    assert accounts and len(accounts) == len(set(accounts))
    values = {"tenant": tenant, "workspace": ledger[3].id, "accounts": list(accounts)}
    settings = load_migration_settings()
    with migration_engine.begin() as db:
        db.execute(text("SET TRANSACTION READ ONLY"))
        # Match the application deadline; the migration connection normally has
        # a larger operator deadline, which must not mask an audit regression.
        db.execute(text("SET LOCAL statement_timeout='1500ms'"))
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
        assert db.scalar(text("SHOW transaction_read_only")) == "on"
        assert db.scalar(text("SHOW statement_timeout")) == "1500ms"
        assert (
            db.scalar(text("SELECT slug FROM app.tenants WHERE id=:tenant"), values)
            == "finance-" + tenant.hex
        )
        assert (
            db.scalar(
                text(
                    "SELECT owner_user_id FROM app.workspaces WHERE tenant_id=:tenant AND id=:workspace"
                ),
                values,
            )
            == ledger[1].id
        )
        observed_accounts = (
            db.execute(
                text(
                    "SELECT id FROM app.accounts WHERE tenant_id=:tenant AND source_workspace_id=:workspace "
                    "AND id=ANY(CAST(:accounts AS uuid[])) ORDER BY id"
                ),
                values,
            )
            .scalars()
            .all()
        )
        assert len(observed_accounts) == len(accounts) and set(observed_accounts) == set(accounts)
        headers = (
            db.execute(
                text(
                    "SELECT t.id,t.account_id,t.source_workspace_id,t.source_revision,"
                    "t.allocation_revision,t.active_allocation_set_id FROM app.transactions t "
                    "WHERE t.tenant_id=:tenant AND t.source_workspace_id=:workspace "
                    "AND t.account_id=ANY(CAST(:accounts AS uuid[])) ORDER BY t.id LIMIT 101"
                ),
                values,
            )
        ).all()
        # Never silently omit an unexpected extra source from the fingerprint.
        assert len(headers) <= 100, "Synthetic fingerprint source bound exceeded"
        identifiers = [row.id for row in headers]
        assert len(identifiers) == len(expected_ids) and set(identifiers) == set(expected_ids)
        versions = []
        for offset in range(0, len(identifiers), 25):
            versions.extend(
                (
                    db.execute(
                        text(
                            "SELECT t.id,t.source_revision,t.allocation_revision,t.active_allocation_set_id,"
                            "v.revision,v.amount_minor,v.source_amount_minor,v.source_sign,v.currency,"
                            "v.transaction_date,v.status FROM app.transactions t "
                            "JOIN app.transaction_versions v ON v.tenant_id=t.tenant_id AND v.transaction_id=t.id "
                            "WHERE t.tenant_id=:tenant AND t.source_workspace_id=:workspace "
                            "AND t.account_id=ANY(CAST(:accounts AS uuid[])) "
                            "AND t.id=ANY(CAST(:transactions AS uuid[])) "
                            "AND v.tenant_id=:tenant "
                            "ORDER BY t.id,v.revision"
                        ),
                        {**values, "transactions": identifiers[offset : offset + 25]},
                    )
                ).all()
            )
        return tuple(headers), tuple(versions)


async def ingest(ledger, selected, *values):
    """Acquire exact USD cash observations; never choose a random first account."""

    @asynccontextmanager
    async def observations(_claim):
        class Reader:
            async def fetch(self, claim, cursor):
                assert cursor is None and claim.adapter == "mock"
                cash = next(account for account in claim.accounts if account.external_id == "cash")
                assert cash.currency == "USD" and cash.exponent == 2
                return BankPage(
                    tuple(
                        ProviderTransaction(
                            cash.external_id,
                            identity,
                            replace(
                                facts(int(amount), currency=cash.currency),
                                status=status,
                                transaction_date=date(2026, 12, 1),
                            ),
                        )
                        for identity, amount, status in values
                    ),
                    None,
                )

        yield Reader()

    hint = await start(ledger, selected)
    assert await execute_page(selected[1], hint, selected[2], observations) == "complete"
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        return await reconciliation.candidates(context, selected[0], 100)


def params(selected, ids, output=None):
    return {
        **api.parameters(selected),
        "selected": list(ids),
        "transactions": list(ids if output is None else output),
    }


def reference_failure_state(engine, ledger):
    """Fixed metadata only; never mask the original failed reference."""
    tables = (
        "transactions",
        "transaction_versions",
        "economic_relationships",
        "tenants",
        "tenant_memberships",
        "workspaces",
        "memberships",
        "consents",
        "tenant_settings",
    )
    try:
        # Local import avoids the authority test's bank_digest import cycle.
        from test_analytics_authority import guard

        with engine.begin() as db:
            db.execute(text("SET TRANSACTION READ ONLY"))
            db.execute(text("SET LOCAL statement_timeout='1500ms'"))
            guard(db, ledger)
            rows = (
                db.execute(
                    text(
                        "SELECT relname,n_live_tup,n_dead_tup,n_mod_since_analyze,pg_relation_size(relid) AS relation_bytes FROM pg_stat_user_tables WHERE schemaname='app' AND relname=ANY(CAST(:tables AS text[])) ORDER BY relname"
                    ),
                    {"tables": list(tables)},
                )
                .mappings()
                .all()
            )
            assert {row["relname"] for row in rows} == set(tables)
            result = []
            for row in rows:
                counts = {
                    name: row[name]
                    for name in (
                        "n_live_tup",
                        "n_dead_tup",
                        "n_mod_since_analyze",
                        "relation_bytes",
                    )
                }
                assert all(type(value) is int and value >= 0 for value in counts.values())
                result.append({"table": row["relname"], **counts})
        print(
            "P221_REFERENCE_FAILURE_STATE "
            + json.dumps({"status": "available", "tables": result}, sort_keys=True),
            flush=True,
        )
    except Exception:
        print('P221_REFERENCE_FAILURE_STATE {"status":"unavailable"}', flush=True)


async def compare(ledger, selected, ids, monkeypatch, *, audit_engine=None):
    """Compare actual legacy whole-window JSON, bounded JSON and original digest."""
    original = api.reader_scalar
    batches = []
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        reference_started = time.perf_counter()
        try:
            old = await original(context, LEGACY, params(selected, ids))
        except FinancialConflict as error:
            reference_elapsed_ms = int((time.perf_counter() - reference_started) * 1000)
            # The application deliberately hides database diagnostics. Preserve
            # that boundary while identifying this unchanged reference call's
            # failure: no SQL, financial values, identifiers or raw messages.
            state, functions = "unknown", []
            cause: BaseException | None = error
            for _ in range(8):
                if isinstance(cause, DBAPIError):
                    raw_state = getattr(cause.orig, "sqlstate", None)
                    if isinstance(raw_state, str) and re.fullmatch(r"[A-Z0-9]{5}", raw_state):
                        state = raw_state
                    diagnostic = getattr(cause.orig, "diag", None)
                    raw_context = getattr(diagnostic, "context", None)
                    if isinstance(raw_context, str):
                        functions = re.findall(
                            r'(?:PL/pgSQL|SQL) function "?([A-Za-z_][A-Za-z0-9_.]{0,100})',
                            raw_context,
                        )[:8]
                    break
                if cause is None:
                    break
                cause = cause.__context__
            if audit_engine is not None:
                try:
                    reference_failure_state(audit_engine, ledger)
                except Exception:
                    pass  # A diagnostic failure cannot replace the reference failure.
            raise AssertionError(
                "Legacy reference SQLSTATE="
                + state
                + " functions="
                + ",".join(functions)
                + " selected_count="
                + str(len(ids))
                + " reference_elapsed_ms="
                + str(reference_elapsed_ms)
            ) from None

        async def capture(actual, statement, values):
            assert actual is context and "app.contribution_batch_inputs(" in statement
            assert values["selected"] == list(ids) and 1 <= len(values["transactions"]) <= 25
            result = await original(actual, statement, values)
            batches.extend(result)
            return result

        with monkeypatch.context() as patch:
            patch.setattr(api, "reader_scalar", capture)
            window = await api.contributions(context, selected, ids)
        assert batches == old
        assert tuple(item.record.posting.id for item in window.items) == ids
        assert window.revision == digest(
            "economic-window-v1",
            selected.scope_key,
            selected.authority_revision,
            [],
            old,
            [asdict(item) for item in window.items],
            False,
        )
        return window, old


async def test_actual_full_window_batch_equivalence_preserves_cross_batch_graph_and_exact_revision(
    contribution_ledger, monkeypatch, migration_engine
):
    ledger = contribution_ledger
    peer = await account(ledger, "batch-peer")
    cash, card = ledger[8], ledger[9]
    special = {
        0: (-9007199254740993, cash),
        1: (-12000, cash),
        25: (12000, peer),
        2: (-8000, cash),
        50: (8000, card),
        3: (-7000, cash),
        75: (7000, cash),
        4: (-10000, cash),
        26: (3000, cash),
        51: (2000, cash),
        5: (-6000, cash),
        76: (6000, peer),
    }
    rows = []
    for n in range(100):
        amount, target = special.get(n, (-1000, cash))
        rows.append(await write(ledger, "batch-parity-" + str(n), amount, target=target))
    for left, right, amount, kind, state in (
        (1, 25, 12000, "internal_transfer", "confirmed"),
        (2, 50, 8000, "credit_card_payment", "confirmed"),
        (3, 75, 7000, "reversal", "confirmed"),
        (4, 26, 3000, "refund", "confirmed"),
        (4, 51, 2000, "refund", "confirmed"),
        (5, 76, 6000, "internal_transfer", "rejected"),
    ):
        await decision(
            ledger, await proposal(ledger, rows[left], rows[right], amount, kind=kind), state
        )
    selected = await selection(ledger)
    ids = tuple(row.id for row in rows)
    fingerprint_accounts = (cash.id, card.id, peer.id)
    before = await bank_digest(ledger, migration_engine, fingerprint_accounts, ids)
    window, raw = await compare(ledger, selected, ids, monkeypatch, audit_engine=migration_engine)
    assert (
        len(window.items) == 100 and len({item.record.posting.id for item in window.items}) == 100
    )
    assert window.items[0].record.posting.amount.amount_minor == -9007199254740993
    assert {part.kind: part.amount.amount_minor for part in window.items[1].parts} == {
        "transfer": -12000
    }
    assert {part.kind: part.amount.amount_minor for part in window.items[25].parts} == {
        "transfer": 12000
    }
    assert {part.kind: part.amount.amount_minor for part in window.items[26].parts} == {
        "refund": 3000
    }
    assert {part.kind: part.amount.amount_minor for part in window.items[51].parts} == {
        "refund": 2000
    }
    assert any(item["link"]["state"] == "rejected" for item in raw[5]["relationships"])
    assert await bank_digest(ledger, migration_engine, fingerprint_accounts, ids) == before
    corrected = await write(ledger, "batch-parity-4", -12000, expected=1)
    assert corrected.id == rows[4].id and corrected.source_revision == 2
    revised, revised_raw = await compare(
        ledger, selected, ids, monkeypatch, audit_engine=migration_engine
    )
    assert revised.revision != window.revision
    assert revised.items[4].record.posting.amount.amount_minor == -12000
    assert all(item["link"]["state"] == "invalidated" for item in revised_raw[4]["relationships"])


async def test_actual_batch_helper_rejects_invalid_full_selection_even_when_output_is_allowed(
    contribution_ledger,
):
    ledger = contribution_ledger
    valid = await write(ledger, "batch-allowed-output", -1000)
    outside_date = await write(
        ledger, "batch-outside-date", -1000, transaction_date=date(2026, 10, 31)
    )
    euro = await account(ledger, "batch-euro", currency="EUR")
    wrong_currency = await write(ledger, "batch-wrong-currency", -1000, target=euro)
    other = await account(ledger, "batch-other-owner", workspace=ledger[6], actor=ledger[2])
    foreign = await write(ledger, "batch-other-owner-source", -1000, target=other, actor=ledger[2])
    selected = await selection(ledger)
    base = params(selected, (valid.id,), (valid.id,))
    invalid = [
        ({"selected": [valid.id, uuid4()]}, "42501"),
        ({"selected": [valid.id, foreign.id]}, "42501"),
        ({"selected": [valid.id, outside_date.id]}, "42501"),
        ({"selected": [valid.id, wrong_currency.id]}, "42501"),
        ({"selected": [valid.id, valid.id]}, "23514"),
        ({"selected": None}, "23514"),
        ({"selected": [valid.id, None]}, "23514"),
        ({"selected": [uuid4() for _ in range(101)]}, "23514"),
        ({"transactions": [valid.id, valid.id]}, "23514"),
        ({"transactions": [uuid4()]}, "23514"),
        ({"transactions": None}, "23514"),
        ({"transactions": [uuid4() for _ in range(26)]}, "23514"),
    ]
    for patch, state in invalid:
        async with tenant_transaction(ledger[0], ledger[1]) as context:
            with pytest.raises(DBAPIError) as error:
                await context.session.scalar(text(SQL), {**base, **patch})
        assert getattr(error.value.orig, "sqlstate", None) == state


async def test_actual_batch_helper_keeps_fixed_owner_role_consent_and_private_table_guards(
    contribution_ledger,
):
    ledger = contribution_ledger
    row = await write(ledger, "batch-role-guard", -1000)
    selected = await selection(ledger)
    values = params(selected, (row.id,), (row.id,))
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        properties = (
            await context.session.execute(
                text(
                    "SELECT p.prosecdef,p.proconfig,r.rolname,has_function_privilege(current_user,p.oid,'EXECUTE'),has_function_privilege('fincopilot_worker',p.oid,'EXECUTE'),EXISTS(SELECT 1 FROM aclexplode(p.proacl) a WHERE a.grantee=0) FROM pg_proc p JOIN pg_roles r ON r.oid=p.proowner WHERE p.oid=CAST(:signature AS regprocedure)"
                ),
                {"signature": SIGNATURE},
            )
        ).one()
        assert properties[0] is True
        assert {item.replace(" ", "") for item in properties[1]} == {
            "search_path=pg_catalog,pg_temp"
        }
        assert tuple(properties[2:]) == ("fincopilot_migrator", True, False, False)
        with pytest.raises(DBAPIError) as denied:
            async with context.session.begin_nested():
                await context.session.execute(
                    text("SELECT * FROM app.economic_relationships LIMIT 1")
                )
        assert getattr(denied.value.orig, "sqlstate", None) == "42501"
        assert len(await context.session.scalar(text(SQL), values)) == 1
    async with tenant_transaction(ledger[0], ledger[2]) as context:
        with pytest.raises(DBAPIError) as denied:
            await context.session.scalar(text(SQL), values)
    assert getattr(denied.value.orig, "sqlstate", None) == "42501"
    await clear_financial_consent(ledger[0], ledger[1], ledger[3].id)
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        with pytest.raises(DBAPIError) as denied:
            await context.session.scalar(text(SQL), values)
    assert getattr(denied.value.orig, "sqlstate", None) == "42501"


async def test_actual_batch_helper_rejects_canonical_alias_in_nonoutput_selection(
    ledger, recon_source, trusted_history_source
):
    cash = trusted_history_source[2]["cash"]
    first = await ingest(ledger, recon_source, ("batch-canonical", "-1000", "posted"))
    assert len(first) == 1 and first[0]["account_id"] == str(cash.id)
    canonical_id = UUID(first[0]["transaction_id"])
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        canonical = await finance.get_transaction(
            context, await resolve_scope(context, "workspace", [ledger[3].id]), canonical_id
        )
    assert canonical.account_id == cash.id and canonical.facts.normalized().amount_minor == -1000
    observed_rows = await ingest(ledger, recon_source, ("batch-observed-alias", "-1000", "posted"))
    assert len(observed_rows) == 2
    observed = next(row for row in observed_rows if UUID(row["transaction_id"]) != canonical_id)
    assert observed["account_id"] == str(cash.id)
    alias = UUID(observed["transaction_id"])
    await reconcile(ledger, recon_source, observed, canonical.id, 1, "same_transaction")
    selected = await selection(ledger, start=date(2026, 12, 1), end_exclusive=date(2027, 1, 1))
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        allowed = await context.session.scalar(
            text(SQL), params(selected, (canonical.id,), (canonical.id,))
        )
        assert len(allowed) == 1 and allowed[0]["posting"]["id"] == str(canonical.id)
        with pytest.raises(DBAPIError) as denied:
            await context.session.scalar(
                text(SQL), params(selected, (canonical.id, alias), (canonical.id,))
            )
    assert getattr(denied.value.orig, "sqlstate", None) == "40001"


async def test_actual_batch_fence_spans_statements_and_blocks_consent_revocation(
    contribution_ledger, migration_engine
):
    ledger = contribution_ledger
    rows = [await write(ledger, "batch-fence-" + str(n), -1000) for n in range(26)]
    selected = await selection(ledger)
    ids = tuple(row.id for row in rows)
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
            first = await context.session.scalar(text(SQL), params(selected, ids, ids[:25]))
            assert len(first) == 25
            entered.set()
            await release.wait()
            last = await context.session.scalar(text(SQL), params(selected, ids, ids[25:]))
            captured["delivered"] = first + last

    async def revoker(captured, attempting):
        async with tenant_transaction(ledger[0], ledger[1]) as context:
            captured["waiting_pid"] = await context.session.scalar(text("SELECT pg_backend_pid()"))
            attempting.set()
            await privacy.revoke(context, consent)

    captured = await run_fenced_read(reader, revoker, migration_engine)
    assert [row["posting"]["id"] for row in captured["delivered"]] == [
        str(identity) for identity in ids
    ]
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        with pytest.raises(DBAPIError) as denied:
            await context.session.scalar(text(SQL), params(selected, ids, ids[25:]))
    assert getattr(denied.value.orig, "sqlstate", None) == "42501"


async def test_actual_late_batch_failure_never_returns_partial_contributions(
    contribution_ledger, monkeypatch, migration_engine
):
    ledger = contribution_ledger
    rows = [await write(ledger, "batch-atomic-" + str(n), -1000) for n in range(26)]
    selected = await selection(ledger)
    ids = tuple(row.id for row in rows)
    original = api.reader_scalar
    calls = 0

    async def corrupted_output(context, statement, values):
        nonlocal calls
        calls += 1
        if calls == 2:
            values = {**values, "transactions": [uuid4()]}
        return await original(context, statement, values)

    before = await bank_digest(ledger, migration_engine, (ledger[8].id,), ids)
    monkeypatch.setattr(api, "reader_scalar", corrupted_output)
    delivered = None
    with pytest.raises(FinancialValidation):
        async with tenant_transaction(ledger[0], ledger[1]) as context:
            delivered = await api.contributions(context, selected, ids)
    assert calls == 2 and delivered is None
    assert await bank_digest(ledger, migration_engine, (ledger[8].id,), ids) == before
