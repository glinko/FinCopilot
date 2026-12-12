"""Manual membership reconciliation around the existing isolated full SQL restore.

Only the parent's nonce-owned synthetic runner/DB is accepted. The operator's
private record survives outside the SQL dump. This is not an automatic product
revocation journal or a production recovery procedure.
"""

import asyncio
import hashlib
import json
import os
import re
import stat
import sys
from pathlib import Path
from uuid import UUID

from fincopilot_api import tenant_members
from fincopilot_api.database import create_database, session_scope
from fincopilot_api.identity import Principal
from fincopilot_api.settings import load_migration_settings, load_settings
from fincopilot_api.tenancy import TenantAccessDenied, verified_tenant_transaction
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.exc import DBAPIError
from sqlalchemy.ext.asyncio import async_sessionmaker

ROOT = Path("/tmp/p231-membership-restore")
TENANT = UUID("23100000-0000-4000-8000-000000000001")
ADMIN = UUID("23100000-0000-4000-8000-000000000002")
REVOKED = UUID("23100000-0000-4000-8000-000000000003")
REQUEST = UUID("23100000-0000-4000-8000-000000000004")
STAGES = {"prepare", "revoke", "reconcile", "verify"}


def directory() -> None:
    value = ROOT.lstat()
    assert stat.S_ISDIR(value.st_mode) and not ROOT.is_symlink()
    assert stat.S_IMODE(value.st_mode) == 0o700 and value.st_uid == os.getuid()


def write_record(name, value) -> None:
    directory()
    assert name in {"before", "latest", "reconciled"}
    descriptor = os.open(
        ROOT / (name + ".json"),
        os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW,
        0o600,
    )
    with os.fdopen(descriptor, "w", encoding="utf-8") as output:
        json.dump(value, output, sort_keys=True)
        output.flush()
        os.fsync(output.fileno())


def read_record(name):
    directory()
    assert name in {"before", "latest", "reconciled"}
    path = ROOT / (name + ".json")
    value = path.lstat()
    assert stat.S_ISREG(value.st_mode) and not path.is_symlink()
    assert stat.S_IMODE(value.st_mode) == 0o600 and value.st_uid == os.getuid()
    assert value.st_size <= 10000
    return json.loads(path.read_text(encoding="utf-8"))


def ownership_digest(db):
    """Only compare existing unrelated ownership coordinates, not bank payloads."""
    rows = db.execute(
        text("SELECT id,tenant_id,owner_user_id FROM app.workspaces ORDER BY id")
    ).all()
    assert rows, "Existing full-restore fixture must supply real unrelated ownership"
    assert all(row[1] != TENANT for row in rows)
    return hashlib.sha256(json.dumps([list(row) for row in rows], default=str).encode()).hexdigest()


def snapshot(db, user):
    row = (
        db.execute(
            text(
                "SELECT id,tenant_id,user_id,role,status,version FROM app.tenant_memberships "
                "WHERE tenant_id=:tenant AND user_id=:user"
            ),
            {"tenant": TENANT, "user": user},
        )
        .mappings()
        .one()
    )
    return {
        "id": str(row["id"]),
        "tenant_id": str(row["tenant_id"]),
        "user_id": str(row["user_id"]),
        "role": row["role"],
        "active": row["status"] == "active",
        "version": row["version"],
    }


def public(member):
    return {key: value for key, value in member.items() if key != "id"}


async def prepare(owner, factory, settings):
    ROOT.mkdir(mode=0o700)
    directory()
    with owner.begin() as db:
        assert (
            db.scalar(
                text("SELECT count(*) FROM app.users WHERE id IN(:admin,:revoked)"),
                {"admin": ADMIN, "revoked": REVOKED},
            )
            == 0
        )
        db.execute(
            text(
                "INSERT INTO app.tenants(id,slug,display_name) "
                "VALUES(:tenant,'p231-owned-restore','Synthetic member restore')"
            ),
            {"tenant": TENANT},
        )
        db.execute(
            text(
                "INSERT INTO app.tenant_settings(tenant_id,display_name) "
                "VALUES(:tenant,'Synthetic member restore')"
            ),
            {"tenant": TENANT},
        )
        for user, subject in ((ADMIN, "p231-restore-admin"), (REVOKED, "p231-restore-revoked")):
            db.execute(
                text(
                    "INSERT INTO app.users(id,oidc_issuer,oidc_subject) VALUES(:user,:issuer,:subject)"
                ),
                {"user": user, "issuer": settings.oidc_issuer, "subject": subject},
            )
            db.execute(
                text(
                    "INSERT INTO app.tenant_memberships(tenant_id,user_id,role) "
                    "VALUES(:tenant,:user,'tenant_admin')"
                ),
                {"tenant": TENANT, "user": user},
            )
        before = {
            "instance_id": settings.instance_id,
            "tenant_id": str(TENANT),
            "tenant_version": db.scalar(
                text("SELECT version FROM app.tenants WHERE id=:id"), {"id": TENANT}
            ),
            "admin": snapshot(db, ADMIN),
            "target": snapshot(db, REVOKED),
            "unrelated_ownership": ownership_digest(db),
        }
        assert before["admin"]["version"] == before["target"]["version"] == 1
    # A real pre-dump positive establishes that the restored administrator would
    # have administrative access if manual reconciliation were omitted.
    async with verified_tenant_transaction(
        factory, Principal(id=REVOKED, email=None), TENANT
    ) as context:
        page = await tenant_members.read_members(context)
        assert {item.user_id for item in page.items} == {ADMIN, REVOKED}
        assert all(item.role == "tenant_admin" and item.active for item in page.items)
    write_record("before", before)


