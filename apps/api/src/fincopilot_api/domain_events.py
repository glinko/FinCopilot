"""Internal event contract and bounded dispatcher; no financial payload in transport."""

import asyncio
from datetime import datetime
from typing import Literal, Protocol
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

EventType = Literal[
    "connection.created",
    "connection.status_changed",
    "connection.disconnected",
    "account.discovered",
    "account.updated",
    "account.usage_changed",
    "balance.updated",
    "transaction.created",
    "transaction.updated",
    "transaction.posted",
    "transaction.removed",
    "transaction.enriched",
    "transaction.classified",
    "transaction.allocated",
    "transaction.review_requested",
    "consent.revoked",
    "sync.completed",
    "sync.failed",
    "data_quality.issue_detected",
    "financial_data.deleted",
]


class DomainEnvelope(BaseModel):
    """Database contract only. This descriptor is not a broker payload or a grant."""

    model_config = ConfigDict(extra="forbid", frozen=True, hide_input_in_errors=True)
    event_id: UUID
    event_type: EventType
    event_version: Literal[1]
    tenant_id: UUID
    workspace_id: UUID
    connection_id: UUID | None
    aggregate_type: Literal["connection", "account", "transaction", "sync", "consent"]
    aggregate_id: UUID
    aggregate_revision: int = Field(gt=0, le=9223372036854775807)
    correlation_id: UUID
    purpose: Literal["financial_data"]
    authorization_proof: dict[Literal["generation"], str] | None
    occurred_at: datetime


class EventHint(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, hide_input_in_errors=True)
    tenant_id: UUID
    subscription_id: UUID
    event_id: UUID
    claim_id: UUID


class Publisher(Protocol):
    async def publish(self, hint: EventHint) -> None: ...


class EventDispatcher:
    """Called only with protected, operator-configured subscription coordinates."""

    def __init__(self, factory: async_sessionmaker[AsyncSession]):
        self.factory = factory

    async def dispatch_once(
        self, tenant_id: UUID, subscription_id: UUID, generation: int, publisher: Publisher
    ) -> int:
        async with self.factory.begin() as session:
            rows = (
                (
                    await session.execute(
                        text("SELECT * FROM app.event_claim(:subscription,:tenant,:generation)"),
                        {
                            "subscription": subscription_id,
                            "tenant": tenant_id,
                            "generation": generation,
                        },
                    )
                )
                .mappings()
                .all()
            )
        sent = 0
        for row in rows:
            hint = EventHint.model_validate(dict(row))
            try:
                await asyncio.wait_for(publisher.publish(hint), timeout=5)
            except Exception:
                # Cancellation/ambiguous publish is recovered from the committed
                # lease. Never label an attempted broker operation successful.
                continue
            async with self.factory.begin() as session:
                await session.execute(
                    text("SELECT app.event_published(:subscription,:tenant,:event,:claim)"),
                    {
                        "subscription": hint.subscription_id,
                        "tenant": hint.tenant_id,
                        "event": hint.event_id,
                        "claim": hint.claim_id,
                    },
                )
            sent += 1
        return sent
