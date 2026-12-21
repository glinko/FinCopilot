"""Real PostgreSQL consent boundaries using only disposable synthetic ledgers."""

import asyncio
import json
import time
from datetime import date
from uuid import uuid4

import httpx2 as httpx
import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from financial_fixture import tenant_transaction
from fincopilot_api import finance, privacy
from fincopilot_api.app import create_app
from fincopilot_api.database import session_scope
from fincopilot_api.providers.contracts import ErrorCode, ProviderError
from fincopilot_api.providers.gateway import ProviderGateway, ProviderRegistry
from fincopilot_api.providers.mock import MockProvider
from fincopilot_api.settings import load_settings
from fincopilot_api.synthetic.contracts import DatasetConfig
from fincopilot_api.workspace_authorization import resolve_scope
from fincopilot_financial_domain.errors import FinancialAccessDenied
from fincopilot_financial_domain.models import Allocation
from fincopilot_financial_domain.money import Money
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from test_finance import facts, imported
from test_finance import ledger as ledger
from test_financial_tenants import second_tenant as second_tenant
from test_synthetic_demo import activations as activations

pytestmark = pytest.mark.integration
POLICY = "phase0-synthetic-v1"


async def clear_financial_consent(factory, actor, workspace):
    """Explicitly revoke fixture grants so they cannot mask no-consent cases."""
    async with tenant_transaction(factory, actor) as context:
        for row in await privacy.list_consents(context, limit=100):
            if (
                row.workspace_id == workspace
                and row.purpose == "financial_data"
                and row.revoked_at is None
            ):
                await privacy.revoke(context, row.id)


async def new_grant(factory, actor, workspace, purpose="financial_data"):
    async with tenant_transaction(factory, actor) as context:
        return await privacy.grant(context, workspace, purpose, POLICY)


async def test_consent_is_explicit_purpose_scoped_and_history_is_not_resurrected(ledger):
    factory, actor, _, _, business, *_ = ledger
    async with tenant_transaction(factory, actor) as context:
        with pytest.raises(FinancialAccessDenied):
            async with context.session.begin_nested():
                await privacy.require_consent(context, business.id, "financial_data")
    first = await new_grant(factory, actor, business.id)
    other = await new_grant(factory, actor, business.id, "synthetic_demo")
    assert first.id != other.id and first.granted_at.tzinfo is not None
    assert first.workspace_id == other.workspace_id == business.id
    assert first.policy_version == other.policy_version == POLICY
    assert first.revoked_at is None and first.revision >= 1
    async with tenant_transaction(factory, actor) as context:
        await privacy.require_consent(context, business.id, "financial_data")
        await privacy.require_consent(context, business.id, "synthetic_demo")
        await privacy.revoke(context, first.id)
    async with tenant_transaction(factory, actor) as context:
        with pytest.raises(FinancialAccessDenied):
            async with context.session.begin_nested():
                await privacy.require_consent(context, business.id, "financial_data")
        await privacy.require_consent(context, business.id, "synthetic_demo")
        rows = {row.id: row for row in await privacy.list_consents(context, limit=100)}
        assert rows[first.id].revoked_at is not None
        assert rows[first.id].revision > first.revision
        assert rows[other.id].revoked_at is None
    replacement = await new_grant(factory, actor, business.id)
    assert replacement.id not in {first.id, other.id}
    async with tenant_transaction(factory, actor) as context:
        rows = {row.id: row for row in await privacy.list_consents(context, limit=100)}
        assert rows[first.id].revoked_at is not None
        assert rows[replacement.id].revoked_at is None


