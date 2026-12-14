"""Explicit tenant binding owned by the synthetic ledger fixture, not runtime."""

import asyncio
from contextlib import asynccontextmanager

from fincopilot_api.tenancy import verified_tenant_transaction
from sqlalchemy.exc import TimeoutError as PoolTimeout


@asynccontextmanager
async def tenant_transaction(factory, user):
    async with verified_tenant_transaction(
        factory, user, factory.kw["info"]["tenant_id"]
    ) as context:
        yield context


@asynccontextmanager
async def admitted_tenant_transaction(factory, user):
    """Test-only bounded pool admission; never replay an entered transaction.

    Eight logical callers can contend for the unchanged three-connection pool.
    Only a failed admission before the verified context is yielded may retry;
    the original context has finished rollback/close before any backoff.
    This helper does not model an HTTP retry or change application deadlines.
    """
    for attempt in range(3):
        entered = False
        try:
            async with tenant_transaction(factory, user) as context:
                entered = True
                yield context
            return
        except PoolTimeout as error:
            if type(error) is not PoolTimeout or entered or attempt == 2:
                raise
            await asyncio.sleep(0.05 * (attempt + 1))
