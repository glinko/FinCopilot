"""Pure-stream L0 SMTP/control tests; no listener or genuine verifier is started."""

import asyncio
import base64
import io
import json
import socket
import sys
from collections import deque
from pathlib import Path
from types import SimpleNamespace
from uuid import uuid4

import pytest
from fincopilot_api.identity_capture import CaptureDenied, CaptureInbox, new_capture_authority
from fincopilot_api.identity_capture_protocol import (
    CaptureProtocol,
    ProtocolConfig,
    main,
    read_protocol_config,
    serve,
    validate_environment,
)
from pydantic import SecretStr
from test_identity_capture import Clock, assert_no_secret_text, binding, config

DENIED = {"ok": False, "error": "capture_unavailable"}
BODY = b"Subject: Synthetic action\r\n\r\nprivate-unit-action-content\r\n"


class Reader:
    """A finite byte stream, deliberately not backed by a socket."""

    def __init__(self, data):
        self.lines = deque(data.splitlines(keepends=True))

    async def readline(self):
        return self.lines.popleft() if self.lines else b""


class Writer:
    def __init__(self):
        self.output = bytearray()
        self.closed = False

    def write(self, data):
        self.output.extend(data)

    async def drain(self):
        pass

    def close(self):
        self.closed = True

    async def wait_closed(self):
        assert self.closed

    def is_closing(self):
        return self.closed

    def get_extra_info(self, name, default=None):
        return ("127.0.0.1", 0) if name == "peername" else default


def setup(*, sleep=None, **capture_options):
    capture = config(**capture_options)
    configured = ProtocolConfig(
        capture=capture,
        authority=new_capture_authority(),
        smtp_username=SecretStr("owned-unit-smtp-username"),
        smtp_password=new_capture_authority(),
    )
    clock = Clock()
    extra = {"sleep": sleep} if sleep is not None else {}
    return CaptureProtocol(configured, clock=clock, **extra), configured, binding(capture), clock


async def command(protocol, configured, op, **arguments):
    return await protocol.control_command(
        {"op": op, "authority": configured.authority.get_secret_value(), **arguments}
    )


def assert_denied(reply):
    # Never reflect unexpected control input/capabilities even on assertion failure.
    minimized = reply == DENIED
    assert minimized, "Expected a minimized capture denial"


async def registered(**options):
    protocol, configured, bound, clock = setup(**options)
    alias = "owned-" + uuid4().hex + "@example.invalid"
    reply = await command(
        protocol, configured, "register", binding=bound.model_dump(mode="json"), recipient=alias
    )
    assert reply == {"ok": True}
    return protocol, configured, bound, clock, alias


def auth(configured, *, password=None):
    raw = (
        b"\x00"
        + configured.smtp_username.get_secret_value().encode()
        + b"\x00"
        + (password or configured.smtp_password.get_secret_value()).encode()
    )
    return b"AUTH PLAIN " + base64.b64encode(raw) + b"\r\n"


def envelope(configured, alias, *, body=BODY, authenticated=True, sender="noreply@example.invalid"):
    return (
        b"EHLO unit.example.invalid\r\n"
        + (auth(configured) if authenticated else b"")
        + ("MAIL FROM:<" + sender + ">\r\nRCPT TO:<" + alias + ">\r\nDATA\r\n").encode()
        + body
        + b".\r\nQUIT\r\n"
    )


def codes(writer):
    return [
        int(line[:3])
        for line in bytes(writer.output).splitlines()
        if len(line) >= 3 and line[:3].isdigit()
    ]


async def smtp(protocol, data):
    writer = Writer()
    await protocol.handle_smtp(Reader(data), writer)
    assert writer.closed
    return writer


async def ids(protocol, configured, bound):
    reply = await command(protocol, configured, "status", binding=bound.model_dump(mode="json"))
    assert reply.get("ok") is True
    assert set(reply) == {"ok", "request_ids"}
    return reply["request_ids"]