async def test_revocation_filters_raw_rows_aggregates_and_denies_fixed_writes(ledger):
    factory, actor, _, personal, _, _, _, link, cash, _ = ledger
    source = await imported(ledger)
    await clear_financial_consent(factory, actor, personal.id)
    async with tenant_transaction(factory, actor) as context:
        scope = await resolve_scope(context, "unified", None)
        assert await finance.list_accounts(context, scope) == []
        assert await finance.list_transactions(context, scope) == []
        for table in (
            "connections",
            "accounts",
            "transactions",
            "transaction_versions",
            "balance_snapshots",
        ):
            assert (
                await context.session.execute(text(f"SELECT count(*) FROM app.{table}"))
            ).scalar_one() == 0
        assert (
            await context.session.execute(
                text("SELECT sum(amount_minor::numeric) FROM app.transaction_versions")
            )
        ).scalar_one() is None
        with pytest.raises(FinancialAccessDenied):
            await finance.get_transaction(context, scope, source.id)
        with pytest.raises(FinancialAccessDenied):
            await finance.get_account(context, scope, cash.id)
    for statement, parameters in (
        (
            "SELECT app.finance_import(:workspace,:account,'after-revocation',0,CAST(:facts AS jsonb))",
            {"workspace": personal.id, "account": cash.id, "facts": json.dumps(facts().to_json())},
        ),
        (
            "SELECT app.finance_account(:workspace,:connection,'{}'::jsonb)",
            {"workspace": personal.id, "connection": link.id},
        ),
    ):
        with pytest.raises(DBAPIError) as error:
            async with tenant_transaction(factory, actor) as context:
                await context.session.execute(text(statement), parameters)
        assert error.value.orig.sqlstate == "42501"
    await new_grant(factory, actor, personal.id)
    async with tenant_transaction(factory, actor) as context:
        scope = await resolve_scope(context, "unified", None)
        assert (await finance.get_transaction(context, scope, source.id)).facts == source.facts


async def test_revoked_consent_denies_namespace_gateway_before_any_adapter_call(ledger):
    class Counted(MockProvider):
        capabilities_calls = 0
        discovery_calls = 0

        async def get_capabilities(self):
            self.capabilities_calls += 1
            return await super().get_capabilities()

        async def get_connections(self, context, page):
            self.discovery_calls += 1
            return await super().get_connections(context, page)

    factory, actor, _, personal, *_ = ledger
    namespace = factory.kw["info"]["namespace_id"]
    adapter = Counted()
    registry = ProviderRegistry()
    registry.register("mock", "synthetic", adapter)
    gateway = ProviderGateway(registry)
    async with tenant_transaction(factory, actor) as context:
        scope = await resolve_scope(context, "unified", None)
        await gateway.connect(context, scope, personal.id, namespace, "p011-consent-discovery")
        await gateway.capabilities(context, scope, personal.id, namespace)
        assert (await gateway.discover(context, scope, personal.id, namespace)).items
    assert adapter.capabilities_calls == adapter.discovery_calls == 1
    await clear_financial_consent(factory, actor, personal.id)
    for operation in (gateway.capabilities, gateway.discover):
        with pytest.raises(ProviderError) as error:
            async with tenant_transaction(factory, actor) as context:
                scope = await resolve_scope(context, "unified", None)
                await operation(context, scope, personal.id, namespace)
        assert error.value.code == ErrorCode.DENIED
    assert adapter.capabilities_calls == adapter.discovery_calls == 1


