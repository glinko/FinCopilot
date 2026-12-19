"""Durable initial/history pages; reader references never confer source authority."""

import asyncio
import base64
import hashlib
import json
import os
from collections.abc import Callable
from contextlib import AbstractAsyncContextManager
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Literal, Protocol
from uuid import UUID

from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from fincopilot_financial_domain.history_coverage import HistoryAttestation
from fincopilot_financial_domain.normalization import NormalizationContext, SourceScope
from pydantic import Field, StrictInt, model_validator
from sqlalchemy import Engine, text
from sqlalchemy.exc import DBAPIError

from fincopilot_api.provider_usage import UsageUnavailable, WorkerMeter, metered
from fincopilot_api.providers.contracts import ErrorCode, ProviderError, ProviderTransaction
from fincopilot_api.providers.normalization import normalize_mock, normalize_quiltt
from fincopilot_api.providers.profile_client import ProfileTransportFailure
from fincopilot_api.providers.quiltt import DataModel, QuilttFailure, QuilttTransientReason
from fincopilot_api.telemetry.events import measured
from fincopilot_api.tenancy import VerifiedTenantTransaction
from fincopilot_api.worker.contracts import WorkerConfig
from fincopilot_api.worker.store import TerminalFailure, TransientFailure, database


class SyncHint(DataModel):
    tenant_id: UUID
    run_id: UUID
    kind: Literal["initial", "historical", "incremental"]


class SyncAccount(DataModel):
    id: UUID
    external_id: str = Field(min_length=1, max_length=128)
    currency: str | None
    exponent: StrictInt | None


class InventoryRef(DataModel):
    connection: str = Field(min_length=1, max_length=128)
    account: str = Field(min_length=1, max_length=128)


class SourceConfiguration(DataModel):
    """Protected source identity shared by SQL claims and both read-only scopes."""

    configuration_ref: str
    connectivity_origin: Literal["mock", "plaid", "mx", "finicity"] = "mock"
    configuration_id: UUID | None = None

    @model_validator(mode="after")
    def require_configuration_id(self) -> "SourceConfiguration":
        if self.connectivity_origin in ("mx", "finicity") and self.configuration_id is None:
            raise ValueError("Missing reviewed source configuration")
        return self


class SyncClaim(SourceConfiguration):
    id: UUID
    tenant: UUID
    binding: UUID
    workspace: UUID
    connection: UUID
    namespace: UUID
    adapter: Literal["mock", "quiltt"]
    environment: Literal["synthetic", "sandbox"]
    profile_id: str
    profile_uuid: UUID | None
    inventory: tuple[InventoryRef, ...] = Field(max_length=100)
    accounts: tuple[SyncAccount, ...] = Field(min_length=1, max_length=100)
    kind: Literal["initial", "historical", "incremental"]
    lease: UUID
    revision: StrictInt = Field(ge=0)
    cursor: str | None


@dataclass(frozen=True, repr=False)
class BankPage:
    rows: tuple[object, ...]
    next_cursor: str | None
    history_attestation: HistoryAttestation | None = None

    def __post_init__(self) -> None:
        if self.history_attestation is not None and not isinstance(
            self.history_attestation, HistoryAttestation
        ):
            raise TerminalFailure("invalid_page")
        if type(self.rows) is not tuple or len(self.rows) > 100:
            raise TerminalFailure("invalid_page")
        if self.next_cursor is not None and (
            type(self.next_cursor) is not str
            or not 1 <= len(self.next_cursor) <= 4096
            or not self.rows
        ):
            raise TerminalFailure("invalid_pagination")

    def __repr__(self) -> str:
        return "BankPage(data=suppressed)"


class BankReader(Protocol):
    async def fetch(self, claim: SyncClaim, cursor: str | None) -> BankPage: ...


ReaderFactory = Callable[[SyncClaim], AbstractAsyncContextManager[BankReader]]


class SyncTemporaryFailure(TransientFailure):
    def __init__(self, delay: int = 5, *, cause: Exception | None = None):
        self.delay = delay
        self.reason = "temporary"
        if isinstance(cause, DBAPIError):
            self.reason = (
                "db_cancelled"
                if getattr(cause.orig, "sqlstate", None) == "57014"
                else "db_transient"
            )
        elif isinstance(cause, TimeoutError):
            self.reason = "page_timeout"
        elif (
            isinstance(cause, ProfileTransportFailure)
            and type(cause.transient_reason) is QuilttTransientReason
        ):
            self.reason = "profile_" + cause.transient_reason.value
        elif (
            isinstance(cause, QuilttFailure)
            and type(cause.transient_reason) is QuilttTransientReason
        ):
            self.reason = cause.transient_reason.value
        elif isinstance(cause, ProviderError):
            self.reason = "provider_unavailable"
        super().__init__("sync_temporarily_unavailable")


def _db_transient(error: DBAPIError) -> bool:
    code = getattr(error.orig, "sqlstate", None)
    return (
        code is None
        or code.startswith("08")
        or code in {"40001", "40P01", "55P03", "57014", "57P01"}
    )


