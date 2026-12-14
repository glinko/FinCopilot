"""Owned synthetic SMTP capture and private harness control; never an SMTP relay.

Importing or constructing the protocol binds nothing. Only the explicitly
authorized fixture CLI may call ``serve``. Neither captured mail nor its receipt
is verification, enrollment, or issuer-token revocation evidence.
"""

import asyncio
import base64
import hashlib
import hmac
import json
import os
import re
import socket
import stat
import sys
from collections.abc import Awaitable, Callable, Mapping
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, BinaryIO, Protocol, Self
from uuid import UUID, uuid4

from pydantic import ConfigDict, Field, SecretStr, StrictBool, model_validator

from fincopilot_api.contracts import ApiModel
from fincopilot_api.identity_capture import (
    CaptureBinding,
    CaptureConfig,
    CaptureDenied,
    CaptureInbox,
    CaptureSimulation,
    _utcnow,
)
from fincopilot_api.identity_enrollment import DeliveryRequest

CONTROL_DIRECTORY = Path("/tmp/identity-capture")
CONTROL_SOCKET = CONTROL_DIRECTORY / "control.sock"
SMTP_SENDER = "noreply@example.invalid"
ERROR = {"ok": False, "error": "capture_unavailable"}
MAX_CONTROL_BYTES = 262144
MAX_LINE_BYTES = 8192


def _token(value: SecretStr, minimum: int) -> bytes:
    raw = value.get_secret_value()
    if not minimum <= len(raw) <= 128 or not re.fullmatch(r"[A-Za-z0-9_-]+", raw):
        raise ValueError("Private fixture credentials are required")
    return raw.encode("ascii")


class ProtocolConfig(ApiModel):
    model_config = ConfigDict(frozen=True)

    capture: CaptureConfig
    authority: SecretStr = Field(repr=False)
    smtp_username: SecretStr = Field(repr=False)
    smtp_password: SecretStr = Field(repr=False)
    simulation: CaptureSimulation = Field(default_factory=CaptureSimulation)
    email_lifecycle: StrictBool = False

    @model_validator(mode="after")
    def separate_private_credentials(self) -> Self:
        values = (
            _token(self.authority, 43),
            _token(self.smtp_username, 22),
            _token(self.smtp_password, 43),
        )
        if len(set(values)) != len(values):
            raise ValueError("Separate fixture credentials are required")
        return self


class _Reader(Protocol):
    async def readline(self) -> bytes: ...


class _Writer(Protocol):
    def write(self, value: bytes) -> None: ...
    async def drain(self) -> None: ...
    def close(self) -> None: ...
    async def wait_closed(self) -> None: ...


def validate_environment(config: ProtocolConfig, environ: Mapping[str, str] | None = None) -> None:
    """The CLI checks actual environment before any filesystem or socket change."""
    observed = os.environ if environ is None else environ
    if (
        observed.get("FINCOPILOT_APP_ENV") != "development"
        or observed.get("FINCOPILOT_DATA_MODE") != "synthetic"
        or observed.get("FINCOPILOT_INSTANCE_ID") != config.capture.instance_nonce
        or not config.capture.fixture_authorized
    ):
        raise CaptureDenied("Capture access is unavailable")


def _json_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Invalid capture control request")
        result[key] = value
    return result


def read_protocol_config(stream: BinaryIO) -> ProtocolConfig:
    raw = stream.read(16385)
    if not 1 <= len(raw) <= 16384:
        raise CaptureDenied("Capture access is unavailable")
    value = json.loads(raw, object_pairs_hook=_json_object)
    return ProtocolConfig.model_validate(value)