async def test_raw_account_writer_requires_consent_for_both_supplied_and_connection_workspaces(
    ledger,
):
    factory, actor, _, personal, business, _, _, connection, *_ = ledger
    await new_grant(factory, actor, business.id)
    await clear_financial_consent(factory, actor, personal.id)
    data = {
        "external_id": "two-input-consent",
        "name": "Synthetic explicitly scoped account",
        "currency": "USD",
        "currency_exponent": 2,
        "account_type": "checking",
        "ownership": "individual",
        "usage": "mixed",
    }
    parameters = {"workspace": business.id, "connection": connection.id, "data": json.dumps(data)}
    statement = text("SELECT app.finance_account(:workspace,:connection,CAST(:data AS jsonb))")
    with pytest.raises(DBAPIError) as error:
        async with tenant_transaction(factory, actor) as context:
            await context.session.execute(statement, parameters)
    assert error.value.orig.sqlstate == "42501"
    async with tenant_transaction(factory, actor) as context:
        # B remains consented and readable, so absence cannot be an artifact of
        # the revoked A policy hiding a successfully created B source account.
        await privacy.require_consent(context, business.id, "financial_data")
        assert (
            await context.session.execute(
                text(
                    "SELECT count(*) FROM app.accounts "
                    "WHERE tenant_id=:tenant AND source_workspace_id=:workspace AND external_id=:external"
                ),
                {
                    "tenant": business.tenant_id,
                    "workspace": business.id,
                    "external": data["external_id"],
                },
            )
        ).scalar_one() == 0
    await new_grant(factory, actor, personal.id)
    async with tenant_transaction(factory, actor) as context:
        identity = (await context.session.execute(statement, parameters)).scalar_one()
        created = (
            await context.session.execute(
                text(
                    "SELECT id,source_workspace_id,connection_id FROM app.accounts "
                    "WHERE tenant_id=:tenant AND id=:id"
                ),
                {"tenant": business.tenant_id, "id": identity},
            )
        ).one()
        assert created.source_workspace_id == business.id and created.connection_id == connection.id


async def test_consent_does_not_replace_owner_or_tenant_authorization(ledger, second_tenant):
    factory, actor, stranger, personal, _, _, foreign, *_ = ledger
    second, other, *_ = second_tenant
    first = await new_grant(factory, actor, personal.id, "synthetic_demo")
    second_grant = await new_grant(second, actor, other.id, "synthetic_demo")
    async with tenant_transaction(factory, stranger) as context:
        assert first.id not in {row.id for row in await privacy.list_consents(context, limit=100)}
        for workspace in (personal.id, other.id):
            with pytest.raises(FinancialAccessDenied):
                await privacy.grant(context, workspace, "financial_data", POLICY)
        with pytest.raises(FinancialAccessDenied):
            await privacy.revoke(context, first.id)
        own = await privacy.grant(context, foreign.id, "synthetic_demo", POLICY)
        assert own.workspace_id == foreign.id
    async with tenant_transaction(factory, actor) as context:
        listed = {row.id for row in await privacy.list_consents(context, limit=100)}
        assert first.id in listed and second_grant.id not in listed
        with pytest.raises(FinancialAccessDenied):
            await privacy.revoke(context, second_grant.id)
        with pytest.raises(FinancialAccessDenied):
            await privacy.revoke(context, uuid4())
    async with tenant_transaction(second, actor) as context:
        await privacy.require_consent(context, other.id, "synthetic_demo")


async def test_business_attribution_and_unrelated_consent_never_expose_personal_source(ledger):
    factory, actor, stranger, personal, business, *_ = ledger
    source = await imported(ledger)
    async with tenant_transaction(factory, actor) as context:
        scope = await resolve_scope(context, "unified", None)
        await finance.finalize_allocations(
            context,
            scope,
            source.id,
            1,
            0,
            (Allocation(business.id, Money(-120000, "USD", 2), "business"),),
        )
    await clear_financial_consent(factory, actor, personal.id)
    await new_grant(factory, actor, business.id)
    async with tenant_transaction(factory, actor) as context:
        scope = await resolve_scope(context, "unified", None)
        assert await finance.list_transactions(context, scope) == []
        assert (
            await context.session.execute(text("SELECT count(*) FROM app.transaction_allocations"))
        ).scalar_one() == 0
    async with tenant_transaction(factory, stranger) as context:
        scope = await resolve_scope(context, "unified", None)
        assert await finance.list_transactions(context, scope) == []


