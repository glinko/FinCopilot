import time
from uuid import uuid4

import httpx2 as httpx
import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from financial_fixture import tenant_transaction
from fincopilot_api import finance, privacy
from fincopilot_api.app import create_app
from fincopilot_api.settings import load_settings
from fincopilot_api.workspace_authorization import resolve_scope
from fincopilot_financial_domain.models import AccountInput, BalanceInput
from fincopilot_financial_domain.money import Money
from sqlalchemy import text
from test_finance import imported
from test_finance import ledger as ledger

pytestmark = pytest.mark.integration


async def test_financial_http_exactness_source_scope_mutation_and_csrf(ledger):
    factory, a, b, personal, business, _, foreign, connection, cash, _ = ledger
    huge = await imported(ledger, "huge", -9007199254740993)
    transaction = await imported(ledger)
    async with tenant_transaction(factory, a) as context:
        scope = await resolve_scope(context, "unified", None)
        await finance.record_balance(
            context, scope, cash.id, "http", BalanceInput(Money(100, "USD", 2), None)
        )
        await finance.create_account(
            context,
            scope,
            personal.id,
            connection.id,
            AccountInput(
                "unobserved-cash", "Unobserved cash", "USD", 2, "savings", "individual", "personal"
            ),
        )
        euro = await finance.create_account(
            context,
            scope,
            personal.id,
            connection.id,
            AccountInput("euro-cash", "Euro cash", "EUR", 2, "checking", "individual", "personal"),
        )
        await finance.record_balance(
            context, scope, euro.id, "http-euro", BalanceInput(Money(300, "EUR", 2), None)
        )
        await finance.create_account(
            context,
            scope,
            personal.id,
            connection.id,
            AccountInput("joint-cash", "Joint cash", "USD", 2, "checking", "joint", "personal"),
        )
        subjects = {
            user.id: (
                await context.session.execute(
                    text("SELECT oidc_subject FROM app.users WHERE id=:id"), {"id": user.id}
                )
            ).scalar_one()
            for user in [a, b]
        }
    settings = load_settings()
    app = create_app(settings)
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    now = int(time.time())
    tokens = {
        user.id: jwt.encode(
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
            headers={"kid": "finance-test"},
        )
        for user in [a, b]
    }
    async with app.router.lifespan_context(app):
        app.state.oidc.keys = {
            "finance-test": jwt.PyJWK.from_json(
                jwt.algorithms.RSAAlgorithm.to_jwk(key.public_key())
            )
        }
        app.state.oidc.expires = time.monotonic() + 300
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url=settings.app_origin
        ) as client:
            headers = {"Authorization": "Bearer " + tokens[a.id]}
            params = {"workspace_id": str(personal.id)}
            path = "/api/v1/transactions/" + str(transaction.id)
            assert (await client.get("/api/v1/accounts", params=params)).status_code == 401
            assert (
                await client.get(
                    "/api/v1/accounts",
                    params=params,
                    headers={
                        **headers,
                        "X-Tenant-Id": str(personal.tenant_id),
                        "X-Session-Generation": "a" * 64,
                    },
                )
            ).status_code == 401

            async def login(user):
                cookie, _ = await app.state.sessions_store.create(
                    tokens[user.id], await app.state.oidc.access(tokens[user.id])
                )
                client.cookies.clear()
                client.cookies.set("fc_session", cookie)
                initial = (await client.get("/api/auth/session")).json()
                selected = await client.post(
                    "/api/auth/tenant",
                    headers={"Origin": settings.app_origin, "X-CSRF-Token": initial["csrf_token"]},
                    json={
                        "tenant_id": str(personal.tenant_id),
                        "session_generation": initial["session_generation"],
                    },
                )
                assert selected.status_code == 200
                active = selected.json()
                return cookie, {
                    "Origin": settings.app_origin,
                    "X-CSRF-Token": active["csrf_token"],
                    "X-Tenant-Id": str(personal.tenant_id),
                    "X-Session-Generation": active["session_generation"],
                }

            cookie, headers = await login(a)
            assert (await client.get("/api/v1/accounts", headers=headers)).status_code == 400
            assert (
                len((await client.get("/api/v1/accounts", params=params, headers=headers)).json())
                == 5
            )
            summary = await client.get("/api/v1/summary/cash", params=params, headers=headers)
            assert summary.status_code == 200
            groups = {
                (group["ownership"], group["currency"]): group for group in summary.json()["groups"]
            }
            assert set(groups) == {("individual", "USD"), ("individual", "EUR"), ("joint", "USD")}
            assert groups[("individual", "USD")]["known_current_minor"] == "100"
            assert groups[("individual", "USD")]["valued_account_count"] == 1
            assert groups[("individual", "USD")]["account_count"] == 2
            assert groups[("individual", "USD")]["observation_complete"] is False
            assert groups[("individual", "EUR")]["known_current_minor"] == "300"
            assert groups[("individual", "EUR")]["account_count"] == 1
            assert groups[("joint", "USD")]["known_current_minor"] is None
            assert groups[("joint", "USD")]["valued_account_count"] == 0
            unified = await client.get(
                "/api/v1/summary/cash",
                params=[
                    ("mode", "unified"),
                    ("workspace_id", str(personal.id)),
                    ("workspace_id", str(personal.id)),
                ],
                headers=headers,
            )
            assert (
                unified.status_code == 200 and unified.json()["groups"] == summary.json()["groups"]
            )
            assert (
                await client.get(
                    "/api/v1/summary/cash",
                    params={"workspace_id": str(foreign.id)},
                    headers=headers,
                )
            ).status_code == 404
            source = await client.get(
                "/api/v1/transactions/" + str(huge.id), params=params, headers=headers
            )
            assert (
                source.status_code == 200
                and source.json()["amount"]["amount_minor"] == "-9007199254740993"
            )
            assert (
                await client.get(path, params={"workspace_id": str(business.id)}, headers=headers)
            ).status_code == 404
            balances = (
                await client.get(
                    "/api/v1/accounts/" + str(cash.id) + "/balances", params=params, headers=headers
                )
            ).json()
            assert balances[0]["available"] is None and balances[0]["observed_at"] is None
            decision = {
                "source_revision": 1,
                "classification_revision": 0,
                "purpose": "business",
                "category": "equipment",
                "economic_type": "expense",
                "tax_review_status": "candidate",
            }
            classified = await client.post(
                path + "/classification", params=params, headers=headers, json=decision
            )
            assert classified.status_code == 200
            assert classified.json()["classification"]["confidence"] is None
            assert classified.json()["classification"]["provenance"] == "user_confirmed"
            assert (
                classified.json()["amount"]["amount_minor"] == "-120000"
                and classified.json()["source_revision"] == 1
            )
            assert (
                await client.post(
                    path + "/classification",
                    params=params,
                    headers=headers,
                    json={**decision, "provenance": "accountant_reviewed"},
                )
            ).status_code == 422
            parts = [
                {
                    "workspace_id": str(business.id),
                    "purpose": "business",
                    "amount": {"amount_minor": "-90000", "currency": "USD", "currency_exponent": 2},
                },
                {
                    "workspace_id": str(personal.id),
                    "purpose": "personal",
                    "amount": {"amount_minor": "-30000", "currency": "USD", "currency_exponent": 2},
                },
            ]
            allocated = await client.post(
                path + "/allocations",
                params=params,
                headers=headers,
                json={"source_revision": 1, "allocation_revision": 0, "entries": parts},
            )
            assert (
                allocated.status_code == 200
                and len(allocated.json()["active_allocations"]["entries"]) == 2
            )
            assert (
                await client.post(
                    path + "/allocations",
                    params=params,
                    headers=headers,
                    json={"source_revision": 1, "allocation_revision": 0, "entries": parts},
                )
            ).status_code == 409
            invalid = [
                parts[0],
                {**parts[1], "amount": {**parts[1]["amount"], "amount_minor": "-40000"}},
            ]
            assert (
                await client.post(
                    path + "/allocations",
                    params=params,
                    headers=headers,
                    json={"source_revision": 1, "allocation_revision": 1, "entries": invalid},
                )
            ).status_code == 422
            after = (await client.get(path, params=params, headers=headers)).json()
            assert after["active_allocations"]["id"] == allocated.json()["active_allocations"]["id"]
            _, denied = await login(b)
            assert (
                await client.get(path, params={"workspace_id": str(foreign.id)}, headers=denied)
            ).status_code == 404
            assert (
                await client.get("/api/v1/summary/cash", params=params, headers=denied)
            ).status_code == 404
            assert (
                await client.get("/api/v1/transactions", params={"mode": "unified"}, headers=denied)
            ).json() == []
            cookie, headers = await login(a)
            decision["classification_revision"] = 1
            assert (
                await client.post(path + "/classification", params=params, json=decision)
            ).status_code == 403
            session = (await client.get("/api/auth/session")).json()
            assert (
                await client.post(
                    path + "/classification",
                    params=params,
                    headers={**headers, "X-CSRF-Token": session["csrf_token"]},
                    json=decision,
                )
            ).status_code == 200
            async with tenant_transaction(factory, a) as context:
                consent = next(
                    item
                    for item in await privacy.list_consents(context)
                    if item.workspace_id == personal.id
                    and item.purpose == "financial_data"
                    and item.revoked_at is None
                )
                await privacy.revoke(context, consent.id)
            assert (
                await client.get("/api/v1/summary/cash", params=params, headers=headers)
            ).json()["groups"] == []
            assert (
                await client.get("/api/v1/accounts", params=params, headers=headers)
            ).json() == []
            await app.state.sessions_store.logout(
                cookie, await app.state.sessions_store.get("session", cookie)
            )
