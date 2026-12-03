import asyncio
import time
from uuid import uuid4

import httpx2 as httpx
import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from fincopilot_api.app import create_app
from fincopilot_api.database import create_database, session_scope
from fincopilot_api.identity import principal_for_identity
from fincopilot_api.migrate import migrate, migration_head
from fincopilot_api.oidc import AccessIdentity
from fincopilot_api.sessions import Sessions
from fincopilot_api.settings import load_migration_settings, load_settings
from redis.asyncio import Redis
from sqlalchemy import create_engine, text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.ext.asyncio import async_sessionmaker

pytestmark = pytest.mark.integration


def test_clean_migration_idempotence_and_runtime_role(migration_engine):
    config = load_migration_settings()
    migrate(config)
    migrate(config)
    with migration_engine.connect() as connection:
        assert connection.execute(text("SELECT version_num FROM app.alembic_version")).scalar_one() == migration_head()
    runtime = create_engine(load_settings().database_url.get_secret_value(), hide_parameters=True)
    try:
        with runtime.connect() as connection:
            assert connection.execute(text("SELECT current_user")).scalar_one() == "fincopilot_app"
            with pytest.raises(DBAPIError):
                connection.execute(text("UPDATE app.alembic_version SET version_num='forged'"))
    finally:
        runtime.dispose()


async def test_transaction_rollback_commit_and_teardown(migration_engine):
    table = "app._p003_" + uuid4().hex
    with migration_engine.begin() as connection:
        connection.execute(text(f"CREATE TABLE {table} (id integer PRIMARY KEY, marker text NOT NULL)"))
    engine = create_database(load_settings())
    factory = async_sessionmaker(engine, expire_on_commit=False)
    try:
        with pytest.raises(RuntimeError):
            async with session_scope(factory) as session:
                async with session.begin():
                    await session.execute(text(f"INSERT INTO {table} VALUES (1,:value)"), {"value": "synthetic rollback"})
                    raise RuntimeError("forced synthetic failure")
        async with session_scope(factory) as session:
            assert (await session.execute(text(f"SELECT count(*) FROM {table}"))).scalar_one() == 0
        async with session_scope(factory) as session:
            async with session.begin():
                await session.execute(text(f"INSERT INTO {table} VALUES (2,:value)"), {"value": "synthetic commit"})
        async with session_scope(factory) as session:
            await session.execute(text(f"INSERT INTO {table} VALUES (3,:value)"), {"value": "uncommitted"})
        async with session_scope(factory) as session:
            assert (await session.execute(text(f"SELECT id FROM {table}"))).scalars().all() == [2]
    finally:
        await engine.dispose()
        with migration_engine.begin() as connection:
            connection.execute(text(f"DROP TABLE {table}"))


async def test_actual_session_encryption_revocation_and_expiry():
    settings = load_settings()
    cache = Redis.from_url(settings.redis_url.get_secret_value())
    store = Sessions(settings, cache)
    identity = AccessIdentity("https://synthetic.example.invalid", "test", None, int(time.time())+300, uuid4().hex)
    try:
        cookie, ttl = await store.create("synthetic-access-secret", identity)
        assert 1 <= ttl <= 300
        raw = await cache.get(store.key("session", cookie))
        assert b"synthetic-access-secret" not in raw
        record = await store.get("session", cookie)
        assert record["token"] == "synthetic-access-secret"
        assert not await store.revoked(identity.token_id)
        await store.logout(cookie, record)
        assert await store.get("session", cookie) is None
        assert await store.revoked(identity.token_id)
        cookie, _ = await store.create("synthetic-access-secret", identity)
        await cache.pexpire(store.key("session", cookie), 20)
        await asyncio.sleep(0.05)
        assert await store.get("session", cookie) is None
    finally:
        await cache.delete(store.key("revoked", identity.token_id))
        await cache.aclose()


async def test_real_ready_and_health(monkeypatch):
    app = create_app(load_settings())
    async with app.router.lifespan_context(app):
        async def provider_ready():
            return True
        # This network intentionally contains only disposable PostgreSQL/Redis.
        monkeypatch.setattr(app.state.oidc, "available", provider_ready)
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
            assert (await client.get("/health")).json() == {"status": "healthy"}
            assert (await client.get("/ready")).json() == {"status": "ready"}