async def test_consent_rows_cannot_be_forged_mutated_or_read_without_verified_context(ledger):
    factory, actor, _, personal, *_ = ledger
    consent = await new_grant(factory, actor, personal.id, "synthetic_demo")
    statements = (
        ("UPDATE app.consents SET revoked_at=NULL WHERE id=:id", {"id": consent.id}),
        ("DELETE FROM app.consents WHERE id=:id", {"id": consent.id}),
        (
            "INSERT INTO app.consents(id,tenant_id,workspace_id,grantor_user_id,purpose,policy_version) "
            "VALUES(:id,:tenant,:workspace,:actor,'synthetic_demo',:policy)",
            {
                "id": uuid4(),
                "tenant": personal.tenant_id,
                "workspace": personal.id,
                "actor": actor.id,
                "policy": POLICY,
            },
        ),
    )
    for statement, parameters in statements:
        with pytest.raises(DBAPIError) as error:
            async with tenant_transaction(factory, actor) as context:
                await context.session.execute(text(statement), parameters)
        assert error.value.orig.sqlstate == "42501"
    async with session_scope(factory) as session:
        async with session.begin():
            await session.execute(
                text("SELECT set_config('fincopilot.user_id',:id,true)"), {"id": str(actor.id)}
            )
            assert (
                await session.execute(text("SELECT count(*) FROM app.consents"))
            ).scalar_one() == 0
            role = (
                await session.execute(
                    text(
                        "SELECT rolsuper,rolbypassrls,rolcreaterole FROM pg_roles WHERE rolname=current_user"
                    )
                )
            ).one()
            assert tuple(role) == (False, False, False)
    # The same small pool was just used with an incomplete context; authorized
    # reuse must bind the verified actor/tenant afresh, never leak the prior GUC.
    async with tenant_transaction(factory, actor) as context:
        assert consent.id in {row.id for row in await privacy.list_consents(context, limit=100)}


async def test_inflight_financial_write_serializes_before_successful_revocation(ledger):
    factory, actor, _, personal, _, _, _, _, cash, _ = ledger
    entered, release = asyncio.Event(), asyncio.Event()
    async with tenant_transaction(factory, actor) as context:
        active = [
            row
            for row in await privacy.list_consents(context, limit=100)
            if row.workspace_id == personal.id
            and row.purpose == "financial_data"
            and row.revoked_at is None
        ]
    assert len(active) == 1

    async def write():
        async with tenant_transaction(factory, actor) as context:
            await privacy.require_consent(context, personal.id, "financial_data")
            entered.set()
            await release.wait()
            scope = await resolve_scope(context, "unified", None)
            await finance.import_transaction(
                context, scope, cash.id, "before-successful-revoke", facts()
            )

    async def revoke():
        async with tenant_transaction(factory, actor) as context:
            await privacy.revoke(context, active[0].id)

    writing = asyncio.create_task(write())
    await asyncio.wait_for(entered.wait(), 3)
    revoking = asyncio.create_task(revoke())
    try:
        await asyncio.sleep(0.1)
        assert not revoking.done()
    finally:
        release.set()
        await asyncio.wait_for(writing, 5)
        await asyncio.wait_for(revoking, 5)
    with pytest.raises(FinancialAccessDenied):
        async with tenant_transaction(factory, actor) as context:
            scope = await resolve_scope(context, "unified", None)
            await finance.import_transaction(
                context, scope, cash.id, "after-successful-revoke", facts()
            )


