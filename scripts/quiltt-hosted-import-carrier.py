"""Closed parent wiring for the explicit P2-25 and P2-30 owned import fixtures only."""

import hashlib
import importlib.util
import json
import os
import re
import secrets
import stat
import subprocess
import time
from pathlib import Path
from uuid import UUID, uuid4

API_DIRECTORY = "/run/owned-quiltt-import"
API_CONTROL = API_DIRECTORY + "/quiltt-import.private.json"
API_MODULE = "/owned/quiltt-hosted-import.py"
MARKER = "os.execvp('fincopilot-api',['fincopilot-api','serve'])"


class CarrierFailure(Exception):
    def __init__(self):
        super().__init__("Owned hosted import operation unavailable")


def require(value):
    if not value:
        raise CarrierFailure() from None


def uuid_text(value):
    try:
        require(type(value) is str and str(UUID(value)) == value)
        return value
    except Exception:
        raise CarrierFailure() from None


def runtime_metadata(value, project):
    require(
        type(value) is dict
        and set(value)
        in (
            {"subject", "configuration_id", "project"},
            {"subject", "configuration_id", "project", "worker_principal_id"},
        )
    )
    require(
        value["project"] == project
        and type(value["subject"]) is str
        and 1 <= len(value["subject"]) <= 512
        and not any(ord(char) < 32 for char in value["subject"])
    )
    uuid_text(value["configuration_id"])
    if "worker_principal_id" in value:
        uuid_text(value["worker_principal_id"])
    return value


SERVE = """import importlib.util,logging,sys,uvicorn
from fincopilot_api.app import create_app
from fincopilot_api.settings import ConfigurationError
from fincopilot_api.telemetry.events import configure_logging
configure_logging('api')
for name in ('sqlalchemy','psycopg','alembic','httpx','httpx2','httpcore','httpcore2','authlib'):
 logging.getLogger(name).setLevel(logging.CRITICAL)
try:
 app=create_app()
 if os.environ.get('FINCOPILOT_HOSTED_PRIVACY_REQUIRED')!='1':
  spec=importlib.util.spec_from_file_location('owned_quiltt_import','/owned/quiltt-hosted-import.py')
  module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
  module.install(app,control_path=Path('/run/owned-quiltt-import/quiltt-import.private.json'),expected_nonce=os.environ['FINCOPILOT_INSTANCE_ID'])
 uvicorn.run(app,host='0.0.0.0',port=8000,workers=1,access_log=False,proxy_headers=False,server_header=False,limit_concurrency=64,log_config=None)
except ConfigurationError:
 print('Backend operation failed; sensitive diagnostics suppressed.',file=sys.stderr);raise SystemExit(2) from None
except Exception:
 print('Backend operation failed; sensitive diagnostics suppressed.',file=sys.stderr);raise SystemExit(1) from None
"""


def api_can_read_source(info):
    """Check the bind mount for the fixture API's fixed 10001:10001 account."""
    if info.st_uid == 10001:
        return bool(info.st_mode & stat.S_IRUSR)
    if info.st_gid == 10001:
        return bool(info.st_mode & stat.S_IRGRP)
    return bool(info.st_mode & stat.S_IROTH)


def mount(services, fixture, source_root):
    """No default mutation; called only after the existing hosted overlay."""
    try:
        nonce = fixture.nonce
        require(type(nonce) is str and re.fullmatch(r"[a-f0-9]{32}", nonce))
        directory = fixture.directory / "import-native"
        api = services["api"]
        source = api["command"][2]
        require(api["command"][:2] == ["python", "-c"] and source.count(MARKER) == 1)
        module = Path(source_root) / "scripts/quiltt-hosted-import.py"
        require(module.is_file() and not module.is_symlink())
        require(api_can_read_source(module.stat()))
        gateway = services["gateway"]
        standard = Path(source_root) / "infrastructure/compose/Caddyfile"
        overlay = standard.with_name("Caddyfile.quiltt-hosted")
        require(overlay.is_file() and not overlay.is_symlink())
        require(gateway["volumes"] == [str(standard) + ":/etc/caddy/Caddyfile:ro"])
        source = source.replace(MARKER, SERVE, 1)
        compile(source, "owned-hosted-import-startup", "exec")
        api["command"][2] = source
        api["environment"].update(
            {
                "FINCOPILOT_OWNED_QUILTT_IMPORT": nonce,
                "FINCOPILOT_QUILTT_IMPORT_CONTROL_FILE": API_CONTROL,
            }
        )
        api["volumes"].extend(
            [
                {"type": "bind", "source": str(module), "target": API_MODULE, "read_only": True},
                {
                    "type": "bind",
                    "source": str(directory),
                    "target": API_DIRECTORY,
                    "read_only": True,
                },
            ]
        )
        gateway["volumes"] = [str(overlay) + ":/etc/caddy/Caddyfile:ro"]
    except Exception:
        raise CarrierFailure() from None


