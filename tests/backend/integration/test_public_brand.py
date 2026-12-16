"""Real restricted SQL publication; no provider, issuer or infrastructure activation."""

import asyncio
import json
from contextlib import asynccontextmanager
from uuid import uuid4

import pytest
from fincopilot_api import platform_management
from fincopilot_api import public_brand as brand
from fincopilot_api.database import session_scope
from fincopilot_api.identity_enrollment import ManagementScope
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from test_analytics_races import run_fenced_read
from test_platform_management import enroll, manual
from test_platform_management import management_db as management_db
from test_platform_management import portal as portal
from test_platform_management import tenant_db as tenant_db

pytestmark = pytest.mark.integration


def payload(**changes):
    return brand.PublicBrandPayload.model_validate(
        {
            "display_name": "Published Harbor",
            "logo_asset": "orbit",
            "accent_color": "#245cbd",
            "canvas_color": "#f6f8fb",
            "text_color": "#16283f",
            "allowed_methods": ["username_password", "email_password", "google"],
            **changes,
        }
    )


def command(*, expected=0, published=True, **changes):
    return brand.BrandPublish(
        expected_revision=expected,
        request_id=uuid4(),
        published=published,
        payload=payload(**changes),
    )


@asynccontextmanager
async def publisher(fixture, user, tenant):
    async with session_scope(fixture.factory) as session, session.begin():
        async with platform_management.management_context(
            session,
            user,
            ManagementScope(
                capability="configuration_publish", scope_kind="tenant", tenant_id=tenant
            ),
        ) as context:
            yield context


async def write(fixture, user, tenant, value):
    async with publisher(fixture, user, tenant) as context:
        return await brand.publish(context, tenant, value)


async def read(fixture, tenant):
    slug = "qa-" + tenant.hex
    async with session_scope(fixture.factory) as session, session.begin():
        return await brand.public_read(session, slug)


async def auth(fixture, tenant, *, purpose="login", method="username_password"):
    async with session_scope(fixture.factory) as session, session.begin():
        return await brand.resolve_auth_binding(session, "qa-" + tenant.hex, method, purpose)


async def test_publications_are_distinct_from_settings_private_drafts_and_membership(management_db):
    fixture = management_db
    first, second = fixture.tenants
    actor = fixture.users[2]  # No tenant membership: explicit management grant only.
    for tenant in fixture.tenants:
        enroll(fixture, actor, capability="configuration_publish", tenant=tenant)
    with pytest.raises(DBAPIError):
        await read(fixture, first)
    async with publisher(fixture, actor, first) as context:
        assert await brand.current_publication(context, first) is None
    a = await write(fixture, actor, first, command())
    await write(
        fixture,
        actor,
        second,
        command(published=False, display_name="Private Orchard", accent_color="#14532d"),
    )
    assert a.revision == a.policy_revision == 1
    view = await read(fixture, first)
    assert view.display_name == "Published Harbor" and view.slug == "qa-" + first.hex
    assert set(view.model_dump()) == {
        "slug",
        "revision",
        "policy_revision",
        "display_name",
        "logo_asset",
        "logo_revision",
        "accent_color",
        "canvas_color",
        "text_color",
        "terms_path",
        "privacy_path",
        "support_path",
        "enrollment_mode",
        "methods",
    }
    assert [method.state for method in view.methods] == [
        "verified",
        "compatibility_unverified",
        "not_configured",
    ]
    with pytest.raises(DBAPIError):
        await read(fixture, second)
    await write(
        fixture,
        actor,
        second,
        command(expected=1, display_name="Published Orchard", accent_color="#14532d"),
    )
    assert (await read(fixture, second)).display_name == "Published Orchard"
    with fixture.migration_engine.begin() as database:
        assert (
            database.scalar(
                text("SELECT count(*) FROM app.tenant_memberships WHERE user_id=:actor"),
                {"actor": actor.id},
            )
            == 0
        )
        assert (
            database.scalar(
                text("SELECT display_name FROM app.tenant_settings WHERE tenant_id=:tenant"),
                {"tenant": first},
            )
            == "Synthetic A"
        )


async def test_customer_tenant_admin_and_other_management_scope_cannot_publish(management_db):
    fixture = management_db
    tenant, foreign = fixture.tenants
    actor = fixture.users[0]  # Existing tenant administrator, no publication capability.
    with pytest.raises(platform_management.ManagementDenied):
        await write(fixture, actor, tenant, command())
    enroll(fixture, actor, capability="configuration_publish", tenant=foreign)
    with pytest.raises(platform_management.ManagementDenied):
        await write(fixture, actor, tenant, command())
    enroll(fixture, actor, capability="configuration_publish")  # Platform is not exact tenant.
    with pytest.raises(platform_management.ManagementDenied):
        await write(fixture, actor, tenant, command())