async def revoke(owner, factory, settings):
    before = read_record("before")
    assert before["instance_id"] == settings.instance_id and before["tenant_id"] == str(TENANT)
    payload = {
        "tenant_version": before["tenant_version"],
        "membership_version": before["admin"]["version"],
        "user_id": str(REVOKED),
        "expected_version": before["target"]["version"],
        "role": "tenant_user",
        "active": False,
        "idempotency_key": str(REQUEST),
    }
    async with session_scope(factory) as session, session.begin():
        await session.execute(
            text("SELECT set_config('fincopilot.user_id',:id,true)"), {"id": str(ADMIN)}
        )
        await session.execute(
            text("SELECT set_config('fincopilot.tenant_id',:id,true)"), {"id": str(TENANT)}
        )
        actual = await session.scalar(
            text("SELECT app.tenant_members_change(CAST(:value AS jsonb))"),
            {"value": json.dumps(payload)},
        )
    assert actual == {
        **public(before["target"]),
        "role": "tenant_user",
        "active": False,
        "version": 2,
    }
    with owner.begin() as db:
        observed = snapshot(db, REVOKED)
        assert public(observed) == actual and observed["id"] == before["target"]["id"]
        assert snapshot(db, ADMIN) == before["admin"]
        assert ownership_digest(db) == before["unrelated_ownership"]
    # This operator-verified current decision remains outside the SQL dump. Its
    # private ownership/custody, not an audit row restored from that dump, is the
    # authority for the downward-only repair in the next explicit operator phase.
    write_record("latest", {"instance_id": settings.instance_id, "target": observed})


async def reconcile(owner, factory, settings):
    del factory
    before, latest = read_record("before"), read_record("latest")
    assert before["instance_id"] == latest["instance_id"] == settings.instance_id
    assert latest["target"] == {
        **before["target"],
        "role": "tenant_user",
        "active": False,
        "version": 2,
    }
    with owner.begin() as db:
        restored = snapshot(db, REVOKED)
        assert restored == before["target"]  # actual old SQL dump restored the live admin
        assert snapshot(db, ADMIN) == before["admin"]
        assert (
            db.scalar(
                text("SELECT count(*) FROM app.tenant_member_changes WHERE tenant_id=:tenant"),
                {"tenant": TENANT},
            )
            == 0
        )
        goal = max(restored["version"], latest["target"]["version"]) + 1
        assert goal == 3
        # The accepted immutable trigger always assigns OLD.version+1. Preserve
        # that trigger and repeat the downward-only operator update twice; do
        # not disable it or assign an invented version over restored evidence.
        current = restored
        for _ in range(goal - restored["version"]):
            db.execute(
                text(
                    "UPDATE app.tenant_memberships SET role='tenant_user',status='revoked' "
                    "WHERE tenant_id=:tenant AND user_id=:user AND id=:membership"
                ),
                {"tenant": TENANT, "user": REVOKED, "membership": UUID(restored["id"])},
            )
            changed = snapshot(db, REVOKED)
            assert changed == {
                **current,
                "role": "tenant_user",
                "active": False,
                "version": current["version"] + 1,
            }
            current = changed
        assert current["version"] == goal > latest["target"]["version"]
        assert snapshot(db, ADMIN) == before["admin"]
        assert ownership_digest(db) == before["unrelated_ownership"]
    write_record("reconciled", {"instance_id": settings.instance_id, "target": current})


