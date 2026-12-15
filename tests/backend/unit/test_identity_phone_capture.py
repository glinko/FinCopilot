"""Disposable phone capture boundary only. No issuer verifier or SMS gateway."""

import asyncio
import importlib.util
import json
import secrets
from pathlib import Path

import pytest

PATH = Path(__file__).resolve().parents[3] / "scripts/identity-phone-capture.py"
SPEC = importlib.util.spec_from_file_location("owned_phone_capture", PATH)
M = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(M)


@pytest.fixture
def config():
    return dict(
        run=secrets.token_hex(16),
        tenant="fincopilot",
        delivery_key=secrets.token_hex(32),
        control_key=secrets.token_hex(32),
        actors={"primary": "+12025550123", "replacement": "+12025550124"},
        bind="phone-capture",
    )


def command(config, op="read", **updates):
    data = dict(
        run=config["run"], tenant=config["tenant"], control_key=config["control_key"], op=op
    )
    if op == "read":
        data.update(actor="primary", purpose="signup")
    return {**data, **updates}


def challenge(config, **updates):
    return {
        "run": config["run"],
        "phone": config["actors"]["primary"],
        "purpose": "signup",
        "code": str(secrets.randbelow(1_000_000)).zfill(6),
        **updates,
    }


def deliver(config, data=None, extra="", path="/deliver", key=None):
    body = json.dumps(data or challenge(config)).encode()
    return (
        f"POST {path} HTTP/1.1\r\nHost: phone-capture:2526\r\nAuthorization: Bearer {key or config['delivery_key']}\r\n"
        f"Content-Type: application/json\r\nContent-Length: {len(body)}\r\n{extra}\r\n"
    ).encode() + body


async def exchange(inbox, raw, local=False):
    # Real isolated loopback sockets with ephemeral ports, no public interface.
    async with await asyncio.start_server(
        lambda r, w: M.handle(r, w, inbox, local), "127.0.0.1", 0, limit=4096
    ) as server:
        reader, writer = await asyncio.open_connection(*server.sockets[0].getsockname())
        try:
            writer.write(raw)
            await writer.drain()
            return await asyncio.wait_for(reader.read(), 4)
        finally:
            writer.close()
            await writer.wait_closed()


@pytest.mark.parametrize("purpose", M.PURPOSES)
async def test_issuer_delivery_is_minimized_and_private_read_is_atomic(config, purpose, caplog):
    inbox = M.Inbox(config)
    body = challenge(config, purpose=purpose)
    if purpose == "notice":
        body["code"] = ""
    receipt = await exchange(inbox, deliver(config, body))
    assert receipt == b"HTTP/1.1 204 No Content\r\nConnection: close\r\n\r\n"
    status = await exchange(inbox, M.frame(command(config, "status")), True)
    assert json.loads(status) == {"ok": True, "remaining": 1, "captured": 1}
    frame = M.frame(command(config, purpose=purpose))
    results = await asyncio.gather(*(exchange(inbox, frame, True) for _ in range(4)))
    assert results.count(M.frame(M.DENIED)) == 3
    assert results.count(M.frame({"ok": True, "code": body["code"]})) == 1
    for secret in (config["delivery_key"], config["control_key"], body["phone"], body["code"]):
        if secret:
            leaked = secret in caplog.text or secret in repr(inbox)
            assert not leaked
    assert await exchange(inbox, M.frame(command(config, "close")), True) == M.frame({"ok": True})
    assert inbox.stop.is_set() and not inbox.entries and not inbox.recipients


@pytest.mark.parametrize(
    "bad",
    [
        {"phone": "+12025550125"},
        {"phone": "+12025550201"},
        {"purpose": "unknown"},
        {"purpose": "notice"},
        {"code": 123456},
        {"code": "１２３４５６"},
        {"code": ""},
        {"code": "1234567"},
        {"run": "bogus"},
        {"tenant": "other"},
    ],
)
async def test_invalid_delivery_fields_are_denied(config, bad):
    inbox = M.Inbox(config)
    reply = await exchange(inbox, deliver(config, challenge(config, **bad)))
    assert reply.startswith(b"HTTP/1.1 403 ") and inbox.captured == 0