async def test_authenticated_smtp_captures_only_a_registered_alias_and_unstuffs_data():
    protocol, configured, bound, _, alias = await registered()
    body = b"Subject: Synthetic action\r\n\r\n..literal-dot\r\nprivate-unit-action-content\r\n"
    writer = await smtp(protocol, envelope(configured, alias, body=body))
    assert codes(writer)[0] == 220 and codes(writer)[-1] == 221
    assert 235 in codes(writer) and 354 in codes(writer)
    assert codes(writer)[-2] == 250
    recorded = await ids(protocol, configured, bound)
    assert len(recorded) == 1
    private = await command(
        protocol, configured, "read", binding=bound.model_dump(mode="json"), request_id=recorded[0]
    )
    assert private["ok"] is True and private["recipient"] == alias
    assert "\r\n.literal-dot\r\n" in private["content"]
    assert "..literal-dot" not in private["content"]
    assert_no_secret_text(
        (configured.authority, configured.smtp_password, SecretStr(private["content"])),
        bytes(writer.output).decode(),
    )
    assert_denied(
        await command(
            protocol,
            configured,
            "read",
            binding=bound.model_dump(mode="json"),
            request_id=recorded[0],
        )
    )


@pytest.mark.parametrize("authenticated", [False, True])
async def test_unknown_recipient_never_becomes_a_relay_or_a_default_tenant(authenticated):
    protocol, configured, bound, _, _ = await registered()
    writer = await smtp(
        protocol, envelope(configured, "unregistered@example.invalid", authenticated=authenticated)
    )
    assert any(code >= 400 for code in codes(writer))
    assert await ids(protocol, configured, bound) == []


async def test_authentication_is_required_even_for_a_known_synthetic_recipient():
    protocol, configured, bound, _, alias = await registered()
    writer = await smtp(protocol, envelope(configured, alias, authenticated=False))
    assert 235 not in codes(writer) and any(code >= 400 for code in codes(writer))
    assert await ids(protocol, configured, bound) == []


async def test_wrong_smtp_credentials_are_not_reflected_and_never_authorize_delivery():
    protocol, configured, bound, _, alias = await registered()
    wrong = new_capture_authority()
    data = envelope(configured, alias).replace(
        auth(configured), auth(configured, password=wrong.get_secret_value())
    )
    writer = await smtp(protocol, data)
    assert 235 not in codes(writer) and any(code >= 400 for code in codes(writer))
    assert await ids(protocol, configured, bound) == []
    assert_no_secret_text(
        (wrong, configured.authority, configured.smtp_password), bytes(writer.output).decode()
    )


@pytest.mark.parametrize("sender", ["other@example.invalid", "noreply@external.invalid"])
async def test_only_the_fixed_issuer_envelope_sender_is_accepted(sender):
    protocol, configured, bound, _, alias = await registered()
    writer = await smtp(protocol, envelope(configured, alias, sender=sender))
    assert any(code >= 400 for code in codes(writer))
    assert await ids(protocol, configured, bound) == []


@pytest.mark.parametrize(
    "recipient",
    ["external@example.com", "other@another.invalid", "bad\r\nRCPT TO:<x@example.invalid>"],
)
async def test_registration_rejects_external_and_command_injected_aliases(recipient):
    protocol, configured, bound, _ = setup()
    assert_denied(
        await command(
            protocol,
            configured,
            "register",
            binding=bound.model_dump(mode="json"),
            recipient=recipient,
        )
    )


async def test_alias_registration_is_immutable_and_subject_headers_cannot_rebind_it():
    protocol, configured, bound, _, alias = await registered()
    other = bound.model_copy(update={"tenant_id": uuid4(), "actor_id": uuid4()})
    assert_denied(
        await command(
            protocol, configured, "register", binding=other.model_dump(mode="json"), recipient=alias
        )
    )
    body = b"Subject: tenant-admin-other\r\nX-Capture-Purpose: password_recovery\r\n\r\nopaque-action\r\n"
    await smtp(protocol, envelope(configured, alias, body=body))
    assert len(await ids(protocol, configured, bound)) == 1
    assert_denied(
        await command(protocol, configured, "status", binding=other.model_dump(mode="json"))
    )


@pytest.mark.parametrize(
    "change",
    [
        {"run_id": str(uuid4())},
        {"actor_id": str(uuid4())},
        {"tenant_id": str(uuid4())},
        {"recipient_ref": str(uuid4())},
        {"purpose": "password_recovery"},
        {"attempt_id": str(uuid4())},
        {"browser_binding": "c" * 64},
        {"generation": str(uuid4())},
    ],
)
async def test_private_protocol_checks_all_binding_axes_before_metadata_or_content(change):
    protocol, configured, bound, _, alias = await registered()
    await smtp(protocol, envelope(configured, alias))
    recorded = await ids(protocol, configured, bound)
    changed = {**bound.model_dump(mode="json"), **change}
    for op, extra in (("status", {}), ("read", {"request_id": recorded[0]})):
        assert_denied(await command(protocol, configured, op, binding=changed, **extra))
    assert len(await ids(protocol, configured, bound)) == 1


