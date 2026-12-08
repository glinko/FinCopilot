"""Private artifact encryption and write-ahead suppression authority mechanics.

No caller-selected path, BFF key reuse, raw payload journal or implicit bootstrap.
The independent operator head must survive financial DB restores. Cryptography
cannot detect coherent rollback of that authority and all its trusted custody.
"""

import asyncio
import hashlib
import hmac
import json
import os
import re
import secrets
import stat
import threading
from collections.abc import AsyncIterator
from contextlib import AbstractContextManager, asynccontextmanager, contextmanager
from contextvars import ContextVar
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterator, Literal
from urllib.parse import urlsplit
from uuid import UUID

from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from pydantic import ConfigDict, Field, SecretStr, field_validator, model_validator

from fincopilot_api.contracts import ApiModel

ZERO = "0" * 64


class PrivacyUnavailable(Exception):
    def __init__(self) -> None:
        super().__init__("Privacy storage unavailable")


def canonical(value: object) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode()


class PrivateModel(ApiModel):
    model_config = ConfigDict(extra="forbid", frozen=True, hide_input_in_errors=True)

    def __repr__(self) -> str:
        return type(self).__name__ + "(private_data=suppressed)"

    def __str__(self) -> str:
        return self.__repr__()


class PrivacyControl(PrivateModel):
    instance_id: str = Field(pattern=r"^[a-f0-9]{32}$")
    artifact_key: SecretStr
    journal_key: SecretStr
    journal_path: Path
    head_path: Path
    proof_seconds: int = Field(ge=1, le=300, strict=True)
    artifact_seconds: int = Field(ge=1, le=3600, strict=True)
    chunk_bytes: int = Field(ge=1024, le=262144, strict=True)
    max_artifact_bytes: int = Field(ge=1024, le=20000000, strict=True)
    broker_url: SecretStr | None = None

    @field_validator("broker_url")
    @classmethod
    def private_broker(cls, value: SecretStr | None) -> SecretStr | None:
        if value is not None:
            try:
                raw = value.get_secret_value()
                parsed = urlsplit(raw)
                if (
                    parsed.scheme != "amqp"
                    or parsed.username != "fincopilot"
                    or parsed.hostname not in {"rabbitmq", "127.0.0.1", "localhost"}
                    or parsed.path != "/fincopilot_demo"
                    or parsed.query
                    or parsed.fragment
                    or not re.fullmatch(r"[a-f0-9]{64}", parsed.password or "")
                    or any(ord(char) < 33 for char in raw)
                ):
                    raise ValueError
            except Exception:
                raise ValueError("Existing private broker required") from None
        return value

    @field_validator("artifact_key", "journal_key")
    @classmethod
    def independent_key(cls, value: SecretStr) -> SecretStr:
        if not re.fullmatch(r"[a-f0-9]{64}", value.get_secret_value()):
            raise ValueError("Independent generated key required")
        return value

    @model_validator(mode="after")
    def boundary(self) -> "PrivacyControl":
        if self.artifact_key.get_secret_value() == self.journal_key.get_secret_value():
            raise ValueError("Independent keys required")
        for path in (self.journal_path, self.head_path):
            if not path.is_absolute() or ".." in path.parts or path.is_symlink():
                raise ValueError("Direct absolute private paths required")
        if self.journal_path.parent == self.head_path.parent:
            raise ValueError("Independent operator head custody required")
        if self.chunk_bytes > self.max_artifact_bytes:
            raise ValueError("Invalid artifact bounds")
        return self


@dataclass(repr=False)
class _JournalLease:
    control: PrivacyControl
    descriptor: int
    owner_thread: int
    owner_task: asyncio.Task[Any] | None
    holders: int = 1
    active: bool = True
    mutex: Any = field(default_factory=threading.Lock)


_JOURNAL_LEASE: ContextVar[_JournalLease | None] = ContextVar("privacy_journal_lease", default=None)


def _current_task() -> asyncio.Task[Any] | None:
    try:
        return asyncio.current_task()
    except RuntimeError:
        return None


def _release_lease(lease: _JournalLease) -> None:
    with lease.mutex:
        lease.holders -= 1
        if lease.holders == 0:
            lease.active = False
            os.close(lease.descriptor)


