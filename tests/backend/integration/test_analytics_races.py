"""P2-02 actual database revocation fences and fixed-function least privilege."""

import asyncio

import pytest
from financial_fixture import tenant_transaction
from fincopilot_api import analytics_scope as analytics
from fincopilot_api import attribution, privacy
from fincopilot_financial_domain.errors import FinancialAccessDenied
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from test_analytics_scope import granted_parts as granted_parts
from test_analytics_scope import query, recipient_query
from test_attribution import reviewed as reviewed
from test_finance import imported
from test_finance import ledger as ledger

pytestmark = pytest.mark.integration


async def wait_for_database_fence(engine, waiting_pid, reader_pid):
    """Observe real blocking, not just an unscheduled coroutine or elapsed sleep."""

    def blocks():
        with engine.connect() as db:
            blockers = db.scalar(text("SELECT pg_blocking_pids(:pid)"), {"pid": waiting_pid})
            return reader_pid in blockers

    while not await asyncio.to_thread(blocks):
        await asyncio.sleep(0.005)


async def run_fenced_read(reader, revoker, migration_engine):
    entered, release, attempting = asyncio.Event(), asyncio.Event(), asyncio.Event()
    captured = {}

    async def reading():
        await reader(captured, entered, release)

    async def revoking():
        await revoker(captured, attempting)

    read_task = asyncio.create_task(reading())
    revoke_task = None
    try:
        await asyncio.wait_for(entered.wait(), 5)
        revoke_task = asyncio.create_task(revoking())
        await asyncio.wait_for(attempting.wait(), 5)
        # The actual application lock_timeout remains1000ms; observe/release
        # inside it instead of extending any SQL or task timeout.
        await asyncio.wait_for(
            wait_for_database_fence(
                migration_engine, captured["waiting_pid"], captured["reader_pid"]
            ),
            0.7,
        )
        assert not revoke_task.done(), "Revocation bypassed the active financial read fence"
    finally:
        release.set()
        pending = [read_task] + ([revoke_task] if revoke_task is not None else [])
        await asyncio.wait_for(asyncio.gather(*pending), 5)
    return captured


async def test_owner_read_serializes_consent_revocation_and_denies_saved_authority(
    ledger, migration_engine
):
    await imported(ledger, "analytics-race-owner", -12000)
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
            captured["selected"] = await analytics.select_owner(
                context, query("personal", ledger[3])
            )
            captured["saved"] = await analytics.owner_records(context, captured["selected"])
            assert len(captured["saved"].items) == 1
            entered.set()
            await release.wait()

    async def revoker(captured, attempting):
        async with tenant_transaction(ledger[0], ledger[1]) as context:
            captured["waiting_pid"] = await context.session.scalar(text("SELECT pg_backend_pid()"))
            attempting.set()
            await privacy.revoke(context, consent)

    captured = await run_fenced_read(reader, revoker, migration_engine)
    with pytest.raises(FinancialAccessDenied):
        async with tenant_transaction(ledger[0], ledger[1]) as context:
            await analytics.resolve_owner_evidence(
                context, captured["selected"], captured["saved"].evidence[0]
            )
    with pytest.raises(FinancialAccessDenied):
        async with tenant_transaction(ledger[0], ledger[1]) as context:
            await analytics.validate_owner_cache(context, captured["selected"], captured["saved"])


async def test_recipient_read_serializes_grant_revocation_and_denies_saved_authority(
    ledger, granted_parts, migration_engine
):
    first, second, *_ = granted_parts

    async def reader(captured, entered, release):
        async with tenant_transaction(ledger[0], ledger[2]) as context:
            captured["reader_pid"] = await context.session.scalar(text("SELECT pg_backend_pid()"))
            captured["selected"] = await analytics.select_recipient(
                context, recipient_query(ledger, first, second)
            )
            captured["saved"] = await analytics.recipient_summary(context, captured["selected"])
            assert captured["saved"].data["totals"][0]["amount_minor"] == "15000"
            entered.set()
            await release.wait()

    async def revoker(captured, attempting):
        async with tenant_transaction(ledger[0], ledger[1]) as context:
            captured["waiting_pid"] = await context.session.scalar(text("SELECT pg_backend_pid()"))
            attempting.set()
            await attribution.revoke(context, first)

    captured = await run_fenced_read(reader, revoker, migration_engine)
    with pytest.raises(FinancialAccessDenied):
        async with tenant_transaction(ledger[0], ledger[2]) as context:
            await analytics.resolve_recipient_evidence(
                context, captured["selected"], captured["saved"].evidence[0]
            )
    with pytest.raises(FinancialAccessDenied):
        async with tenant_transaction(ledger[0], ledger[2]) as context:
            await analytics.validate_recipient_cache(
                context, captured["selected"], captured["saved"]
            )


@pytest.mark.parametrize(
    "signature",
    [
        pytest.param("app.analytics_owner_authority(uuid[])", id="owner-authority"),
        pytest.param("app.analytics_recipient_selected(uuid,uuid[])", id="recipient-selected"),
    ],
)
async def test_analytics_functions_keep_fixed_search_path_and_no_private_table_authority(
    ledger, migration_engine, signature
):
    with migration_engine.connect() as db:
        security, configuration, owner = db.execute(
            text(
                "SELECT p.prosecdef,p.proconfig,r.rolname FROM pg_proc p JOIN pg_roles r ON r.oid=p.proowner "
                "WHERE p.oid=CAST(:signature AS regprocedure)"
            ),
            {"signature": signature},
        ).one()
        public_execute = db.scalar(
            text(
                "SELECT EXISTS(SELECT 1 FROM pg_proc p,"
                "LATERAL aclexplode(COALESCE(p.proacl,acldefault('f',p.proowner))) a "
                "WHERE p.oid=CAST(:signature AS regprocedure) AND a.grantee=0 AND a.privilege_type='EXECUTE')"
            ),
            {"signature": signature},
        )
    assert security is True
    assert owner == "fincopilot_migrator"
    assert {value.replace(" ", "") for value in configuration} == {"search_path=pg_catalog,pg_temp"}
    assert public_execute is False
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        permitted, create_schema = (
            await context.session.execute(
                text(
                    "SELECT has_function_privilege(current_user,:signature,'EXECUTE'),"
                    "has_schema_privilege(current_user,'app','CREATE')"
                ),
                {"signature": signature},
            )
        ).one()
        assert tuple((permitted, create_schema)) == (True, False)
        with pytest.raises(DBAPIError) as denied:
            async with context.session.begin_nested():
                await context.session.execute(
                    text("UPDATE app.business_projections SET projection=projection WHERE false")
                )
        assert denied.value.orig.sqlstate == "42501"