async def test_publication_cas_concurrent_replay_and_unpublish_never_resurrect(management_db):
    fixture, tenant, actor = management_db, management_db.tenants[0], management_db.users[2]
    enroll(fixture, actor, capability="configuration_publish", tenant=tenant)
    value = command()
    results = await asyncio.gather(*(write(fixture, actor, tenant, value) for _ in range(2)))
    assert results[0] == results[1] and results[0].revision == 1
    with pytest.raises(platform_management.ManagementConflict):
        await write(fixture, actor, tenant, command())
    changed = value.model_copy(update={"payload": payload(display_name="Changed request")})
    with pytest.raises(platform_management.ManagementConflict):
        await write(fixture, actor, tenant, changed)
    # Inspect the raw kernel error inside a rollback-only savepoint, before
    # management_context translates SQLSTATE40001 into its public conflict type.
    async with publisher(fixture, actor, tenant) as context:
        for rejected in (command(), changed):
            with pytest.raises(DBAPIError) as raw:
                async with context.session.begin_nested():
                    await brand.publish(context, tenant, rejected)
            assert raw.value.orig.sqlstate == "40001"
    await write(fixture, actor, tenant, command(expected=1, published=False))
    assert (
        await write(fixture, actor, tenant, value)
    ).revision == 1  # Receipt only, not a head rewrite.
    with pytest.raises(DBAPIError):
        await read(fixture, tenant)
    with fixture.migration_engine.begin() as database:
        assert (
            database.scalar(
                text("SELECT revision FROM app.public_brand_heads WHERE tenant_id=:tenant"),
                {"tenant": tenant},
            )
            == 2
        )
        assert (
            database.scalar(
                text("SELECT count(*) FROM app.public_brand_publications WHERE tenant_id=:tenant"),
                {"tenant": tenant},
            )
            == 2
        )


async def test_concurrent_distinct_publication_requests_have_exactly_one_cas_winner(management_db):
    fixture, tenant, actor = management_db, management_db.tenants[0], management_db.users[2]
    enroll(fixture, actor, capability="configuration_publish", tenant=tenant)
    commands = [command(display_name=name) for name in ("Published Harbor", "Published Orchard")]
    assert commands[0].request_id != commands[1].request_id
    results = await asyncio.gather(
        *(write(fixture, actor, tenant, value) for value in commands), return_exceptions=True
    )
    winners = [
        (index, value)
        for index, value in enumerate(results)
        if isinstance(value, brand.PublicationView)
    ]
    conflicts = [
        value for value in results if isinstance(value, platform_management.ManagementConflict)
    ]
    assert len(winners) == len(conflicts) == 1
    index, winner = winners[0]
    assert winner.revision == 1
    assert await write(fixture, actor, tenant, commands[index]) == winner
    with fixture.migration_engine.connect() as database:
        row = database.execute(
            text(
                "SELECT h.revision,p.request_id,p.actor_id FROM app.public_brand_heads h "
                "JOIN app.public_brand_publications p ON(p.tenant_id,p.revision)=(h.tenant_id,h.revision) "
                "WHERE h.tenant_id=:tenant"
            ),
            {"tenant": tenant},
        ).one()
        assert tuple(row) == (1, commands[index].request_id, actor.id)
        assert (
            database.scalar(
                text("SELECT count(*) FROM app.public_brand_publications WHERE tenant_id=:tenant"),
                {"tenant": tenant},
            )
            == 1
        )


async def test_private_auth_binding_rechecks_policy_lifecycle_and_available_method(management_db):
    fixture, tenant, actor = management_db, management_db.tenants[0], management_db.users[2]
    enroll(fixture, actor, capability="configuration_publish", tenant=tenant)
    await write(fixture, actor, tenant, command(enrollment_mode="closed"))
    old = await auth(fixture, tenant)
    assert old.purpose == "login" and old.enrollment_mode == "closed"
    with pytest.raises(brand.BrandUnavailable):
        await auth(fixture, tenant, purpose="register")
    for method in ("email_password", "google", "phone"):
        with pytest.raises(brand.BrandUnavailable):
            await auth(fixture, tenant, method=method)
    await write(fixture, actor, tenant, command(expected=1, enrollment_mode="open_customer"))
    async with session_scope(fixture.factory) as session, session.begin():
        with pytest.raises(brand.BrandChanged):
            await brand.revalidate_auth_binding(session, old)
    current = await auth(fixture, tenant, purpose="register")
    assert (
        current.tenant_id == tenant and current.policy_revision == current.publication_revision == 2
    )
    with fixture.migration_engine.begin() as database:
        database.execute(
            text("UPDATE app.tenants SET status='suspended' WHERE id=:tenant"), {"tenant": tenant}
        )
    with pytest.raises(DBAPIError):
        await read(fixture, tenant)
    with pytest.raises(brand.BrandUnavailable):
        await auth(fixture, tenant)