def create_storage(fixture, *, run=subprocess.run):
    try:
        directory = fixture.directory
        require(
            directory.is_absolute()
            and directory.name == "quiltt-hosted-" + fixture.nonce
            and directory.parent.name == "p225-hosted"
            and not directory.is_symlink()
        )
        info = directory.lstat()
        require(
            stat.S_ISDIR(info.st_mode)
            and info.st_uid == os.getuid()
            and stat.S_IMODE(info.st_mode) == 0o700
        )
        child = directory / "import-native"
        child.mkdir(mode=0o700)
        result = run(["sudo", "-n", "chown", "10001:10001", "--", str(child)], capture_output=True)
        require(result.returncode == 0)
        info = child.lstat()
        require(
            stat.S_ISDIR(info.st_mode)
            and not child.is_symlink()
            and stat.S_IMODE(info.st_mode) == 0o700
            and info.st_uid == 10001
        )
        return child
    except Exception:
        raise CarrierFailure() from None


def create_worker_role(compose, ownership, nonce, password):
    try:
        require(type(nonce) is str and re.fullmatch(r"[a-f0-9]{32}", nonce))
        require(type(password) is str and re.fullmatch(r"[a-f0-9]{64}", password))
        ownership()
        sql = (
            "BEGIN;DO $$ BEGIN IF NOT EXISTS(SELECT 1 FROM infra.environment_guard WHERE "
            "environment='development' AND data_mode='synthetic' AND project='fincopilot-dev' AND instance_id='"
            + nonce
            + "') THEN RAISE EXCEPTION 'Target denied';END IF;END $$;"
            "CREATE ROLE fincopilot_worker LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION "
            "NOBYPASSRLS NOINHERIT CONNECTION LIMIT 4 PASSWORD '" + password + "';"
            "GRANT CONNECT ON DATABASE fincopilot_demo TO fincopilot_worker;"
            "GRANT USAGE ON SCHEMA infra TO fincopilot_worker;"
            "GRANT SELECT ON infra.environment_guard TO fincopilot_worker;COMMIT;"
        )
        compose(
            "exec",
            "-T",
            "postgres",
            "psql",
            "-U",
            "fincopilot_admin",
            "-d",
            "fincopilot_demo",
            "-Xq",
            "-v",
            "ON_ERROR_STOP=1",
            "-v",
            "VERBOSITY=sqlstate",
            stdin=sql,
            timeout=30,
        )
    except Exception:
        raise CarrierFailure() from None


WRITE_CONTROL = r"""import json,os,stat,sys
from pathlib import Path
raw=sys.stdin.buffer.read(32769);assert len(raw)<=32768
p=json.loads(raw);assert set(p)=={'directory','nonce','owner','value'}
root=Path(p['directory']);assert root.is_absolute() and root.name=='quiltt-hosted-'+p['nonce']
assert root.parent.name=='p225-hosted' and root.parent.parent.name=='deployment-records'
assert not any(x.is_symlink() for x in (root,*root.parents))
s=root.lstat();assert stat.S_ISDIR(s.st_mode) and stat.S_IMODE(s.st_mode)==448 and s.st_uid==p['owner']
child=root/'import-native';s=child.lstat();assert stat.S_ISDIR(s.st_mode) and stat.S_IMODE(s.st_mode)==448 and s.st_uid==10001 and not child.is_symlink()
path=child/'quiltt-import.private.json'
fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,384)
with os.fdopen(fd,'wb') as out:
 out.write(json.dumps(p['value'],sort_keys=True,separators=(',',':')).encode());out.flush();os.fsync(out.fileno());os.fchown(out.fileno(),10001,10001)
s=path.lstat();assert stat.S_ISREG(s.st_mode) and stat.S_IMODE(s.st_mode)==384 and s.st_uid==10001 and s.st_nlink==1
print('ok')
"""