async def test_unknown_control_fields_operations_and_wrong_capability_fail_closed():
    protocol, configured, bound, _, _ = await registered()
    for payload in (
        {"op": "status", "binding": bound.model_dump(mode="json"), "role": "tenant_admin"},
        {"op": "send_external", "binding": bound.model_dump(mode="json")},
        {
            "op": "status",
            "binding": bound.model_dump(mode="json"),
            "authority": new_capture_authority().get_secret_value(),
        },
    ):
        assert_denied(
            await protocol.control_command(
                {"authority": configured.authority.get_secret_value(), **payload}
            )
        )


async def test_smtp_and_control_reject_overlong_or_malformed_input_without_secret_echo():
    protocol, configured, bound, _, _ = await registered()
    writer = await smtp(protocol, b"EHLO " + b"x" * 8193 + b"\r\n")
    assert any(code >= 400 for code in codes(writer))
    assert await ids(protocol, configured, bound) == []
    for raw in (
        b"{broken private-unit-action-content\n",
        b"[]\n",
        b"\xff\xfe\n",
        b"x" * 262145 + b"\n",
    ):
        writer = Writer()
        await protocol.handle_control(Reader(raw), writer)
        assert writer.closed
        assert_denied(json.loads(bytes(writer.output)))
        assert_no_secret_text(
            (
                configured.authority,
                configured.smtp_password,
                SecretStr("private-unit-action-content"),
            ),
            bytes(writer.output).decode(),
        )


async def test_oversized_data_is_rejected_without_unbounded_line_or_body_buffering():
    protocol, configured, bound, _, alias = await registered()
    body = b"Subject: Bounded data\r\n\r\n" + (b"x" * 2000 + b"\r\n") * 33
    writer = await smtp(protocol, envelope(configured, alias, body=body))
    assert any(code >= 400 for code in codes(writer))
    assert await ids(protocol, configured, bound) == []


async def test_smtp_command_and_authentication_attempt_budgets_survive_new_connections():
    protocol, configured, _, _ = setup()
    writer = await smtp(protocol, b"EHLO unit.invalid\r\n" + b"NOOP\r\n" * 101)
    assert any(code >= 400 for code in codes(writer))
    for _ in range(32):
        await smtp(
            protocol,
            b"EHLO unit.invalid\r\n"
            + auth(configured, password="wrong-private-password")
            + b"QUIT\r\n",
        )
    writer = await smtp(protocol, b"EHLO unit.invalid\r\n" + auth(configured) + b"QUIT\r\n")
    assert 235 not in codes(writer)


async def test_current_revocation_blocks_smtp_and_private_capture_reads():
    protocol, configured, bound, _, alias = await registered()
    assert await command(protocol, configured, "revoke", binding=bound.model_dump(mode="json")) == {
        "ok": True
    }
    writer = await smtp(protocol, envelope(configured, alias))
    assert any(code >= 400 for code in codes(writer))
    assert_denied(
        await command(protocol, configured, "status", binding=bound.model_dump(mode="json"))
    )


async def test_idle_cleanup_discards_expired_content_and_closes_at_the_run_deadline(monkeypatch):
    purged = []
    original = CaptureInbox.purge

    async def observed(self, *, authority):
        count = await original(self, authority=authority)
        purged.append(count)
        return count

    monkeypatch.setattr(CaptureInbox, "purge", observed)
    protocol, configured, bound, clock, alias = await registered()
    await smtp(protocol, envelope(configured, alias))
    assert len(await ids(protocol, configured, bound)) == 1
    clock.advance(120)
    assert await protocol.cleanup_tick() is True
    assert 1 in purged
    assert_denied(
        await command(protocol, configured, "status", binding=bound.model_dump(mode="json"))
    )
    clock.advance(480)
    assert await protocol.cleanup_tick() is False
    assert_denied(
        await command(
            protocol, configured, "register", binding=bound.model_dump(mode="json"), recipient=alias
        )
    )


