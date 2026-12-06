"""Quiltt verification and minimized notifications; never a financial-data writer."""

import asyncio
import base64
import hashlib
import hmac
import json
import os
import re
import stat
from datetime import datetime, timezone
from pathlib import Path
from typing import Annotated, Any, Protocol
from uuid import UUID

from pydantic import (
    AwareDatetime,
    ConfigDict,
    Field,
    SecretStr,
    ValidationError,
    field_validator,
    model_validator,
)
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from fincopilot_api.providers.quiltt import DataModel, credential

MAX_BYTES = 262144
MAX_EVENTS = 100
CONNECTION_EVENTS = frozenset(
    {
        "connection.created",
        "connection.synced.successful",
        "connection.synced.successful.initial",
        "connection.synced.successful.historical",
        "connection.synced.errored.repairable",
        "connection.synced.errored.institution",
        "connection.synced.errored.provider",
        "connection.synced.errored.service",
        "connection.disconnected",
    }
)
ACCOUNT_EVENTS = frozenset({"account.created", "account.reconnected"})
Identifier = Annotated[str, Field(strict=True, pattern=r"^[A-Za-z0-9_-]{1,128}$")]


class WebhookFailure(Exception):
    def __init__(self, status: int = 400):
        self.status = status
        super().__init__("webhook_rejected")


class WebhookKey(DataModel):
    model_config = ConfigDict(extra="forbid", frozen=True, hide_input_in_errors=True)
    secret: SecretStr
    not_before: AwareDatetime
    not_after: AwareDatetime

    @field_validator("secret")
    @classmethod
    def protected_secret(cls, value: SecretStr) -> SecretStr:
        return credential(value)

    @model_validator(mode="after")
    def window(self) -> "WebhookKey":
        if self.not_after <= self.not_before:
            raise ValueError("Invalid key interval")
        return self


class WebhookEndpoint(DataModel):
    model_config = ConfigDict(extra="forbid", frozen=True, hide_input_in_errors=True)
    id: UUID
    tenant_id: UUID
    configuration_id: UUID
    generation: Annotated[int, Field(strict=True, ge=1, le=2147483647)]
    environment_id: Identifier
    keys: Annotated[tuple[WebhookKey, ...], Field(min_length=1, max_length=2)]

    @model_validator(mode="after")
    def distinct(self) -> "WebhookEndpoint":
        if len({k.secret.get_secret_value() for k in self.keys}) != len(self.keys):
            raise ValueError("Independent keys required")
        return self


class WebhookConfig(DataModel):
    model_config = ConfigDict(extra="forbid", frozen=True, hide_input_in_errors=True)
    endpoints: Annotated[tuple[WebhookEndpoint, ...], Field(min_length=1, max_length=16)]

    @model_validator(mode="after")
    def distinct(self) -> "WebhookConfig":
        keys = [k.secret.get_secret_value() for e in self.endpoints for k in e.keys]
        if len({e.id for e in self.endpoints}) != len(self.endpoints) or len(set(keys)) != len(
            keys
        ):
            raise ValueError("Independent subscription configuration required")
        return self


def load_webhook_config(path: Path) -> WebhookConfig:
    """Explicit protected Linux operator file; no dotenv or silent platform fallback."""
    try:
        if (
            not hasattr(os, "O_NOFOLLOW")
            or not path.is_absolute()
            or path.is_symlink()
            or ".." in path.parts
        ):
            raise ValueError
        descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
        try:
            info = os.fstat(descriptor)
            if (
                not stat.S_ISREG(info.st_mode)
                or info.st_size > 32768
                or stat.S_IMODE(info.st_mode) & 0o077
                or info.st_uid not in {0, getattr(os, "geteuid", lambda: -1)()}
            ):
                raise ValueError
            with os.fdopen(descriptor, "rb", closefd=False) as stream:
                return WebhookConfig.model_validate_json(stream.read(32769))
        finally:
            os.close(descriptor)
    except (OSError, ValueError, ValidationError):
        raise WebhookFailure(503) from None