async def test_audit_is_closed_scoped_append_only_and_truthful_about_operator_changes(
    ledger, migration_engine
):
    factory, actor, stranger, _, business, *_ = ledger
    first = await new_grant(factory, actor, business.id, "synthetic_demo")
    again = await new_grant(factory, actor, business.id, "synthetic_demo")
    assert first.id == again.id
    async with tenant_transaction(factory, actor) as context:
        await privacy.revoke(context, first.id)
        await privacy.revoke(context, first.id)
        rows = (
            (
                await context.session.execute(
                    text(
                        "SELECT to_jsonb(e) FROM app.security_audit_events e WHERE target_id=:target ORDER BY occurred_at,id"
                    ),
                    {"target": first.id},
                )
            )
            .scalars()
            .all()
        )
        assert [row["action"] for row in rows] == ["consent_granted", "consent_revoked"]
        assert all(
            set(row)
            == {
                "id",
                "tenant_id",
                "actor_kind",
                "actor_user_id",
                "actor_db_role",
                "action",
                "target_id",
                "outcome",
                "occurred_at",
            }
            for row in rows
        )
        assert all(
            row["tenant_id"] == str(business.tenant_id)
            and row["actor_user_id"] == str(actor.id)
            and row["actor_kind"] == "user"
            and row["actor_db_role"] == "fincopilot_app"
            and row["outcome"] == "succeeded"
            and row["target_id"] == str(first.id)
            for row in rows
        )
        event = rows[0]["id"]
    async with tenant_transaction(factory, stranger) as context:
        assert (
            await context.session.execute(
                text("SELECT count(*) FROM app.security_audit_events WHERE target_id=:id"),
                {"id": first.id},
            )
        ).scalar_one() == 0
    for statement, parameters in (
        ("UPDATE app.security_audit_events SET outcome='succeeded' WHERE id=:id", {"id": event}),
        ("DELETE FROM app.security_audit_events WHERE id=:id", {"id": event}),
        (
            "SELECT app.privacy_record_event(:tenant,'consent_granted',:id)",
            {"tenant": business.tenant_id, "id": first.id},
        ),
    ):
        with pytest.raises(DBAPIError) as error:
            async with tenant_transaction(factory, actor) as context:
                await context.session.execute(text(statement), parameters)
        assert error.value.orig.sqlstate == "42501"
    with migration_engine.begin() as db:
        db.execute(
            text(
                "UPDATE app.tenants SET display_name='Synthetic operator audit test' WHERE id=:id"
            ),
            {"id": business.tenant_id},
        )
        operator = db.execute(
            text(
                "SELECT actor_kind,actor_user_id,actor_db_role,outcome FROM app.security_audit_events "
                "WHERE tenant_id=:tenant AND target_id=:tenant AND action='tenant_changed' ORDER BY occurred_at DESC,id LIMIT 1"
            ),
            {"tenant": business.tenant_id},
        ).one()
        assert operator.actor_kind == "operator" and operator.actor_user_id is None
        assert operator.actor_db_role in {"fincopilot_migrator", "fincopilot_admin", "postgres"}
        assert operator.outcome == "succeeded"
    async with tenant_transaction(factory, actor) as context:
        assert (
            await context.session.execute(
                text("SELECT count(*) FROM app.security_audit_events WHERE actor_kind='operator'")
            )
        ).scalar_one() == 0


async def test_maintenance_consent_insert_and_valid_revocation_have_truthful_private_operator_audits(
    ledger,
    migration_engine,
):
    factory, actor, _, _, business, *_ = ledger
    identity = uuid4()
    parameters = {
        "id": identity,
        "tenant": business.tenant_id,
        "workspace": business.id,
        "actor": actor.id,
        "policy": POLICY,
    }
    # This privileged connection belongs to this disposable synthetic fixture.
    # It verifies truthful maintenance attribution, not a runtime grant bypass.
    with migration_engine.begin() as db:
        db.execute(
            text(
                "INSERT INTO app.consents(id,tenant_id,workspace_id,grantor_user_id,purpose,policy_version) "
                "VALUES(:id,:tenant,:workspace,:actor,'synthetic_demo',:policy)"
            ),
            parameters,
        )
        db.execute(
            text(
                "UPDATE app.consents SET revoked_at=clock_timestamp(),revision=revision+1 "
                "WHERE tenant_id=:tenant AND id=:id"
            ),
            parameters,
        )
        events = db.execute(
            text(
                "SELECT action,actor_kind,actor_user_id,actor_db_role,outcome,occurred_at "
                "FROM app.security_audit_events WHERE tenant_id=:tenant AND target_id=:id "
                "AND action IN ('consent_granted','consent_revoked')"
            ),
            parameters,
        ).all()
        assert len(events) == 2
        assert {event.action for event in events} == {"consent_granted", "consent_revoked"}
        assert all(
            event.actor_kind == "operator"
            and event.actor_user_id is None
            and event.actor_db_role in {"fincopilot_migrator", "fincopilot_admin", "postgres"}
            and event.outcome == "succeeded"
            and event.occurred_at.tzinfo is not None
            for event in events
        )
        stored = db.execute(
            text("SELECT revision,revoked_at FROM app.consents WHERE tenant_id=:tenant AND id=:id"),
            parameters,
        ).one()
        assert stored.revision == 2 and stored.revoked_at is not None
    async with tenant_transaction(factory, actor) as context:
        assert (
            await context.session.execute(
                text(
                    "SELECT count(*) FROM app.security_audit_events "
                    "WHERE tenant_id=:tenant AND target_id=:id"
                ),
                parameters,
            )
        ).scalar_one() == 0


