"""Actual full-dump management quarantine, only in the nonce-owned test runner.

prepare -> dump -> revoke -> SQL restore -> restored -> ordinary privacy replay
-> verify. Private observations stay outside the SQL dump; none authorize grant
reactivation. No public/runtime management enrollment or exposure is performed.
"""

import asyncio
import json
import os
import re
import stat
import sys
from datetime import datetime, timedelta
from pathlib import Path
from uuid import UUID

from fincopilot_api import platform_management
from fincopilot_api.database import create_database, session_scope
from fincopilot_api.identity import Principal
from fincopilot_api.identity_enrollment import ManagementScope
from fincopilot_api.settings import load_migration_settings, load_settings
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import async_sessionmaker

ROOT = Path("/tmp/p238-management-restore")
USER = UUID("23800000-0000-4000-8000-000000000001")
STATS_TENANT = UUID("23500000-0000-4000-8000-000000000002")
SCOPE = {"capability": "registry_read", "scope_kind": "platform", "tenant_id": None}
STAGES = {"prepare", "revoke", "restored", "verify"}


def private_directory():
    info = ROOT.lstat()
    assert stat.S_ISDIR(info.st_mode) and not ROOT.is_symlink()
    assert stat.S_IMODE(info.st_mode) == 0o700 and info.st_uid == os.getuid()


def write_record(name, value):
    assert name in {"before", "latest", "restored"}
    private_directory()
    descriptor = os.open(
        ROOT / (name + ".json"), os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600
    )
    with os.fdopen(descriptor, "w", encoding="utf-8") as output:
        json.dump(value, output)
        output.flush()
        os.fsync(output.fileno())


def read_record(name):
    assert name in {"before", "latest", "restored"}
    private_directory()
    path = ROOT / (name + ".json")
    info = path.lstat()
    assert stat.S_ISREG(info.st_mode) and not path.is_symlink()
    assert stat.S_IMODE(info.st_mode) == 0o600 and info.st_uid == os.getuid()
    assert info.st_size <= 4096
    return json.loads(path.read_text(encoding="utf-8"))


async def current(factory):
    async with session_scope(factory) as session, session.begin():
        async with platform_management.management_context(
            session, Principal(id=USER, email=None), ManagementScope.model_validate(SCOPE)
        ) as context:
            return platform_management.read_context(context).model_dump(mode="json")


def observed(owner, identifier):
    with owner.connect() as db:
        row = db.execute(
            text(
                "SELECT id,user_id,revision,status FROM app.platform_management_grants WHERE id=CAST(:id AS uuid)"
            ),
            {"id": identifier},
        ).one()
    assert row[1] == USER
    return {"grant_id": str(row[0]), "revision": row[2], "status": row[3]}


INCIDENT_TENANT = UUID("23600000-0000-4000-8000-000000000001")


def prepare_incident(db):
    db.execute(
        text(
            "INSERT INTO app.tenants(id,slug,display_name,status) VALUES(:t,'qa-restore-236','Incident restore','suspended')"
        ),
        {"t": INCIDENT_TENANT},
    )
    for cap in ("finding_read", "finding_write"):
        db.scalar(
            text("SELECT app.operations_enroll(CAST(:p AS jsonb))"),
            {
                "p": json.dumps(
                    {
                        "user_id": str(USER),
                        "capability": cap,
                        "scope_kind": "tenant",
                        "tenant_id": str(INCIDENT_TENANT),
                        "expected_revision": 0,
                    }
                )
            },
        )


async def record_incident(factory):
    async with session_scope(factory) as session, session.begin():
        async with platform_management.management_context(
            session, Principal(id=USER, email=None), ManagementScope.model_validate(SCOPE)
        ):

            async def perform(**params):
                return await session.scalar(
                    text("SELECT app.incident_queue(CAST(:value AS jsonb))"),
                    {"value": json.dumps({"tenant_id": str(INCIDENT_TENANT), **params})},
                )

            result = await perform()
            row = result["items"][0]
            result = await perform(
                action="acknowledge",
                code=row["code"],
                proof=row["proof"],
                expected_revision=row["revision"],
            )
            row = result["items"][0]
            due = (datetime.fromisoformat(result["server_now"]) + timedelta(hours=1)).isoformat()
            result = await perform(
                action="remind",
                code=row["code"],
                proof=row["proof"],
                expected_revision=row["revision"],
                due_at=due,
            )
            assert result["items"][0]["due_at"]