class CursorVault:
    """Dedicated caller-owned key; every ciphertext is run/source/revision-bound."""

    def __init__(self, key: bytes):
        if type(key) is not bytes or len(key) != 32:
            raise ValueError("Invalid cursor key")
        self._cipher = AESGCM(key)

    @staticmethod
    def _aad(claim: SyncClaim, revision: int) -> bytes:
        return json.dumps(
            [str(claim.tenant), str(claim.binding), str(claim.id), claim.kind, revision]
        ).encode()

    def seal(self, claim: SyncClaim, cursor: str | None) -> bytes:
        nonce = os.urandom(12)
        return nonce + self._cipher.encrypt(
            nonce, json.dumps(cursor).encode(), self._aad(claim, claim.revision + 1)
        )

    def open(self, claim: SyncClaim) -> str | None:
        if claim.cursor is None:
            if claim.revision != 0:
                raise TerminalFailure("missing_checkpoint")
            return None
        try:
            raw = base64.b64decode(claim.cursor, validate=False)
            value = json.loads(
                self._cipher.decrypt(raw[:12], raw[12:], self._aad(claim, claim.revision))
            )
            if type(value) is not str or not 1 <= len(value) <= 4096:
                raise ValueError
            return value
        except Exception:
            raise TerminalFailure("invalid_checkpoint") from None


async def schedule(
    context: VerifiedTenantTransaction,
    binding_id: UUID,
    principal_id: UUID,
    kind: Literal["initial", "historical"],
    request_id: UUID,
) -> UUID:
    context.require_scope(context.scope)
    value = await context.session.scalar(
        text("SELECT app.sync_schedule(:binding,:principal,:kind,:key)"),
        {"binding": binding_id, "principal": principal_id, "kind": kind, "key": request_id},
    )
    if not isinstance(value, UUID):
        raise TerminalFailure("invalid_sync_identity")
    return value


async def status(context: VerifiedTenantTransaction, run_id: UUID) -> dict[str, object]:
    context.require_scope(context.scope)
    value = await context.session.scalar(text("SELECT app.sync_status(:id)"), {"id": run_id})
    if type(value) is not dict:
        raise TerminalFailure("invalid_sync_status")
    return value


def normalized_page(claim: SyncClaim, page: BankPage, retrieved_at: datetime) -> dict[str, object]:
    """Partition by proved accounts before normalization; never infer a mapping."""
    groups: dict[str, list[tuple[int, object]]] = {a.external_id: [] for a in claim.accounts}
    issues: list[dict[str, object]] = []
    accepted: list[dict[str, object]] = []
    for position, row in enumerate(page.rows):
        external = None
        if claim.adapter == "mock" and isinstance(row, ProviderTransaction):
            external = row.account_id
        elif claim.adapter == "quiltt" and type(row) is dict:
            account = row.get("account")
            external = account.get("id") if type(account) is dict else None
        if type(external) is str and external in groups:
            groups[external].append((position, row))
        else:
            issues.append({"position": position, "reason": "unmapped_account"})
    for account in claim.accounts:
        indexed = groups[account.external_id]
        context = NormalizationContext(
            SourceScope(
                claim.tenant,
                claim.workspace,
                claim.namespace,
                claim.connection,
                account.id,
                claim.adapter,
                claim.environment,
                claim.configuration_ref,
                account.external_id,
            ),
            account.currency,
            account.exponent,
            retrieved_at,
        )
        normalize = normalize_mock if claim.adapter == "mock" else normalize_quiltt
        batch = normalize(context, [row for _, row in indexed])
        for issue in batch.quarantine:
            local = issue.position
            position = indexed[local][0] if local is not None else -1
            issues.append({"position": position, "reason": issue.reason.value})
        for item in batch.accepted:
            position = next(
                original
                for original, row in indexed
                if (
                    row.external_id
                    if isinstance(row, ProviderTransaction)
                    else row.get("id")
                    if isinstance(row, dict)
                    else None
                )
                == item.external_id
            )
            if item.facts.status == "removed" and claim.adapter != "mock":
                issues.append({"position": position, "reason": "invalid_status"})
                continue
            times = item.times
            accepted.append(
                {
                    "position": position,
                    "account": account.external_id,
                    "external_id": item.external_id,
                    "facts": item.facts.to_json(),
                    "schema": item.source_schema_version,
                    "rule": item.rule_version,
                    "entry_type": item.entry_type,
                    "description": item.description,
                    "authorized_date": times.authorized_date,
                    "authorized_at": times.authorized_at,
                    "posted_date": times.posted_date,
                    "posted_at": times.posted_at,
                    "provider_updated_at": times.provider_updated_at,
                    "ingested_at": times.ingested_at,
                    "upstream_provider": item.upstream_provider,
                }
            )
    result: dict[str, object] = {"accepted": accepted, "issues": issues}
    if page.history_attestation is not None:
        result["history_attestation"] = page.history_attestation.to_json()
    return result


