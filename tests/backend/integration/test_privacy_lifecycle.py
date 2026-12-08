"""Real restricted PostgreSQL/BFF/Redis privacy flow; synthetic signed IdP fixture."""

import asyncio
import json
import os
import re
import secrets
import time
from urllib.parse import parse_qs, urlsplit
from uuid import UUID, uuid4

import httpx2 as httpx
import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from financial_fixture import tenant_transaction
from fincopilot_api.app import create_app
from fincopilot_api.privacy_lifecycle import replay_authority
from fincopilot_api.privacy_storage import SuppressionJournal, load_control
from fincopilot_api.settings import load_settings
from fincopilot_api.worker.contracts import WorkerConfig
from fincopilot_api.worker.privacy import PrivacyHint, execute_hint
from fincopilot_api.worker.store import TerminalFailure
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from test_attribution import expense, share
from test_attribution import reviewed as reviewed
from test_connection_lifecycle import source as source
from test_finance import imported
from test_finance import ledger as ledger
from test_sandbox_connector import sandbox as sandbox

pytestmark = pytest.mark.integration


@pytest.fixture(scope="session")
def lifecycle_control(tmp_path_factory, migration_engine):
    if os.name != "posix":
        pytest.skip("Privacy private-file boundary requires native POSIX")
    root = tmp_path_factory.mktemp("privacy-authority")
    root.chmod(0o700)
    for name in ("journal", "trusted"):
        (root / name).mkdir(mode=0o700)
    path = root / "control.json"
    path.write_text(
        json.dumps(
            {
                "instance_id": load_settings().instance_id,
                "artifact_key": secrets.token_hex(32),
                "journal_key": secrets.token_hex(32),
                "journal_path": str(root / "journal" / "intents"),
                "head_path": str(root / "trusted" / "head"),
                "proof_seconds": 300,
                "artifact_seconds": 3600,
                "chunk_bytes": 8192,
                "max_artifact_bytes": 20000000,
            }
        ),
        encoding="utf-8",
    )
    path.chmod(0o600)
    control = load_control(path)
    SuppressionJournal(control).initialize_for_operator()
    yield path
    # Journal/head remain independent of test financial rows; never reset their
    # monotonic watermark merely to make another test pass.


@pytest.fixture
async def lifecycle_http(ledger, lifecycle_control, migration_engine, monkeypatch):
    factory, actor, stranger, personal, *_ = ledger
    settings = load_settings().model_copy(update={"privacy_control_file": lifecycle_control})
    with migration_engine.connect() as db:
        subjects = {
            user.id: db.scalar(
                text("SELECT oidc_subject FROM app.users WHERE id=:id"), {"id": user.id}
            )
            for user in (actor, stranger)
        }
    app = create_app(settings)
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)

    def access(user):
        now = int(time.time())
        return jwt.encode(
            {
                "iss": settings.oidc_issuer,
                "sub": subjects[user.id],
                "aud": "fincopilot-api",
                "azp": "fincopilot-bff",
                "typ": "Bearer",
                "jti": uuid4().hex,
                "iat": now,
                "exp": now + 300,
            },
            key,
            algorithm="RS256",
            headers={"kid": "lifecycle-test"},
        )

    async with app.router.lifespan_context(app):
        app.state.oidc.keys = {
            "lifecycle-test": jwt.PyJWK.from_json(
                jwt.algorithms.RSAAlgorithm.to_jwk(key.public_key())
            )
        }
        app.state.oidc.expires = time.monotonic() + 300
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url=settings.app_origin
        ) as client:

            async def login(user=actor):
                token = access(user)
                cookie, _ = await app.state.sessions_store.create(
                    token, await app.state.oidc.access(token)
                )
                client.cookies.clear()
                client.cookies.set("fc_session", cookie)
                initial = (await client.get("/api/auth/session")).json()
                response = await client.post(
                    "/api/auth/tenant",
                    headers={"Origin": settings.app_origin, "X-CSRF-Token": initial["csrf_token"]},
                    json={
                        "tenant_id": str(personal.tenant_id),
                        "session_generation": initial["session_generation"],
                    },
                )
                assert response.status_code == 200
                current = response.json()
                return {
                    "Origin": settings.app_origin,
                    "X-CSRF-Token": current["csrf_token"],
                    "X-Tenant-Id": str(personal.tenant_id),
                    "X-Session-Generation": current["session_generation"],
                }

            async def prove(headers, action, *, user=actor, auth_time="fresh"):
                response = await client.post(
                    "/api/v1/privacy/authorize", headers=headers, json={**action, "confirmed": True}
                )
                assert response.status_code == 200, response.status_code
                query = parse_qs(urlsplit(response.json()["authorization_url"]).query)
                assert query["prompt"] == ["login"] and query["max_age"] == ["0"]
                assert query["code_challenge_method"] == ["S256"]
                pending = await app.state.sessions_store.get("login", query["state"][0])

                async def exchange(code, verifier):
                    assert code == "synthetic-private-code" and verifier == pending["verifier"]
                    token = access(user)
                    now = int(time.time())
                    claims = {
                        "iss": settings.oidc_issuer,
                        "sub": subjects[user.id],
                        "aud": "fincopilot-bff",
                        "azp": "fincopilot-bff",
                        "iat": now,
                        "exp": now + 300,
                        "nonce": query["nonce"][0],
                    }
                    if auth_time != "missing":
                        claims["auth_time"] = now if auth_time == "fresh" else auth_time
                    return {
                        "access_token": token,
                        "id_token": jwt.encode(
                            claims, key, algorithm="RS256", headers={"kid": "lifecycle-test"}
                        ),
                    }

                monkeypatch.setattr(app.state.oidc, "exchange", exchange)
                return await client.get(
                    "/api/auth/callback",
                    params={"state": query["state"][0], "code": "synthetic-private-code"},
                )

            yield client, login, prove, settings, app
    with migration_engine.begin() as db:
        for table in ("privacy_chunks", "privacy_jobs", "privacy_fences", "privacy_workers"):
            db.execute(
                text(f"DELETE FROM app.{table} WHERE tenant_id=:tenant"),
                {"tenant": personal.tenant_id},
            )
        db.execute(
            text("DELETE FROM worker.principals WHERE tenant_id=:tenant"),
            {"tenant": personal.tenant_id},
        )