def test_migration_rejects_wrong_instance_guard():
    settings = load_migration_settings()
    settings.instance_id = "f" * 32 if settings.instance_id != "f" * 32 else "e" * 32
    with pytest.raises(Exception, match="guard mismatch"):
        migrate(settings)


async def test_concurrent_identity_and_same_email_separation():
    engine = create_database(load_settings())
    factory = async_sessionmaker(engine, expire_on_commit=False)
    issuer = "https://synthetic.example.invalid/"+uuid4().hex

    async def provision(subject):
        async with session_scope(factory) as session:
            return await principal_for_identity(session, issuer, subject, "shared@example.invalid")
    try:
        results = await asyncio.gather(*(provision("same-subject") for _ in range(12)))
        assert len({user.id for user in results}) == 1
        separate = await provision("other-subject")
        assert separate.id != results[0].id
        async with session_scope(factory) as session:
            another_issuer = await principal_for_identity(session, issuer+"/different", "same-subject", "shared@example.invalid")
        assert another_issuer.id not in {separate.id, results[0].id}
        async with session_scope(factory) as session:
            assert (await session.execute(text("SELECT count(*) FROM app.users WHERE oidc_issuer LIKE :issuer"), {"issuer": issuer+"%"})).scalar_one() == 3
    finally:
        async with session_scope(factory) as session:
            async with session.begin():
                await session.execute(text("DELETE FROM app.users WHERE oidc_issuer IN (:a,:b)"), {"a": issuer, "b": issuer+"/different"})
        await engine.dispose()


async def test_authenticated_api_principals_cookie_csrf_and_bearer_revocation():
    """Real PostgreSQL/Redis + signed test JWTs; hosted Keycloak is tested separately."""
    settings = load_settings()
    app = create_app(settings)
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    subjects = ["p005-"+uuid4().hex for _ in range(2)]
    ids = [uuid4().hex for _ in subjects]
    now = int(time.time())

    def signed(subject, jti, **changes):
        claims = {"iss": settings.oidc_issuer, "sub": subject, "aud": "fincopilot-api",
                  "iat": now, "exp": now+300, "jti": jti, "typ": "Bearer", "azp": "fincopilot-bff",
                  "email": "shared@example.invalid", "email_verified": True, **changes}
        return jwt.encode(claims, key, algorithm="RS256", headers={"kid": "isolated-test"})

    async with app.router.lifespan_context(app):
        app.state.oidc.keys = {"isolated-test": jwt.PyJWK.from_json(jwt.algorithms.RSAAlgorithm.to_jwk(key.public_key()))}
        app.state.oidc.expires = time.monotonic()+300
        try:
            async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url=settings.app_origin) as client:
                token = signed(subjects[0], ids[0])
                first = await client.get("/api/v1/users/me", headers={"Authorization": "Bearer "+token})
                assert first.status_code == 200
                other = await client.get("/api/v1/users/me", headers={"Authorization": "Bearer "+signed(subjects[1], ids[1])})
                assert other.status_code == 200 and other.json()["id"] != first.json()["id"]
                assert (await client.get("/api/v1/users/me", headers={"Authorization": "Bearer "+signed(subjects[0], ids[0], typ="ID")})).status_code == 401
                cookie, _ = await app.state.sessions_store.create(token, await app.state.oidc.access(token))
                client.cookies.set("fc_session", cookie)
                assert (await client.get("/api/v1/users/me")).json() == first.json()
                session = (await client.get("/api/auth/session")).json()
                assert (await client.post("/api/auth/logout")).status_code == 403
                assert (await client.post("/api/auth/logout", headers={"Origin": settings.app_origin, "X-CSRF-Token": session["csrf_token"]})).status_code == 200
                # Cookie deletion by the response plus server-side deletion/revocation.
                client.cookies.clear()
                assert (await client.get("/api/v1/users/me", headers={"Cookie": "fc_session="+cookie})).status_code == 401
                assert (await client.get("/api/v1/users/me", headers={"Authorization": "Bearer "+token})).status_code == 401
        finally:
            async with session_scope(app.state.sessions) as session:
                async with session.begin():
                    await session.execute(text("DELETE FROM app.users WHERE oidc_issuer=:issuer AND oidc_subject IN (:a,:b)"), {"issuer": settings.oidc_issuer, "a": subjects[0], "b": subjects[1]})
            for jti in ids:
                await app.state.cache.delete(app.state.sessions_store.key("revoked", jti))