async def test_protocol_only_uses_the_supplied_streams_and_never_resolves_or_connects(monkeypatch):
    def no_network(*args, **kwargs):
        raise AssertionError("Pure protocol test attempted a network operation")

    monkeypatch.setattr(socket, "getaddrinfo", no_network)
    monkeypatch.setattr(socket, "create_connection", no_network)
    monkeypatch.setattr(socket.socket, "connect", no_network)
    monkeypatch.setattr(socket.socket, "bind", no_network)
    monkeypatch.setattr(asyncio, "start_server", no_network)
    monkeypatch.setattr(asyncio, "start_unix_server", no_network, raising=False)
    protocol, configured, bound, _, alias = await registered()
    await smtp(protocol, envelope(configured, alias))
    assert len(await ids(protocol, configured, bound)) == 1


@pytest.mark.parametrize(
    "environment",
    [
        {},
        {
            "FINCOPILOT_APP_ENV": "production",
            "FINCOPILOT_DATA_MODE": "synthetic",
            "FINCOPILOT_INSTANCE_ID": "a" * 32,
        },
        {
            "FINCOPILOT_APP_ENV": "development",
            "FINCOPILOT_DATA_MODE": "real",
            "FINCOPILOT_INSTANCE_ID": "a" * 32,
        },
        {
            "FINCOPILOT_APP_ENV": "development",
            "FINCOPILOT_DATA_MODE": "synthetic",
            "FINCOPILOT_INSTANCE_ID": "b" * 32,
        },
    ],
)
async def test_invalid_actual_environment_is_rejected_before_any_listener_bind(
    monkeypatch, environment
):
    _, configured, _, _ = setup()
    for key in ("FINCOPILOT_APP_ENV", "FINCOPILOT_DATA_MODE", "FINCOPILOT_INSTANCE_ID"):
        monkeypatch.delenv(key, raising=False)
    for key, value in environment.items():
        monkeypatch.setenv(key, value)

    def forbidden_bind(*args, **kwargs):
        raise AssertionError("Invalid capture configuration reached a listener bind")

    monkeypatch.setattr(asyncio, "start_server", forbidden_bind)
    monkeypatch.setattr(asyncio, "start_unix_server", forbidden_bind, raising=False)
    with pytest.raises(CaptureDenied):
        validate_environment(configured)
    with pytest.raises(CaptureDenied):
        await serve(configured)


async def test_smtp_plain_authentication_also_supports_the_bounded_challenge_response_form():
    protocol, configured, bound, _, alias = await registered()
    initial = auth(configured)
    challenged = b"AUTH PLAIN\r\n" + initial[len(b"AUTH PLAIN ") :]
    writer = await smtp(protocol, envelope(configured, alias).replace(initial, challenged))
    assert 334 in codes(writer) and 235 in codes(writer)
    assert len(await ids(protocol, configured, bound)) == 1


@pytest.mark.parametrize("self_identity", [True, False])
async def test_smtp_plain_authorization_id_cannot_delegate_to_a_different_identity(self_identity):
    protocol, configured, bound, _, alias = await registered()
    username = configured.smtp_username.get_secret_value().encode()
    authorization = username if self_identity else b"another-private-identity"
    encoded = base64.b64encode(
        authorization
        + b"\x00"
        + username
        + b"\x00"
        + configured.smtp_password.get_secret_value().encode()
    )
    writer = await smtp(
        protocol,
        envelope(configured, alias).replace(auth(configured), b"AUTH PLAIN " + encoded + b"\r\n"),
    )
    assert (235 in codes(writer)) is self_identity
    assert len(await ids(protocol, configured, bound)) == (1 if self_identity else 0)


async def test_duplicate_json_keys_cannot_replace_a_control_operation_or_authority():
    protocol, configured, bound, _, _ = await registered()
    raw = (
        '{"op":"status","op":"close","authority":'
        + json.dumps(configured.authority.get_secret_value())
        + ',"binding":'
        + bound.model_dump_json()
        + "}\n"
    ).encode()
    writer = Writer()
    await protocol.handle_control(Reader(raw), writer)
    assert_denied(json.loads(bytes(writer.output)))
    assert_no_secret_text(
        (configured.authority, configured.smtp_password), bytes(writer.output).decode()
    )
    assert await ids(protocol, configured, bound) == []


