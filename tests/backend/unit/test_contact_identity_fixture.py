"""Private contact proof contracts and real encrypted BFF record integration.

Issuer network and SQL transport are mocked here; this is not native issuer proof.
"""

import ast
import importlib.util
import io
import json
import sys
import time
from contextlib import asynccontextmanager
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import UUID, uuid4

import pytest
from fincopilot_api import browser_tenants, database, oidc
from fincopilot_api import settings as settings_module
from fincopilot_api.oidc import AccessIdentity
from fincopilot_api.sessions import Sessions
from redis.asyncio import Redis
from test_identity import MemoryCache

ROOT = Path(__file__).resolve().parents[3]


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


FIXTURE = load("contact_identity_custody", "credential-revocation-fixture.py")
HARNESS = load("contact_identity_harness", "identity-capture-harness.py")
ACTOR, SUBJECT, USER = (str(uuid4()) for _ in range(3))
RECIPIENT = "owned-" + "2" * 32 + "@example.invalid"
FIELDS = {
    "ok": True,
    "subject_matches": True,
    "local_id_matches": True,
    "contact_matches": True,
    "verified": True,
}


def test_contact_proof_never_allocates_bearer_or_exports_contact():
    calls = []
    store = FIXTURE.RevocationSnapshots(lambda value: calls.append(value) or dict(FIELDS))
    result = store.contact_identity(ACTOR, "a" * 64, SUBJECT, USER, RECIPIENT)
    assert result == FIELDS and not store._records and store._issued == 0
    assert RECIPIENT not in json.dumps(result) and "a" * 64 not in json.dumps(result)
    assert calls[0]["op"] == "contact" and calls[0]["contact"] == RECIPIENT
    for _ in range(11):
        store.contact_identity(ACTOR, "a" * 64, SUBJECT, USER, RECIPIENT)
    store.clear()
    with pytest.raises(FIXTURE.RevocationFixtureError):
        store.contact_identity(ACTOR, "a" * 64, SUBJECT, USER, RECIPIENT)
    assert len(calls) == 12


@pytest.mark.parametrize(
    "change",
    [
        {"verified": False},
        {"contact_matches": 1},
        {"subject_matches": False},
        {"local_id_matches": False},
        {"email": RECIPIENT},
        {"ok": "true"},
    ],
)
def test_false_coerced_or_sensitive_result_cannot_be_a_contact_proof(change):
    store = FIXTURE.RevocationSnapshots(lambda value: {**FIELDS, **change})
    with pytest.raises(FIXTURE.RevocationFixtureError):
        store.contact_identity(ACTOR, "a" * 64, SUBJECT, USER, RECIPIENT)
    assert store._contact_issued == 1 and store._issued == 0


def test_contact_command_is_closed_and_only_exists_in_owned_lifecycle():
    value = {
        "op": "contact_identity",
        "actor_handle": ACTOR,
        "cookie": "a" * 64,
        "recipient_handle": str(uuid4()),
    }
    assert HARNESS.validate_command(value, email_lifecycle=True) == value
    for altered in (
        value,
        {**value, "contact": RECIPIENT},
        {**value, "recipient_handle": "foreign"},
    ):
        with pytest.raises(HARNESS.CaptureHarnessError):
            HARNESS.validate_command(altered, email_lifecycle=False if altered is value else True)


