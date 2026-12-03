"""Explicit tenant binding owned by the synthetic ledger fixture, not runtime."""
from contextlib import asynccontextmanager

from fincopilot_api.tenancy import verified_tenant_transaction


@asynccontextmanager
async def tenant_transaction(factory, user):
    async with verified_tenant_transaction(factory, user, factory.kw["info"]["tenant_id"]) as context:
        yield context