async def test_oversized_plain_authentication_attempts_do_not_bypass_the_aggregate_budget():
    protocol, configured, _, _ = setup()
    for _ in range(32):
        await smtp(
            protocol,
            b"EHLO unit.invalid\r\nAUTH PLAIN " + b"A" * 1025 + b"\r\nQUIT\r\n",
        )
    writer = await smtp(protocol, b"EHLO unit.invalid\r\n" + auth(configured) + b"QUIT\r\n")
    assert 235 not in codes(writer)


async def test_revocation_during_smtp_data_read_is_rechecked_before_capture_persistence():
    protocol, configured, bound, _, alias = await registered()
    waiting, resume = asyncio.Event(), asyncio.Event()

    class GatedDataReader(Reader):
        async def readline(self):
            line = await super().readline()
            if line == b".\r\n":
                waiting.set()
                await resume.wait()
            return line

    writer = Writer()
    task = asyncio.create_task(
        protocol.handle_smtp(GatedDataReader(envelope(configured, alias)), writer)
    )
    await waiting.wait()
    assert await command(protocol, configured, "revoke", binding=bound.model_dump(mode="json")) == {
        "ok": True
    }
    resume.set()
    await task
    assert 451 in codes(writer)
    assert_denied(
        await command(protocol, configured, "status", binding=bound.model_dump(mode="json"))
    )


async def test_global_connection_bound_is_shared_without_opening_any_socket():
    protocol, configured, _, _ = setup()
    entered = [asyncio.Event() for _ in range(4)]
    resume = asyncio.Event()

    class HoldingReader:
        def __init__(self, index):
            self.index = index

        async def readline(self):
            entered[self.index].set()
            await resume.wait()
            return b""

    writers = [Writer() for _ in range(4)]
    tasks = [
        asyncio.create_task(protocol.handle_smtp(HoldingReader(i), writers[i])) for i in range(4)
    ]
    try:
        await asyncio.gather(*(event.wait() for event in entered))
        refused = await smtp(protocol, b"EHLO excess.invalid\r\n")
        assert codes(refused) == [421]
        control_writer = Writer()
        await protocol.handle_control(Reader(b"{}\n"), control_writer)
        assert control_writer.closed and not control_writer.output
    finally:
        resume.set()
        await asyncio.gather(*tasks)
    accepted = await smtp(protocol, b"EHLO unit.invalid\r\n" + auth(configured) + b"QUIT\r\n")
    assert 235 in codes(accepted)


def config_payload(configured):
    return {
        "capture": configured.capture.model_dump(mode="json"),
        "authority": configured.authority.get_secret_value(),
        "smtp_username": configured.smtp_username.get_secret_value(),
        "smtp_password": configured.smtp_password.get_secret_value(),
    }


def test_startup_configuration_parsing_is_bounded_and_rejects_duplicate_keys():
    _, configured, _, _ = setup()
    payload = json.dumps(config_payload(configured))
    parsed = read_protocol_config(io.BytesIO(payload.encode()))
    assert parsed.capture == configured.capture
    for raw in (
        b"",
        b"x" * 16385,
        b"[]",
        b"{broken",
        (payload[:-1] + ',"authority":"duplicate"}').encode(),
    ):
        with pytest.raises((ValueError, CaptureDenied)):
            read_protocol_config(io.BytesIO(raw))


@pytest.mark.parametrize("field", ["authority", "smtp_username", "smtp_password"])
def test_smtp_and_harness_credentials_are_separate_bounded_secrets(field):
    _, configured, _, _ = setup()
    payload = config_payload(configured)
    for invalid in ("short", "x" * 129, "\r\ninjected-credential", "private*invalid-character"):
        with pytest.raises(ValueError):
            ProtocolConfig.model_validate({**payload, field: invalid})
    with pytest.raises(ValueError):
        ProtocolConfig.model_validate({**payload, "smtp_password": payload["authority"]})


