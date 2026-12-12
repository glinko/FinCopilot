"""Private synthetic delivery capture, never an identity/contact verifier.

Only an owned test harness constructs this port. Capture authority, current
browser/generation checks and transport budgets confer no product permissions.
Supersession and consume below concern captured content, not issuer action tokens.
"""

import asyncio
import hashlib
import hmac
import secrets
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from typing import Literal, NoReturn, Self
from uuid import UUID

from pydantic import ConfigDict, Field, SecretStr, StrictBool, model_validator

from fincopilot_api.contracts import ApiModel, UtcDatetime
from fincopilot_api.identity_enrollment import DeliveryPurpose, DeliveryRequest, DeliveryResult


class CaptureDenied(Exception):
    """A deliberately non-enumerating failure of the private capture boundary."""


class CaptureConfig(ApiModel):
    model_config = ConfigDict(frozen=True)

    app_env: Literal["development"]
    data_mode: Literal["synthetic"]
    mode: Literal["capture"]
    run_id: UUID
    instance_nonce: str = Field(pattern=r"^[a-f0-9]{32}$", repr=False)
    fixture_authorized: StrictBool
    ttl_seconds: int = Field(default=600, ge=1, le=600, strict=True)
    max_records: int = Field(default=32, ge=1, le=32, strict=True)
    max_content_bytes: int = Field(default=65536, ge=1, le=65536, strict=True)
    max_access_failures: int = Field(default=32, ge=1, le=32, strict=True)

    @model_validator(mode="after")
    def owned_fixture_only(self) -> Self:
        if not self.fixture_authorized:
            raise ValueError("Owned fixture authorization is required")
        return self


class CaptureBinding(ApiModel):
    model_config = ConfigDict(frozen=True)

    run_id: UUID
    actor_id: UUID
    tenant_id: UUID
    recipient_ref: UUID
    purpose: DeliveryPurpose
    attempt_id: UUID
    browser_binding: str = Field(pattern=r"^[a-f0-9]{64}$", repr=False)
    generation: UUID
    issued_at: UtcDatetime
    expires_at: UtcDatetime

    @model_validator(mode="after")
    def short_lifetime(self) -> Self:
        if not timedelta(0) < self.expires_at - self.issued_at <= timedelta(seconds=600):
            raise ValueError("Invalid capture binding lifetime")
        return self


class CaptureSimulation(ApiModel):
    model_config = ConfigDict(frozen=True)

    kind: Literal["capture", "delay", "drop", "failure", "rate_limit", "unknown"] = "capture"
    delay_seconds: int = Field(default=0, ge=0, le=5, strict=True)
    retry_after_seconds: int = Field(default=1, ge=1, le=3600, strict=True)

    @model_validator(mode="after")
    def explicit_delay(self) -> Self:
        if self.kind != "delay" and self.delay_seconds:
            raise ValueError("Delay requires the explicit delay simulation")
        return self


class CapturedContent(ApiModel):
    model_config = ConfigDict(frozen=True)

    request_id: UUID
    recipient: SecretStr = Field(repr=False)
    content: SecretStr = Field(repr=False)


def new_capture_authority() -> SecretStr:
    """Runtime harness authority is random, never a universal synthetic code."""
    return SecretStr(secrets.token_urlsafe(32))


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _secret_bytes(value: SecretStr, *, maximum: int) -> bytes:
    if not isinstance(value, SecretStr):
        raise CaptureDenied("Capture access is unavailable")
    try:
        text = value.get_secret_value()
        if not 1 <= len(text) <= maximum:
            raise CaptureDenied("Capture access is unavailable")
        result = text.encode("utf-8")
    except (UnicodeError, AttributeError):
        raise CaptureDenied("Capture access is unavailable") from None
    if not 1 <= len(result) <= maximum:
        raise CaptureDenied("Capture access is unavailable")
    return result


def _authority_hash(value: SecretStr) -> bytes:
    raw = _secret_bytes(value, maximum=128)
    if len(raw) < 43 or any(
        c not in b"ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_" for c in raw
    ):
        raise CaptureDenied("Capture access is unavailable")
    return hashlib.sha256(raw).digest()


@dataclass(repr=False)
class _Lease:
    binding: CaptureBinding
    recipient_hash: bytes
    revoked: bool = False