async def test_maximum_demo_pagination_filters_revoked_sources_before_global_page_bounds(
    ledger, activations
):
    factory, actor, _, personal, *_ = ledger
    denied_ids = {
        row.id
        for row in [
            await imported(ledger, "pagination-private-" + str(index)) for index in range(3)
        ]
    }
    receipt = await activations.create(
        actor, DatasetConfig("multiple_businesses", 24, 18011, date(2026, 12, 4))
    )
    assert receipt.transaction_count > 100 and len(receipt.workspace_ids) > 1
    await clear_financial_consent(factory, actor, personal.id)
    async with tenant_transaction(factory, actor) as context:
        requested = [personal.id, *receipt.workspace_ids]
        scope = await resolve_scope(context, "unified", requested)
        assert personal.id in scope.workspace_ids  # Owner permission alone is retained.
        expected = []
        after = None
        for _ in range(11):
            statement = (
                "SELECT id FROM app.transactions WHERE tenant_id=:tenant "
                "AND source_workspace_id=ANY(CAST(:workspaces AS uuid[]))"
            )
            parameters = {
                "tenant": context.scope.tenant_id,
                "workspaces": list(receipt.workspace_ids),
            }
            if after is not None:
                statement += " AND id>:after"
                parameters["after"] = after
            page = (
                (
                    await context.session.execute(
                        text(statement + " ORDER BY id LIMIT 100"), parameters
                    )
                )
                .scalars()
                .all()
            )
            if not page:
                break
            expected.extend(page)
            after = page[-1]
        else:
            pytest.fail("Synthetic header oracle exceeded its explicit page bound")
        assert len(expected) == receipt.transaction_count
        assert not denied_ids.intersection(expected)
        actual = []
        for offset in range(0, receipt.transaction_count + 100, 100):
            page = await finance.list_transactions(context, scope, limit=100, offset=offset)
            remaining = max(0, receipt.transaction_count - offset)
            assert len(page) == min(100, remaining)
            assert all(row.source_workspace_id in receipt.workspace_ids for row in page)
            actual.extend(row.id for row in page)
        assert len(actual) == len(set(actual)) == receipt.transaction_count
        assert actual == expected
        assert [identity.int for identity in actual] == sorted(identity.int for identity in actual)
        assert not denied_ids.intersection(actual)
    await activations.remove(actor, receipt)