def cursor_digest(cursor: str | None) -> str:
    # Explicit first-page sentinel cannot collide with an actual cursor string.
    return hashlib.sha256(json.dumps(cursor).encode()).hexdigest()


def _guard(engine: Engine, config: WorkerConfig) -> None:
    with engine.begin() as db:
        value = db.execute(
            text("SELECT environment,data_mode,project,instance_id FROM infra.environment_guard")
        ).one()
        if tuple(value) != ("development", "synthetic", "fincopilot-dev", config.instance_id):
            raise TerminalFailure("target_denied")


def claim_once(config: WorkerConfig, hint: SyncHint) -> SyncClaim | None:
    engine = database(config)
    try:
        _guard(engine, config)
        with engine.begin() as db:
            value = db.execute(
                text("SELECT worker.sync_claim(:principal,:tenant,:run)"),
                {"principal": config.principal_id, "tenant": hint.tenant_id, "run": hint.run_id},
            ).scalar_one()
        return None if value is None else SyncClaim.model_validate(value)
    except DBAPIError as error:
        if _db_transient(error):
            raise SyncTemporaryFailure() from None
        raise TerminalFailure("sync_claim_denied") from None
    finally:
        engine.dispose()


@measured("sync")
async def execute_page(
    config: WorkerConfig, hint: SyncHint, vault: CursorVault, readers: ReaderFactory
) -> str:
    claim = claim_once(config, hint)
    if claim is None:
        return "idle"
    engine = database(config)
    parameters = {
        "principal": config.principal_id,
        "tenant": hint.tenant_id,
        "run": hint.run_id,
        "lease": claim.lease,
    }
    try:
        if claim.kind != hint.kind:
            raise TerminalFailure("wrong_sync_route")
        cursor = vault.open(claim)
        with metered(WorkerMeter(config, claim.tenant, claim.id, claim.lease)):
            async with asyncio.timeout(30):
                async with readers(claim) as reader:
                    page = await reader.fetch(claim, cursor)
        if not isinstance(page, BankPage):
            raise TerminalFailure("invalid_page")
        payload = normalized_page(claim, page, datetime.now(timezone.utc))
        with engine.begin() as db:
            value = db.execute(
                text(
                    "SELECT worker.sync_commit(:principal,:tenant,:run,:lease,:revision,"
                    "CAST(:page AS jsonb),:cursor,:request,:next,:exhausted)"
                ),
                {
                    **parameters,
                    "revision": claim.revision,
                    "page": json.dumps(payload, default=lambda value: value.isoformat()),
                    "cursor": vault.seal(claim, page.next_cursor),
                    "request": cursor_digest(cursor),
                    "next": None if page.next_cursor is None else cursor_digest(page.next_cursor),
                    "exhausted": page.next_cursor is None,
                },
            ).scalar_one()
            if value not in {"complete", "more"}:
                raise TerminalFailure("invalid_sync_result")
            return str(value)
    except Exception as error:
        transient = isinstance(error, (TimeoutError, TransientFailure))
        delay = 5
        if isinstance(error, ProviderError):
            transient = error.code == ErrorCode.UNAVAILABLE and not (
                isinstance(error, UsageUnavailable) and error.limited
            )
            supplied = getattr(error, "retry_after_seconds", None)
            if type(supplied) is int and 0 <= supplied <= 86400:
                delay = max(1, supplied)
        if isinstance(error, DBAPIError):
            transient = _db_transient(error)
        failure_code = "temporarily_unavailable" if transient else "unknown_failure"
        if isinstance(error, ProviderError) and error.code in {
            ErrorCode.DENIED,
            ErrorCode.DISCONNECTED,
        }:
            failure_code = "access_changed"
        if isinstance(error, DBAPIError) and getattr(error.orig, "sqlstate", None) == "42501":
            failure_code = "access_changed"
        if isinstance(error, TerminalFailure):
            failure_code = {
                "invalid_checkpoint": "checkpoint_invalid",
                "missing_checkpoint": "checkpoint_invalid",
                "profile_inventory_changed": "scope_changed",
                "reader_scope_denied": "access_changed",
                "reader_configuration_denied": "access_changed",
                "invalid_page": "invalid_page",
                "invalid_pagination": "invalid_page",
                "wrong_sync_route": "invalid_page",
            }.get(str(error), "unknown_failure")
        try:
            with engine.begin() as db:
                db.execute(
                    text(
                        "SELECT worker.sync_failed(:principal,:tenant,:run,:lease,:terminal,:delay,:code)"
                    ),
                    {**parameters, "terminal": not transient, "delay": delay, "code": failure_code},
                )
        except DBAPIError:
            pass  # Lease expiry is the durable fallback; never release another claim.
        if transient:
            raise SyncTemporaryFailure(delay, cause=error) from None
        raise TerminalFailure("sync_denied_or_invalid") from None
    finally:
        engine.dispose()