@pytest.mark.parametrize("kind", ["smtp", "control"])
async def test_shutdown_cancels_and_joins_only_its_owned_pending_stream_handlers(kind):
    protocol, configured, bound, _, alias = await registered()
    entered, resume = asyncio.Event(), asyncio.Event()

    class WaitingControlReader:
        async def readline(self):
            entered.set()
            await resume.wait()
            return b""

    class WaitingSmtpReader(Reader):
        async def readline(self):
            line = await super().readline()
            if line == b".\r\n":
                entered.set()
                await resume.wait()
            return line

    writer = Writer()
    if kind == "smtp":
        task = asyncio.create_task(
            protocol.handle_smtp(WaitingSmtpReader(envelope(configured, alias)), writer)
        )
    else:
        task = asyncio.create_task(protocol.handle_control(WaitingControlReader(), writer))
    await entered.wait()
    await protocol.shutdown()
    assert task.done() and writer.closed and protocol.closed.is_set()
    await asyncio.gather(task, return_exceptions=True)
    assert_denied(
        await command(protocol, configured, "status", binding=bound.model_dump(mode="json"))
    )
    # A separate run is not touched by this lifecycle operation.
    other, other_cfg, other_binding, _, other_alias = await registered()
    await smtp(other, envelope(other_cfg, other_alias))
    assert len(await ids(other, other_cfg, other_binding)) == 1


async def test_run_deadline_housekeeping_closes_an_active_control_stream_before_returning():
    protocol, _, _, clock = setup(ttl_seconds=1)
    entered = asyncio.Event()

    class WaitingReader:
        async def readline(self):
            entered.set()
            await asyncio.Event().wait()

    writer = Writer()
    task = asyncio.create_task(protocol.handle_control(WaitingReader(), writer))
    await entered.wait()
    clock.advance(1)
    assert await protocol.cleanup_tick() is False
    assert task.done() and writer.closed
    await asyncio.gather(task, return_exceptions=True)


def test_cli_rejects_production_before_filesystem_or_network_and_never_echoes_private_config(
    monkeypatch, capsys
):
    _, configured, _, _ = setup()
    payload = json.dumps(config_payload(configured)).encode()
    monkeypatch.setattr(sys, "stdin", SimpleNamespace(buffer=io.BytesIO(payload)))
    monkeypatch.setenv("FINCOPILOT_APP_ENV", "production")
    monkeypatch.setenv("FINCOPILOT_DATA_MODE", "synthetic")
    monkeypatch.setenv("FINCOPILOT_INSTANCE_ID", configured.capture.instance_nonce)

    def forbidden(*args, **kwargs):
        raise AssertionError("Production capture attempted a filesystem or listener change")

    monkeypatch.setattr(Path, "mkdir", forbidden)
    monkeypatch.setattr(asyncio, "start_server", forbidden)
    monkeypatch.setattr(asyncio, "start_unix_server", forbidden, raising=False)
    assert main() == 1
    output = capsys.readouterr()
    assert output.out == ""
    assert output.err == "Synthetic identity capture refused.\n"
    assert_no_secret_text(
        (configured.authority, configured.smtp_username, configured.smtp_password), output.err
    )


@pytest.mark.parametrize("closure", ["authenticated_control", "run_expiry"])
async def test_closure_discards_alias_request_and_message_references_while_protocol_is_retained(
    closure,
):
    protocol, configured, bound, clock, alias = await registered()
    await smtp(protocol, envelope(configured, alias))
    assert len(await ids(protocol, configured, bound)) == 1
    # Narrow disposal audit: public read denial alone cannot prove raw recipient
    # aliases and message references were discarded from a retained process.
    registered_aliases = bool(protocol._aliases)
    tracked_requests = bool(protocol._requests)
    assert registered_aliases and tracked_requests
    entered = asyncio.Event()

    class WaitingReader:
        async def readline(self):
            entered.set()
            await asyncio.Event().wait()

    pending_writer = Writer()
    pending = asyncio.create_task(protocol.handle_control(WaitingReader(), pending_writer))
    await entered.wait()
    if closure == "authenticated_control":
        raw = (
            json.dumps(
                {"op": "close", "authority": configured.authority.get_secret_value()}
            ).encode()
            + b"\n"
        )
        acknowledgment = Writer()
        await protocol.handle_control(Reader(raw), acknowledgment)
        assert acknowledgment.closed
        accepted = json.loads(bytes(acknowledgment.output)) == {"ok": True}
        assert accepted, "Authenticated cleanup did not acknowledge completion"
    else:
        clock.advance(600)
        assert await protocol.cleanup_tick() is False
    await asyncio.gather(pending, return_exceptions=True)
    assert pending.done() and pending_writer.closed and protocol.closed.is_set()
    retained_aliases = bool(protocol._aliases)
    retained_requests = bool(protocol._requests)
    retained_messages = bool(protocol.inbox._entries)
    assert not retained_aliases, "Closed capture retained recipient aliases"
    assert not retained_requests, "Closed capture retained request metadata"
    assert not retained_messages, "Closed capture retained message entries"
    assert_denied(
        await command(protocol, configured, "status", binding=bound.model_dump(mode="json"))
    )


