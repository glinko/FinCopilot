"""Real restricted-role metadata isolation, CAS and rollout tests; no mocked DB."""

import asyncio
from datetime import timedelta

import pytest
from fastapi import HTTPException
from fincopilot_api.authorization import tenant_transaction
from fincopilot_api.presentation import PresentationChange, preference
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from test_tenancy import tenant_db as tenant_db

pytestmark = pytest.mark.integration


@pytest.fixture
def rollout(migration_engine):
    with migration_engine.begin() as db:
        saved = (
            db.execute(text("SELECT * FROM app.presentation_rollout")).mappings().one()
        )
        db.execute(
            text(
                "UPDATE app.presentation_rollout SET modern_available=false,first_available_at=NULL"
            )
        )
    yield migration_engine
    with migration_engine.begin() as db:
        db.execute(
            text(
                "UPDATE app.presentation_rollout SET modern_available=:modern_available,first_available_at=:first_available_at,revision=:revision"
            ),
            dict(saved),
        )


async def test_principal_choice_crosses_tenant_contexts_not_principals(
    tenant_db, rollout
):
    factory, (a, b, none), (ta, tb) = tenant_db
    initial = await preference(factory, a)
    assert (
        initial.choice is None
        and initial.revision == 0
        and initial.effective_mode == "CLASSIC"
    )
    stored = await preference(
        factory, a, PresentationChange(choice="CLASSIC", expected_revision=0)
    )
    assert stored.revision == 1
    for tenant in (ta, tb):
        async with tenant_transaction(factory, a) as ctx:
            await ctx.session.execute(
                text("SELECT set_config('fincopilot.tenant_id',:tenant,true)"),
                {"tenant": str(tenant)},
            )
            result = await ctx.session.scalar(text("SELECT app.presentation_read()"))
            assert result["choice"] == "CLASSIC" and result["revision"] == 1
    for other in (b, none):
        assert (await preference(factory, other)).revision == 0
    # No tenant membership is required to edit identity-only presentation metadata.
    assert (
        await preference(
            factory, none, PresentationChange(choice="CLASSIC", expected_revision=0)
        )
    ).revision == 1


async def test_cas_concurrent_devices_and_reset_no_aba(tenant_db, rollout):
    factory, (a, _, _), _ = tenant_db
    change = PresentationChange(choice="CLASSIC", expected_revision=0)
    results = await asyncio.gather(
        preference(factory, a, change),
        preference(factory, a, change),
        return_exceptions=True,
    )
    assert sum(not isinstance(value, Exception) for value in results) == 1
    assert [
        value.status_code for value in results if isinstance(value, HTTPException)
    ] == [409]
    reset = await preference(
        factory, a, PresentationChange(choice=None, expected_revision=1)
    )
    assert reset.choice is None and reset.revision == 2
    with pytest.raises(HTTPException) as error:
        await preference(factory, a, change)
    assert error.value.status_code == 409
    assert (await preference(factory, a)).revision == 2


async def test_rollout_cutover_defaults_disable_and_reenable(tenant_db, rollout):
    factory, (a, b, _), _ = tenant_db
    with rollout.begin() as db:
        db.execute(text("SELECT app.presentation_set_availability(true)"))
        cutover = db.scalar(
            text("SELECT first_available_at FROM app.presentation_rollout")
        )
        db.execute(
            text("UPDATE app.users SET created_at=:at WHERE id=:id"),
            {"at": cutover - timedelta(seconds=1), "id": a.id},
        )
        db.execute(
            text("UPDATE app.users SET created_at=:at WHERE id=:id"),
            {"at": cutover + timedelta(seconds=1), "id": b.id},
        )
    assert (await preference(factory, a)).default_mode == "CLASSIC"
    assert (await preference(factory, b)).default_mode == "MODERN"
    modern = await preference(
        factory, a, PresentationChange(choice="MODERN", expected_revision=0)
    )
    with rollout.begin() as db:
        db.execute(text("SELECT app.presentation_set_availability(false)"))
    fallback = await preference(factory, a)
    assert fallback.choice == "MODERN" and fallback.effective_mode == "CLASSIC"
    assert (
        fallback.revision == modern.revision
        and fallback.updated_at == modern.updated_at
    )
    with pytest.raises(HTTPException) as error:
        await preference(
            factory, b, PresentationChange(choice="MODERN", expected_revision=0)
        )
    assert error.value.status_code == 409
    assert (await preference(factory, b)).revision == 0
    with rollout.begin() as db:
        db.execute(text("SELECT app.presentation_set_availability(true)"))
        assert (
            db.scalar(text("SELECT first_available_at FROM app.presentation_rollout"))
            == cutover
        )
    assert (await preference(factory, a)).effective_mode == "MODERN"


async def test_direct_tables_and_activation_denied_to_runtime(tenant_db, rollout):
    factory, (a, _, _), _ = tenant_db
    for sql in (
        "SELECT * FROM app.presentation_preferences",
        "SELECT * FROM app.presentation_rollout",
        "SELECT app.presentation_set_availability(true)",
    ):
        with pytest.raises(DBAPIError) as error:
            async with tenant_transaction(factory, a) as ctx:
                await ctx.session.execute(text(sql))
        assert error.value.orig.sqlstate == "42501"
    with rollout.begin() as db:
        rows = db.execute(
            text(
                "SELECT relrowsecurity,relforcerowsecurity FROM pg_class WHERE oid IN('app.presentation_preferences'::regclass,'app.presentation_rollout'::regclass)"
            )
        ).all()
        assert len(rows) == 2 and all(tuple(row) == (True, True) for row in rows)
        if db.scalar(
            text(
                "SELECT EXISTS(SELECT 1 FROM pg_roles WHERE rolname='fincopilot_worker')"
            )
        ):
            for signature in (
                "presentation_read()",
                "presentation_write(text,integer)",
                "presentation_set_availability(boolean)",
            ):
                assert not db.scalar(
                    text(
                        "SELECT has_function_privilege('fincopilot_worker',:signature,'EXECUTE')"
                    ),
                    {"signature": "app." + signature},
                )
            for table in ("presentation_preferences", "presentation_rollout"):
                assert not db.scalar(
                    text(
                        "SELECT has_table_privilege('fincopilot_worker',:table,'SELECT')"
                    ),
                    {"table": "app." + table},
                )


async def test_no_actor_denied_and_no_financial_mutation(tenant_db, rollout):
    factory, (a, _, _), _ = tenant_db
    with rollout.begin() as db:
        before = db.scalar(
            text(
                "SELECT md5(coalesce(jsonb_agg(to_jsonb(t) ORDER BY id)::text,'[]')) FROM app.tenant_memberships t"
            )
        )
    async with factory() as db:
        with pytest.raises(DBAPIError) as error:
            async with db.begin():
                await db.execute(text("SELECT app.presentation_read()"))
        assert error.value.orig.sqlstate == "42501"
    await preference(
        factory, a, PresentationChange(choice="CLASSIC", expected_revision=0)
    )
    with rollout.begin() as db:
        after = db.scalar(
            text(
                "SELECT md5(coalesce(jsonb_agg(to_jsonb(t) ORDER BY id)::text,'[]')) FROM app.tenant_memberships t"
            )
        )
    assert before == after
