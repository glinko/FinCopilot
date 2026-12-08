"""Real async PG transactions retain authority without locking slow responses."""

import asyncio
from uuid import uuid4

import pytest
from financial_fixture import tenant_transaction
from fincopilot_api import privacy
from fincopilot_api.finance_routes import CurrentUser
from fincopilot_api.privacy_lifecycle import replay_authority
from fincopilot_api.privacy_storage import (
    PrivacyUnavailable,
    SuppressionIntent,
    SuppressionJournal,
    load_control,
)
from fincopilot_api.tenancy import verified_tenant_transaction
from fincopilot_api.workspace_routes import SelectedTenant
from sqlalchemy import text
from test_finance import ledger as ledger
from test_privacy_lifecycle import lifecycle_http as lifecycle_http

pytestmark = pytest.mark.integration


async def test_async_financial_transactions_serialize_authority_and_recheck_failed_intent(
    ledger, lifecycle_http, lifecycle_control, migration_engine
):
    client, login, _, _, app = lifecycle_http
    headers = await login()
    journal = SuppressionJournal(load_control(lifecycle_control))
    entered, resume = asyncio.Event(), asyncio.Event()
    pause = False
    visits = []

    @app.get("/api/v1/_test/guarded-financial-transaction")
    async def financial(principal: CurrentUser, tenant: SelectedTenant):
        async with verified_tenant_transaction(app.state.sessions, principal, tenant) as context:
            assert await context.session.scalar(text("SELECT 1")) == 1
            visits.append(True)
            if pause:
                entered.set()
                await resume.wait()
            else:
                await asyncio.sleep(0.01)
        return {"authorized_transaction": True}

    path = "/api/v1/_test/guarded-financial-transaction"
    concurrent = await asyncio.gather(*(client.get(path, headers=headers) for _ in range(3)))
    codes = [response.status_code for response in concurrent]
    assert codes == [200, 200, 200], "HTTP statuses=" + str(codes)
    pause = True
    request = asyncio.create_task(client.get(path, headers=headers))
    try:
        async with asyncio.timeout(2):
            await entered.wait()

        def competing_authority():
            with pytest.raises(PrivacyUnavailable):
                with journal.lock():
                    pytest.fail("Financial transaction lost its independent authority lock")

        await asyncio.to_thread(competing_authority)
    finally:
        resume.set()
    assert (await request).status_code == 200
    before = journal.verified()[1]
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        consent = next(
            row
            for row in await privacy.list_consents(context)
            if row.workspace_id == ledger[3].id
            and row.purpose == "financial_data"
            and row.revoked_at is None
        )
    # Durable intent followed by a simulated SQL failure must quarantine every
    # subsequent financial request, including this already-created async engine.
    journal.append(
        SuppressionIntent(
            operation_id=uuid4(),
            tenant_id=ledger[3].tenant_id,
            actor_id=ledger[1].id,
            workspace_id=ledger[3].id,
            consent_id=consent.id,
            kind="revoke",
        )
    )
    try:
        assert (await client.get(path, headers=headers)).status_code == 503
        assert len(visits) == 4
        assert (await client.get("/api/v1/meta")).status_code == 200
    finally:
        assert (
            await asyncio.to_thread(
                replay_authority, migration_engine, load_control(lifecycle_control)
            )
            == before.seq + 1
        )


async def test_configured_privacy_preserves_metadata_denials_during_financial_session_fanout(
    ledger, lifecycle_http
):
    client, login, *_ = lifecycle_http
    headers = await login()
    path = "/api/v1/workspaces"
    wrong = {**headers, "X-Tenant-Id": str(uuid4())}
    for _ in range(3):
        sessions = await asyncio.gather(*(client.get("/api/auth/session") for _ in range(4)))
        assert [row.status_code for row in sessions] == [200] * 4
        responses = await asyncio.gather(
            client.get(path, headers=headers),
            client.get(path, headers=wrong),
            client.get("/api/v1/accounts?mode=unified", headers=headers),
            client.get("/api/v1/accounts?mode=unified", headers=headers),
            client.get("/api/v1/accounts?mode=unified", headers=headers),
            client.get("/api/v1/workspaces", headers=headers),
        )
        codes = [row.status_code for row in responses]
        assert codes == [200, 404, 200, 200, 200, 200], "HTTP statuses=" + str(codes)