def delivery_sql(pins, principal, checkpoint):
    """Only the two private request keys for the assigned source are eligible."""
    tenant, binding, initial, replay = (
        uuid_text(pins[k]) for k in ("tenant_id", "binding_id", "request_id", "replay_request_id")
    )
    principal = uuid_text(principal)
    require(type(checkpoint) is int and 0 <= checkpoint < 80)
    extra = ""
    if checkpoint:
        extra = f"""
          AND r.status='running' AND w.active AND NOT w.exhausted
          AND w.page_revision={checkpoint} AND w.lease_id IS NULL
          AND w.attempts=0 AND w.error_code IS NULL AND w.issue_count=0
          AND EXISTS (SELECT FROM app.sync_checkpoints cp
              WHERE cp.tenant_id=w.tenant_id AND cp.binding_id=w.binding_id
                AND cp.stream='initial' AND cp.run_id=w.run_id AND cp.sealed_cursor IS NOT NULL)
        """
    return f"""
        SELECT COALESCE(jsonb_agg(to_jsonb(x)),'[]') FROM (
            SELECT r.id,r.idempotency_key
            FROM app.sync_runs r JOIN app.sync_work w ON w.tenant_id=r.tenant_id AND w.run_id=r.id
            WHERE r.tenant_id='{tenant}' AND r.binding_id='{binding}' AND w.principal_id='{principal}'
            AND r.kind='initial' AND r.status IN('pending','running')
            AND r.idempotency_key IN('{initial}','{replay}') {extra}
            LIMIT 2
        ) x;
    """


def replay_proof_sql(tenant, binding, first_run, second_run):
    """Compare both sets including revisions, returning only a boolean to the operator."""
    tenant, binding, first, second = map(uuid_text, (tenant, binding, first_run, second_run))
    require(first != second)
    return f"""
    WITH runs AS (
        SELECT w.run_id,w.accepted_count,w.created_count
        FROM app.sync_work w JOIN app.sync_runs r ON r.tenant_id=w.tenant_id AND r.id=w.run_id
        WHERE w.tenant_id='{tenant}' AND w.binding_id='{binding}'
          AND w.run_id IN ('{first}','{second}') AND r.kind='initial' AND r.status='complete'
          AND w.exhausted AND NOT w.active AND w.issue_count=0 AND w.accepted_count BETWEEN 1 AND 2000
    ), observations AS (
        SELECT o.run_id,o.transaction_id,o.source_revision
        FROM app.sync_observations o JOIN runs USING(run_id)
        WHERE o.tenant_id='{tenant}' AND o.binding_id='{binding}'
    )
    SELECT to_jsonb((SELECT count(*) FROM runs)=2
      AND EXISTS (SELECT FROM runs WHERE run_id='{second}' AND created_count=0)
      AND NOT EXISTS (
          SELECT FROM runs r LEFT JOIN observations o USING(run_id)
          GROUP BY r.run_id,r.accepted_count HAVING count(o.transaction_id)<>r.accepted_count
      )
      AND NOT EXISTS (
          SELECT FROM observations GROUP BY transaction_id
          HAVING count(*)<>2 OR count(DISTINCT run_id)<>2 OR count(DISTINCT source_revision)<>1
      ));
    """


def unique_receipt(pairs):
    result = dict(pairs)
    require(len(result) == len(pairs))
    return result


