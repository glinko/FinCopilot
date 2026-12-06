#!/usr/bin/env python3
"""Encrypted owned SFTP backups; no credentials or document content in output."""

import argparse
import hashlib
import json
import os
import shlex
import subprocess
import tempfile
import tarfile
import importlib.util
import secrets
import re
import copy
import socket
from datetime import datetime, timezone
from pathlib import Path

CLIENT = Path("/srv/fincopilot/review-backup-client")
REPOSITORY = "sftp:fincopilot-backup@192.168.88.10:/data/repository"


def file_hash(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def run_restic(*args, timeout=180):
    if CLIENT.is_symlink() or CLIENT.stat().st_uid != os.getuid() or CLIENT.stat().st_mode & 0o077:
        raise ValueError("Unsafe backup client directory")
    for name in ["restic-password", "id_ed25519", "known_hosts"]:
        path = CLIENT / name
        if path.is_symlink() or not path.is_file() or path.stat().st_mode & 0o077:
            raise ValueError("Unsafe backup client credentials/pins")
    ssh = shlex.join(
        [
            "ssh",
            "-F",
            "/dev/null",
            "-i",
            str(CLIENT / "id_ed25519"),
            "-o",
            "BatchMode=yes",
            "-o",
            "IdentitiesOnly=yes",
            "-o",
            "StrictHostKeyChecking=yes",
            "-o",
            "UserKnownHostsFile=" + str(CLIENT / "known_hosts"),
            "-s",
            "fincopilot-backup@192.168.88.10",
            "sftp",
        ]
    )
    command = [
        "restic",
        "--no-cache",
        "-r",
        REPOSITORY,
        "--password-file",
        str(CLIENT / "restic-password"),
        "-o",
        "sftp.command=" + ssh,
        *args,
    ]
    result = subprocess.run(
        command,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        timeout=timeout,
        env={"PATH": os.environ["PATH"], "HOME": os.environ["HOME"]},
        text=True,
    )
    if result.returncode:
        raise ValueError("Backup operation failed; private diagnostics suppressed")
    return result.stdout


def publish_and_verify(packet: Path, restored: Path, tag: str):
    if tag not in {"verification", "review", "daily"} or packet.is_symlink():
        raise ValueError("Unexpected owned backup target")
    files = {}
    for path in packet.iterdir():
        if not path.is_file() or path.is_symlink() or path.name == "manifest.json":
            raise ValueError("Unsafe recovery packet")
        files[path.name] = file_hash(path)
    (packet / "manifest.json").write_text(json.dumps({"schema_version": 1, "files": files}))
    (packet / "manifest.json").chmod(0o600)
    output = run_restic(
        "backup",
        "--json",
        "--one-file-system",
        "--tag",
        "fincopilot-review",
        "--tag",
        tag,
        str(packet),
    )
    summary = [json.loads(line) for line in output.splitlines() if line.strip()]
    identifier = next(
        item["snapshot_id"] for item in summary if item.get("message_type") == "summary"
    )
    run_restic("restore", identifier, "--target", str(restored), "--include", str(packet))
    recovered = restored / packet.relative_to("/")
    if recovered.is_symlink():
        raise ValueError("Unsafe restored recovery root")
    manifest = json.loads((recovered / "manifest.json").read_text())
    if manifest != {"schema_version": 1, "files": files}:
        raise ValueError("Recovery manifest differs")
    for name, digest in files.items():
        path = recovered / name
        if path.is_symlink() or file_hash(path) != digest:
            raise ValueError("Recovered content integrity mismatch")
    return {"snapshot_id": identifier, "files_verified": len(files), "recovered": str(recovered)}


def module(name):
    spec = importlib.util.spec_from_file_location(name, Path(__file__).with_name(name + ".py"))
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


def fingerprint(compose, database, schemas):
    if database not in {"fincopilot_review", "keycloak_dev"} or any(
        s not in {"app", "infra", "public"} for s in schemas
    ):
        raise ValueError("Unexpected review database/schema")

    def sql(command):
        return compose(
            "exec",
            "-T",
            "postgres",
            "psql",
            "-U",
            "fincopilot_admin",
            "-d",
            database,
            "-XAtqc",
            command,
        ).strip()

    tables = sql(
        "SELECT schemaname||'.'||tablename FROM pg_tables WHERE schemaname IN ("
        + ",".join("'" + s + "'" for s in schemas)
        + ") ORDER BY 1"
    ).splitlines()
    parts = []
    for table in tables:
        if not re.fullmatch(r"(app|infra|public)\.[a-zA-Z0-9_]+", table):
            raise ValueError("Unexpected relation name")
        qualified = ".".join('"' + part + '"' for part in table.split("."))
        parts.append(
            "SELECT '"
            + table
            + "' AS name,count(*)||':'||encode(sha256(convert_to(COALESCE(jsonb_agg(to_jsonb(x) ORDER BY to_jsonb(x)::text)::text,'[]'),'UTF8')),'hex') AS fingerprint FROM "
            + qualified
            + " x"
        )
    # One bounded server query avoids hundreds of Compose/psql process launches
    # while preserving the exact same per-table count and content hashes.
    result = (
        json.loads(
            sql(
                "SELECT COALESCE(jsonb_object_agg(name,fingerprint)::text,'{}') FROM ("
                + " UNION ALL ".join(parts)
                + ") x"
            )
        )
        if parts
        else {}
    )
    schema_set = ",".join("'" + s + "'" for s in schemas)
    metadata = {
        "owners": sql(
            "SELECT COALESCE(jsonb_agg(jsonb_build_array(schemaname,tablename,tableowner) ORDER BY schemaname,tablename)::text,'[]') FROM pg_tables WHERE schemaname IN ("
            + schema_set
            + ")"
        ),
        "rls": sql(
            "SELECT COALESCE(jsonb_agg(jsonb_build_array(n.nspname,c.relname,c.relrowsecurity,c.relforcerowsecurity) ORDER BY n.nspname,c.relname)::text,'[]') FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace WHERE c.relkind='r' AND n.nspname IN ("
            + schema_set
            + ")"
        ),
        "table_acl": sql(
            "SELECT COALESCE(jsonb_agg(jsonb_build_array(table_schema,table_name,grantee,privilege_type) ORDER BY table_schema,table_name,grantee,privilege_type)::text,'[]') FROM information_schema.table_privileges WHERE table_schema IN ("
            + schema_set
            + ")"
        ),
        # pg_dump reparses policy expressions, flattening associative AND nodes.
        # PostgreSQL's own pretty deparser preserves semantic grouping while
        # removing that irrelevant representation difference; never strip parentheses.
        "policies": sql(
            "SELECT COALESCE(jsonb_agg(to_jsonb(x) ORDER BY schemaname,tablename,policyname)::text,'[]') FROM (SELECT n.nspname AS schemaname,c.relname AS tablename,p.polname AS policyname,p.polpermissive,p.polcmd,ARRAY(SELECT pg_get_userbyid(r) FROM unnest(p.polroles) r ORDER BY 1) AS roles,pg_get_expr(p.polqual,p.polrelid,true) AS qual,pg_get_expr(p.polwithcheck,p.polrelid,true) AS with_check FROM pg_policy p JOIN pg_class c ON c.oid=p.polrelid JOIN pg_namespace n ON n.oid=c.relnamespace WHERE n.nspname IN ("
            + schema_set
            + ")) x"
        ),
        "database_owner": sql(
            "SELECT pg_get_userbyid(datdba) FROM pg_database WHERE datname=current_database()"
        ),
    }
    return {"data": result, "security": metadata}


def financial_scope_proof(compose, fixture):
    """Compare actual scoped account identities; demo inventory is not fixed at two."""
    from uuid import UUID, uuid4

    actor = str(UUID(fixture["accounts"]["review-administrator"]["user_id"]))
    tenant = str(UUID(fixture["tenant_id"]))
    query = (
        "BEGIN; SET LOCAL ROLE fincopilot_app;"
        "SELECT set_config('fincopilot.user_id','" + actor + "',true);"
        "SELECT * FROM app.verify_tenant('" + tenant + "');"
        "SELECT set_config('fincopilot.tenant_id','" + tenant + "',true);"
        "SELECT 'owned='||count(*)||':'||encode(sha256(convert_to(COALESCE("
        "jsonb_agg(id ORDER BY id)::text,'[]'),'UTF8')),'hex') FROM app.accounts;"
        "SELECT set_config('fincopilot.tenant_id','" + str(uuid4()) + "',true);"
        "SELECT 'foreign='||count(*) FROM app.accounts; ROLLBACK;"
    )
    rows = compose(
        "exec",
        "-T",
        "postgres",
        "psql",
        "-U",
        "fincopilot_admin",
        "-d",
        "fincopilot_review",
        "-XAtqc",
        query,
    ).splitlines()
    owned = [line for line in rows if re.fullmatch(r"owned=[0-9]+:[a-f0-9]{64}", line)]
    if len(owned) != 1 or rows.count("foreign=0") != 1:
        raise ValueError("Synthetic financial isolation proof unavailable")
    return {"owned": owned[0], "foreign": 0}


def restore_database_proof(packet, expected):
    """Full owners/ACL restore into a new nonce-owned PG, never the source cluster."""
    S = module("dev-stack")
    nonce = secrets.token_hex(16)
    project = "fincopilot-review-recover-" + nonce[:12]
    with tempfile.TemporaryDirectory(prefix="db-proof-", dir=CLIENT) as directory:
        root = Path(directory)
        saved = dict(
            line.split("=", 1) for line in (packet / "review.env").read_text().splitlines()
        )
        if (
            set(saved) != S.KEYS
            or saved["APP_ENV"] != "review"
            or saved["DATA_MODE"] != "synthetic"
            or any(not re.fullmatch("[a-f0-9]{64}", saved.get(k, "")) for k in S.PASSWORDS)
        ):
            raise ValueError("Recovered credential configuration differs")
        values = {
            "APP_ENV": "review",
            "DATA_MODE": "synthetic",
            "FINCOPILOT_INSTANCE_ID": nonce,
            **{k: saved[k] for k in S.PASSWORDS},
        }
        env = root / "review.env"
        fd = os.open(env, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        with os.fdopen(fd, "w") as f:
            f.write("".join(k + "=" + v + "\n" for k, v in values.items()))
        raw = json.loads(
            S.docker(
                "compose",
                "--project-name",
                project,
                "--env-file",
                str(env),
                "-f",
                str(S.ROOT / "infrastructure/compose/backend-test.yaml"),
                "config",
                "--format",
                "json",
                values=values,
            )
        )
        init = root / "postgres-init.sh"
        init.write_text(
            (S.ROOT / "infrastructure/compose/postgres-init.sh")
            .read_text()
            .replace("fincopilot_demo", "fincopilot_review")
            .replace("'development'", "'review'")
            .replace("'fincopilot-dev'", "'fincopilot-review'")
        )
        init.chmod(0o644)
        service = copy.deepcopy(raw["services"]["postgres"])
        service["healthcheck"]["test"] = [
            part.replace("fincopilot_demo", "fincopilot_review")
            for part in service["healthcheck"]["test"]
        ]
        for mount in service["volumes"]:
            if mount.get("source", "").endswith("postgres-init.sh"):
                mount["source"] = str(init)
        config = {"services": {"postgres": service}, "networks": raw["networks"]}
        path = root / "compose.json"
        path.write_text(json.dumps(config))
        path.chmod(0o600)

        def compose(*args, timeout=120):
            return S.docker(
                "compose",
                "--project-name",
                project,
                "--env-file",
                str(env),
                "-f",
                str(path),
                *args,
                values=values,
                timeout=timeout,
            )

        def owned():
            ids = S.docker(
                "ps",
                "-aq",
                "--filter",
                "label=com.docker.compose.project=" + project,
                values=values,
            ).split()
            if len(ids) != 1:
                raise ValueError("Recovery ownership mismatch")
            item = json.loads(S.docker("inspect", *ids, values=values))[0]
            if item["Config"]["Labels"].get("cv.fincopilot.test-run") != nonce:
                raise ValueError("Recovery guard mismatch")
            return ids[0]

        try:
            compose("up", "-d", "--wait", "--wait-timeout", "120", "postgres", timeout=150)
            identifier = owned()
            for database in expected:
                archive = packet / (database + ".dump")
                if archive.is_symlink():
                    raise ValueError("Unsafe recovered archive")
                S.docker(
                    "cp", str(archive), identifier + ":/tmp/" + database + ".dump", values=values
                )
                # Only fresh disposable databases from this guarded init; no source access.
                compose("exec", "-T", "postgres", "dropdb", "-U", "fincopilot_admin", database)
                owner = "fincopilot_migrator" if database == "fincopilot_review" else "keycloak_dev"
                compose(
                    "exec",
                    "-T",
                    "postgres",
                    "createdb",
                    "-U",
                    "fincopilot_admin",
                    "-O",
                    owner,
                    database,
                )
                compose(
                    "exec",
                    "-T",
                    "postgres",
                    "pg_restore",
                    "-U",
                    "fincopilot_admin",
                    "--exit-on-error",
                    "-d",
                    database,
                    "/tmp/" + database + ".dump",
                )
                acl = "REVOKE ALL ON DATABASE " + database + " FROM PUBLIC;"
                if database == "fincopilot_review":
                    acl += "GRANT CONNECT ON DATABASE fincopilot_review TO fincopilot_app;"
                compose(
                    "exec",
                    "-T",
                    "postgres",
                    "psql",
                    "-U",
                    "fincopilot_admin",
                    "-d",
                    database,
                    "-XAtqc",
                    acl,
                )
                schemas = ["app", "infra"] if database == "fincopilot_review" else ["public"]
                actual = fingerprint(compose, database, schemas)
                if actual != expected[database]:
                    difference = {
                        "database": database,
                        "data_tables": [
                            name
                            for name in set(actual["data"]) | set(expected[database]["data"])
                            if actual["data"].get(name) != expected[database]["data"].get(name)
                        ],
                        "security_fields": {
                            name: {
                                "expected": expected[database]["security"].get(name),
                                "actual": actual["security"].get(name),
                            }
                            for name in actual["security"]
                            if actual["security"].get(name)
                            != expected[database]["security"].get(name)
                        },
                    }
                    diagnostic = CLIENT / "restore-mismatch.private.json"
                    descriptor = os.open(
                        diagnostic, os.O_CREAT | os.O_TRUNC | os.O_WRONLY | os.O_NOFOLLOW, 0o600
                    )
                    with os.fdopen(descriptor, "w") as stream:
                        json.dump(difference, stream)
                    raise ValueError("Restored database differs")
            # Real runtime-role properties and fail-closed missing collaboration context.
            checks = compose(
                "exec",
                "-T",
                "postgres",
                "psql",
                "-U",
                "fincopilot_admin",
                "-d",
                "fincopilot_review",
                "-XAtqc",
                "BEGIN; SET LOCAL ROLE fincopilot_app; SELECT current_user||':'||rolsuper||':'||rolbypassrls FROM pg_roles WHERE rolname=current_user; SELECT count(*) FROM app.feedback_notes; ROLLBACK;",
            )
            if "fincopilot_app:false:false" not in checks or "\n0\n" not in "\n" + checks + "\n":
                raise ValueError("Restored runtime role/context isolation failed")
            # Actual TCP/SCRAM login with the recovered application's password,
            # rather than merely SET ROLE through a trusted local admin socket.
            authenticated = compose(
                "exec",
                "-T",
                "postgres",
                "sh",
                "-ec",
                'PGPASSWORD="$FINCOPILOT_APP_PASSWORD" psql -h 127.0.0.1 -U fincopilot_app -d fincopilot_review -XAtqc "SELECT current_user; SELECT count(*) FROM app.feedback_notes; SELECT count(*) FROM app.accounts"',
            )
            if authenticated.strip().splitlines() != ["fincopilot_app", "0", "0"]:
                raise ValueError("Recovered runtime credentials/context failed")
            identity = compose(
                "exec",
                "-T",
                "postgres",
                "psql",
                "-U",
                "fincopilot_admin",
                "-d",
                "fincopilot_review",
                "-XAtqc",
                "SELECT m.project_id||':'||m.user_id FROM app.project_memberships m JOIN app.projects p ON p.id=m.project_id JOIN app.tenants t ON t.id=p.tenant_id WHERE m.role='administrator' AND m.status='active' AND p.status='active' AND t.status='active' ORDER BY m.project_id,m.user_id LIMIT 1",
            ).strip()
            if not re.fullmatch(r"[a-f0-9-]{36}:[a-f0-9-]{36}", identity):
                raise ValueError("Restored administrator proof identity unavailable")
            project_id, actor = identity.split(":")
            query = (
                "BEGIN; SET LOCAL ROLE fincopilot_app;"
                "SELECT set_config('fincopilot.user_id','"
                + actor
                + "',true),set_config('fincopilot.project_id','"
                + project_id
                + "',true);"
                "SELECT 'role='||app.portal_role('" + project_id + "');"
                "SELECT 'notes='||count(*) FROM app.feedback_notes WHERE project_id='"
                + project_id
                + "'; ROLLBACK;"
            )
            positive = compose(
                "exec",
                "-T",
                "postgres",
                "psql",
                "-U",
                "fincopilot_admin",
                "-d",
                "fincopilot_review",
                "-XAtqc",
                query,
            )
            expected_count = compose(
                "exec",
                "-T",
                "postgres",
                "psql",
                "-U",
                "fincopilot_admin",
                "-d",
                "fincopilot_review",
                "-XAtqc",
                "SELECT count(*) FROM app.feedback_notes WHERE project_id='" + project_id + "'",
            ).strip()
            if (
                "role=administrator" not in positive.splitlines()
                or "notes=" + expected_count not in positive.splitlines()
            ):
                raise ValueError("Restored positive project authorization differs")
            financial = False
            if (packet / "synthetic-financial-demo.private.json").exists():
                fixture = json.loads((packet / "synthetic-financial-demo.private.json").read_text())
                captured = json.loads((packet / "financial-scope.private.json").read_text())
                if financial_scope_proof(compose, fixture) != captured:
                    raise ValueError("Restored synthetic financial scope differs")
                financial = True
            return {
                "database_fingerprints_equal": True,
                "owners_acl_restored": True,
                "runtime_missing_context_denied": True,
                "runtime_project_grant_verified": True,
                "runtime_password_auth_verified": True,
                "runtime_synthetic_finance_isolation_verified": financial,
            }
        finally:
            ids = S.docker(
                "ps",
                "-aq",
                "--filter",
                "label=com.docker.compose.project=" + project,
                values=values,
            ).split()
            if ids:
                owned()
                compose("down", "--timeout", "15")


def backup_review(keep_quiesced=False, kind="review"):
    """Caller holds review operation lock. Keep writes stopped until proof succeeds."""
    if kind not in {"review", "daily"}:
        raise ValueError("Unexpected recovery purpose")
    R = module("review-stack")
    v = R.values()
    R.ownership(v)

    def compose(*args, timeout=120):
        return R.compose(*args, v=v, timeout=timeout)

    guard = compose(
        "exec",
        "-T",
        "postgres",
        "psql",
        "-U",
        "fincopilot_admin",
        "-d",
        "fincopilot_review",
        "-XAtqc",
        "SELECT environment||':'||data_mode||':'||project||':'||instance_id FROM infra.environment_guard",
    ).strip()
    if guard != "review:synthetic:fincopilot-review:" + v["FINCOPILOT_INSTANCE_ID"]:
        raise ValueError("Backup target mismatch")
    compose("stop", "--timeout", "20", "api", "web", "keycloak", timeout=75)
    success = False
    try:
        with tempfile.TemporaryDirectory(prefix="consistent-", dir=CLIENT) as directory:
            root = Path(directory)
            packet = root / "packet"
            packet.mkdir(mode=0o700)
            expected = {}
            for database, schemas in [
                ("fincopilot_review", ["app", "infra"]),
                ("keycloak_dev", ["public"]),
            ]:
                expected[database] = fingerprint(compose, database, schemas)
                argv = [
                    "sudo",
                    "-n",
                    "docker",
                    "--host",
                    "unix:///var/run/docker.sock",
                    "compose",
                    "--project-name",
                    R.PROJECT,
                    "--project-directory",
                    str(R.S.ROOT),
                    "--env-file",
                    str(R.BASE / "review.env"),
                    "-f",
                    str(R.BASE / "compose.private.json"),
                    "exec",
                    "-T",
                    "postgres",
                    "pg_dump",
                    "-U",
                    "fincopilot_admin",
                    "-Fc",
                    database,
                ]
                target = packet / (database + ".dump")
                with target.open("wb") as f:
                    result = subprocess.run(argv, stdout=f, stderr=subprocess.PIPE, timeout=120)
                target.chmod(0o600)
                if result.returncode:
                    raise ValueError("Guarded review dump failed")
            # Binary files never enter source, stdout or customer-facing logs.
            with (packet / "blobs.tar").open("wb") as f:
                result = subprocess.run(
                    [
                        "sudo",
                        "-n",
                        "tar",
                        "--one-file-system",
                        "-C",
                        str(R.BASE / "blobs"),
                        "-cf",
                        "-",
                        ".",
                    ],
                    stdout=f,
                    stderr=subprocess.PIPE,
                    timeout=120,
                )
            if result.returncode:
                raise ValueError("Blob snapshot failed")
            config_files = ["review.env", "realm.private.json", "compose.private.json", "Caddyfile"]
            for optional in [
                "reviewer-accounts.private.json",
                "enrollment-identities.private.json",
                "synthetic-financial-demo.private.json",
                "migration-history.private.json",
                "candidate-release.private.json",
            ]:
                if (R.BASE / optional).exists():
                    config_files.append(optional)
            for name in config_files:
                source = R.BASE / name
                if source.is_symlink():
                    raise ValueError("Unsafe review configuration")
                (packet / name).write_bytes(source.read_bytes())
                (packet / name).chmod(0o600)
            if (packet / "synthetic-financial-demo.private.json").exists():
                fixture = json.loads((packet / "synthetic-financial-demo.private.json").read_text())
                scope = packet / "financial-scope.private.json"
                scope.write_text(json.dumps(financial_scope_proof(compose, fixture)))
                scope.chmod(0o600)
            for name in ["progress.json", "deployment.json", "release.json"]:
                source = R.BASE / "progress" / name
                if source.exists():
                    if source.is_symlink():
                        raise ValueError("Unsafe release metadata")
                    (packet / name).write_bytes(source.read_bytes())
                    (packet / name).chmod(0o600)
            (packet / "inventory.json").write_text(json.dumps(expected))
            (packet / "inventory.json").chmod(0o600)
            result = publish_and_verify(packet, root / "restored", kind)
            recovered = Path(result["recovered"])
            # No uploaded archive/member is executed or allowed to escape the recovery root.
            with tarfile.open(recovered / "blobs.tar") as archive:
                for member in archive.getmembers():
                    if not (member.name == "." and member.isdir()) and not (
                        re.fullmatch(r"\./[a-f0-9]{32}", member.name)
                        and member.isfile()
                        and member.size <= 20_000_000
                    ):
                        raise ValueError("Unexpected blob archive entry")
                archive.extractall(root / "verified-blobs", filter="data")
            database_proof = restore_database_proof(recovered, expected)
            proof = {k: x for k, x in result.items() if k != "recovered"}
            proof.update(database_proof)
            proof.update(
                {
                    "instance_id": v["FINCOPILOT_INSTANCE_ID"],
                    "writes_quiesced": True,
                    "purpose": kind,
                    "captured_at": datetime.now(timezone.utc).isoformat(),
                    "compose_sha256": file_hash(R.BASE / "compose.private.json"),
                }
            )
            R.private_write(R.BASE / "recovery-approved.private.json", json.dumps(proof))
            success = True
            return proof
    finally:
        # No schema changes occur in a backup operation; previous matching images
        # can safely resume after its success/failure. Deploy keeps them quiesced.
        if not (keep_quiesced and success):
            compose(
                "up", "-d", "--wait", "--wait-timeout", "180", "keycloak", "api", "web", timeout=210
            )


def retain_daily(new_snapshot):
    """Only verified daily copies participate; pre-upgrade/manual copies survive."""
    if not re.fullmatch(r"[a-f0-9]{64}", new_snapshot):
        raise ValueError("A verified new full snapshot ID is required")
    plan = json.loads(
        run_restic(
            "forget",
            "--dry-run",
            "--json",
            "--host",
            socket.gethostname(),
            "--tag",
            "fincopilot-review,daily",
            "--group-by",
            "host,tags",
            "--keep-daily",
            "7",
        )
    )
    keep = set()
    remove = set()
    if not isinstance(plan, list) or not plan:
        raise ValueError("Daily retention plan is unavailable")
    for group in plan:
        for key, target in [("keep", keep), ("remove", remove)]:
            for snapshot in group.get(key) or []:
                identifier = snapshot["id"]
                if (
                    not re.fullmatch(r"[a-f0-9]{64}", identifier)
                    or set(snapshot.get("tags", [])) != {"fincopilot-review", "daily"}
                    or snapshot.get("hostname") != socket.gethostname()
                ):
                    raise ValueError("Retention tried to cross the daily backup boundary")
                target.add(identifier)
    if new_snapshot not in keep or keep & remove:
        raise ValueError("New verified recovery point must survive retention")
    if remove:
        run_restic("forget", "--prune", *sorted(remove), timeout=600)
    return {
        "daily_snapshots_kept": len(keep),
        "daily_snapshots_removed": len(remove),
        "manual_preupgrade_snapshots_touched": False,
    }


def verify_fixture():
    with tempfile.TemporaryDirectory(prefix="verification-", dir=CLIENT) as private:
        root = Path(private)
        packet = root / "packet"
        packet.mkdir(mode=0o700)
        # Explicit synthetic records only. Not a successful application DB restore.
        (packet / "synthetic-note.txt").write_text("Synthetic recovery fixture; not customer data.")
        (packet / "synthetic-attachment.txt").write_bytes(b"synthetic document bytes\n")
        result = publish_and_verify(packet, root / "restored", "verification")
        return {
            **{k: v for k, v in result.items() if k != "recovered"},
            "encryption": "restic repository v2",
            "application_database_restore": False,
        }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["init", "verify-fixture", "check"])
    args = parser.parse_args()
    try:
        if args.action == "init":
            run_restic("init", "--repository-version", "2")
            result = {
                "initialized": True,
                "repository": "dedicated Proxmox review repository",
                "encryption": True,
            }
        elif args.action == "verify-fixture":
            result = verify_fixture()
        else:
            run_restic("check")
            result = {"repository_check": "passed"}
        print(json.dumps(result))
    except Exception:
        raise SystemExit("Review backup refused/failed; private diagnostics suppressed.") from None