def action_for(ledger, kind="export", scope=None):
    return {
        "kind": kind,
        "scope": scope or {"kind": "workspace", "workspace_id": str(ledger[3].id)},
        "request_id": str(uuid4()),
    }


@pytest.fixture
def lifecycle_worker(ledger, migration_engine):
    url = os.environ.get("FINCOPILOT_SCENARIO_WORKER_DATABASE_URL") or os.environ.get(
        "FINCOPILOT_WORKER_DATABASE_URL"
    )
    assert url, "Restricted scenario worker URL required; no silent lifecycle omission"
    principal = uuid4()
    tenant = ledger[3].tenant_id
    with migration_engine.begin() as db:
        db.execute(
            text(
                "INSERT INTO worker.principals(id,tenant_id,db_role) VALUES(:id,:tenant,'fincopilot_worker')"
            ),
            {"id": principal, "tenant": tenant},
        )
        db.execute(
            text(
                "INSERT INTO app.privacy_workers(tenant_id,principal_id,enabled) VALUES(:tenant,:id,true)"
            ),
            {"id": principal, "tenant": tenant},
        )
    return WorkerConfig(
        "amqp://fincopilot:" + "a" * 64 + "@127.0.0.1:5672/fincopilot_demo",
        url,
        principal,
        load_settings().instance_id,
    )


async def request_job(http, ledger, action=None, *, user=None):
    client, login, prove, *_ = http
    headers = await login(user or ledger[1])
    action = action or action_for(ledger)
    assert (await prove(headers, action, user=user or ledger[1])).status_code == 303
    response = await client.post("/api/v1/privacy/jobs", headers=headers, json=action)
    assert response.status_code == 202, response.status_code
    return headers, response.json(), action


async def claim(ledger, identity, *, user=None):
    async with tenant_transaction(ledger[0], user or ledger[1]) as context:
        raw = await context.session.scalar(
            text("SELECT app.privacy_claim(:tenant,:job,:claim)"),
            {"tenant": ledger[3].tenant_id, "job": UUID(identity), "claim": uuid4()},
        )
    return PrivacyHint.model_validate({"version": 1, **raw})


async def finish(config, path, hint, *, bound=400):
    for _ in range(bound):
        try:
            result = await asyncio.to_thread(execute_hint, config, path, hint)
        except Exception as error:
            cause = error
            for _ in range(5):
                if isinstance(cause, DBAPIError):
                    diagnostic = getattr(cause.orig, "diag", None)
                    state = getattr(cause.orig, "sqlstate", "unknown")
                    constraint = getattr(diagnostic, "constraint_name", None)
                    column = getattr(diagnostic, "column_name", None)
                    if column is None:
                        match = re.fullmatch(
                            r'column "([A-Za-z_][A-Za-z0-9_.]{0,100})" does not exist',
                            getattr(diagnostic, "message_primary", "") or "",
                        )
                        if match is None:
                            match = re.fullmatch(
                                r'column reference "([A-Za-z_][A-Za-z0-9_.]{0,100})" is ambiguous',
                                getattr(diagnostic, "message_primary", "") or "",
                            )
                        column = match.group(1) if match else None
                    column = (
                        column
                        if re.fullmatch(r"[A-Za-z_][A-Za-z0-9_.]{0,100}", column or "")
                        else "none"
                    )
                    functions = re.findall(
                        r'(?:PL/pgSQL|SQL) function "?([A-Za-z_][A-Za-z0-9_.]{0,100})',
                        getattr(diagnostic, "context", "") or "",
                    )
                    state = state if re.fullmatch(r"[A-Z0-9]{5}", state or "") else "unknown"
                    constraint = (
                        constraint
                        if re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]{0,100}", constraint or "")
                        else "none"
                    )
                    raise AssertionError(
                        "Privacy SQLSTATE="
                        + state
                        + " column="
                        + column
                        + " constraint="
                        + constraint
                        + " functions="
                        + ",".join(functions[:8])
                    ) from None
                nested = cause.__context__
                if nested is None:
                    break
                cause = nested
            raise
        if result not in {"continue", "duplicate"}:
            return result
    pytest.fail("Privacy bounded walker did not reach a terminal receipt")


