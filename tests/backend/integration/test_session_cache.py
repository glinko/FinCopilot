"""Real cache saturation must not turn a short browser burst into auth failure."""

import asyncio
from contextlib import asynccontextmanager
from unittest.mock import patch

import pytest
from test_browser_tenants import browser, headers, select, session
from test_tenancy import tenant_db as tenant_db

pytestmark = pytest.mark.integration


@asynccontextmanager
async def held_cache(cache):
    pool = cache.connection_pool
    assert pool.max_connections == 3
    leases = []
    try:
        for _ in range(3):
            leases.append(await pool.get_connection())
        yield pool, leases
    finally:
        for lease in leases:
            await pool.release(lease)


@pytest.mark.parametrize("scope", ["unselected", "mismatched", "stale"])
async def test_short_cache_contention_preserves_session_and_scope(tenant_db, scope):
    _, _, (ta, tb) = tenant_db
    async with browser(tenant_db) as (app, client, _, _):
        initial = await session(client)
        if scope == "unselected":
            expected = initial
            path, proof, status = "/api/auth/session", {}, 200
        else:
            active = (await select(client, ta)).json()
            expected = active if scope == "mismatched" else (await select(client, tb)).json()
            path = f"/api/v1/tenants/{ta}/settings"
            proof = headers(active, tb if scope == "mismatched" else ta)
            status = 404 if scope == "mismatched" else 409
        task = None
        async with held_cache(app.state.cache) as (pool, leases):
            attempted = asyncio.Event()
            acquire = pool.get_connection

            async def observed(*args, **kwargs):
                attempted.set()
                return await acquire(*args, **kwargs)

            try:
                with patch.object(pool, "get_connection", observed):
                    task = asyncio.create_task(client.get(path, headers=proof))
                    await asyncio.wait_for(attempted.wait(), 2)
                    # Synchronize on the fourth checkout, never sleep/retry an HTTP failure.
                    await pool.release(leases.pop())
                    response = await asyncio.wait_for(task, 3)
                assert response.status_code == status
            finally:
                if task is not None:
                    task.cancel()
                    await asyncio.gather(task, return_exceptions=True)
        fresh = await session(client)
        assert fresh["user"] == initial["user"]
        assert fresh["active_tenant"] == expected["active_tenant"]
        assert fresh["session_generation"] == expected["session_generation"]
        assert fresh["csrf_token"] == expected["csrf_token"]


async def test_persistent_cache_contention_fails_closed_and_recovers(tenant_db):
    async with browser(tenant_db) as (app, client, _, _):
        before = await session(client)
        async with held_cache(app.state.cache):
            response = await asyncio.wait_for(client.get("/api/auth/session"), 3)
            assert response.status_code == 503
            assert response.json()["error"]["code"] == "not_ready"
        assert await session(client) == before


async def test_cancelled_cache_wait_does_not_leak_capacity_or_session(tenant_db):
    async with browser(tenant_db) as (app, client, _, _):
        before = await session(client)
        async with held_cache(app.state.cache) as (pool, _):
            attempted = asyncio.Event()
            acquire = pool.get_connection

            async def observed(*args, **kwargs):
                attempted.set()
                return await acquire(*args, **kwargs)

            with patch.object(pool, "get_connection", observed):
                task = asyncio.create_task(client.get("/api/auth/session"))
                try:
                    await asyncio.wait_for(attempted.wait(), 2)
                    task.cancel()
                    with pytest.raises(asyncio.CancelledError):
                        await task
                finally:
                    task.cancel()
                    await asyncio.gather(task, return_exceptions=True)
        # Reacquire all three real connections after cancellation; no leaked permit.
        async with held_cache(app.state.cache):
            pass
        assert await session(client) == before
