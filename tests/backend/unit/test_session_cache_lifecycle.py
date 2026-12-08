from unittest.mock import AsyncMock

from fincopilot_api.app import create_app
from redis.asyncio import BlockingConnectionPool


async def test_session_cache_keeps_bounded_capacity_and_wait_and_closes_its_pool(settings):
    app = create_app(settings)
    closed = AsyncMock()
    async with app.router.lifespan_context(app):
        cache = app.state.cache
        pool = cache.connection_pool
        assert isinstance(pool, BlockingConnectionPool)
        assert pool.max_connections == 3
        assert pool.timeout == 1
        assert pool.connection_kwargs["socket_connect_timeout"] == 1
        assert pool.connection_kwargs["socket_timeout"] == 1
        assert cache.auto_close_connection_pool is True
        pool.disconnect = closed
    closed.assert_awaited_once()