async def test_admitted_financial_waiters_leave_pool_available_for_metadata(
    ledger, lifecycle_http, lifecycle_control
):
    from fincopilot_api.privacy_admission import FINANCIAL_REQUEST

    client, login, _, _, app = lifecycle_http
    headers = await login()
    wrong = {**headers, "X-Tenant-Id": str(uuid4())}
    journal = SuppressionJournal(load_control(lifecycle_control))
    started = [asyncio.Event() for _ in range(3)]

    async def admitted(index):
        token = FINANCIAL_REQUEST.set(True)
        try:
            async with app.state.sessions() as session:
                async with session.begin():
                    started[index].set()
                    return await session.scalar(text("SELECT 1"))
        finally:
            FINANCIAL_REQUEST.reset(token)

    tasks = []
    try:
        # They were admitted before a competing local authority operation.
        # Waiting for that authority must not reserve every database slot.
        with journal.lock():
            tasks = [asyncio.create_task(admitted(index)) for index in range(3)]
            await asyncio.gather(*(event.wait() for event in started))
            await asyncio.sleep(0.05)
            response = await client.get("/api/v1/workspaces", headers=wrong)
            code = response.status_code
    finally:
        results = await asyncio.gather(*tasks)
    assert results == [1, 1, 1]
    assert code == 404, "Metadata HTTP status=" + str(code)


@pytest.mark.parametrize("failure", ["runtime", "cancelled"])
async def test_session_cleanup_failure_releases_authority_after_physical_close(
    lifecycle_http, lifecycle_control, monkeypatch, failure
):
    from fincopilot_api.privacy_admission import FINANCIAL_REQUEST

    app = lifecycle_http[4]
    session = app.state.sessions()
    token = FINANCIAL_REQUEST.set(True)
    try:
        assert await session.scalar(text("SELECT 1")) == 1
        connection = (await session.connection()).sync_connection
        original = connection.close
        error = RuntimeError if failure == "runtime" else asyncio.CancelledError

        def close_then_fail():
            original()
            raise error("Synthetic connection cleanup failure")

        with monkeypatch.context() as patch:
            patch.setattr(connection, "close", close_then_fail)
            with pytest.raises(error):
                await session.close()
    finally:
        await session.close()
        FINANCIAL_REQUEST.reset(token)

    def available():
        with SuppressionJournal(load_control(lifecycle_control)).lock():
            return True

    assert await asyncio.to_thread(available)
    assert app.state.engine.sync_engine.pool.checkedout() == 0


async def test_session_connection_failure_before_checkout_does_not_strand_authority(
    lifecycle_http, lifecycle_control, monkeypatch
):
    from fincopilot_api.privacy_admission import FINANCIAL_REQUEST

    app = lifecycle_http[4]
    token = FINANCIAL_REQUEST.set(True)

    def unavailable(*args, **kwargs):
        raise RuntimeError("Synthetic connection unavailable")

    try:
        with monkeypatch.context() as patch:
            patch.setattr(app.state.engine.sync_engine, "connect", unavailable)
            async with app.state.sessions() as session:
                with pytest.raises(RuntimeError):
                    await session.scalar(text("SELECT 1"))
    finally:
        FINANCIAL_REQUEST.reset(token)

    def available():
        with SuppressionJournal(load_control(lifecycle_control)).lock():
            return True

    assert await asyncio.to_thread(available)
    assert app.state.engine.sync_engine.pool.checkedout() == 0