@pytest.fixture
async def privacy_http(ledger):
    factory, actor, stranger, personal, *_ = ledger
    async with tenant_transaction(factory, actor) as context:
        subjects = {
            user.id: (
                await context.session.execute(
                    text("SELECT oidc_subject FROM app.users WHERE id=:id"), {"id": user.id}
                )
            ).scalar_one()
            for user in (actor, stranger)
        }
    settings = load_settings()
    app = create_app(settings)
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    async with app.router.lifespan_context(app):
        app.state.oidc.keys = {
            "privacy-test": jwt.PyJWK.from_json(
                jwt.algorithms.RSAAlgorithm.to_jwk(key.public_key())
            )
        }
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url=settings.app_origin
        ) as client:

            async def login(user):
                # Explicit sign-in issues fresh credentials. Existing sessions retain their own expiry.
                now = int(time.time())
                token = jwt.encode(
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
                    headers={"kid": "privacy-test"},
                )
                app.state.oidc.expires = time.monotonic() + 300
                cookie, _ = await app.state.sessions_store.create(
                    token, await app.state.oidc.access(token)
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
                return {
                    "Origin": settings.app_origin,
                    "X-CSRF-Token": active["csrf_token"],
                    "X-Tenant-Id": str(personal.tenant_id),
                    "X-Session-Generation": active["session_generation"],
                }

            yield client, login, actor, stranger, personal, settings


async def test_privacy_http_requires_current_session_tenant_generation_origin_and_csrf(
    privacy_http,
):
    client, login, actor, stranger, personal, settings = privacy_http
    body = {"workspace_id": str(personal.id), "purpose": "synthetic_demo", "policy_version": POLICY}
    assert (await client.get("/api/v1/consents")).status_code == 401
    assert (await client.post("/api/v1/consents", json=body)).status_code == 401
    headers = await login(actor)
    for omission in ("Origin", "X-CSRF-Token"):
        assert (
            await client.post(
                "/api/v1/consents",
                json=body,
                headers={key: value for key, value in headers.items() if key != omission},
            )
        ).status_code == 403
    assert (
        await client.get("/api/v1/consents", headers={**headers, "X-Session-Generation": "f" * 64})
    ).status_code == 409
    assert (
        await client.post(
            "/api/v1/consents",
            json=body,
            headers={**headers, "Origin": "https://untrusted.example.invalid"},
        )
    ).status_code == 403
    response = await client.post("/api/v1/consents", json=body, headers=headers)
    assert response.status_code == 200
    consent = response.json()
    assert set(consent) == {
        "tenant_id",
        "id",
        "workspace_id",
        "purpose",
        "policy_version",
        "revision",
        "granted_at",
        "revoked_at",
    }
    assert consent["workspace_id"] == str(personal.id) and consent["revoked_at"] is None
    assert (
        await client.get("/api/v1/consents", headers=headers, params={"limit": 101})
    ).status_code == 422
    listing = await client.get("/api/v1/consents", headers=headers)
    assert listing.status_code == 200
    page = listing.json()
    assert set(page) == {"tenant_id", "items", "limit", "offset", "has_more"}
    assert page["tenant_id"] == str(personal.tenant_id) and page["has_more"] is False
    assert consent["id"] in {row["id"] for row in page["items"]}
    path = "/api/v1/consents/" + consent["id"] + "/revoke"
    assert (
        await client.post(
            path,
            headers={key: value for key, value in headers.items() if key != "X-CSRF-Token"},
            json={},
        )
    ).status_code == 403
    denied = await login(stranger)
    assert (await client.post(path, headers=denied, json={})).status_code == 404
    assert (await client.post("/api/v1/consents", headers=denied, json=body)).status_code == 404
    headers = await login(actor)
    assert (await client.post(path, headers=headers, json={})).status_code == 204
    rows = (await client.get("/api/v1/consents", headers=headers)).json()["items"]
    assert next(row for row in rows if row["id"] == consent["id"])["revoked_at"] is not None


async def test_privacy_api_rejects_unknown_purpose_policy_and_payload_fields(privacy_http):
    client, login, actor, _, personal, _ = privacy_http
    headers = await login(actor)
    base = {"workspace_id": str(personal.id), "purpose": "financial_data", "policy_version": POLICY}
    for change in (
        {"purpose": "external_ai"},
        {"purpose": "money_movement"},
        {"policy_version": "unknown"},
        {"grantor_user_id": str(uuid4())},
        {"financial_payload": "synthetic-token-and-amount-120000"},
    ):
        response = await client.post("/api/v1/consents", headers=headers, json={**base, **change})
        assert response.status_code == 422
        assert "synthetic-token-and-amount" not in response.text