async def test_privacy_action_requires_real_signed_fresh_same_actor_and_exact_one_use(
    lifecycle_http, ledger
):
    client, login, prove, *_ = lifecycle_http
    headers = await login()
    action = action_for(ledger)
    assert (
        await client.post("/api/v1/privacy/jobs", headers=headers, json=action)
    ).status_code == 404
    for auth_time in ("missing", True, int(time.time()) - 60, int(time.time()) + 60):
        assert (await prove(headers, action, auth_time=auth_time)).status_code == 401
    assert (await prove(headers, action, user=ledger[2])).status_code == 401
    assert (await prove(headers, action)).status_code == 303
    assert (
        await client.post("/api/v1/privacy/jobs", headers=headers, json=action_for(ledger))
    ).status_code == 404
    response = await client.post("/api/v1/privacy/jobs", headers=headers, json=action)
    assert response.status_code == 202
    assert (await client.get("/api/v1/privacy/action", headers=headers)).status_code == 404
    replay = await client.post("/api/v1/privacy/jobs", headers=headers, json=action)
    assert replay.status_code == 202 and replay.json()["id"] == response.json()["id"]
    denied = await login(ledger[2])
    assert (
        await client.get("/api/v1/privacy/jobs/" + response.json()["id"], headers=denied)
    ).status_code == 404
    assert (await client.get("/api/v1/privacy/jobs", headers=denied)).json()["items"] == []


async def test_owner_export_uses_restricted_worker_encrypted_chunks_current_session_and_expiry(
    lifecycle_http, ledger, lifecycle_worker, lifecycle_control, migration_engine
):
    source = await imported(ledger)
    headers, job, _ = await request_job(lifecycle_http, ledger)
    hint = await claim(ledger, job["id"])
    assert await finish(lifecycle_worker, lifecycle_control, hint) == "ready"
    client, login, *_ = lifecycle_http
    # A replacement authenticated BFF generation is allowed; proof was only for
    # creation. Current actor/tenant/authority still checked independently.
    headers = await login()
    response = await client.get(f"/api/v1/privacy/jobs/{job['id']}/download", headers=headers)
    assert response.status_code == 200 and response.headers["cache-control"] == "no-store"
    rows = [json.loads(line) for line in response.text.splitlines()]
    bank = next(
        row
        for row in rows
        if row["record_type"] == "bank_version" and row["transaction_id"] == str(source.id)
    )
    assert bank["amount_minor"] == "-120000" and bank["merchant"] == "Synthetic store"
    assert "external_id" not in response.text and "source-transaction" not in response.text
    with migration_engine.begin() as db:
        chunks = (
            db.execute(
                text("SELECT sealed FROM app.privacy_chunks WHERE job_id=:id"),
                {"id": UUID(job["id"])},
            )
            .scalars()
            .all()
        )
        assert chunks and all(b"Synthetic store" not in bytes(value) for value in chunks)
        db.execute(
            text(
                "UPDATE app.privacy_jobs SET artifact_expires_epoch=extract(epoch FROM clock_timestamp())::bigint-1 WHERE id=:id"
            ),
            {"id": UUID(job["id"])},
        )
    assert (
        await client.get(f"/api/v1/privacy/jobs/{job['id']}/download", headers=headers)
    ).status_code == 409
    with migration_engine.connect() as db:
        assert (
            db.scalar(
                text("SELECT count(*) FROM app.privacy_chunks WHERE job_id=:id"),
                {"id": UUID(job["id"])},
            )
            == 0
        )


async def test_owner_erase_after_revocation_preserves_other_scope_and_has_truthful_backup_receipt(
    lifecycle_http, ledger, lifecycle_worker, lifecycle_control, migration_engine
):
    from fincopilot_api import privacy

    source = await imported(ledger)
    from fincopilot_api import finance
    from fincopilot_api.workspace_authorization import resolve_scope
    from fincopilot_financial_domain.models import AccountInput
    from test_finance import facts

    survivors = []
    for owner, workspace in ((ledger[1], ledger[5]), (ledger[2], ledger[6])):
        async with tenant_transaction(ledger[0], owner) as context:
            await privacy.grant(context, workspace.id, "financial_data", privacy.POLICY_VERSION)
            scope = await resolve_scope(context, "unified", None)
            link = await finance.create_connection(
                context,
                scope,
                workspace.id,
                "surviving-source",
                namespace_id=ledger[0].kw["info"]["namespace_id"],
            )
            account = await finance.create_account(
                context,
                scope,
                workspace.id,
                link.id,
                AccountInput("retained-cash", "Retained synthetic account", "USD", 2),
            )
            survivor = await finance.import_transaction(
                context, scope, account.id, "retained-fact", facts(-12345)
            )
            survivors.append(survivor.id)
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        consent = next(
            row
            for row in await privacy.list_consents(context)
            if row.workspace_id == ledger[3].id
            and row.purpose == "financial_data"
            and row.revoked_at is None
        )
        await privacy.revoke(context, consent.id)
    headers, job, _ = await request_job(lifecycle_http, ledger, action_for(ledger, "delete"))
    hint = await claim(ledger, job["id"])
    assert await finish(lifecycle_worker, lifecycle_control, hint) == "waiting_backup"
    client, *_ = lifecycle_http
    result = (await client.get(f"/api/v1/privacy/jobs/{job['id']}", headers=headers)).json()
    stages = {row["name"]: row["state"] for row in result["stages"]}
    assert stages == {
        "processing": "confirmed",
        "local": "confirmed",
        "external": "not_applicable",
        "backup": "manual_action",
    }
    with migration_engine.connect() as db:
        assert (
            db.scalar(text("SELECT count(*) FROM app.transactions WHERE id=:id"), {"id": source.id})
            == 0
        )
        assert (
            db.scalar(
                text("SELECT count(*) FROM app.accounts WHERE source_workspace_id=:id"),
                {"id": ledger[3].id},
            )
            == 0
        )
        assert (
            db.scalar(
                text("SELECT count(*) FROM app.workspaces WHERE id=:id"), {"id": ledger[6].id}
            )
            == 1
        )
        assert (
            db.scalar(
                text("SELECT count(*) FROM app.workspaces WHERE id=:id"), {"id": ledger[3].id}
            )
            == 1
        )
        for identity in survivors:
            assert (
                db.scalar(
                    text("SELECT count(*) FROM app.transactions WHERE id=:id"), {"id": identity}
                )
                == 1
            )
            assert (
                db.scalar(
                    text(
                        "SELECT amount_minor FROM app.transaction_versions WHERE transaction_id=:id"
                    ),
                    {"id": identity},
                )
                == -12345
            )