def private_read(path: Path, maximum: int) -> bytes:
    if (
        not hasattr(os, "O_NOFOLLOW")
        or not path.is_absolute()
        or path.is_symlink()
        or path.resolve() != path
        or ".." in path.parts
    ):
        raise PrivacyUnavailable()
    descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
    try:
        info = os.fstat(descriptor)
        if (
            not stat.S_ISREG(info.st_mode)
            or not 0 <= info.st_size <= maximum
            or stat.S_IMODE(info.st_mode) & 0o077
            or info.st_uid not in {0, os.geteuid()}
        ):
            raise PrivacyUnavailable()
        with os.fdopen(descriptor, "rb", closefd=False) as stream:
            return stream.read(maximum + 1)
    finally:
        os.close(descriptor)


def load_control(path: Path, *, forbidden_keys: tuple[str, ...] = ()) -> PrivacyControl:
    try:

        def unique(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
            result: dict[str, Any] = {}
            for key, item in pairs:
                if key in result:
                    raise PrivacyUnavailable()
                result[key] = item
            return result

        value = PrivacyControl.model_validate(
            json.loads(private_read(path, 16384), object_pairs_hook=unique)
        )
        if any(
            key in forbidden_keys
            for key in (value.artifact_key.get_secret_value(), value.journal_key.get_secret_value())
        ):
            raise PrivacyUnavailable()
        return value
    except Exception:
        raise PrivacyUnavailable() from None


class ArtifactContext(PrivateModel):
    job_id: UUID
    tenant_id: UUID
    requester_id: UUID
    scope_digest: str = Field(pattern=r"^[a-f0-9]{64}$")
    ordinal: int = Field(ge=0, le=100000, strict=True)
    expires_at: int = Field(ge=1, strict=True)


class ArtifactCipher:
    def __init__(self, key: str, maximum: int) -> None:
        if (
            not re.fullmatch(r"[a-f0-9]{64}", key)
            or type(maximum) is not int
            or not 1 <= maximum <= 262144
        ):
            raise PrivacyUnavailable()
        self._cipher = AESGCM(bytes.fromhex(key))
        self.maximum = maximum

    def seal(self, value: bytes, context: ArtifactContext) -> bytes:
        if not isinstance(value, bytes) or not 0 < len(value) <= self.maximum:
            raise PrivacyUnavailable()
        nonce = secrets.token_bytes(12)
        return nonce + self._cipher.encrypt(
            nonce, value, canonical(context.model_dump(mode="json"))
        )

    def open(self, value: bytes, context: ArtifactContext, *, now: int) -> bytes:
        try:
            if (
                type(now) is not int
                or now >= context.expires_at
                or not 28 < len(value) <= self.maximum + 28
            ):
                raise PrivacyUnavailable()
            return self._cipher.decrypt(
                value[:12], value[12:], canonical(context.model_dump(mode="json"))
            )
        except Exception:
            raise PrivacyUnavailable() from None


class SuppressionIntent(PrivateModel):
    operation_id: UUID
    tenant_id: UUID
    actor_id: UUID
    workspace_id: UUID
    kind: Literal["revoke", "delete", "projection_revoke"]
    consent_id: UUID | None
    projection_id: UUID | None = None

    @model_validator(mode="after")
    def exact_target(self) -> "SuppressionIntent":
        if (self.kind == "revoke") != (self.consent_id is not None):
            raise ValueError("Exact suppression target required")
        if (self.kind == "projection_revoke") != (self.projection_id is not None):
            raise ValueError("Exact projection target required")
        return self


class JournalEntry(SuppressionIntent):
    seq: int = Field(ge=1, strict=True)
    previous: str = Field(pattern=r"^[a-f0-9]{64}$")
    mac: str = Field(pattern=r"^[a-f0-9]{64}$")


class JournalHead(PrivateModel):
    seq: int = Field(ge=0, strict=True)
    mac: str = Field(pattern=r"^[a-f0-9]{64}$")
    signature: str = Field(pattern=r"^[a-f0-9]{64}$")


class JournalCodec:
    """Pure chain verification against an independently supplied trusted head."""

    def __init__(self, key: str) -> None:
        if not re.fullmatch(r"[a-f0-9]{64}", key):
            raise PrivacyUnavailable()
        self._key = bytes.fromhex(key)

    def digest(self, domain: str, value: object) -> str:
        return hmac.new(
            self._key, domain.encode() + b"\0" + canonical(value), hashlib.sha256
        ).hexdigest()

    def head(self, seq: int, mac: str) -> JournalHead:
        return JournalHead(
            seq=seq, mac=mac, signature=self.digest("privacy-head-v1", {"seq": seq, "mac": mac})
        )

    def entry(self, intent: SuppressionIntent, previous: JournalHead) -> JournalEntry:
        value = {
            **intent.model_dump(mode="json"),
            "seq": previous.seq + 1,
            "previous": previous.mac,
        }
        return JournalEntry.model_validate(
            {**value, "mac": self.digest("privacy-intent-v1", value)}
        )

    def verify(self, raw: bytes, trusted: JournalHead) -> list[JournalEntry]:
        try:
            if not hmac.compare_digest(
                trusted.signature, self.head(trusted.seq, trusted.mac).signature
            ):
                raise PrivacyUnavailable()
            if len(raw) > 64 * 1024 * 1024 or (raw and not raw.endswith(b"\n")):
                raise PrivacyUnavailable()
            rows: list[JournalEntry] = []
            previous = self.head(0, ZERO)
            identities: set[UUID] = set()
            for line in raw.splitlines():
                if len(line) > 2048:
                    raise PrivacyUnavailable()
                row = JournalEntry.model_validate_json(line)
                if canonical(row.model_dump(mode="json")) != line:
                    raise PrivacyUnavailable()
                intent = SuppressionIntent.model_validate(
                    row.model_dump(exclude={"seq", "previous", "mac"})
                )
                expected = self.entry(intent, previous)
                if row != expected or row.operation_id in identities:
                    raise PrivacyUnavailable()
                rows.append(row)
                identities.add(row.operation_id)
                previous = self.head(row.seq, row.mac)
            if previous != trusted:
                raise PrivacyUnavailable()
            return rows
        except Exception:
            raise PrivacyUnavailable() from None


class SuppressionJournal:
    def __init__(self, control: PrivacyControl) -> None:
        self.control = control
        self.codec = JournalCodec(control.journal_key.get_secret_value())
        self.lock_path = control.journal_path.with_suffix(".lock")

    def _directories(self) -> None:
        for path in (self.control.journal_path.parent, self.control.head_path.parent):
            info = path.lstat()
            if (
                not stat.S_ISDIR(info.st_mode)
                or path.resolve() != path
                or stat.S_IMODE(info.st_mode) & 0o077
                or info.st_uid not in {0, os.geteuid()}
            ):
                raise PrivacyUnavailable()

    @contextmanager
    def lock(self) -> Iterator[None]:
        import fcntl

        lease = _JOURNAL_LEASE.get()
        if (
            lease is not None
            and lease.active
            and lease.owner_thread == threading.get_ident()
            and lease.owner_task is _current_task()
        ):
            with lease.mutex:
                if not lease.active or lease.control != self.control:
                    raise PrivacyUnavailable()
                lease.holders += 1
            try:
                yield
            finally:
                _release_lease(lease)
            return
        self._directories()
        descriptor = os.open(self.lock_path, os.O_RDWR | os.O_NOFOLLOW)
        try:
            info = os.fstat(descriptor)
            if (
                not stat.S_ISREG(info.st_mode)
                or stat.S_IMODE(info.st_mode) & 0o077
                or info.st_uid not in {0, os.geteuid()}
            ):
                raise PrivacyUnavailable()
            fcntl.flock(descriptor, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except Exception:
            os.close(descriptor)
            raise PrivacyUnavailable() from None
        lease = _JournalLease(self.control, descriptor, threading.get_ident(), _current_task())
        # SQLAlchemy greenlets may share/copy Context objects. Resetting a token
        # in a later pool callback can target a different context. An inactive
        # reference is harmless; a new entry replaces it after the last release.
        # Child asyncio Tasks and OS threads can never borrow this active lease.
        _JOURNAL_LEASE.set(lease)
        try:
            yield
        finally:
            _release_lease(lease)

    async def acquire_async(self, wait_seconds: float = 0.35) -> AbstractContextManager[None]:
        """Already-entered lease for trusted async SQLAlchemy/API integration.

        Wait only for local authority contention, using the caller's existing
        readiness budget (maximum5s); pure/internal callers default to350ms.
        Workers retain nonblocking lock/retry semantics. Callers must release
        the returned manager exactly once after actual transaction completion.
        """
        if type(wait_seconds) not in (int, float) or not 0 < wait_seconds <= 5:
            raise PrivacyUnavailable()
        loop = asyncio.get_running_loop()
        deadline = loop.time() + wait_seconds
        while True:
            if loop.time() >= deadline:
                raise PrivacyUnavailable()
            manager = self.lock()
            try:
                manager.__enter__()
                return manager
            except (PrivacyUnavailable, OSError):
                remaining = deadline - loop.time()
                if remaining <= 0:
                    raise PrivacyUnavailable() from None
                await asyncio.sleep(min(0.005, remaining))

    @asynccontextmanager
    async def async_lock(self, wait_seconds: float = 0.35) -> AsyncIterator[None]:
        manager = await self.acquire_async(wait_seconds)
        try:
            yield
        finally:
            manager.__exit__(None, None, None)

    def _read(self) -> tuple[list[JournalEntry], JournalHead]:
        trusted = JournalHead.model_validate_json(private_read(self.control.head_path, 2048))
        return self.codec.verify(
            private_read(self.control.journal_path, 64 * 1024 * 1024), trusted
        ), trusted

    def verified(self) -> tuple[list[JournalEntry], JournalHead]:
        try:
            with self.lock():
                return self._read()
        except Exception:
            raise PrivacyUnavailable() from None

    def append(self, intent: SuppressionIntent) -> JournalEntry:
        """Durable intent first; SQL failure must not silently remove suppression."""
        try:
            with self.lock():
                return self.append_locked(intent)
        except Exception:
            raise PrivacyUnavailable() from None

    def verified_locked(self) -> tuple[list[JournalEntry], JournalHead]:
        """Caller owns lock through the matching database transaction commit."""
        return self._read()

    def append_locked(self, intent: SuppressionIntent) -> JournalEntry:
        """Caller owns lock through the matching database transaction commit."""
        rows, head = self._read()
        for row in rows:
            if row.operation_id == intent.operation_id:
                if row.model_dump(exclude={"seq", "previous", "mac"}) != intent.model_dump():
                    raise PrivacyUnavailable()
                return row
        value = self.codec.entry(intent, head)
        raw = canonical(value.model_dump(mode="json")) + b"\n"
        descriptor = os.open(self.control.journal_path, os.O_WRONLY | os.O_APPEND | os.O_NOFOLLOW)
        try:
            if os.fstat(descriptor).st_size + len(raw) > 64 * 1024 * 1024:
                raise PrivacyUnavailable()
            if os.write(descriptor, raw) != len(raw):
                raise PrivacyUnavailable()
            os.fsync(descriptor)
        finally:
            os.close(descriptor)
        self._write_head(self.codec.head(value.seq, value.mac))
        return value

    def _write_head(self, value: JournalHead) -> None:
        path = self.control.head_path
        temporary = path.with_name(path.name + "." + secrets.token_hex(12))
        descriptor = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
        try:
            raw = canonical(value.model_dump()) + b"\n"
            if os.write(descriptor, raw) != len(raw):
                raise PrivacyUnavailable()
            os.fsync(descriptor)
        finally:
            os.close(descriptor)
        os.replace(temporary, path)
        directory = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        try:
            os.fsync(directory)
        finally:
            os.close(directory)

    def initialize_for_operator(self) -> None:
        """Explicit offline bootstrap only; never called by an application route."""
        self._directories()
        for path in (self.control.journal_path, self.lock_path):
            descriptor = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW, 0o600)
            os.fsync(descriptor)
            os.close(descriptor)
        if self.control.head_path.exists():
            raise PrivacyUnavailable()
        self._write_head(self.codec.head(0, ZERO))


def context_for(job: dict[str, Any], ordinal: int) -> ArtifactContext:
    return ArtifactContext(
        job_id=job["id"],
        tenant_id=job["tenant_id"],
        requester_id=job["requester_id"],
        scope_digest=hashlib.sha256(canonical(job["scope"])).hexdigest(),
        ordinal=ordinal,
        expires_at=int(job["artifact_expires_epoch"]),
    )