class CaptureProtocol:
    """One private run with bounded streams, aliases, metadata, and secret storage."""

    def __init__(
        self,
        config: ProtocolConfig,
        *,
        clock: Callable[[], datetime] = _utcnow,
        sleep: Callable[[float], Awaitable[None]] = asyncio.sleep,
    ) -> None:
        self.config = ProtocolConfig.model_validate(config.model_dump())
        self._clock = clock
        self._aliases: dict[str, CaptureBinding] = {}
        self._active: dict[UUID, CaptureBinding] = {}
        self._requests: dict[UUID, list[UUID]] = {}
        self._authority_hash = hashlib.sha256(_token(config.authority, 43)).digest()
        self._smtp_user = hashlib.sha256(_token(config.smtp_username, 22)).digest()
        self._smtp_password = hashlib.sha256(_token(config.smtp_password, 43)).digest()
        self._connections = 0
        self._writers: list[_Writer] = []
        self._handler_writers: dict[asyncio.Task[Any], _Writer] = {}
        self._auth_failures = 0
        self._control_failures = 0
        self._simulation = config.simulation
        self._action_lock = asyncio.Lock()
        self._closing = False
        self.closed = asyncio.Event()
        self.inbox = CaptureInbox(
            config.capture,
            config.authority,
            clock=clock,
            sleep=sleep,
            is_current=lambda binding: self._active.get(binding.attempt_id) == binding,
        )
        self._deadline = self.inbox._deadline

    def __repr__(self) -> str:
        return "<CaptureProtocol protected synthetic delivery>"

    def _authorize(self, value: object) -> SecretStr:
        authority = SecretStr(value) if isinstance(value, str) else SecretStr("")
        try:
            valid = hmac.compare_digest(
                self._authority_hash, hashlib.sha256(_token(authority, 43)).digest()
            )
        except Exception:
            valid = False
        if not valid:
            self._control_failures = min(32, self._control_failures + 1)
            raise CaptureDenied("Capture access is unavailable") from None
        return authority

    def _binding(self, value: object) -> CaptureBinding:
        binding = CaptureBinding.model_validate(value)
        if self._active.get(binding.attempt_id) != binding:
            raise CaptureDenied("Capture access is unavailable")
        return binding

    async def control_command(self, payload: object) -> dict[str, Any]:
        """Secret replies belong only to the private authenticated harness socket."""
        try:
            if not isinstance(payload, dict):
                raise CaptureDenied("Capture access is unavailable")
            operation = payload.get("op")
            authority = self._authorize(payload.get("authority"))
            fields = {
                "register": {"op", "authority", "binding", "recipient"},
                "status": {"op", "authority", "binding"},
                "read": {"op", "authority", "binding", "request_id", "consume"},
                "consume": {"op", "authority", "binding", "request_id"},
                "revoke": {"op", "authority", "binding"},
                "close": {"op", "authority"},
                "simulate": {"op", "authority", "kind"},
                "stats": {"op", "authority"},
            }
            if self.config.email_lifecycle:
                fields["advance"] = {"op", "authority", "binding", "next_binding", "recipient"}
            if not isinstance(operation, str) or operation not in fields:
                raise CaptureDenied("Capture access is unavailable")
            if self._control_failures >= 32 and operation != "close":
                raise CaptureDenied("Capture access is unavailable")
            required = fields[operation] - ({"consume"} if operation == "read" else set())
            if not required <= payload.keys() or not payload.keys() <= fields[operation]:
                raise CaptureDenied("Capture access is unavailable")
            if operation == "close":
                await self.inbox.close(authority=authority)
                self._active.clear()
                self._aliases.clear()
                self._requests.clear()
                self._closing = True
                await self._cancel_handlers()
                return {"ok": True}
            if self._closing:
                raise CaptureDenied("Capture access is unavailable")
            if operation == "simulate":
                simulation = CaptureSimulation(
                    kind=payload["kind"],
                    delay_seconds=1 if payload["kind"] == "delay" else 0,
                    retry_after_seconds=1,
                )
                # The trusted fixture may change transport only. The same inbox,
                # leases, attempt tombstones and aggregate budgets are retained.
                async with self.inbox._lock:
                    self.inbox._active(authority)
                    self._simulation = simulation
                return {"ok": True, "kind": simulation.kind}
            if operation == "stats":
                async with self.inbox._lock:
                    # Observe disposal without making the observation itself
                    # purge expired content. The owned timer remains responsible.
                    self.inbox._authenticate(authority)
                    now = self.inbox._now()
                    if self.inbox._closed or now >= self.inbox._deadline:
                        raise CaptureDenied("Capture access is unavailable")
                    used = len(self.inbox._entries)
                    return {
                        "ok": True,
                        "used_attempts": used,
                        "remaining_attempts": self.config.capture.max_records - used,
                        "limit": self.config.capture.max_records,
                        "current_capture_count": sum(
                            entry.content is not None for entry in self.inbox._entries.values()
                        ),
                        "outcome_counts": {
                            outcome: sum(
                                entry.result.outcome == outcome
                                for entry in self.inbox._entries.values()
                            )
                            for outcome in ("captured", "unknown", "unavailable", "rate_limited")
                        },
                    }
            if operation == "register":
                binding = CaptureBinding.model_validate(payload["binding"])
                alias = payload["recipient"]
                if (
                    not isinstance(alias, str)
                    or not re.fullmatch(r"[a-z0-9][a-z0-9._+-]{0,63}@example\.invalid", alias)
                    or len(self._aliases) >= self.config.capture.max_records
                    and alias not in self._aliases
                    or alias in self._aliases
                    and self._aliases[alias] != binding
                    or binding.attempt_id in self._active
                    and self._active[binding.attempt_id] != binding
                ):
                    raise CaptureDenied("Capture access is unavailable")
                prior = self._active.get(binding.attempt_id)
                self._active[binding.attempt_id] = binding
                try:
                    await self.inbox.register(
                        binding, recipient=SecretStr(alias), authority=authority
                    )
                except Exception:
                    if prior is None:
                        self._active.pop(binding.attempt_id, None)
                    else:
                        self._active[binding.attempt_id] = prior
                    raise
                chain = (
                    binding.actor_id,
                    binding.tenant_id,
                    binding.recipient_ref,
                    binding.purpose,
                )
                for attempt, old in list(self._active.items()):
                    if attempt != binding.attempt_id and chain == (
                        old.actor_id,
                        old.tenant_id,
                        old.recipient_ref,
                        old.purpose,
                    ):
                        del self._active[attempt]
                self._aliases[alias] = binding
                self._requests.setdefault(binding.attempt_id, [])
                return {"ok": True}
            binding = self._binding(payload["binding"])
            if operation == "advance":
                async with self._action_lock:
                    return await self._advance_action(payload, authority)
            if operation == "revoke":
                await self.inbox.revoke(binding, authority=authority)
                self._active.pop(binding.attempt_id, None)
                return {"ok": True}
            if operation == "status":
                await self.inbox.check_binding(binding, authority=authority)
                now = self._clock()
                if not binding.issued_at <= now < min(binding.expires_at, self._deadline):
                    raise CaptureDenied("Capture access is unavailable")
                return {
                    "ok": True,
                    "request_ids": [str(x) for x in self._requests[binding.attempt_id]],
                }
            consume = True if operation == "consume" else payload.get("consume", True)
            if type(consume) is not bool:
                raise CaptureDenied("Capture access is unavailable")
            message = await self.inbox.read(
                UUID(payload["request_id"]), binding=binding, authority=authority, consume=consume
            )
            return {
                "ok": True,
                "request_id": str(message.request_id),
                "recipient": message.recipient.get_secret_value(),
                "content": message.content.get_secret_value(),
            }
        except Exception:
            return dict(ERROR)

    async def _advance_action(
        self, payload: dict[str, Any], authority: SecretStr
    ) -> dict[str, Any]:
        binding = self._binding(payload["binding"])
        # Private owned-fixture action transition, never a verifier or
        # issuer-token revocation. The same inbox retains all budgets.
        next_binding = CaptureBinding.model_validate(payload["next_binding"])
        alias = payload["recipient"]
        transitions = {
            ("email_verification", "password_recovery"),
            ("password_recovery", "security_notice"),
            ("contact_change", "password_recovery"),
            ("contact_change", "security_notice"),
            ("security_notice", "security_notice"),
        }
        if (
            not isinstance(alias, str)
            or self._aliases.get(alias) != binding
            or (binding.purpose, next_binding.purpose) not in transitions
            or any(
                getattr(binding, field) != getattr(next_binding, field)
                for field in (
                    "run_id",
                    "actor_id",
                    "tenant_id",
                    "recipient_ref",
                    "browser_binding",
                    "expires_at",
                )
            )
            or next_binding.attempt_id == binding.attempt_id
            or next_binding.attempt_id in self._active
            or next_binding.generation == binding.generation
            or next_binding.issued_at < binding.issued_at
        ):
            raise CaptureDenied("Capture access is unavailable")
        await self.inbox.check_binding(binding, authority=authority)
        await self.inbox.revoke(binding, authority=authority)
        self._active.pop(binding.attempt_id, None)
        self._active[next_binding.attempt_id] = next_binding
        try:
            await self.inbox.register(next_binding, recipient=SecretStr(alias), authority=authority)
        except Exception:
            self._active.pop(next_binding.attempt_id, None)
            raise
        self._aliases[alias] = next_binding
        self._requests.setdefault(next_binding.attempt_id, [])
        return {"ok": True}

    async def cleanup_tick(self) -> bool:
        """Immediate read expiry; idle physical cleanup has at most one tick's grace."""
        try:
            await self.inbox.purge(authority=self.config.authority)
            if self._clock() >= self._deadline:
                self._closing = True
        except Exception:
            self._closing = True
        if self._closing:
            await self.shutdown()
            return False
        return True

    async def _cancel_handlers(self) -> None:
        current = asyncio.current_task()
        pending = [
            task for task in self._handler_writers if task is not current and not task.done()
        ]
        for task in pending:
            try:
                self._handler_writers[task].close()
            except Exception:
                pass
            task.cancel()
        if pending:
            await asyncio.gather(*pending, return_exceptions=True)

    async def shutdown(self) -> None:
        """Discard owned pending protocol buffers without relying on asyncio.run."""
        self._closing = True
        await self.inbox.close(authority=self.config.authority)
        self._active.clear()
        self._aliases.clear()
        self._requests.clear()
        await self._cancel_handlers()
        self.closed.set()

    async def _write(self, writer: _Writer, value: bytes) -> None:
        writer.write(value)
        await asyncio.wait_for(writer.drain(), timeout=10)

    async def _line(self, reader: _Reader, maximum: int) -> bytes:
        value = await asyncio.wait_for(reader.readline(), timeout=10)
        if len(value) > maximum or value and not value.endswith(b"\n"):
            raise CaptureDenied("Capture access is unavailable")
        return value

    async def _close(self, writer: _Writer) -> None:
        writer.close()
        try:
            await asyncio.wait_for(writer.wait_closed(), timeout=2)
        except Exception:
            pass

    async def handle_control(self, reader: _Reader, writer: _Writer) -> None:
        if self._connections >= 4 or self._closing:
            writer.close()
            return
        self._connections += 1
        self._writers.append(writer)
        task = asyncio.current_task()
        if task is not None:
            self._handler_writers[task] = writer
        try:
            raw = await self._line(reader, MAX_CONTROL_BYTES)
            if not raw:
                return
            try:
                payload = json.loads(raw, object_pairs_hook=_json_object)
                result = await self.control_command(payload)
            except Exception:
                result = dict(ERROR)
            encoded = json.dumps(result, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
            if len(encoded) > MAX_CONTROL_BYTES:
                encoded = json.dumps(ERROR).encode("ascii")
            await self._write(writer, encoded + b"\n")
            if self._closing:
                self.closed.set()
        except Exception:
            try:
                await self._write(writer, json.dumps(ERROR).encode("ascii") + b"\n")
            except Exception:
                pass
        finally:
            try:
                await self._close(writer)
            finally:
                self._connections -= 1
                self._writers = [value for value in self._writers if value is not writer]
                if task is not None:
                    self._handler_writers.pop(task, None)

    def _smtp_auth(self, encoded: bytes) -> bool:
        if self._auth_failures >= 32:
            return False
        if len(encoded) > 1024:
            self._auth_failures = min(32, self._auth_failures + 1)
            return False
        try:
            decoded = base64.b64decode(encoded, validate=True)
            authorization, username, password = decoded.split(b"\x00")
            valid = (
                authorization in (b"", username)
                and hmac.compare_digest(self._smtp_user, hashlib.sha256(username).digest())
                and hmac.compare_digest(self._smtp_password, hashlib.sha256(password).digest())
            )
        except Exception:
            valid = False
        if not valid:
            self._auth_failures = min(32, self._auth_failures + 1)
        return valid

    async def _capture(self, alias: str, data: bytes) -> None:
        binding = self._aliases[alias]
        if self._active.get(binding.attempt_id) != binding:
            raise CaptureDenied("Capture access is unavailable")
        now = self._clock().astimezone(timezone.utc)
        request = DeliveryRequest(
            request_id=uuid4(),
            tenant_id=binding.tenant_id,
            run_id=binding.run_id,
            attempt_id=binding.attempt_id,
            recipient_ref=binding.recipient_ref,
            purpose=binding.purpose,
            mode="capture",
            idempotency_key=uuid4(),
            issued_at=now,
            expires_at=min(binding.expires_at, self._deadline),
        )
        port = self.inbox.delivery_port(
            binding, authority=self.config.authority, simulation=self._simulation
        )
        result = await port.send(
            request, recipient=SecretStr(alias), content=SecretStr(data.decode("utf-8"))
        )
        if result.outcome != "captured":
            raise CaptureDenied("Capture access is unavailable")
        self._requests[binding.attempt_id].append(request.request_id)

    async def handle_smtp(self, reader: _Reader, writer: _Writer) -> None:
        if self._connections >= 4 or self._closing:
            try:
                writer.write(b"421 Synthetic capture unavailable\r\n")
            finally:
                writer.close()
            return
        self._connections += 1
        self._writers.append(writer)
        task = asyncio.current_task()
        if task is not None:
            self._handler_writers[task] = writer
        authenticated = greeted = sender = False
        recipient: str | None = None
        failures = 0
        data = bytearray()
        try:
            await self._write(writer, b"220 Synthetic capture ESMTP\r\n")
            for _ in range(100):
                raw = await self._line(reader, MAX_LINE_BYTES)
                if not raw:
                    return
                if not raw.endswith(b"\r\n"):
                    raise CaptureDenied("Capture access is unavailable")
                command, _, argument = raw[:-2].partition(b" ")
                command = command.upper()
                if command in {b"EHLO", b"HELO"}:
                    greeted, sender, recipient = True, False, None
                    await self._write(
                        writer,
                        b"250-capture.invalid\r\n250-SIZE 65536\r\n250 AUTH PLAIN\r\n",
                    )
                elif command == b"QUIT":
                    await self._write(writer, b"221 Synthetic capture closed\r\n")
                    return
                elif command in {b"RSET", b"NOOP"}:
                    if command == b"RSET":
                        sender, recipient = False, None
                    await self._write(writer, b"250 OK\r\n")
                elif command == b"AUTH" and greeted:
                    method, _, encoded = argument.partition(b" ")
                    if method.upper() != b"PLAIN":
                        await self._write(writer, b"504 Authentication unavailable\r\n")
                        continue
                    if not encoded:
                        await self._write(writer, b"334 \r\n")
                        encoded = (await self._line(reader, MAX_LINE_BYTES)).rstrip(b"\r\n")
                    authenticated = self._smtp_auth(encoded)
                    await self._write(
                        writer,
                        b"235 Authenticated\r\n"
                        if authenticated
                        else b"535 Authentication unavailable\r\n",
                    )
                    if not authenticated:
                        failures += 1
                        if failures >= 3:
                            return
                elif not authenticated:
                    await self._write(writer, b"530 Authentication required\r\n")
                elif command == b"MAIL":
                    sender, recipient = False, None
                    match = re.fullmatch(
                        rb"FROM:<([^<>\s]+)>(?: SIZE=([0-9]{1,6}))?",
                        argument,
                        flags=re.IGNORECASE,
                    )
                    if (
                        match is None
                        or match[1] != SMTP_SENDER.encode("ascii")
                        or match[2]
                        and int(match[2]) > 65536
                    ):
                        await self._write(writer, b"550 Sender unavailable\r\n")
                        continue
                    sender = True
                    await self._write(writer, b"250 OK\r\n")
                elif command == b"RCPT":
                    match = re.fullmatch(rb"TO:<([^<>\s]+)>", argument)
                    candidate = match[1].decode("ascii") if match is not None else ""
                    binding = self._aliases.get(candidate)
                    if (
                        not sender
                        or recipient is not None
                        or binding is None
                        or self._active.get(binding.attempt_id) != binding
                    ):
                        await self._write(writer, b"550 Recipient unavailable\r\n")
                        continue
                    recipient = candidate
                    await self._write(writer, b"250 OK\r\n")
                elif command == b"DATA" and sender and recipient is not None:
                    await self._write(writer, b"354 End with dot\r\n")
                    data = bytearray()
                    while True:
                        line = await self._line(reader, MAX_LINE_BYTES)
                        if not line or not line.endswith(b"\r\n"):
                            raise CaptureDenied("Capture access is unavailable")
                        if line == b".\r\n":
                            break
                        if line.startswith(b"."):
                            line = line[1:]
                        if (
                            any(x < 32 and x not in (9, 10, 13) for x in line)
                            or len(data) + len(line) > 65536
                        ):
                            raise CaptureDenied("Capture access is unavailable")
                        data.extend(line)
                    try:
                        await self._capture(recipient, bytes(data))
                    except Exception:
                        await self._write(writer, b"451 Capture unavailable\r\n")
                    else:
                        await self._write(writer, b"250 Captured synthetic message\r\n")
                    sender, recipient = False, None
                else:
                    await self._write(writer, b"503 Command unavailable\r\n")
            await self._write(writer, b"421 Command limit reached\r\n")
        except Exception:
            try:
                await self._write(writer, b"554 Capture unavailable\r\n")
            except Exception:
                pass
        finally:
            data.clear()
            try:
                await self._close(writer)
            finally:
                self._connections -= 1
                self._writers = [value for value in self._writers if value is not writer]
                if task is not None:
                    self._handler_writers.pop(task, None)


async def serve(config: ProtocolConfig) -> None:
    """Start only the approved private fixture; never expose a host/public inbox."""
    validate_environment(config)
    protocol = CaptureProtocol(config)
    created = False
    directory_inode: int | None = None
    socket_inode: int | None = None
    smtp: asyncio.AbstractServer | None = None
    control: asyncio.AbstractServer | None = None
    housekeeping: asyncio.Task[None] | None = None

    async def clean_periodically() -> None:
        while await protocol.cleanup_tick():
            remaining = max(0.0, (protocol._deadline - datetime.now(timezone.utc)).total_seconds())
            await asyncio.sleep(min(1.0, remaining))

    try:
        if not CONTROL_DIRECTORY.exists():
            CONTROL_DIRECTORY.mkdir(mode=0o700)
            created = True
        info = CONTROL_DIRECTORY.lstat()
        if (
            not stat.S_ISDIR(info.st_mode)
            or info.st_uid != os.getuid()
            or stat.S_IMODE(info.st_mode) != 0o700
            or any(CONTROL_DIRECTORY.iterdir())
        ):
            raise CaptureDenied("Capture access is unavailable")
        directory_inode = info.st_ino
        smtp = await asyncio.start_server(
            protocol.handle_smtp,
            host="0.0.0.0",
            port=2525,
            family=socket.AF_INET,
            flags=socket.AI_NUMERICHOST,
            limit=MAX_LINE_BYTES + 1,
            backlog=4,
        )
        control = await asyncio.start_unix_server(
            protocol.handle_control, path=CONTROL_SOCKET, limit=MAX_CONTROL_BYTES + 1, backlog=4
        )
        CONTROL_SOCKET.chmod(0o600)
        socket_inode = CONTROL_SOCKET.lstat().st_ino
        housekeeping = asyncio.create_task(clean_periodically())
        try:
            await asyncio.wait_for(protocol.closed.wait(), timeout=config.capture.ttl_seconds)
        except TimeoutError:
            pass
    finally:
        protocol._closing = True
        if housekeeping is not None:
            housekeeping.cancel()
            await asyncio.gather(housekeeping, return_exceptions=True)
        for server in (control, smtp):
            if server is not None:
                server.close()
                await server.wait_closed()
        await protocol.shutdown()
        await asyncio.gather(
            *(protocol._close(writer) for writer in list(protocol._writers)), return_exceptions=True
        )
        if socket_inode is not None:
            info = CONTROL_SOCKET.lstat()
            if (
                stat.S_ISSOCK(info.st_mode)
                and info.st_uid == os.getuid()
                and info.st_ino == socket_inode
            ):
                CONTROL_SOCKET.unlink()
        if created and directory_inode is not None:
            info = CONTROL_DIRECTORY.lstat()
            if (
                info.st_ino == directory_inode
                and info.st_uid == os.getuid()
                and not any(CONTROL_DIRECTORY.iterdir())
            ):
                CONTROL_DIRECTORY.rmdir()


def main() -> int:
    try:
        config = read_protocol_config(sys.stdin.buffer)
        asyncio.run(serve(config))
    except Exception:
        print("Synthetic identity capture refused.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