async def test_private_job_tables_and_worker_capabilities_are_not_app_grants(
    lifecycle_http, ledger
):
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        for sql in (
            "SELECT * FROM app.privacy_chunks",
            "SELECT * FROM app.privacy_jobs",
            "SELECT * FROM app.privacy_intents",
            "SELECT * FROM app.privacy_erasure_audit",
            "SELECT worker.privacy_claim(:id,:id,:id,:id)",
            "SELECT worker.privacy_expire_assigned(:id,25)",
        ):
            with pytest.raises(DBAPIError) as error:
                async with context.session.begin_nested():
                    await context.session.execute(text(sql), {"id": uuid4()})
            assert error.value.orig.sqlstate == "42501"


async def test_worker_rejects_another_principal_claim_and_actual_current_authority(
    lifecycle_http, ledger, lifecycle_worker, lifecycle_control, migration_engine
):
    _, job, _ = await request_job(lifecycle_http, ledger)
    hint = await claim(ledger, job["id"])
    generic_principal = uuid4()
    with migration_engine.begin() as db:
        db.execute(
            text(
                "INSERT INTO worker.principals(id,tenant_id,db_role) VALUES(:id,:tenant,'fincopilot_worker')"
            ),
            {"id": generic_principal, "tenant": ledger[3].tenant_id},
        )
    wrong = WorkerConfig(
        lifecycle_worker.broker_url,
        lifecycle_worker.database_url,
        generic_principal,
        lifecycle_worker.instance_id,
    )
    from fincopilot_api.worker.store import database

    generic_engine = database(wrong)
    try:
        with generic_engine.begin() as db:
            for statement in (
                "SELECT * FROM app.privacy_erasure_audit",
                "DELETE FROM app.provider_source_bindings WHERE tenant_id=:id",
                "SELECT app.privacy_verify_erasure_audit(:id,:id,'binding',:id)",
            ):
                with pytest.raises(DBAPIError) as denied:
                    with db.begin_nested():
                        db.execute(text(statement), {"id": ledger[3].tenant_id})
                assert denied.value.orig.sqlstate == "42501"
    finally:
        generic_engine.dispose()
    with pytest.raises(TerminalFailure):
        await asyncio.to_thread(execute_hint, wrong, lifecycle_control, hint)
    with pytest.raises(TerminalFailure):
        await asyncio.to_thread(
            execute_hint,
            lifecycle_worker,
            lifecycle_control,
            hint.model_copy(update={"claim_id": uuid4()}),
        )
    from fincopilot_api import privacy

    async with tenant_transaction(ledger[0], ledger[1]) as context:
        consent = next(
            row
            for row in await privacy.list_consents(context)
            if row.workspace_id == ledger[3].id
            and row.purpose == "financial_data"
            and row.revoked_at is None
        )
        await privacy.revoke(context, consent.id)
    assert (
        await asyncio.to_thread(execute_hint, lifecycle_worker, lifecycle_control, hint)
        == "cancelled"
    )