@pytest.mark.parametrize(
    "mail",
    [
        b"mail from:<noreply@example.invalid> size=100\r\n",
        b"mAiL FrOm:<noreply@example.invalid> SiZe=100\r\n",
    ],
)
async def test_standard_smtp_keyword_case_accepts_size_without_changing_sender_authority(mail):
    protocol, configured, bound, _, alias = await registered()
    data = envelope(configured, alias).replace(b"MAIL FROM:<noreply@example.invalid>\r\n", mail)
    writer = await smtp(protocol, data)
    assert 235 in codes(writer) and 354 in codes(writer) and codes(writer)[-2] == 250
    assert len(await ids(protocol, configured, bound)) == 1


async def test_smtp_keyword_case_compatibility_does_not_casefold_the_fixed_sender_local_part():
    protocol, configured, bound, _, alias = await registered()
    data = envelope(configured, alias).replace(
        b"MAIL FROM:<noreply@example.invalid>\r\n",
        b"mail from:<NOREPLY@example.invalid> size=100\r\n",
    )
    writer = await smtp(protocol, data)
    assert any(code >= 400 for code in codes(writer))
    assert await ids(protocol, configured, bound) == []


async def simulation(protocol, configured, kind):
    reply = await command(protocol, configured, "simulate", kind=kind)
    assert reply.get("ok") is True and set(reply) <= {"ok", "kind"}
    if "kind" in reply:
        assert reply["kind"] == kind


async def private_stats(protocol, configured):
    reply = await command(protocol, configured, "stats")
    assert set(reply) == {
        "ok",
        "used_attempts",
        "remaining_attempts",
        "limit",
        "current_capture_count",
        "outcome_counts",
    }
    assert reply["ok"] is True
    assert all(type(reply[name]) is int for name in reply if name not in {"ok", "outcome_counts"})
    assert set(reply["outcome_counts"]) == {"captured", "unknown", "unavailable", "rate_limited"}
    assert all(type(value) is int and value >= 0 for value in reply["outcome_counts"].values())
    assert sum(reply["outcome_counts"].values()) == reply["used_attempts"]
    assert reply["used_attempts"] + reply["remaining_attempts"] == reply["limit"]
    return reply


async def test_statistics_do_not_hide_expired_retained_content_from_idle_cleanup_oracle():
    protocol, configured, bound, clock, alias = await registered()
    await smtp(protocol, envelope(configured, alias))
    request_id = (await ids(protocol, configured, bound))[0]
    assert (await private_stats(protocol, configured))["current_capture_count"] == 1
    clock.advance(121)
    # Observe physical retention before any read/status operation can purge it.
    expired = await private_stats(protocol, configured)
    assert expired["current_capture_count"] == 1 and expired["used_attempts"] == 1
    assert await protocol.cleanup_tick() is True
    cleaned = await private_stats(protocol, configured)
    assert cleaned["current_capture_count"] == 0 and cleaned["used_attempts"] == 1
    assert_denied(
        await command(
            protocol,
            configured,
            "read",
            binding=bound.model_dump(mode="json"),
            request_id=request_id,
        )
    )


@pytest.mark.parametrize("kind", ["capture", "delay", "drop", "failure", "rate_limit", "unknown"])
async def test_trusted_fixed_simulations_keep_one_inbox_and_truthful_smtp_results(kind):
    sleeps = []

    async def sleep(seconds):
        sleeps.append(seconds)

    protocol, configured, bound, _, alias = await registered(sleep=sleep)
    initial = await private_stats(protocol, configured)
    assert initial["used_attempts"] == initial["current_capture_count"] == 0
    await simulation(protocol, configured, kind)
    writer = await smtp(protocol, envelope(configured, alias))
    after = await private_stats(protocol, configured)
    assert after["used_attempts"] == 1 and after["remaining_attempts"] == after["limit"] - 1
    outcome = {
        "capture": "captured",
        "delay": "captured",
        "drop": "unknown",
        "failure": "unavailable",
        "rate_limit": "rate_limited",
        "unknown": "unknown",
    }[kind]
    assert after["outcome_counts"][outcome] == 1
    if kind in {"capture", "delay"}:
        assert codes(writer)[-2] == 250 and after["current_capture_count"] == 1
        assert len(await ids(protocol, configured, bound)) == 1
    else:
        assert 451 in codes(writer) and after["current_capture_count"] == 0
        assert await ids(protocol, configured, bound) == []
    assert sleeps == ([1] if kind == "delay" else [])
    await simulation(protocol, configured, "capture")
    final = await private_stats(protocol, configured)
    assert (
        final["used_attempts"] == 1 and final["remaining_attempts"] == after["remaining_attempts"]
    )