async def verify(owner, factory, settings):
    before, latest, repaired = (read_record(name) for name in ("before", "latest", "reconciled"))
    assert (
        before["instance_id"]
        == latest["instance_id"]
        == repaired["instance_id"]
        == settings.instance_id
    )
    with owner.begin() as db:
        assert snapshot(db, REVOKED) == repaired["target"]
        assert snapshot(db, ADMIN) == before["admin"]
        assert ownership_digest(db) == before["unrelated_ownership"]
        assert (
            repaired["target"]["version"]
            > latest["target"]["version"]
            > before["target"]["version"]
        )
    try:
        async with verified_tenant_transaction(factory, Principal(id=REVOKED, email=None), TENANT):
            raise AssertionError(
                "Restored revoked principal entered a current human authority context"
            )
    except TenantAccessDenied:
        pass
    # Even a raw app transaction retaining its old selected tenant and version
    # proofs cannot use the directory or the separate staff read path.
    queries = (
        (
            "SELECT app.tenant_members_read(CAST(:value AS jsonb))",
            {
                "tenant_version": before["tenant_version"],
                "membership_version": before["target"]["version"],
                "limit": 25,
                "offset": 0,
            },
        ),
        (
            "SELECT app.staff_read(CAST(:value AS jsonb))",
            {
                "kind": "accounts",
                "start": "2026-12-01",
                "end_exclusive": "2027-01-01",
                "fields": ["label"],
                "limit": 25,
                "offset": 0,
            },
        ),
    )
    for query, payload in queries:
        try:
            async with session_scope(factory) as session, session.begin():
                await session.execute(
                    text("SELECT set_config('fincopilot.user_id',:id,true)"), {"id": str(REVOKED)}
                )
                await session.execute(
                    text("SELECT set_config('fincopilot.tenant_id',:id,true)"), {"id": str(TENANT)}
                )
                await session.scalar(text(query), {"value": json.dumps(payload)})
            raise AssertionError("Restored old membership proof regained a protected read")
        except DBAPIError as error:
            assert getattr(error.orig, "sqlstate", None) == "42501"
    async with verified_tenant_transaction(
        factory, Principal(id=ADMIN, email=None), TENANT
    ) as context:
        page = await tenant_members.read_members(context)
        observed = {item.user_id: item.model_dump(mode="json") for item in page.items}
        assert observed == {ADMIN: public(before["admin"]), REVOKED: public(repaired["target"])}


async def main(stage):
    assert stage in STAGES
    settings, migration = load_settings(), load_migration_settings()
    app_url, owner_url = (
        make_url(value.get_secret_value())
        for value in (settings.database_url, migration.migration_database_url)
    )
    assert app_url.host == owner_url.host == "postgres"
    assert app_url.database == owner_url.database == "fincopilot_demo"
    assert app_url.username == "fincopilot_app" and owner_url.username == "fincopilot_migrator"
    owner = create_engine(owner_url, hide_parameters=True)
    engine = create_database(settings)
    try:
        with owner.connect() as db:
            assert tuple(
                db.execute(
                    text(
                        "SELECT environment,data_mode,project,instance_id FROM infra.environment_guard"
                    )
                ).one()
            ) == (
                "development",
                "synthetic",
                "fincopilot-dev",
                settings.instance_id,
            )
            assert tuple(
                db.execute(
                    text(
                        "SELECT current_user,rolsuper,rolcreatedb,rolcreaterole,rolreplication,rolbypassrls FROM pg_roles WHERE rolname=current_user"
                    )
                ).one()
            ) == (
                "fincopilot_migrator",
                False,
                False,
                False,
                False,
                False,
            )
        factory = async_sessionmaker(engine, expire_on_commit=False)
        await {"prepare": prepare, "revoke": revoke, "reconcile": reconcile, "verify": verify}[
            stage
        ](owner, factory, settings)
    finally:
        await engine.dispose()
        owner.dispose()


if __name__ == "__main__":
    stage = sys.argv[1] if len(sys.argv) == 2 else "invalid"
    try:
        asyncio.run(main(stage))
        print("PASS isolated membership manual restore phase=" + stage)
    except Exception as error:
        trace = error.__traceback__
        while trace is not None and trace.tb_next is not None:
            trace = trace.tb_next
        code = getattr(getattr(error, "orig", None), "sqlstate", None)
        print(
            json.dumps(
                {
                    "event": "member_restore_check_failed",
                    "stage": stage if stage in STAGES else "invalid",
                    "class": type(error).__name__,
                    "sqlstate": code
                    if isinstance(code, str) and re.fullmatch(r"[A-Z0-9]{5}", code)
                    else None,
                    "function": trace.tb_frame.f_code.co_name if trace else None,
                    "line": trace.tb_lineno if trace else None,
                }
            ),
            file=sys.stderr,
        )
        raise SystemExit(
            "Membership restore verification failed; private diagnostics suppressed"
        ) from None