async def test_replayed_source_revoke_suppresses_old_restored_consent(
    lifecycle_http, ledger, lifecycle_control, migration_engine
):
    from fincopilot_api import privacy

    ledger[0].kw["info"]["privacy_control_file"] = lifecycle_control
    with migration_engine.connect() as db:
        before = db.execute(text("SELECT seq,mac FROM app.privacy_authority")).one()
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        consent = next(
            row
            for row in await privacy.list_consents(context)
            if row.workspace_id == ledger[3].id
            and row.purpose == "financial_data"
            and row.revoked_at is None
        )
        await privacy.revoke(context, consent.id)
        await privacy.revoke(context, consent.id)
    # Explicit synthetic operator simulation of an older financial snapshot;
    # root additionally exercises a genuine private dump/restore boundary.
    with migration_engine.begin() as db:
        # Restore the previous synthetic row as a snapshot would. Do not turn
        # off or weaken the immutable consent UPDATE trigger.
        row = db.scalar(
            text("SELECT to_jsonb(c) FROM app.consents c WHERE id=:id"), {"id": consent.id}
        )
        row.update({"revoked_at": None, "revision": consent.revision})
        db.execute(text("DELETE FROM app.consents WHERE id=:id"), {"id": consent.id})
        db.execute(
            text(
                "INSERT INTO app.consents SELECT * FROM jsonb_populate_record(NULL::app.consents,CAST(:row AS jsonb))"
            ),
            {"row": json.dumps(row)},
        )
        db.execute(text("DELETE FROM app.privacy_intents WHERE seq>:seq"), {"seq": before.seq})
        db.execute(
            text("UPDATE app.privacy_authority SET seq=:seq,mac=:mac"),
            {"seq": before.seq, "mac": before.mac},
        )
    assert (
        await asyncio.to_thread(replay_authority, migration_engine, load_control(lifecycle_control))
        >= 1
    )
    with migration_engine.connect() as db:
        assert (
            db.scalar(
                text("SELECT revoked_at IS NOT NULL FROM app.consents WHERE id=:id"),
                {"id": consent.id},
            )
            is True
        )


async def test_projection_export_is_exactly_eight_fields_and_recipient_cannot_erase_or_read_source(
    lifecycle_http, ledger, reviewed, lifecycle_worker, lifecycle_control
):
    await expense(ledger, reviewed)
    projection = await share(ledger, reviewed)
    action = action_for(
        ledger, scope={"kind": "business_projection", "projection_id": str(projection)}
    )
    headers, job, _ = await request_job(lifecycle_http, ledger, action, user=ledger[2])
    hint = await claim(ledger, job["id"], user=ledger[2])
    assert await finish(lifecycle_worker, lifecycle_control, hint) == "ready"
    client, _, prove, *_ = lifecycle_http
    result = await client.get(f"/api/v1/privacy/jobs/{job['id']}/download", headers=headers)
    assert result.status_code == 200
    rows = [json.loads(line) for line in result.text.splitlines()]
    assert len(rows) == 1
    assert set(rows[0]) == {
        "id",
        "business_id",
        "amount_minor",
        "currency",
        "currency_exponent",
        "date",
        "merchant",
        "purpose",
    }
    assert rows[0]["amount_minor"] == "-84000" and rows[0]["purpose"] == "business"
    assert str(ledger[8].id) not in result.text and str(reviewed.id) not in result.text
    for denied in (action_for(ledger), action_for(ledger, "delete")):
        response = await client.post(
            "/api/v1/privacy/authorize", headers=headers, json={**denied, "confirmed": True}
        )
        assert response.status_code == 404
    assert (
        await client.post(
            "/api/v1/privacy/authorize",
            headers=headers,
            json={**action, "kind": "delete", "confirmed": True},
        )
    ).status_code == 422


async def test_projection_revoke_cancels_queued_export_and_denies_prepared_download(
    lifecycle_http, ledger, reviewed, lifecycle_worker, lifecycle_control
):
    from fincopilot_api import attribution, privacy

    await expense(ledger, reviewed)
    projection = await share(ledger, reviewed)
    scope = {"kind": "business_projection", "projection_id": str(projection)}
    headers, prepared, _ = await request_job(
        lifecycle_http, ledger, action_for(ledger, scope=scope), user=ledger[2]
    )
    prepared_hint = await claim(ledger, prepared["id"], user=ledger[2])
    assert await finish(lifecycle_worker, lifecycle_control, prepared_hint) == "ready"
    headers, queued, _ = await request_job(
        lifecycle_http, ledger, action_for(ledger, scope=scope), user=ledger[2]
    )
    queued_hint = await claim(ledger, queued["id"], user=ledger[2])
    ledger[0].kw["info"]["privacy_control_file"] = lifecycle_control
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        await attribution.revoke(context, projection)
    assert (
        await asyncio.to_thread(execute_hint, lifecycle_worker, lifecycle_control, queued_hint)
        == "cancelled"
    )
    client, *_ = lifecycle_http
    assert (
        await client.get(f"/api/v1/privacy/jobs/{prepared['id']}/download", headers=headers)
    ).status_code == 404
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        await privacy.require_consent(context, ledger[3].id, "financial_data")


async def test_projection_revoke_replay_keeps_grant_denied_with_source_consent_active(
    lifecycle_http, ledger, reviewed, lifecycle_control, migration_engine
):
    from fincopilot_api import attribution, privacy
    from fincopilot_financial_domain.errors import FinancialAccessDenied

    await expense(ledger, reviewed)
    projection = await share(ledger, reviewed)
    ledger[0].kw["info"]["privacy_control_file"] = lifecycle_control
    with migration_engine.connect() as db:
        before = db.execute(text("SELECT seq,mac FROM app.privacy_authority")).one()
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        await attribution.revoke(context, projection)
        await attribution.revoke(context, projection)
    assert SuppressionJournal(load_control(lifecycle_control)).verified()[1].seq == before.seq + 1
    with migration_engine.begin() as db:
        db.execute(
            text("DELETE FROM app.projection_revocations WHERE projection_id=:id"),
            {"id": projection},
        )
        db.execute(text("DELETE FROM app.privacy_intents WHERE seq>:seq"), {"seq": before.seq})
        db.execute(
            text("UPDATE app.privacy_authority SET seq=:seq,mac=:mac"),
            {"seq": before.seq, "mac": before.mac},
        )
    assert (
        await asyncio.to_thread(replay_authority, migration_engine, load_control(lifecycle_control))
        >= 1
    )
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        await privacy.require_consent(context, ledger[3].id, "financial_data")
    async with tenant_transaction(ledger[0], ledger[2]) as context:
        with pytest.raises((FinancialAccessDenied, DBAPIError)):
            async with context.session.begin_nested():
                await attribution.projection(context, projection)