async def test_no_cross_channel_or_ambiguous_delivery(config):
    inbox = M.Inbox(config)
    for payload in (
        deliver(config, key=config["control_key"]),
        deliver(config, path="/read"),
        deliver(config, extra="Transfer-Encoding: chunked\r\n"),
        deliver(config, extra="content-length: 1\r\n"),
        M.frame(command(config)) + b"\r\n\r\n",
    ):
        assert (await exchange(inbox, payload)).startswith(b"HTTP/1.1 403 ")
    with pytest.raises(ValueError):
        M.decode(b'{"code":"one","code":"two"}')
    assert inbox.captured == 0
    await exchange(inbox, deliver(config))
    for args in (
        {"run": "wrong"},
        {"tenant": "foreign"},
        {"control_key": config["delivery_key"]},
        {"actor": "replacement"},
        {"purpose": "login"},
        {"actor": "unknown"},
    ):
        assert await exchange(inbox, M.frame(command(config, **args)), True) == M.frame(M.DENIED)
    assert inbox.command(command(config))["ok"]


def test_age_and_budget_survive_supersession_and_read(config):
    now = [0]
    inbox = M.Inbox(config, lambda: now[0])
    key = "Bearer " + config["delivery_key"]
    inbox.deliver(key, challenge(config, code="000001"))
    inbox.deliver(key, challenge(config, code="000002"))
    assert inbox.command(command(config)) == {"ok": True, "code": "000002"}
    inbox.deliver(key, challenge(config))
    now[0] = 240
    assert inbox.command(command(config)) == M.DENIED
    for _ in range(29):
        inbox.deliver(key, challenge(config))
    with pytest.raises(ValueError):
        inbox.deliver(key, challenge(config))
    now[0] = 600
    inbox.purge()
    assert inbox.stop.is_set() and not inbox.entries


def test_aggregate_denials_destroy_inbox(config):
    inbox = M.Inbox(config)
    inbox.deliver("Bearer " + config["delivery_key"], challenge(config))
    for _ in range(32):
        inbox.failed()
    assert not inbox.entries and inbox.stop.is_set()
    with pytest.raises(ValueError):
        inbox.command(command(config))


def test_startup_requires_private_network_owned_runtime_and_separate_keys(config, monkeypatch):
    monkeypatch.setattr(M.os, "getuid", lambda: 10001, raising=False)
    monkeypatch.setattr(M.os, "getgid", lambda: 10001, raising=False)
    monkeypatch.setattr(M.socket, "gethostbyname", lambda hostname: "172.16.0.3")
    for name, value in (
        ("APP_ENV", "development"),
        ("DATA_MODE", "synthetic"),
        ("INSTANCE_ID", config["run"]),
    ):
        monkeypatch.setenv("FINCOPILOT_" + name, value)
    assert M.address(config) == "172.16.0.3"
    for host in ("0.0.0.0", "8.8.8.8", "127.0.0.1", "::", "localhost"):
        with pytest.raises(ValueError):
            M.address({**config, "bind": host})
    monkeypatch.setenv("FINCOPILOT_APP_ENV", "review")
    with pytest.raises(ValueError):
        M.address(config)
    for bad in (
        {"control_key": config["delivery_key"]},
        {"actors": {"primary": "+12025550200"}},
        {"actors": {"a": "+12025550100", "b": "+12025550100"}},
    ):
        with pytest.raises(ValueError):
            M.Inbox({**config, **bad})


@pytest.mark.parametrize("signal", [b"done\n", b"", b"no\n", None])
def test_sink_exit_waits_for_owner_after_wiping_config(config, signal, monkeypatch):
    import io
    import select
    from types import SimpleNamespace

    consumed = []
    stream = io.BytesIO(M.frame(config) + (signal or b""))

    async def serve(data):
        assert data == config
        consumed.append(data)

    def ready(readers, writers, errors, timeout):
        assert consumed == [{}]
        assert readers == [stream] and not writers and not errors and timeout == 10
        return (readers if signal is not None else [], [], [])

    monkeypatch.setattr(M, "serve", serve)
    monkeypatch.setattr(
        M, "sys", SimpleNamespace(argv=["sink"], stdin=SimpleNamespace(buffer=stream))
    )
    monkeypatch.setattr(select, "select", ready)
    if signal == b"done\n":
        M.main()
    else:
        with pytest.raises(SystemExit if signal is None else ValueError):
            M.main()
    assert consumed == [{}]