def verify(
    endpoint: WebhookEndpoint,
    body: bytes,
    timestamp: str,
    signature: str,
    now: datetime,
) -> None:
    """Exact documented message: b'1' + ASCII Unix seconds + unchanged body."""
    if len(body) > MAX_BYTES:
        raise WebhookFailure(413)
    if (
        not body
        or now.tzinfo is None
        or not re.fullmatch(r"[1-9][0-9]{0,10}", timestamp)
        or not re.fullmatch(r"[A-Za-z0-9+/]{43}=", signature)
    ):
        raise WebhookFailure(401)
    seconds = int(timestamp)
    if abs(now.timestamp() - seconds) > 300:
        raise WebhookFailure(401)
    try:
        supplied = base64.b64decode(signature, validate=True)
    except ValueError:
        raise WebhookFailure(401) from None
    if base64.b64encode(supplied).decode("ascii") != signature:
        raise WebhookFailure(401)
    message = b"1" + timestamp.encode("ascii") + body
    matched = False
    for key in endpoint.keys:
        expected = hmac.digest(key.secret.get_secret_value().encode(), message, "sha256")
        # Evaluate all configured keys; expiry must bound verification time too.
        equal = hmac.compare_digest(expected, supplied)
        active = (
            key.not_before <= now <= key.not_after
            and key.not_before.timestamp() <= seconds <= key.not_after.timestamp()
        )
        matched |= equal and active
    if not matched:
        raise WebhookFailure(401)


class Notice(DataModel):
    """Only source lookup hints: no balances, transactions, status or arbitrary metadata."""

    external_id: Identifier
    event_type: str
    occurred_at: AwareDatetime
    profile_id: Identifier
    record_id: Identifier
    record_kind: str
    start_date: str | None = None
    end_date: str | None = None

    def digest(self) -> str:
        value = json.dumps(self.model_dump(mode="json"), sort_keys=True, separators=(",", ":"))
        return hashlib.sha256(value.encode()).hexdigest()


def _object(value: object) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise WebhookFailure(422)
    return value


def _id(value: object) -> str:
    if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,128}", value):
        raise WebhookFailure(422)
    return value


def _unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise WebhookFailure(422)
        result[key] = value
    return result


def _reject_constant(value: str) -> None:
    raise WebhookFailure(422)