async def test_sandbox_shared_profile_erase_is_local_only_preserves_other_binding_and_staging_is_gone(
    lifecycle_http, ledger, source, sandbox, lifecycle_worker, lifecycle_control, migration_engine
):
    from fincopilot_api import privacy

    factory, actor, _, workspace, business, *_ = ledger
    with migration_engine.connect() as db:
        binding = db.execute(
            text(
                "SELECT b.id AS binding_id,b.profile_id,b.configuration_id,c.provider_namespace_id FROM app.provider_source_bindings b JOIN app.connections c ON c.id=b.connection_id WHERE b.connection_id=:id"
            ),
            {"id": source[0]},
        ).one()
    async with tenant_transaction(factory, actor) as context:
        await privacy.grant(context, business.id, "financial_data", privacy.POLICY_VERSION)
    other_connection = uuid4()
    other_binding = uuid4()
    with migration_engine.begin() as db:
        db.execute(
            text(
                "INSERT INTO app.connections(id,tenant_id,provider_namespace_id,workspace_id,provider,namespace,external_id) SELECT :id,tenant_id,provider_namespace_id,:workspace,provider,namespace,'conn_OtherSynthetic' FROM app.connections WHERE id=:source"
            ),
            {"id": other_connection, "workspace": business.id, "source": source[0]},
        )
        db.execute(
            text(
                "INSERT INTO app.provider_source_bindings(id,tenant_id,workspace_id,connection_id,configuration_id,profile_id,external_connection_id,status,proof_digest) VALUES(:id,:tenant,:workspace,:connection,:configuration,:profile,'conn_OtherSynthetic','verified',:proof)"
            ),
            {
                "id": other_binding,
                "tenant": workspace.tenant_id,
                "workspace": business.id,
                "connection": other_connection,
                "configuration": binding.configuration_id,
                "profile": binding.profile_id,
                "proof": "a" * 64,
            },
        )
    calls = sandbox[1].revocations
    headers, job, _ = await request_job(lifecycle_http, ledger, action_for(ledger, "delete"))
    hint = await claim(ledger, job["id"])
    assert await finish(lifecycle_worker, lifecycle_control, hint) == "waiting_external"
    client, *_ = lifecycle_http
    result = (await client.get(f"/api/v1/privacy/jobs/{job['id']}", headers=headers)).json()
    states = {row["name"]: row["state"] for row in result["stages"]}
    assert states == {
        "processing": "confirmed",
        "local": "confirmed",
        "external": "manual_action",
        "backup": "manual_action",
    }
    assert sandbox[1].revocations == calls
    with migration_engine.connect() as db:
        assert (
            db.scalar(
                text("SELECT count(*) FROM app.provider_source_bindings WHERE id=:id"),
                {"id": other_binding},
            )
            == 1
        )
        assert (
            db.scalar(
                text("SELECT count(*) FROM app.provider_profiles WHERE id=:id"),
                {"id": binding.profile_id},
            )
            == 1
        )
        audit = db.execute(
            text(
                "SELECT object_id,principal_id,workspace_id,claim_id,verified FROM app.privacy_erasure_audit WHERE job_id=:job AND object_kind='binding'"
            ),
            {"job": UUID(job["id"])},
        ).one()
        assert tuple(audit) == (
            binding.binding_id,
            lifecycle_worker.principal_id,
            workspace.id,
            hint.claim_id,
            True,
        )
        for table in ("accounts", "transactions"):
            assert (
                db.scalar(
                    text(f"SELECT count(*) FROM app.{table} WHERE source_workspace_id=:workspace"),
                    {"workspace": workspace.id},
                )
                == 0
            )
        for table in (
            "connector_attempts",
            "connector_verified_accounts",
            "sandbox_connector_attempts",
            "provider_profile_leases",
            "provider_profile_scopes",
        ):
            assert (
                db.scalar(
                    text(
                        f"SELECT count(*) FROM app.{table} WHERE tenant_id=:tenant AND workspace_id=:workspace"
                    ),
                    {"tenant": workspace.tenant_id, "workspace": workspace.id},
                )
                == 0
            )
        assert (
            db.scalar(
                text(
                    "SELECT count(*) FROM app.sandbox_connector_sessions s JOIN app.sandbox_connector_attempts a ON a.id=s.attempt_id WHERE a.workspace_id=:id"
                ),
                {"id": workspace.id},
            )
            == 0
        )