def assert_incident(db, active):
    params = {"u": USER, "issue": str(INCIDENT_TENANT)}
    assert db.scalar(
        text("SELECT count(*) FROM app.incident_due WHERE issue=:issue AND actor=:u"), params
    ) == int(active)
    assert (
        db.scalar(
            text(
                "SELECT count(*) FROM app.incident_history WHERE issue=:issue AND action='acknowledge'"
            ),
            params,
        )
        == 1
    )
    assert db.scalar(
        text(
            "SELECT count(*) FROM app.operations_grants WHERE tenant_id=CAST(:issue AS uuid) AND user_id=:u AND status='active'"
        ),
        params,
    ) == (2 if active else 0)


def prepare_statistics(db):
    db.execute(
        text(
            "INSERT INTO app.tenants(id,slug,display_name) VALUES(:t,'qa-restore-235','Synthetic restore')"
        ),
        {"t": STATS_TENANT},
    )
    db.scalar(
        text("SELECT app.operations_enroll(CAST(:value AS jsonb))"),
        {
            "value": json.dumps(
                {
                    "user_id": str(USER),
                    "capability": "statistics_read",
                    "scope_kind": "tenant",
                    "tenant_id": str(STATS_TENANT),
                    "expected_revision": 0,
                }
            )
        },
    )
    rows = [
        dict(
            client=str(UUID(int=n)),
            kind="customer",
            permitted=True,
            prior=True,
            previous=True,
            current=True,
            activity="week",
            onboarded=True,
            sync="fresh",
            outcome="success",
            accounts=[],
        )
        for n in range(1, 11)
    ]
    db.execute(
        text(
            "SELECT app.publish_synthetic_statistics(:t,clock_timestamp(),'complete',CAST(:rows AS jsonb))"
        ),
        {"t": STATS_TENANT, "rows": json.dumps(rows)},
    )


def assert_statistics(db, status):
    observed = db.execute(
        text("""
        SELECT g.status,s.metrics IS NOT NULL,s.as_of IS NOT NULL
        FROM app.operations_grants g JOIN app.synthetic_statistics s ON s.tenant_id=g.tenant_id
        WHERE g.user_id=:u AND g.tenant_id=:t AND g.capability='statistics_read'
        """),
        {"u": USER, "t": STATS_TENANT},
    ).one()
    assert tuple(observed) == (status, status == "active", status == "active")