@dataclass(repr=False)
class _Entry:
    binding: CaptureBinding
    fingerprint: bytes
    result: DeliveryResult
    expires_at: datetime
    recipient: SecretStr | None = None
    content: SecretStr | None = None
    pending: asyncio.Future[None] | None = None


@dataclass(repr=False)
class _CapturePort:
    inbox: "CaptureInbox"
    binding: CaptureBinding
    authority: SecretStr = field(repr=False)
    simulation: CaptureSimulation

    async def send(
        self, request: DeliveryRequest, *, recipient: SecretStr, content: SecretStr
    ) -> DeliveryResult:
        return await self.inbox._send(
            request,
            binding=self.binding,
            authority=self.authority,
            simulation=self.simulation,
            recipient=recipient,
            content=content,
        )


class CaptureInbox:
    """A bounded single-run inbox; it has no HTTP, SMTP or external-network client.

    `is_current` is a mandatory trusted harness check, including its actual actor
    and browser generation. It must not be replaced by a caller-supplied role.
    Expiry removes secret references; bounded metadata tombstones and budgets
    survive until close so resend/expiry cannot manufacture a fresh allowance.
    """

    def __init__(
        self,
        config: CaptureConfig,
        authority: SecretStr,
        *,
        is_current: Callable[[CaptureBinding], bool],
        clock: Callable[[], datetime] = _utcnow,
        sleep: Callable[[float], Awaitable[None]] = asyncio.sleep,
    ) -> None:
        self.config = CaptureConfig.model_validate(config.model_dump())
        self._authority_hash = _authority_hash(authority)
        if not callable(is_current) or not callable(clock) or not callable(sleep):
            raise CaptureDenied("Capture access is unavailable")
        self._clock, self._is_current, self._sleep = clock, is_current, sleep
        try:
            now = self._clock()
            if not isinstance(now, datetime) or now.utcoffset() is None:
                raise ValueError("Invalid capture clock")
            self._last_now = now.astimezone(timezone.utc)
        except Exception:
            raise CaptureDenied("Capture access is unavailable") from None
        self._deadline = self._last_now + timedelta(seconds=self.config.ttl_seconds)
        self._lock = asyncio.Lock()
        self._leases: dict[UUID, _Lease] = {}
        self._latest: dict[tuple[UUID, UUID, UUID, str], UUID] = {}
        self._entries: dict[UUID, _Entry] = {}
        self._request_keys: dict[UUID, UUID] = {}
        self._failures = 0
        self._closed = False

    def __repr__(self) -> str:
        return "<CaptureInbox protected synthetic delivery>"

    def _deny(self) -> NoReturn:
        self._failures = min(self._failures + 1, self.config.max_access_failures)
        if self._failures >= self.config.max_access_failures:
            self._clear()
        raise CaptureDenied("Capture access is unavailable") from None

    def _authenticate(self, authority: SecretStr) -> None:
        try:
            valid = hmac.compare_digest(self._authority_hash, _authority_hash(authority))
        except CaptureDenied:
            valid = False
        if not valid:
            self._deny()

    def _now(self) -> datetime:
        try:
            now = self._clock()
            if not isinstance(now, datetime) or now.utcoffset() is None:
                raise ValueError("Invalid capture clock")
            now = now.astimezone(timezone.utc)
        except Exception:
            self._deny()
        if now < self._last_now:
            self._deny()
        self._last_now = now
        return self._last_now

    def _active(self, authority: SecretStr) -> datetime:
        self._authenticate(authority)
        now = self._now()
        self._purge(now)
        if self._closed or now >= self._deadline:
            self._clear()
            self._deny()
        return now

    @staticmethod
    def _chain(binding: CaptureBinding) -> tuple[UUID, UUID, UUID, str]:
        return binding.actor_id, binding.tenant_id, binding.recipient_ref, binding.purpose

    def _binding(self, binding: CaptureBinding, now: datetime, *, registered: bool) -> None:
        if (
            binding.run_id != self.config.run_id
            or not binding.issued_at <= now < binding.expires_at
        ):
            self._deny()
        try:
            current = self._is_current(binding)
        except Exception:
            current = False
        if current is not True:
            self._deny()
        if registered:
            lease = self._leases.get(binding.attempt_id)
            if (
                lease is None
                or lease.revoked
                or lease.binding != binding
                or self._latest.get(self._chain(binding)) != binding.attempt_id
            ):
                self._deny()

    def _purge(self, now: datetime) -> int:
        removed = 0
        for entry in self._entries.values():
            if now >= entry.expires_at and entry.content is not None:
                entry.content = entry.recipient = None
                removed += 1
        return removed

    def _clear(self) -> None:
        self._closed = True
        for entry in self._entries.values():
            entry.content = entry.recipient = None
            if entry.pending is not None and not entry.pending.done():
                entry.pending.set_result(None)
        self._entries.clear()
        self._request_keys.clear()
        self._leases.clear()
        self._latest.clear()

    async def register(
        self, binding: CaptureBinding, *, recipient: SecretStr, authority: SecretStr
    ) -> None:
        async with self._lock:
            now = self._active(authority)
            self._binding(binding, now, registered=False)
            recipient_raw = _secret_bytes(recipient, maximum=320)
            if any(c in recipient_raw for c in (b"\r", b"\n", b"\x00")):
                self._deny()
            recipient_hash = hashlib.sha256(recipient_raw).digest()
            prior = self._leases.get(binding.attempt_id)
            if prior is not None:
                if prior.binding != binding or not hmac.compare_digest(
                    prior.recipient_hash, recipient_hash
                ):
                    self._deny()
                self._binding(binding, now, registered=True)
                return
            if len(self._leases) >= self.config.max_records:
                self._deny()
            chain = self._chain(binding)
            old = self._latest.get(chain)
            if old is not None:
                self._leases[old].revoked = True
                for entry in self._entries.values():
                    if entry.binding.attempt_id == old:
                        entry.content = entry.recipient = None
            self._leases[binding.attempt_id] = _Lease(binding, recipient_hash)
            self._latest[chain] = binding.attempt_id

    def delivery_port(
        self,
        binding: CaptureBinding,
        *,
        authority: SecretStr,
        simulation: CaptureSimulation | None = None,
    ) -> _CapturePort:
        self._authenticate(authority)
        selected = CaptureSimulation.model_validate(
            (simulation or CaptureSimulation()).model_dump()
        )
        return _CapturePort(self, binding, authority, selected)

    async def _send(
        self,
        request: DeliveryRequest,
        *,
        binding: CaptureBinding,
        authority: SecretStr,
        simulation: CaptureSimulation,
        recipient: SecretStr,
        content: SecretStr,
    ) -> DeliveryResult:
        # Do not retain a caller-mutable request across a simulated delay.
        request = DeliveryRequest.model_validate(request.model_dump())
        async with self._lock:
            now = self._active(authority)
            self._binding(binding, now, registered=True)
            recipient_raw = _secret_bytes(recipient, maximum=320)
            content_raw = _secret_bytes(content, maximum=self.config.max_content_bytes)
            if (
                request.mode != "capture"
                or request.run_id != binding.run_id
                or request.tenant_id != binding.tenant_id
                or request.attempt_id != binding.attempt_id
                or request.recipient_ref != binding.recipient_ref
                or request.purpose != binding.purpose
                or request.issued_at < binding.issued_at
                or request.expires_at > binding.expires_at
                or not request.issued_at <= now < request.expires_at
                or not hmac.compare_digest(
                    self._leases[binding.attempt_id].recipient_hash,
                    hashlib.sha256(recipient_raw).digest(),
                )
            ):
                self._deny()
            fingerprint = hashlib.sha256(
                request.model_dump_json().encode()
                + b"\x00"
                + binding.model_dump_json().encode()
                + b"\x00"
                + recipient_raw
                + b"\x00"
                + content_raw
                + b"\x00"
                + simulation.model_dump_json().encode()
            ).digest()
            key = request.idempotency_key
            prior_key = self._request_keys.get(request.request_id)
            entry = self._entries.get(key)
            if (prior_key is not None and prior_key != key) or (
                entry is not None and not hmac.compare_digest(entry.fingerprint, fingerprint)
            ):
                self._deny()
            duplicate = entry is not None
            if entry is None:
                if len(self._entries) >= self.config.max_records:
                    self._deny()
                entry = _Entry(
                    binding,
                    fingerprint,
                    DeliveryResult(
                        request_id=request.request_id,
                        mode="capture",
                        outcome="unknown",
                        retry_after_seconds=1,
                    ),
                    min(request.expires_at, binding.expires_at, self._deadline),
                )
                self._entries[key] = entry
                self._request_keys[request.request_id] = key
                if simulation.kind == "delay" and simulation.delay_seconds:
                    entry.pending = asyncio.get_running_loop().create_future()
            pending = entry.pending
            if duplicate and (pending is None or pending.done()):
                return entry.result.model_copy(deep=True)
            if pending is None:
                return self._complete(entry, request, simulation, recipient, content)
        try:
            if duplicate:
                await asyncio.shield(pending)
            else:
                await self._sleep(simulation.delay_seconds)
            async with self._lock:
                now = self._active(authority)
                self._binding(binding, now, registered=True)
                if self._entries.get(key) is not entry or now >= entry.expires_at:
                    self._deny()
                if duplicate:
                    return entry.result.model_copy(deep=True)
                return self._complete(entry, request, simulation, recipient, content)
        except CaptureDenied:
            raise
        except asyncio.CancelledError:
            raise
        except Exception:
            raise CaptureDenied("Capture access is unavailable") from None
        finally:
            if not duplicate and not pending.done():
                pending.set_result(None)

    @staticmethod
    def _complete(
        entry: _Entry,
        request: DeliveryRequest,
        simulation: CaptureSimulation,
        recipient: SecretStr,
        content: SecretStr,
    ) -> DeliveryResult:
        outcome: Literal["captured", "unknown", "unavailable", "rate_limited"]
        if simulation.kind in {"capture", "delay"}:
            outcome = "captured"
            entry.recipient, entry.content = recipient, content
            retry = None
        else:
            if simulation.kind == "failure":
                outcome = "unavailable"
            elif simulation.kind == "rate_limit":
                outcome = "rate_limited"
            else:
                outcome = "unknown"
            retry = simulation.retry_after_seconds
        entry.result = DeliveryResult(
            request_id=request.request_id,
            mode="capture",
            outcome=outcome,
            retry_after_seconds=retry,
        )
        return entry.result.model_copy(deep=True)

    async def read(
        self,
        request_id: UUID,
        *,
        binding: CaptureBinding,
        authority: SecretStr,
        consume: bool = True,
    ) -> CapturedContent:
        async with self._lock:
            now = self._active(authority)
            self._binding(binding, now, registered=True)
            if type(request_id) is not UUID:
                self._deny()
            key = self._request_keys.get(request_id)
            entry = self._entries.get(key) if key is not None else None
            if (
                type(consume) is not bool
                or entry is None
                or entry.binding != binding
                or entry.content is None
                or entry.recipient is None
                or now >= entry.expires_at
            ):
                self._deny()
            assert entry is not None and entry.recipient is not None and entry.content is not None
            captured = CapturedContent(
                request_id=request_id, recipient=entry.recipient, content=entry.content
            )
            if consume:
                entry.content = entry.recipient = None
            return captured

    async def purge(self, *, authority: SecretStr) -> int:
        async with self._lock:
            self._authenticate(authority)
            now = self._now()
            count = self._purge(now)
            if now >= self._deadline:
                self._clear()
            return count

    async def check_binding(self, binding: CaptureBinding, *, authority: SecretStr) -> None:
        """Authorize minimized capture metadata with the same current lease fence."""
        async with self._lock:
            now = self._active(authority)
            self._binding(binding, now, registered=True)

    async def revoke(self, binding: CaptureBinding, *, authority: SecretStr) -> None:
        async with self._lock:
            self._active(authority)
            lease = self._leases.get(binding.attempt_id)
            if binding.run_id != self.config.run_id or lease is None or lease.binding != binding:
                self._deny()
            lease.revoked = True
            for entry in self._entries.values():
                if entry.binding == binding:
                    entry.content = entry.recipient = None
                    if entry.pending is not None and not entry.pending.done():
                        entry.pending.set_result(None)

    async def close(self, *, authority: SecretStr) -> None:
        async with self._lock:
            self._authenticate(authority)
            self._clear()