async def test_erasure_preflight_conflict_keeps_intent_job_head_and_foreign_attribution_unchanged(
    lifecycle_http, ledger, migration_engine, lifecycle_control
):
    from fincopilot_api import finance
    from fincopilot_api.workspace_authorization import resolve_scope
    from fincopilot_financial_domain.models import Allocation
    from fincopilot_financial_domain.money import Money

    transaction = await imported(ledger)
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        await finance.finalize_allocations(
            context,
            await resolve_scope(context, "unified", None),
            transaction.id,
            1,
            0,
            (Allocation(ledger[4].id, Money(-120000, "USD", 2), "business"),),
        )
    with migration_engine.begin() as db:
        db.execute(text("SET CONSTRAINTS ALL DEFERRED"))
        db.execute(
            text(
                "UPDATE app.memberships SET role='Viewer' WHERE tenant_id=:tenant AND workspace_id=:workspace AND user_id=:old"
            ),
            {"tenant": ledger[3].tenant_id, "workspace": ledger[4].id, "old": ledger[1].id},
        )
        db.execute(
            text(
                "INSERT INTO app.memberships(id,tenant_id,workspace_id,user_id,role) VALUES(:id,:tenant,:workspace,:user,'Owner')"
            ),
            {
                "id": uuid4(),
                "tenant": ledger[3].tenant_id,
                "workspace": ledger[4].id,
                "user": ledger[2].id,
            },
        )
        db.execute(
            text("UPDATE app.workspaces SET owner_user_id=:owner WHERE id=:workspace"),
            {"owner": ledger[2].id, "workspace": ledger[4].id},
        )
        head = db.execute(text("SELECT seq,mac FROM app.privacy_authority")).one()
    client, login, *_ = lifecycle_http
    headers = await login()
    action = action_for(ledger, "delete")
    response = await client.post(
        "/api/v1/privacy/authorize", headers=headers, json={**action, "confirmed": True}
    )
    assert response.status_code == 409
    assert SuppressionJournal(load_control(lifecycle_control)).verified()[1].seq == head.seq
    with migration_engine.connect() as db:
        assert tuple(db.execute(text("SELECT seq,mac FROM app.privacy_authority")).one()) == tuple(
            head
        )
        assert (
            db.scalar(
                text("SELECT count(*) FROM app.privacy_jobs WHERE tenant_id=:tenant"),
                {"tenant": ledger[3].tenant_id},
            )
            == 0
        )
        assert (
            db.scalar(
                text("SELECT count(*) FROM app.privacy_fences WHERE tenant_id=:tenant"),
                {"tenant": ledger[3].tenant_id},
            )
            == 0
        )
        assert (
            db.scalar(
                text(
                    "SELECT amount_minor FROM app.transaction_allocations WHERE workspace_id=:workspace"
                ),
                {"workspace": ledger[4].id},
            )
            == -120000
        )
        assert (
            db.scalar(
                text("SELECT count(*) FROM app.transactions WHERE id=:id"), {"id": transaction.id}
            )
            == 1
        )


async def test_live_connector_escrow_survives_cleanup_failure_until_verified_revoke(
    lifecycle_http,
    ledger,
    sandbox,
    lifecycle_worker,
    lifecycle_control,
    migration_engine,
    monkeypatch,
):
    from fincopilot_api.providers.contracts import ErrorCode, ProviderError
    from test_sandbox_connector import launch

    _, launched = await launch(ledger, sandbox)
    service, port, _ = sandbox
    original = port.revoke

    async def fail(session):
        raise ProviderError(ErrorCode.UNAVAILABLE)

    monkeypatch.setattr(port, "revoke", fail)
    headers, job, _ = await request_job(lifecycle_http, ledger, action_for(ledger, "delete"))
    hint = await claim(ledger, job["id"])
    assert await finish(lifecycle_worker, lifecycle_control, hint) == "deferred"
    await service.tick()
    assert service.cleanup_healthy is False
    with migration_engine.connect() as db:
        row = db.execute(
            text(
                "SELECT ciphertext,cleanup_outcome FROM app.sandbox_connector_sessions WHERE attempt_id=:id"
            ),
            {"id": launched.id},
        ).one()
        assert row.ciphertext is not None and row.cleanup_outcome is None
        assert (
            db.scalar(
                text("SELECT local_state FROM app.privacy_jobs WHERE id=:id"),
                {"id": UUID(job["id"])},
            )
            == "running"
        )
    client, *_ = lifecycle_http
    receipt = (await client.get(f"/api/v1/privacy/jobs/{job['id']}", headers=headers)).json()
    assert receipt["status"] == "running"
    assert next(row for row in receipt["stages"] if row["name"] == "local")["state"] != "confirmed"
    monkeypatch.setattr(port, "revoke", original)
    # Advance only the technical cleanup lease in this disposable fixture, not
    # SQL timeouts, bank facts, provider expiry or the action proof.
    with migration_engine.begin() as db:
        db.execute(
            text(
                "UPDATE app.sandbox_connector_sessions SET cleanup_claimed_at=clock_timestamp()-interval '31 seconds' WHERE attempt_id=:id"
            ),
            {"id": launched.id},
        )
    await service.tick()
    assert service.cleanup_healthy is True
    with migration_engine.connect() as db:
        assert (
            db.scalar(
                text(
                    "SELECT cleanup_outcome FROM app.sandbox_connector_sessions WHERE attempt_id=:id"
                ),
                {"id": launched.id},
            )
            == "revoked"
        )
    assert await finish(lifecycle_worker, lifecycle_control, hint) == "waiting_backup"
    with migration_engine.connect() as db:
        assert (
            db.scalar(
                text("SELECT count(*) FROM app.sandbox_connector_sessions WHERE attempt_id=:id"),
                {"id": launched.id},
            )
            == 0
        )
        assert (
            db.scalar(
                text("SELECT local_state FROM app.privacy_jobs WHERE id=:id"),
                {"id": UUID(job["id"])},
            )
            == "confirmed"
        )