async def main(stage):
    assert stage in STAGES
    settings, migration = load_settings(), load_migration_settings()
    app_url = make_url(settings.database_url.get_secret_value())
    owner_url = make_url(migration.migration_database_url.get_secret_value())
    assert app_url.host == owner_url.host == "postgres"
    assert app_url.database == owner_url.database == "fincopilot_demo"
    assert app_url.username == "fincopilot_app" and owner_url.username == "fincopilot_migrator"
    owner = create_engine(owner_url, hide_parameters=True)
    engine = create_database(settings)
    factory = async_sessionmaker(engine, expire_on_commit=False)
    try:
        with owner.connect() as db:
            assert tuple(
                db.execute(
                    text(
                        "SELECT environment,data_mode,project,instance_id FROM infra.environment_guard"
                    )
                ).one()
            ) == ("development", "synthetic", "fincopilot-dev", settings.instance_id)
            assert tuple(
                db.execute(
                    text(
                        "SELECT current_user,rolsuper,rolcreatedb,rolcreaterole,rolreplication,rolbypassrls FROM pg_roles WHERE rolname=current_user"
                    )
                ).one()
            ) == ("fincopilot_migrator", False, False, False, False, False)
        if stage == "prepare":
            ROOT.mkdir(mode=0o700)
            with owner.begin() as db:
                db.execute(
                    text(
                        "INSERT INTO app.users(id,oidc_issuer,oidc_subject) VALUES(:id,:issuer,'p238-protected-restore')"
                    ),
                    {"id": USER, "issuer": settings.oidc_issuer},
                )
                grant = db.scalar(
                    text("SELECT app.platform_management_enroll(CAST(:value AS jsonb))"),
                    {"value": json.dumps({"user_id": str(USER), **SCOPE, "expected_revision": 0})},
                )
                prepare_statistics(db)
                prepare_incident(db)
                assert_statistics(db, "active")
            await record_incident(factory)
            with owner.connect() as db:
                assert_incident(db, True)
            assert grant["revision"] == 1 and grant["status"] == "active"
            assert await current(factory) == {"grant_id": grant["grant_id"], **SCOPE, "revision": 1}
            write_record("before", {"instance_id": settings.instance_id, **grant})
        elif stage == "revoke":
            before = read_record("before")
            assert before["instance_id"] == settings.instance_id
            with owner.begin() as db:
                grant = db.scalar(
                    text("SELECT app.platform_management_revoke(CAST(:value AS jsonb))"),
                    {
                        "value": json.dumps(
                            {
                                "grant_id": before["grant_id"],
                                "expected_revision": before["revision"],
                            }
                        )
                    },
                )
                db.execute(
                    text(
                        "SELECT app.operations_revoke(jsonb_build_object('grant_id',id,'expected_revision',revision)) FROM app.operations_grants WHERE tenant_id=:t AND user_id=:u AND capability='statistics_read'"
                    ),
                    {"u": USER, "t": STATS_TENANT},
                )
                assert_statistics(db, "revoked")
                db.execute(
                    text(
                        "SELECT app.operations_revoke(jsonb_build_object('grant_id',id,'expected_revision',revision)) FROM app.operations_grants WHERE tenant_id=:t AND user_id=:u"
                    ),
                    {"t": INCIDENT_TENANT, "u": USER},
                )
                assert_incident(db, False)
            assert grant == {"grant_id": before["grant_id"], "revision": 2, "status": "revoked"}
            assert observed(owner, before["grant_id"]) == grant
            try:
                await current(factory)
                raise AssertionError("Revoked management grant remained active before restore")
            except platform_management.ManagementDenied:
                pass
            write_record("latest", {"instance_id": settings.instance_id, **grant})
        elif stage == "restored":
            before, latest = read_record("before"), read_record("latest")
            assert before["instance_id"] == latest["instance_id"] == settings.instance_id
            # Demonstrate the actual old SQL dump contains former active grant
            # state. Admission remains closed; this isolated metadata read does
            # not replace the subsequent mandatory restore quarantine.
            assert observed(owner, before["grant_id"]) == {
                key: before[key] for key in ("grant_id", "revision", "status")
            }
            with owner.connect() as db:
                assert_statistics(db, "active")
                assert_incident(db, True)
            proof = await current(factory)
            assert proof == {"grant_id": before["grant_id"], **SCOPE, "revision": 1}
            write_record("restored", {"instance_id": settings.instance_id, **proof})
        else:
            with owner.connect() as db:
                assert_statistics(db, "quarantined")
                assert_incident(db, False)
            before, latest, restored = (
                read_record(name) for name in ("before", "latest", "restored")
            )
            assert (
                before["instance_id"]
                == latest["instance_id"]
                == restored["instance_id"]
                == settings.instance_id
            )
            assert observed(owner, before["grant_id"]) == {
                "grant_id": before["grant_id"],
                "revision": 2,
                "status": "quarantined",
            }
            try:
                await current(factory)
                raise AssertionError(
                    "Old SQL restore revived management authority after privacy replay"
                )
            except platform_management.ManagementDenied:
                pass
            with owner.connect() as db:
                assert (
                    db.scalar(
                        text("SELECT count(*) FROM app.tenant_memberships WHERE user_id=:id"),
                        {"id": USER},
                    )
                    == 0
                )
                assert (
                    db.scalar(
                        text("SELECT count(*) FROM app.workspaces WHERE owner_user_id=:id"),
                        {"id": USER},
                    )
                    == 0
                )
                assert db.execute(
                    text("SELECT oidc_issuer,oidc_subject FROM app.users WHERE id=:id"),
                    {"id": USER},
                ).one() == (settings.oidc_issuer, "p238-protected-restore")
    finally:
        await engine.dispose()
        owner.dispose()


if __name__ == "__main__":
    selected = sys.argv[1] if len(sys.argv) == 2 else "invalid"
    try:
        asyncio.run(main(selected))
        print("PASS isolated management full SQL restore phase=" + selected)
    except Exception as error:
        trace = error.__traceback__
        while trace is not None and trace.tb_next is not None:
            trace = trace.tb_next
        sqlstate = getattr(getattr(error, "orig", None), "sqlstate", None)
        print(
            json.dumps(
                {
                    "event": "management_restore_check_failed",
                    "stage": selected if selected in STAGES else "invalid",
                    "class": type(error).__name__,
                    "sqlstate": sqlstate
                    if isinstance(sqlstate, str) and re.fullmatch(r"[A-Z0-9]{5}", sqlstate)
                    else None,
                    "function": trace.tb_frame.f_code.co_name if trace else None,
                    "line": trace.tb_lineno if trace else None,
                }
            ),
            file=sys.stderr,
        )
        raise SystemExit(
            "Management restore verification failed; private diagnostics suppressed"
        ) from None