@pytest.mark.parametrize(
    "extra",
    [
        {"kind": "real"},
        {"kind": "production"},
        {"kind": []},
        {"kind": None},
        {"kind": "delay", "delay_seconds": 3600},
        {"kind": "rate_limit", "retry_after_seconds": 3600},
        {"kind": "capture", "binding": {}},
    ],
)
async def test_simulation_control_never_accepts_live_mode_unbounded_policy_or_scope_overrides(
    extra,
):
    protocol, configured, _, _ = setup()
    assert_denied(await command(protocol, configured, "simulate", **extra))
    state = await private_stats(protocol, configured)
    assert state["used_attempts"] == 0


async def test_simulation_and_statistics_require_private_authority_and_exact_fields():
    protocol, configured, _, _ = setup()
    for operation, extra in (("simulate", {"kind": "capture"}), ("stats", {})):
        assert_denied(
            await protocol.control_command(
                {"op": operation, "authority": new_capture_authority().get_secret_value(), **extra}
            )
        )
    assert_denied(await command(protocol, configured, "stats", actor_id=str(uuid4())))
    assert (await private_stats(protocol, configured))["used_attempts"] == 0


async def test_attempt_budget_survives_mode_changes_and_reissue_and_cleanup_still_works():
    protocol, configured, bound, _, alias = await registered(max_records=2)
    await simulation(protocol, configured, "failure")
    assert 451 in codes(await smtp(protocol, envelope(configured, alias)))
    await simulation(protocol, configured, "capture")
    assert codes(await smtp(protocol, envelope(configured, alias)))[-2] == 250
    exhausted = await private_stats(protocol, configured)
    assert exhausted["used_attempts"] == exhausted["limit"] == 2
    assert exhausted["remaining_attempts"] == 0
    new_binding = bound.model_copy(update={"attempt_id": uuid4(), "generation": uuid4()})
    new_alias = "owned-" + uuid4().hex + "@example.invalid"
    assert await command(
        protocol,
        configured,
        "register",
        binding=new_binding.model_dump(mode="json"),
        recipient=new_alias,
    ) == {"ok": True}
    await simulation(protocol, configured, "drop")
    assert 451 in codes(await smtp(protocol, envelope(configured, new_alias)))
    after = await private_stats(protocol, configured)
    assert after["used_attempts"] == 2 and after["remaining_attempts"] == 0
    assert await command(protocol, configured, "close") == {"ok": True}
    assert_denied(await command(protocol, configured, "stats"))


async def test_changing_simulation_during_delay_keeps_each_attempts_original_outcome_and_budget():
    entered, resume = asyncio.Event(), asyncio.Event()

    async def sleep(seconds):
        assert seconds == 1
        entered.set()
        await resume.wait()

    protocol, configured, _, _, alias = await registered(sleep=sleep)
    await simulation(protocol, configured, "delay")
    pending = asyncio.create_task(smtp(protocol, envelope(configured, alias)))
    await entered.wait()
    await simulation(protocol, configured, "failure")
    resume.set()
    first = await pending
    assert codes(first)[-2] == 250
    second = await smtp(protocol, envelope(configured, alias))
    assert 451 in codes(second)
    state = await private_stats(protocol, configured)
    assert state["used_attempts"] == 2 and state["current_capture_count"] == 1


async def test_simulation_changes_cannot_reset_the_private_control_guess_budget():
    protocol, configured, _, _ = setup()
    await simulation(protocol, configured, "unknown")
    for _ in range(32):
        assert_denied(
            await protocol.control_command(
                {"op": "stats", "authority": new_capture_authority().get_secret_value()}
            )
        )
    assert_denied(await command(protocol, configured, "simulate", kind="capture"))
    assert_denied(await command(protocol, configured, "stats"))
    assert await command(protocol, configured, "close") == {"ok": True}