@pytest.mark.parametrize(
    "fault", ["missing", "foreign_workspace", "stale_claim", "stale_registration"]
)
async def test_private_binding_audit_rejects_missing_foreign_and_stale_proof(
    lifecycle_http,
    ledger,
    source,
    sandbox,
    lifecycle_worker,
    lifecycle_control,
    migration_engine,
    fault,
):
    with migration_engine.connect() as db:
        binding = db.scalar(
            text("SELECT id FROM app.provider_source_bindings WHERE connection_id=:id"),
            {"id": source[0]},
        )
    _, job, _ = await request_job(lifecycle_http, ledger, action_for(ledger, "delete"))
    hint = await claim(ledger, job["id"])
    # A narrowly scoped fault trigger changes only this synthetic staged proof.
    # No runtime role gets DML, SELECT or a test function EXECUTE capability.
    patch = {
        "foreign_workspace": f"r.workspace_id='{ledger[4].id}'::uuid;",
        "stale_claim": "r.claim_id=gen_random_uuid();",
        "stale_registration": "r.registration_generation=r.registration_generation+1;",
    }.get(fault, "")
    restore = "" if fault == "missing" else "INSERT INTO app.privacy_erasure_audit SELECT (r).*;"
    with migration_engine.begin() as db:
        db.execute(
            text(f"""CREATE FUNCTION app.privacy_audit_fault_fixture() RETURNS trigger LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
        DECLARE r app.privacy_erasure_audit;BEGIN
        IF OLD.id='{binding}'::uuid THEN
         SELECT * INTO r FROM app.privacy_erasure_audit WHERE tenant_id=OLD.tenant_id AND object_id=OLD.id AND object_kind='binding' AND transaction_id=txid_current();
         DELETE FROM app.privacy_erasure_audit WHERE tenant_id=OLD.tenant_id AND object_id=OLD.id AND object_kind='binding' AND transaction_id=txid_current();
         {patch}{restore}
        END IF;RETURN OLD;END $$""")
        )
        db.execute(
            text(
                "REVOKE ALL ON FUNCTION app.privacy_audit_fault_fixture() FROM PUBLIC,fincopilot_app"
            )
        )
        db.execute(
            text(
                "CREATE TRIGGER privacy_audit_fault_fixture BEFORE DELETE ON app.provider_source_bindings FOR EACH ROW EXECUTE FUNCTION app.privacy_audit_fault_fixture()"
            )
        )
    try:
        with pytest.raises(AssertionError, match="Privacy SQLSTATE=42501"):
            await finish(lifecycle_worker, lifecycle_control, hint)
        with migration_engine.connect() as db:
            assert (
                db.scalar(
                    text("SELECT count(*) FROM app.provider_source_bindings WHERE id=:id"),
                    {"id": binding},
                )
                == 1
            )
            assert (
                db.scalar(
                    text("SELECT count(*) FROM app.privacy_erasure_audit WHERE job_id=:id"),
                    {"id": UUID(job["id"])},
                )
                == 0
            )
    finally:
        with migration_engine.begin() as db:
            db.execute(
                text("DROP TRIGGER privacy_audit_fault_fixture ON app.provider_source_bindings")
            )
            db.execute(text("DROP FUNCTION app.privacy_audit_fault_fixture()"))
    assert await finish(lifecycle_worker, lifecycle_control, hint) == "waiting_external"
    with migration_engine.connect() as db:
        assert (
            db.scalar(
                text("SELECT bool_and(verified) FROM app.privacy_erasure_audit WHERE job_id=:id"),
                {"id": UUID(job["id"])},
            )
            is True
        )


async def test_unverified_private_erasure_receipt_cannot_commit(
    lifecycle_http, ledger, lifecycle_worker, migration_engine
):
    _, job, _ = await request_job(lifecycle_http, ledger, action_for(ledger, "delete"))
    hint = await claim(ledger, job["id"])
    with pytest.raises(DBAPIError) as error:
        with migration_engine.begin() as db:
            db.execute(
                text(
                    "INSERT INTO app.privacy_erasure_audit(tenant_id,job_id,principal_id,object_kind,object_id,workspace_id,claim_id,principal_generation,registration_generation,backend_id,transaction_id) VALUES(:tenant,:job,:principal,'binding',:binding,:workspace,:claim,1,1,pg_backend_pid(),txid_current())"
                ),
                {
                    "tenant": ledger[3].tenant_id,
                    "job": UUID(job["id"]),
                    "principal": lifecycle_worker.principal_id,
                    "binding": uuid4(),
                    "workspace": ledger[3].id,
                    "claim": hint.claim_id,
                },
            )
    assert error.value.orig.sqlstate == "23514"
    with migration_engine.connect() as db:
        assert (
            db.scalar(
                text("SELECT count(*) FROM app.privacy_erasure_audit WHERE job_id=:id"),
                {"id": UUID(job["id"])},
            )
            == 0
        )