async def test_sql_private_storage_and_helpers_stay_closed_and_payload_validation_is_authoritative(
    management_db,
):
    fixture, tenant, actor = management_db, management_db.tenants[0], management_db.users[2]
    enroll(fixture, actor, capability="configuration_publish", tenant=tenant)
    await write(fixture, actor, tenant, command())
    async with session_scope(fixture.factory) as session, session.begin():
        for table in ("public_brand_publications", "public_brand_heads"):
            row = (
                await session.execute(
                    text(
                        "SELECT has_table_privilege(current_user,:name,'SELECT'),has_table_privilege(current_user,:name,'INSERT'),has_table_privilege(current_user,:name,'UPDATE'),has_table_privilege(current_user,:name,'DELETE'),relrowsecurity,relforcerowsecurity FROM pg_class WHERE oid=CAST(:name AS regclass)"
                    ),
                    {"name": "app." + table},
                )
            ).one()
            assert tuple(row) == (False, False, False, False, True, True)
        for function in (
            "public_brand_validate(jsonb)",
            "public_brand_contrast(text,text)",
            "public_brand_method(text)",
            "public_brand_immutable()",
        ):
            assert not await session.scalar(
                text("SELECT has_function_privilege(current_user,:name,'EXECUTE')"),
                {"name": "app." + function},
            )
    for changes in (
        {"logo_asset": "https://foreign.invalid/logo.svg"},
        {"logo_revision": True},
        {"logo_revision": 1.0},
        {"logo_revision": 2},
        {"text_color": "#f6f8fb"},
        {"allowed_methods": ["unreleased_method"]},
        {"issuer": "foreign"},
        {"display_name": "<svg>"},
        {"privacy_path": "//foreign.invalid"},
    ):
        with pytest.raises(DBAPIError) as failure:
            async with publisher(fixture, actor, tenant) as context:
                await context.session.scalar(
                    text(
                        "SELECT app.public_brand_publish(:tenant,1,:request,true,CAST(:payload AS jsonb))"
                    ),
                    {
                        "tenant": tenant,
                        "request": uuid4(),
                        "payload": json.dumps({**payload().model_dump(mode="json"), **changes}),
                    },
                )
        assert failure.value.orig.sqlstate == "23514"


async def test_revoked_publication_capability_cannot_reuse_old_receipt(management_db):
    fixture, tenant, actor = management_db, management_db.tenants[0], management_db.users[2]
    grant = enroll(fixture, actor, capability="configuration_publish", tenant=tenant)
    value = command()
    await write(fixture, actor, tenant, value)
    manual(fixture, "revoke", {"grant_id": grant["grant_id"], "expected_revision": 1})
    with pytest.raises(platform_management.ManagementDenied):
        await write(fixture, actor, tenant, value)


@pytest.mark.parametrize("reader_kind", ["public", "register"])
async def test_newly_visible_first_publication_fences_unpublish_until_reader_commits(
    management_db, reader_kind
):
    fixture, tenant, actor = management_db, management_db.tenants[0], management_db.users[2]
    enroll(fixture, actor, capability="configuration_publish", tenant=tenant)
    slug = "qa-" + tenant.hex

    async def selected(session):
        if reader_kind == "public":
            return await brand.public_read(session, slug)
        return await brand.resolve_auth_binding(session, slug, "username_password", "register")

    async def reader(captured, entered, release):
        async with session_scope(fixture.factory) as session, session.begin():
            captured["reader_pid"] = await session.scalar(text("SELECT pg_backend_pid()"))
            # Start the restricted transaction before any head exists. Its first
            # missing-entry observation grants no authority and rolls back only
            # this savepoint; a later statement must fence the head it observes.
            with pytest.raises(DBAPIError if reader_kind == "public" else brand.BrandUnavailable):
                async with session.begin_nested():
                    await selected(session)
            await write(fixture, actor, tenant, command(enrollment_mode="open_customer"))
            captured["view"] = await selected(session)
            entered.set()
            await release.wait()

    async def unpublish(captured, attempting):
        async with publisher(fixture, actor, tenant) as context:
            captured["waiting_pid"] = await context.session.scalar(text("SELECT pg_backend_pid()"))
            attempting.set()
            captured["unpublished"] = await brand.publish(
                context, tenant, command(expected=1, published=False)
            )

    captured = await run_fenced_read(reader, unpublish, fixture.migration_engine)
    view = captured["view"]
    assert (view.revision if reader_kind == "public" else view.publication_revision) == 1
    assert captured["unpublished"].revision == 2 and not captured["unpublished"].published
    with pytest.raises(DBAPIError):
        await read(fixture, tenant)
    with pytest.raises(brand.BrandUnavailable):
        await auth(fixture, tenant, purpose="register")