class ImportControl:
    """Private no-argument operator seam; actual Owner action stays in browser."""

    def __init__(
        self, control, source_root, *, worker_principal_id, worker_password=None, run=subprocess.run
    ):
        self.control, self.source_root, self.run = control, Path(source_root), run
        self.principal = uuid_text(worker_principal_id)
        require(
            worker_password is None
            or type(worker_password) is str
            and re.fullmatch(r"[a-f0-9]{64}", worker_password)
        )
        self._password = worker_password
        self._pins = None
        self._attempted = set()
        self._paused = None
        self._first_run = None
        self._mx = False

    def __repr__(self):
        return "ImportControl(owned, private)"

    def enroll(self):
        try:
            tenant = uuid_text(self.control.configuration["tenant_id"])
            require(
                self.control.db(
                    "INSERT INTO worker.principals(id,tenant_id,db_role) VALUES('"
                    + self.principal
                    + "','"
                    + tenant
                    + "','fincopilot_worker');SELECT 'true'::jsonb;"
                )
                is True
            )
        except Exception:
            raise CarrierFailure() from None

    def revoke(self):
        self._paused = None
        self._expires = 0
        try:
            tenant = uuid_text(self.control.configuration["tenant_id"])
            self.control.db(
                "UPDATE worker.principals SET status='revoked' WHERE id='"
                + self.principal
                + "' AND tenant_id='"
                + tenant
                + "' AND db_role='fincopilot_worker';SELECT 'true'::jsonb;"
            )
            self._password = None
        except Exception:
            raise CarrierFailure() from None

    def prepare(self):
        try:
            c = self.control
            c.ownership()
            if self._pins is not None:
                return {"phase": "import_action_ready", "already_prepared": True}
            require(self._password is not None and c.actor is not None and c.workspace is not None)
            actor, workspace = uuid_text(c.actor_identity()), uuid_text(c.workspace)
            require(actor == c.actor)
            profile = c.projection()
            require(
                type(profile) is list
                and len(profile) == 1
                and profile[0]["actor_id"] == actor
                and profile[0]["workspace_id"] == workspace
            )
            tenant, configuration = (
                uuid_text(c.configuration["tenant_id"]),
                uuid_text(c.configuration_id),
            )
            provider = c.configuration["provider"]
            origin = provider["expected_connectivity_origin"]
            # Only fixed literals from this table may enter the operator SQL.
            upstream, reference = {
                "PLAID": ("plaid", "p225_hosted"),
                "MX": ("mx", "p230_mx"),
                "FINICITY": ("finicity", "p230_finicity"),
            }[origin]
            require(provider["reference"] == reference)
            if origin != "PLAID":
                from fincopilot_api.providers.quiltt import QuilttConfig

                connector = c.configuration["connector_id"]
                require(
                    type(connector) is str and c.configuration["configuration_id"] == configuration
                )
                QuilttConfig.model_validate(provider).require_reviewed_scope(
                    UUID(tenant),
                    c.configuration["environment_id"],
                    connector_id=connector,
                    configuration_id=UUID(configuration),
                )
            else:
                require("reviewed_sandbox" not in provider)
            rows = c.db(
                "SELECT COALESCE(jsonb_agg(to_jsonb(x)),'[]') FROM (SELECT b.id AS binding_id,b.profile_id,"
                "ctx.id AS context_id,ctx.remote_uuid AS remote_profile_uuid,p.external_id AS external_profile_id "
                "FROM app.provider_source_bindings b JOIN app.provider_profiles p ON p.tenant_id=b.tenant_id AND p.id=b.profile_id "
                "JOIN app.provider_profile_contexts ctx ON ctx.tenant_id=p.tenant_id AND ctx.profile_id=p.id "
                "JOIN app.provider_configurations cfg ON cfg.tenant_id=b.tenant_id AND cfg.id=b.configuration_id "
                "WHERE b.tenant_id='" + tenant + "' AND b.configuration_id='" + configuration + "' "
                "AND b.workspace_id='"
                + workspace
                + "' AND b.status='verified' AND b.proof_digest IS NOT NULL "
                f"AND b.connectivity_origin='{upstream}' AND cfg.expected_connectivity_origin='{upstream}' "
                f"AND cfg.configuration_ref='{reference}' AND cfg.status='active' "
                "AND cfg.adapter='quiltt' AND cfg.environment='sandbox' AND ctx.state='active' "
                "AND ctx.actor_user_id='"
                + actor
                + "' AND p.authorized_user_id='"
                + actor
                + "' AND p.status='active' "
                "AND ctx.id='" + uuid_text(profile[0]["context_id"]) + "' LIMIT 2) x;"
            )
            require(
                type(rows) is list
                and len(rows) == 1
                and set(rows[0])
                == {
                    "binding_id",
                    "profile_id",
                    "context_id",
                    "remote_profile_uuid",
                    "external_profile_id",
                }
            )
            row = rows[0]
            for name in ("binding_id", "profile_id", "context_id", "remote_profile_uuid"):
                uuid_text(row[name])
            require(
                row["remote_profile_uuid"] == profile[0]["remote_uuid"]
                and row["external_profile_id"] == profile[0]["remote_id"]
            )
            value = {
                "schema_version": 1,
                "nonce": c.nonce,
                "tenant_id": tenant,
                "actor_id": actor,
                "workspace_id": workspace,
                "configuration_id": configuration,
                **row,
                "worker_principal_id": self.principal,
                "request_id": str(uuid4()),
                "replay_request_id": str(uuid4()),
                "provider": c.configuration["provider"],
                "environment_id": c.configuration["environment_id"],
                "cursor_key": secrets.token_hex(32),
                "worker_database_url": "postgresql+psycopg://fincopilot_worker:"
                + self._password
                + "@postgres:5432/fincopilot_demo",
                "expires_at": int(time.time()) + 600,
            }
            spec = importlib.util.spec_from_file_location(
                "private_import_intake", self.source_root / "scripts/quiltt-hosted-import.py"
            )
            intake = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(intake)
            value = intake.validate_control(value, c.nonce)
            raw = json.dumps(
                {
                    "directory": str(c.fixture.directory),
                    "nonce": c.nonce,
                    "owner": os.getuid(),
                    "value": value,
                }
            )
            require(len(raw.encode()) <= 32768)
            result = self.run(
                ["sudo", "-n", "python3", "-c", WRITE_CONTROL],
                input=raw,
                text=True,
                capture_output=True,
                timeout=10,
            )
            require(result.returncode == 0 and result.stdout.strip() == "ok")
            self._digest = hashlib.sha256(
                json.dumps(value, sort_keys=True, separators=(",", ":")).encode()
            ).hexdigest()
            self._expires = value["expires_at"]
            self._mx = value["provider"]["expected_connectivity_origin"] == "MX"
            self._pins = {
                name: value[name]
                for name in ("tenant_id", "binding_id", "request_id", "replay_request_id")
            }
            self._password = None
            return {"phase": "import_action_ready", "already_prepared": False}
        except Exception:
            raise CarrierFailure() from None

    def execute(self):
        require(self._paused is None)
        return self._deliver(None)

    def resume(self):
        # Consume first. Never retry an uncertain delivery if the child disappears.
        paused, self._paused = self._paused, None
        require(self._mx and paused is not None)
        return self._deliver(paused)

    def _deliver(self, paused):
        try:
            require(self._pins is not None and time.time() < self._expires)
            checkpoint = 0 if paused is None else paused[2]
            c, p = self.control, self._pins
            c.ownership()
            rows = c.db(delivery_sql(p, self.principal, checkpoint))
            require(type(rows) is list and len(rows) <= 1)
            if not rows:
                require(paused is None)
                return {"phase": "no_import_scheduled"}
            require(set(rows[0]) == {"id", "idempotency_key"})
            run, key = uuid_text(rows[0]["id"]), uuid_text(rows[0]["idempotency_key"])
            require(key in {p["request_id"], p["replay_request_id"]})
            if paused is None:
                require(key not in self._attempted)
                self._attempted.add(key)
                command = {"op": "execute", "run_id": run}
            else:
                require((run, key) == paused[:2] and key in self._attempted)
                command = {
                    "op": "resume",
                    "run_id": run,
                    "checkpoint": checkpoint,
                    "digest": self._digest,
                }
            if self._mx and key == p["replay_request_id"]:
                require(self._first_run is not None and self._first_run != run)
            result = json.loads(
                c.compose(
                    "exec",
                    "-T",
                    "--user",
                    "10001:10001",
                    "api",
                    "python",
                    API_MODULE,
                    stdin=json.dumps(command),
                    timeout=150,
                ),
                object_pairs_hook=unique_receipt,
            )
            if type(result) is dict and result.get("phase") == "paused":
                require(self._mx and set(result) == {"phase", "pages", "checkpoint"})
                require(type(result["pages"]) is int and result["pages"] in {19, 20})
                require(
                    type(result["checkpoint"]) is int
                    and checkpoint + result["pages"] == result["checkpoint"] < 80
                )
                self._paused = (run, key, result["checkpoint"])
                return result
            if type(result) is dict and result.get("phase") == "operation_unconfirmed":
                require(
                    set(result) == {"phase", "reason"}
                    and result["reason"]
                    in {
                        "temporary",
                        "db_cancelled",
                        "db_transient",
                        "page_timeout",
                        "provider_unavailable",
                        "rate_limited",
                        "service_unavailable",
                        "transport_timeout",
                        "transport_error",
                        "request_deadline",
                        "page_limit",
                        "profile_rate_limited",
                        "profile_service_unavailable",
                        "profile_transport_timeout",
                        "profile_transport_error",
                    }
                )
                return result
            require(
                type(result) is dict
                and set(result)
                == {"phase", "pages", "duplicate_delivery_idle", "transport", "broker_tested"}
            )
            require(
                result["phase"] == "complete"
                and type(result["pages"]) is int
                and 1 <= result["pages"] <= 20
                and result["duplicate_delivery_idle"] is True
                and result["transport"] == "restricted_db_direct"
                and result["broker_tested"] is False
                and checkpoint + result["pages"] <= 80
            )
            if self._mx:
                if key == p["request_id"]:
                    self._first_run = run
                else:
                    require(
                        c.db(
                            replay_proof_sql(p["tenant_id"], p["binding_id"], self._first_run, run)
                        )
                        is True
                    )
            return result
        except Exception:
            raise CarrierFailure() from None