@pytest.fixture
async def client_fixture(settings, monkeypatch):
    configured = settings.model_copy(update={"sandbox_credential_revocation": True})
    cache = MemoryCache()
    cache.exists = AsyncMock(return_value=False)
    cache.aclose = AsyncMock()
    identity = AccessIdentity(
        configured.oidc_issuer, SUBJECT, RECIPIENT, int(time.time()) + 240, "owned-contact-unit-jti"
    )
    token = "a" * 24 + "." + "b" * 24 + "." + "c" * 24
    store = Sessions(
        configured, cache
    )  # Real constructor and Fernet, never a signature-compatible stub.
    cookie, _ = await store.create(token, identity)
    record = await store.get("session", cookie)
    observed = {"email": RECIPIENT, "change_cache": False, "accesses": 0}

    class Result:
        def __init__(self, row):
            self.row = row

        def one(self):
            return self.row

    class Connection:
        async def execute(self, query, parameters=None):
            if "infra.environment_guard" in str(query):
                return Result(
                    ("development", "synthetic", "fincopilot-dev", configured.instance_id)
                )
            if "app.users" in str(query):
                return Result(SimpleNamespace(id=UUID(USER)))
            return Result(None)

        @asynccontextmanager
        async def begin(self):
            yield self

    engine = SimpleNamespace(dispose=AsyncMock())

    @asynccontextmanager
    async def connect():
        yield Connection()

    engine.connect = connect

    @asynccontextmanager
    async def scope(_factory):
        yield Connection()

    class Provider:
        def __init__(self, configuration):
            assert configuration is configured
            self.close = AsyncMock()

        async def access(self, supplied):
            assert supplied == token
            observed["accesses"] += 1
            if observed["change_cache"] and observed["accesses"] == 3:
                changed = {**record, "generation": "f" * 64}
                await store.put("session", cookie, changed, 200)
            return AccessIdentity(
                identity.issuer,
                identity.subject,
                observed["email"],
                identity.expires_at,
                identity.token_id,
            )

    monkeypatch.setattr(settings_module, "load_settings", lambda: configured)
    monkeypatch.setattr(database, "create_database", lambda _: engine)
    monkeypatch.setattr(browser_tenants, "session_scope", scope)
    monkeypatch.setattr(oidc, "OIDC", Provider)
    monkeypatch.setattr(Redis, "from_pool", lambda *args, **kwargs: cache)
    monkeypatch.setattr(Redis, "from_url", lambda *args, **kwargs: cache)
    monkeypatch.setenv("FINCOPILOT_APP_ENV", "development")
    monkeypatch.setenv("FINCOPILOT_DATA_MODE", "synthetic")
    return SimpleNamespace(
        settings=configured,
        cache=cache,
        store=store,
        cookie=cookie,
        record=record,
        identity=identity,
        token=token,
        engine=engine,
        observed=observed,
    )


def client_main(source):
    tree = ast.parse(source)
    assert isinstance(tree.body[-1], ast.Try)
    namespace = {}
    exec(
        compile(ast.Module(body=tree.body[:-1], type_ignores=[]), "<owned-client-L0>", "exec"),
        namespace,
    )
    return namespace["main"]


async def test_existing_snapshot_uses_real_session_constructor_and_encrypted_record(
    client_fixture, monkeypatch
):
    fixture = client_fixture
    command = {
        "op": "snapshot",
        "cookie": fixture.cookie,
        "subject": SUBJECT,
        "local_user_id": USER,
        "instance_id": fixture.settings.instance_id,
    }
    monkeypatch.setattr(sys, "stdin", io.StringIO(json.dumps(command)))
    result = await client_main(FIXTURE.CLIENT)()
    assert result["token"] == fixture.token and result["local_user_id"] == USER
    fixture.cache.aclose.assert_awaited_once()
    fixture.engine.dispose.assert_awaited_once()


async def test_contact_client_uses_actual_bff_lock_real_session_and_fresh_identity(
    client_fixture, monkeypatch
):
    fixture = client_fixture
    command = {
        "op": "contact",
        "cookie": fixture.cookie,
        "subject": SUBJECT,
        "local_user_id": USER,
        "contact": RECIPIENT,
        "instance_id": fixture.settings.instance_id,
    }
    monkeypatch.setattr(sys, "stdin", io.StringIO(json.dumps(command)))
    assert await client_main(FIXTURE.CONTACT_CLIENT)() == FIELDS
    assert fixture.observed["accesses"] == 4  # Pre-read, real lock entry, proof and precommit.
    fixture.cache.aclose.assert_awaited_once()
    fixture.engine.dispose.assert_awaited_once()


@pytest.mark.parametrize(
    "failure", ["unverified", "wrong_signed_contact", "record_jti", "late_generation_change"]
)
async def test_cached_contact_or_changed_bff_record_never_verifies(
    client_fixture, monkeypatch, failure
):
    fixture = client_fixture
    if failure == "unverified":
        fixture.observed["email"] = None
    elif failure == "wrong_signed_contact":
        fixture.observed["email"] = "owned-" + "3" * 32 + "@example.invalid"
    elif failure == "record_jti":
        await fixture.store.put("session", fixture.cookie, {**fixture.record, "jti": "stale"}, 200)
    else:
        fixture.observed["change_cache"] = True
    command = {
        "op": "contact",
        "cookie": fixture.cookie,
        "subject": SUBJECT,
        "local_user_id": USER,
        "contact": RECIPIENT,
        "instance_id": fixture.settings.instance_id,
    }
    monkeypatch.setattr(sys, "stdin", io.StringIO(json.dumps(command)))
    with pytest.raises(AssertionError):
        await client_main(FIXTURE.CONTACT_CLIENT)()
    fixture.cache.aclose.assert_awaited_once()
    fixture.engine.dispose.assert_awaited_once()