def parse_verified(endpoint: WebhookEndpoint, body: bytes) -> tuple[Notice, ...]:
    """Call only after verify. Unresolved/profile-wide/unsupported events fail closed."""
    from datetime import date

    try:
        payload = _object(
            json.loads(
                body.decode("utf-8"),
                object_pairs_hook=_unique_object,
                parse_constant=_reject_constant,
            )
        )
        environment = _object(payload.get("environment"))
        if environment.get("id") != endpoint.environment_id or environment.get("mode") != "SANDBOX":
            raise WebhookFailure(409)
        events, types = payload.get("events"), payload.get("eventTypes")
        if (
            not isinstance(events, list)
            or not 1 <= len(events) <= MAX_EVENTS
            or not isinstance(types, list)
            or not 1 <= len(types) <= MAX_EVENTS
            or any(not isinstance(t, str) for t in types)
            or len(set(types)) != len(types)
        ):
            raise WebhookFailure(422)
        result = []
        for value in events:
            event = _object(value)
            kind = event.get("type")
            record = _object(event.get("record"))
            metadata = event.get("metadata")
            metadata = {} if metadata is None else _object(metadata)
            if kind in CONNECTION_EVENTS:
                record_kind, reference = "connection", record.get("id")
            elif kind in ACCOUNT_EVENTS:
                record_kind, reference = "account", record.get("id")
            elif kind == "profile.ready" and metadata.get("connectionId"):
                record_kind, reference = "connection", metadata["connectionId"]
            else:
                raise WebhookFailure(422)
            at = event.get("at")
            if not isinstance(at, str) or len(at) > 40:
                raise WebhookFailure(422)
            occurred = datetime.fromisoformat(at.replace("Z", "+00:00"))
            if occurred.tzinfo is None:
                raise WebhookFailure(422)
            start, end = metadata.get("startDate"), metadata.get("endDate")
            if start is not None or end is not None:
                for day in (start, end):
                    if not isinstance(day, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", day):
                        raise WebhookFailure(422)
                    date.fromisoformat(day)
                assert isinstance(start, str) and isinstance(end, str)
                if start > end:
                    raise WebhookFailure(422)
            notice = Notice(
                external_id=_id(event.get("id")),
                event_type=kind,
                occurred_at=occurred.astimezone(timezone.utc),
                profile_id=_id(_object(event.get("profile")).get("id")),
                record_id=_id(reference),
                record_kind=record_kind,
                start_date=start,
                end_date=end,
            )
            result.append(notice)
        if set(types) != {n.event_type for n in result}:
            raise WebhookFailure(422)
        return tuple(result)
    except (ValueError, TypeError, RecursionError, OverflowError, ValidationError):
        raise WebhookFailure(422) from None


class Hint(DataModel):
    model_config = ConfigDict(extra="forbid", frozen=True, hide_input_in_errors=True)
    tenant_id: UUID
    subscription_id: UUID
    event_id: UUID
    claim_id: UUID


class Publisher(Protocol):
    async def publish(self, hint: Hint) -> None: ...


class WebhookGateway:
    def __init__(self, factory: async_sessionmaker[AsyncSession], config: WebhookConfig):
        self.factory = factory
        self.endpoints = {endpoint.id: endpoint for endpoint in config.endpoints}

    async def receive(self, endpoint: WebhookEndpoint, notices: tuple[Notice, ...]) -> None:
        try:
            async with self.factory.begin() as session:
                # One transaction for the whole batch; no partial successful ACK.
                for notice in notices:
                    await session.execute(
                        text(
                            "SELECT app.webhook_receive(:endpoint,:tenant,:cfg,:gen,:env,CAST(:notice AS jsonb),:digest)"
                        ),
                        {
                            "endpoint": endpoint.id,
                            "tenant": endpoint.tenant_id,
                            "cfg": endpoint.configuration_id,
                            "gen": endpoint.generation,
                            "env": endpoint.environment_id,
                            "notice": notice.model_dump_json(),
                            "digest": notice.digest(),
                        },
                    )
        except DBAPIError as error:
            code = getattr(error.orig, "sqlstate", None)
            raise WebhookFailure(409 if code in {"42501", "23514", "40001"} else 503) from None

    async def dispatch_once(self, endpoint: WebhookEndpoint, publisher: Publisher) -> int:
        # Claim one bounded batch, release DB locks before any broker operation.
        try:
            async with self.factory.begin() as session:
                rows = (
                    (
                        await session.execute(
                            text("SELECT * FROM app.webhook_claim(:endpoint,:tenant,:gen)"),
                            {
                                "endpoint": endpoint.id,
                                "tenant": endpoint.tenant_id,
                                "gen": endpoint.generation,
                            },
                        )
                    )
                    .mappings()
                    .all()
                )
            count = 0
            for row in rows:
                hint = Hint.model_validate(dict(row))
                try:
                    await asyncio.wait_for(publisher.publish(hint), timeout=5)
                except Exception:
                    # Committed lease expires; no premature published flag.
                    continue
                async with self.factory.begin() as session:
                    await session.execute(
                        text("SELECT app.webhook_published(:endpoint,:tenant,:event,:claim)"),
                        {
                            "endpoint": hint.subscription_id,
                            "tenant": hint.tenant_id,
                            "event": hint.event_id,
                            "claim": hint.claim_id,
                        },
                    )
                count += 1
            return count
        except DBAPIError:
            raise WebhookFailure(503) from None
