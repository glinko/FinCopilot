#!/usr/bin/env python3
"""Hosted OIDC + tenant sessions on disposable resources; never the shared realm.

Builds separate test tags. Browser canonical localhost URLs are intercepted and
forwarded only to this run's random loopback ports; production URL validation stays
fixed. Synthetic secrets stay in restricted temporary config/process pipes,
never logs or recordings.
"""

import argparse
import copy
import importlib.util
import json
import os
import re
import secrets
import shutil
import stat
import subprocess
import sys
import tempfile
from pathlib import Path
from uuid import uuid4

SPEC = importlib.util.spec_from_file_location("stack", Path(__file__).with_name("dev-stack.py"))
S = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(S)


def write_realm_fixture(private, realm):
    """A private host directory protects a file readable by Keycloak's UID.

    Bind-mounting this one file bypasses its host parent directory. The image's
    UID1000 must read it even when the unprivileged host operator has another UID.
    No host-wide read access is granted through the enclosing owned0700 directory.
    """
    details = private.lstat()
    if (
        not stat.S_ISDIR(details.st_mode)
        or details.st_uid != os.getuid()
        or stat.S_IMODE(details.st_mode) != 0o700
    ):
        raise S.StackError("Realm fixture requires an owned private directory.")
    path = private / "realm.json"
    descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(descriptor, "w") as stream:
        json.dump(realm, stream)
        # Explicitly defeat a restrictive umask only for this authorized bind.
        os.fchmod(stream.fileno(), 0o644)
    return path


STARTUP_SERVICES = ("postgres", "redis", "keycloak", "api", "web", "gateway")
STARTUP_STATES = frozenset(
    ("created", "running", "paused", "restarting", "removing", "exited", "dead")
)


def startup_summary(inspected, project, nonce):
    """Return only closed state fields, never config, health output or logs."""
    services = {}
    if not isinstance(inspected, list) or len(inspected) > len(STARTUP_SERVICES):
        raise ValueError("Invalid startup inventory")
    for item in inspected:
        labels = (item.get("Config") or {}).get("Labels") or {}
        name = labels.get("com.docker.compose.service")
        if (
            labels.get("cv.fincopilot.test-run") != nonce
            or labels.get("com.docker.compose.project") != project
            or name not in STARTUP_SERVICES
            or name in services
        ):
            raise ValueError("Unowned startup inventory")
        state = item.get("State") or {}
        status = state.get("Status")
        health = (state.get("Health") or {}).get("Status", "none")
        code, oom = state.get("ExitCode"), state.get("OOMKilled")
        if (
            status not in STARTUP_STATES
            or health not in ("none", "starting", "healthy", "unhealthy")
            or type(code) is not int
            or not -255 <= code <= 255
            or type(oom) is not bool
        ):
            raise ValueError("Unexpected startup state")
        services[name] = {
            "service": name,
            "state": status,
            "health": health,
            "exit_code": code,
            "oom_killed": oom,
        }
    return {
        "event": "identity_startup_failed",
        "services": [
            services.get(
                name,
                {
                    "service": name,
                    "state": "absent",
                    "health": "none",
                    "exit_code": None,
                    "oom_killed": False,
                },
            )
            for name in STARTUP_SERVICES
        ],
    }


def print_startup_diagnostics(project, nonce):
    try:
        ids = S.docker(
            "ps", "-aq", "--filter", "label=com.docker.compose.project=" + project
        ).split()
        inspected = json.loads(S.docker("inspect", *ids)) if ids else []
        summary = startup_summary(inspected, project, nonce)
    except Exception:
        summary = {"event": "identity_startup_failed", "services": "unavailable"}
    try:
        print(json.dumps(summary, sort_keys=True), flush=True)
    except Exception:
        # Diagnostics are best effort; a closed stdout must not hide startup's
        # original refusal or bypass the caller's owned-resource cleanup.
        pass


def build_review_image(kind, values):
    """Bind reusable runtime images to all current production source inputs.

    Browser scripts/README changes do not force a full Next rebuild. Tests and
    typechecks run from checkout separately; no product-source drift is allowed.
    """
    source_spec = importlib.util.spec_from_file_location(
        "review_source", Path(__file__).with_name("review-source.py")
    )
    source = importlib.util.module_from_spec(source_spec)
    source_spec.loader.exec_module(source)
    digest = source.image_fingerprint(S.ROOT, kind)
    tag = "fincopilot-" + kind + "-tenant-test:dev"
    ids = S.docker("image", "ls", "-q", tag, values=values).split()
    if ids:
        image = json.loads(
            S.docker("image", "inspect", "--platform", "linux/amd64", tag, values=values)
        )[0]
        if (image.get("Config", {}).get("Labels") or {}).get(
            "cv.fincopilot.review-source"
        ) == digest:
            print(
                "Reused " + kind + " review image: production source fingerprint matches.",
                flush=True,
            )
            return
    S.docker(
        "build",
        "-f",
        "apps/" + kind + "/Dockerfile",
        "--target",
        "runtime",
        "--label",
        "cv.fincopilot.review-source=" + digest,
        "-t",
        tag,
        ".",
        values=values,
        timeout=1200,
    )


def validated_capture_summary(value):
    """Only closed outcome fields may leave the private browser/capture pipes."""
    allowed = {
        "capture_alone": {"unverified_and_unenrolled"},
        "wrong_capture_scope": {"denied"},
        "tampered_action": {"rejected_without_verification"},
        "normal_verification": {"email_verified_without_membership"},
        "reused_action": {"rejected", "already_verified_without_new_membership"},
        "resend_cooldown": {"new_message_denied"},
        "old_action_after_resend": {"verified", "not_verified"},
        "another_browser": {
            "confirmation_then_verified",
            "confirmation_without_verification",
            "verified_without_confirmation",
            "not_verified",
        },
        "expired_action": {"rejected_without_verification"},
        "primary_action_page": {
            "application_today",
            "application_login",
            "application_callback",
            "application_other",
            "issuer_confirmation",
            "issuer_info",
            "issuer_login",
            "issuer_restart",
            "issuer_error",
            "issuer_other",
            "unexpected_origin",
        },
    }
    boolean_observations = {
        "primary_action_email_verified",
        "primary_action_local_admission",
    }
    transport = {
        "wrong_authority_denied",
        "smtp_wrong_password_denied",
        "unknown_alias_denied",
        "oversized_message_denied",
        "smtp_capture_sent",
        "wrong_scope_denied",
        "smtp_capture_roundtrip",
        "expired_capture_denied",
        "internal_only",
        "no_host_ports",
    }
    remaining = {
        "delay_bounded",
        "drop_unknown_no_capture",
        "failure_unavailable_no_capture",
        "rate_limit_bounded",
        "unknown_bounded_no_capture",
        "aggregate_attempt_budget_enforced",
        "concurrent_issue_bounded",
        "guess_budget_across_connections",
        "production_config_rejected_before_bind",
        "real_mode_unavailable_without_fallback",
    }
    try:
        assert isinstance(value, dict) and set(value) == {
            "passed",
            "observations",
            "transport_checks",
            "remaining_checks",
        }
        assert value["passed"] is True
        assert set(value["observations"]) == set(allowed) | boolean_observations
        assert all(value["observations"][key] in choices for key, choices in allowed.items())
        assert value["observations"]["primary_action_email_verified"] is True
        assert type(value["observations"]["primary_action_local_admission"]) is bool
        assert set(value["transport_checks"]) == transport
        assert all(value["transport_checks"][key] is True for key in transport)
        assert set(value["remaining_checks"]) == remaining
        assert all(value["remaining_checks"][key] is True for key in remaining)
    except Exception:
        raise S.StackError("Missing or unsafe owned identity capture evidence") from None
    return value


def issuer_logging_environment(capture_delivery=False):
    """The private capture fixture suppresses contact-bearing issuer event details."""
    if type(capture_delivery) is not bool:
        raise S.StackError("Invalid owned identity logging mode")
    return {"KC_LOG_LEVEL": "INFO,org.keycloak.events:OFF"} if capture_delivery else {}


def main(capture_delivery=False):
    syntax = subprocess.run(
        ["node", "--check", "apps/web/tests/tenant-identity.mjs"],
        cwd=S.ROOT,
        capture_output=True,
        text=True,
    )
    if syntax.returncode:
        raise S.StackError("Hosted browser script syntax check failed before resources.")
    if shutil.disk_usage("/").free < 2 * 1024**3:
        raise S.StackError("Insufficient compact-VM disk headroom for isolated identity review.")
    nonce = secrets.token_hex(16)
    project = "fincopilot-p005-" + nonce[:12]
    values = {
        "APP_ENV": "development",
        "DATA_MODE": "synthetic",
        "FINCOPILOT_INSTANCE_ID": nonce,
        **{key: secrets.token_hex(32) for key in S.PASSWORDS},
    }
    directory = S.ROOT.parent / "deployment-records"
    with tempfile.TemporaryDirectory(prefix="p005-review-", dir=directory) as private:
        private = Path(private)
        env_file = private / "synthetic.env"
        with os.fdopen(
            os.open(env_file, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w"
        ) as stream:
            stream.write("".join(k + "=" + v + "\n" for k, v in values.items()))
        base_file = S.ROOT / "infrastructure/compose/backend-test.yaml"
        base = json.loads(
            S.docker(
                "compose",
                "--project-name",
                project,
                "--env-file",
                str(env_file),
                "-f",
                str(base_file),
                "config",
                "--format",
                "json",
                values=values,
            )
        )
        services = {n: base["services"][n] for n in ("postgres", "redis")}
        api = copy.deepcopy(base["services"]["runner"])
        api["image"] = "fincopilot-api-tenant-test:dev"
        api["command"] = ["fincopilot-api", "serve"]
        api["environment"].pop("FINCOPILOT_MIGRATION_DATABASE_URL")
        api["environment"]["FINCOPILOT_PRIVACY_CONTROL_FILE"] = "/tmp/privacy-native/control.json"
        # Generated inside this owned UID10001 container; no host-readable key
        # bind, live settings, external calls or persistent volume activation.
        api["command"] = [
            "python",
            "-c",
            """import json,os,secrets
from pathlib import Path
from fincopilot_api.privacy_storage import SuppressionJournal,load_control
root=Path('/tmp/privacy-native');root.mkdir(mode=0o700)
for name in ('journal','operator'): (root/name).mkdir(mode=0o700)
path=root/'control.json'
path.write_text(json.dumps({'instance_id':os.environ['FINCOPILOT_INSTANCE_ID'],
 'artifact_key':secrets.token_hex(32),'journal_key':secrets.token_hex(32),
 'journal_path':str(root/'journal'/'intents'),'head_path':str(root/'operator'/'head'),
 'proof_seconds':300,'artifact_seconds':3600,'chunk_bytes':8192,'max_artifact_bytes':20000000}))
path.chmod(0o600);SuppressionJournal(load_control(path)).initialize_for_operator()
os.execvp('fincopilot-api',['fincopilot-api','serve'])
""",
        ]
        api["mem_limit"] = "256m"
        api["healthcheck"] = {
            "test": [
                "CMD",
                "python",
                "-c",
                "import urllib.request;urllib.request.urlopen('http://localhost:8000/ready',timeout=4)",
            ],
            "interval": "5s",
            "timeout": "5s",
            "retries": 50,
        }
        # Real repository projection, mounted read-only only into owned test API.
        progress_dir = private / "progress"
        subprocess.run(
            [
                "uv",
                "run",
                "--frozen",
                "--no-sync",
                "python",
                "scripts/review-sync.py",
                "--output",
                str(progress_dir),
            ],
            cwd=S.ROOT,
            check=True,
            capture_output=True,
        )
        progress_dir.chmod(0o755)
        for item in progress_dir.iterdir():
            if item.is_file():
                item.chmod(0o644)
        api["environment"]["FINCOPILOT_PORTAL_ROOT"] = "/progress"
        api["volumes"] = [
            {
                "type": "bind",
                "source": str(progress_dir),
                "target": "/progress",
                "read_only": True,
            },
        ]
        services["api"] = api
        migrator = copy.deepcopy(api)
        migrator["profiles"] = ["tools"]
        migrator["environment"] = {
            **{
                k: v
                for k, v in api["environment"].items()
                if k
                in (
                    "FINCOPILOT_APP_ENV",
                    "FINCOPILOT_DATA_MODE",
                    "FINCOPILOT_INSTANCE_ID",
                )
            },
            "FINCOPILOT_MIGRATION_DATABASE_URL": base["services"]["runner"]["environment"][
                "FINCOPILOT_MIGRATION_DATABASE_URL"
            ],
        }
        migrator.pop("healthcheck")
        migrator["command"] = ["fincopilot-api", "migrate"]
        services["migrate"] = migrator
        labels = {"cv.fincopilot.test-run": nonce}
        common = {
            "labels": labels,
            "networks": ["private"],
            "cap_drop": ["ALL"],
            "security_opt": ["no-new-privileges:true"],
            "restart": "no",
        }
        realm = json.loads(
            (S.ROOT / "infrastructure/compose/fincopilot-dev-realm.json").read_text()
        )
        subject = str(uuid4())
        realm["users"][0]["id"] = subject
        realm["users"][0]["credentials"][0]["value"] = values["FINCOPILOT_DEMO_PASSWORD"]
        realm["registrationAllowed"] = True
        realm["clients"] = [
            {"clientId": "fincopilot-api", "enabled": True, "bearerOnly": True},
            {
                "clientId": "fincopilot-bff",
                "enabled": True,
                "protocol": "openid-connect",
                "publicClient": False,
                "clientAuthenticatorType": "client-secret",
                "secret": values["OIDC_CLIENT_SECRET"],
                "standardFlowEnabled": True,
                "directAccessGrantsEnabled": False,
                "serviceAccountsEnabled": False,
                "implicitFlowEnabled": False,
                "fullScopeAllowed": False,
                "redirectUris": ["http://localhost:13000/api/auth/callback"],
                "webOrigins": [],
                "defaultClientScopes": ["web-origins", "acr", "basic", "email"],
                "optionalClientScopes": [],
                "attributes": {
                    "pkce.code.challenge.method": "S256",
                    "post.logout.redirect.uris": "http://localhost:13000/login",
                    "access.token.lifespan": "300",
                },
                "protocolMappers": [
                    {
                        "name": "fincopilot-api-audience",
                        "protocol": "openid-connect",
                        "protocolMapper": "oidc-audience-mapper",
                        "consentRequired": False,
                        "config": {
                            "included.client.audience": "fincopilot-api",
                            "id.token.claim": "false",
                            "access.token.claim": "true",
                        },
                    }
                ],
            },
        ]
        realm_file = write_realm_fixture(private, realm)
        services["keycloak"] = {
            **common,
            "image": "quay.io/keycloak/keycloak:26.8.2@sha256:7e66a96e4739239070aeaf72e4c5decf0f7f682cfc725b9f7ea2b336eaba38b3",
            "mem_limit": "640m",
            "cpus": 1.0,
            "command": ["start-dev", "--import-realm"],
            "environment": {
                **issuer_logging_environment(capture_delivery),
                "KC_DB": "postgres",
                "KC_DB_URL": "jdbc:postgresql://postgres:5432/keycloak_dev",
                "KC_DB_USERNAME": "keycloak_dev",
                "KC_DB_PASSWORD": values["KEYCLOAK_DB_PASSWORD"],
                "KC_HOSTNAME": "http://localhost:18080",
                "KC_HTTP_ENABLED": "true",
                "KC_HEALTH_ENABLED": "true",
                "KC_BOOTSTRAP_ADMIN_USERNAME": "p238-owned-operator",
                "KC_BOOTSTRAP_ADMIN_PASSWORD": values["KEYCLOAK_ADMIN_PASSWORD"],
                "JAVA_OPTS_KC_HEAP": "-Xms96m -Xmx256m",
                "FINCOPILOT_DEMO_PASSWORD": values["FINCOPILOT_DEMO_PASSWORD"],
                "OIDC_CLIENT_SECRET": values["OIDC_CLIENT_SECRET"],
            },
            "volumes": [
                str(realm_file) + ":/opt/keycloak/data/import/realm.json:ro",
                str(S.ROOT / "infrastructure/compose/keycloak-health.sh")
                + ":/opt/fincopilot-health.sh:ro",
            ],
            "healthcheck": {
                "test": ["CMD", "bash", "/opt/fincopilot-health.sh"],
                "interval": "5s",
                "timeout": "4s",
                "retries": 40,
            },
        }
        services["web"] = {
            **common,
            "image": "fincopilot-web-tenant-test:dev",
            "mem_limit": "192m",
            "read_only": True,
            "tmpfs": ["/tmp:size=32m,mode=1777"],
            "healthcheck": {
                "test": [
                    "CMD",
                    "node",
                    "-e",
                    "fetch('http://localhost:3000/login').then(r=>process.exit(r.ok?0:1)).catch(()=>process.exit(1))",
                ],
                "interval": "3s",
                "timeout": "3s",
                "retries": 20,
            },
        }
        services["gateway"] = {
            **common,
            "image": "docker.io/library/caddy:2.11.9-alpine@sha256:003a97808e781aa9f7e75cc2f43d34d461099031faf5e20faefb9f61126836f0",
            "user": "1000:1000",
            "read_only": True,
            "mem_limit": "48m",
            "networks": ["private", "loopback"],
            "ports": ["127.0.0.1::8080", "127.0.0.1::8082"],
            "tmpfs": [
                "/data:uid=1000,gid=1000,size=1m",
                "/config:uid=1000,gid=1000,size=1m",
            ],
            "volumes": [
                str(S.ROOT / "infrastructure/compose/Caddyfile") + ":/etc/caddy/Caddyfile:ro"
            ],
        }
        config = {
            "services": services,
            "networks": {
                "private": {"internal": True, "labels": labels},
                "loopback": {"internal": False, "labels": labels},
            },
        }
        compose_file = private / "compose.json"
        compose_file.write_text(json.dumps(config))
        compose_file.chmod(0o600)

        def compose(*args, timeout=60, stdin=None):
            return S.docker(
                "compose",
                "--project-name",
                project,
                "--env-file",
                str(env_file),
                "-f",
                str(compose_file),
                *args,
                values=values,
                timeout=timeout,
                stdin=stdin,
            )

        def ownership():
            ids = S.docker(
                "ps", "-aq", "--filter", "label=com.docker.compose.project=" + project
            ).split()
            if ids:
                for item in json.loads(S.docker("inspect", *ids)):
                    if item["Config"]["Labels"].get("cv.fincopilot.test-run") != nonce:
                        raise S.StackError(
                            "Refused: isolated identity container ownership mismatch."
                        )
            names = S.docker("network", "ls", "--format", "{{.Name}}").splitlines()
            for suffix in ("private", "loopback"):
                if project + "_" + suffix in names:
                    network = json.loads(S.docker("network", "inspect", project + "_" + suffix))[0]
                    if network["Labels"].get("cv.fincopilot.test-run") != nonce or network[
                        "Internal"
                    ] != (suffix == "private"):
                        raise S.StackError("Refused: isolated identity network ownership mismatch.")

        if S.docker("ps", "-aq", "--filter", "label=com.docker.compose.project=" + project).strip():
            raise S.StackError("Refused: isolated identity project already exists.")
        print(
            "Building separate identity test tags sequentially; live tags unchanged.",
            flush=True,
        )
        build_review_image("api", values)
        build_review_image("web", values)
        capture = None
        try:
            if capture_delivery:
                spec = importlib.util.spec_from_file_location(
                    "capture_harness", S.ROOT / "scripts/identity-capture-harness.py"
                )
                capture_module = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(capture_module)
                source_spec = importlib.util.spec_from_file_location(
                    "capture_source", S.ROOT / "scripts/review-source.py"
                )
                source = importlib.util.module_from_spec(source_spec)
                source_spec.loader.exec_module(source)
                image = json.loads(S.docker("image", "inspect", "fincopilot-api-tenant-test:dev"))[
                    0
                ]
                fingerprint = source.image_fingerprint(S.ROOT, "api")
                if image["Config"]["Labels"].get("cv.fincopilot.review-source") != fingerprint:
                    raise S.StackError("Owned capture API image source mismatch")
                config["services"]["capture"] = capture_module.capture_service(image["Id"], nonce)
                compose_file.write_text(json.dumps(config))
                compose_file.chmod(0o600)
                capture = capture_module.CaptureHarness(
                    root=S.ROOT,
                    private=private,
                    project=project,
                    nonce=nonce,
                    image_id=image["Id"],
                    fingerprint=fingerprint,
                    values=values,
                    compose_file=compose_file,
                    env_file=env_file,
                    docker=S.docker,
                    ownership=ownership,
                )
            print(
                "Starting disposable PG/Redis/Keycloak with synthetic credentials.",
                flush=True,
            )
            try:
                compose(
                    "up",
                    "-d",
                    "--wait",
                    "--wait-timeout",
                    "90",
                    "postgres",
                    "redis",
                    timeout=120,
                )
                compose("run", "--rm", "--no-deps", "migrate", timeout=60)
                compose(
                    "up",
                    "-d",
                    "--wait",
                    "--wait-timeout",
                    "240",
                    "keycloak",
                    "api",
                    "web",
                    "gateway",
                    timeout=270,
                )
            except S.StackError:
                print_startup_diagnostics(project, nonce)
                raise
            ownership()
            probe_source = (S.ROOT / "scripts/probe-identity-provider.py").read_text()
            catalog = json.loads(
                compose(
                    "exec",
                    "-T",
                    "api",
                    "python",
                    "-c",
                    probe_source,
                    stdin=json.dumps(
                        {"instance_id": nonce, "password": values["KEYCLOAK_ADMIN_PASSWORD"]}
                    ),
                    timeout=40,
                )
            )
            if (
                catalog.get("scope") != "owned-L1-installed-catalog-only"
                or catalog.get("version") != "26.8.2"
            ):
                raise S.StackError("Missing source-pinned internal identity catalog evidence")
            print("IDENTITY_CATALOG " + json.dumps(catalog, sort_keys=True), flush=True)
            ports = [compose("port", "gateway", str(p)).strip() for p in (8082, 8080)]
            if any(
                not re.fullmatch(r"127\.0\.0\.1:[0-9]+", p)
                or p.split(":")[1] in ("13000", "18000", "18080")
                for p in ports
            ):
                raise S.StackError("Refused: invalid isolated identity loopback binding.")
            control = private / "control.py"
            # Test-only operator control, guarded by exact project/nonce at every call.
            control.write_text(
                """import sys,json,re,hashlib,importlib.util
from pathlib import Path
spec=importlib.util.spec_from_file_location('stack',ROOT+'/scripts/dev-stack.py');s=importlib.util.module_from_spec(spec);spec.loader.exec_module(s)
project=PROJECT;nonce=NONCE;cmd=json.load(sys.stdin)
ids=s.docker('ps','-q','--filter','label=com.docker.compose.project='+project).split()
assert len(ids)==6
assert all(x['Config']['Labels'].get('cv.fincopilot.test-run')==nonce for x in json.loads(s.docker('inspect',*ids)))
def safe_failure(kind,error,traceback):
 category='guard' if issubclass(kind,AssertionError) else 'control'
 if isinstance(error,s.StackError):
  state=re.search(r'ERROR:\\s+([A-Z0-9]{5})\\b',str(error))
  category='sql-'+state.group(1) if state else 'command'
 sys.stderr.write('fixture-control-'+category+'\\n')
sys.excepthook=safe_failure
def compose(*args,stdin=None):
 if 'psql' in args:
  index=args.index('psql')+1
  args=(*args[:index],'-v','VERBOSITY=sqlstate',*args[index:])
 return s.docker('compose','--project-name',project,'--env-file',ENV,'-f',COMPOSE,*args,stdin=stdin)
if cmd['op']=='presentation_available':
 # Operator-only function, never an HTTP flag. The exact disposable project /
 # nonce ownership check above applies before this isolated rollout mutation.
 assert type(cmd.get('enabled')) is bool
 enabled='true' if cmd['enabled'] else 'false'
 compose('exec','-T','postgres','psql','-U','fincopilot_admin','-d','fincopilot_demo','-X','-v','ON_ERROR_STOP=1',stdin='SELECT app.presentation_set_availability('+enabled+');')
elif cmd['op'] in ('management_enroll','management_revoke'):
 # Protected operator fixture only, bound to this run's actual OIDC principal.
 actor="(SELECT id FROM app.users WHERE oidc_issuer='http://localhost:18080/realms/fincopilot-dev' AND oidc_subject='"+SUBJECT+"')"
 if cmd['op']=='management_enroll':
  sql="SELECT app.platform_management_enroll(jsonb_build_object('user_id',"+actor+",'capability','registry_read','scope_kind','platform','tenant_id',NULL,'expected_revision',0));"
 else:
  sql="SELECT app.platform_management_revoke(jsonb_build_object('grant_id',(SELECT id FROM app.platform_management_grants WHERE user_id="+actor+" AND capability='registry_read' AND scope_kind='platform' AND status='active'),'expected_revision',1));"
 compose('exec','-T','postgres','psql','-U','fincopilot_migrator','-d','fincopilot_demo','-X','-v','ON_ERROR_STOP=1',stdin=sql)
elif cmd['op'] in ('enroll','enroll_context_member','seed_member','revoke','suspend','seed_finance','share_business','seed_portal','portal_reviewer'):
 sql="SELECT id FROM app.tenants WHERE slug='fincopilot';"
 tenant=compose('exec','-T','postgres','psql','-U','fincopilot_admin','-d','fincopilot_demo','-XAtqc',sql).strip()
 assert re.fullmatch(r'[a-f0-9-]{36}',tenant)
 if cmd['op']=='enroll':
  sql="INSERT INTO app.tenants(id,slug,display_name) VALUES ('"+PARTNER+"','harbor-review','Harbor'); INSERT INTO app.tenant_settings(tenant_id,display_name,accent_color,canvas_color,text_color,features) VALUES ('"+PARTNER+"','Harbor','#7a3f18','#fff7ed','#332419','{\\"workspace_management\\":true}'); "
  for t,role in [(tenant,'tenant_user'),(PARTNER,'tenant_admin')]:
   sql+="INSERT INTO app.tenant_memberships(tenant_id,user_id,role) SELECT '"+t+"',id,'"+role+"' FROM app.users WHERE oidc_issuer='http://localhost:18080/realms/fincopilot-dev' AND oidc_subject='"+SUBJECT+"'; "
 elif cmd['op']=='enroll_context_member':
  # Existing tenant_user role only, for a newly registered synthetic principal.
  # No membership in another principal's financial workspace is created.
  member=cmd['member']
  assert re.fullmatch(r'[a-f0-9-]{36}',member)
  sql="INSERT INTO app.tenant_memberships(tenant_id,user_id,role) VALUES ('"+tenant+"','"+member+"','tenant_user');"
 elif cmd['op']=='seed_member':
  member=cmd['member']
  assert member=='23100000-0000-4000-8000-000000000001'
  # Earlier suspension evidence is complete. Restore only this nonce-owned
  # fixture tenant before its separate membership scenario; no runtime bypass.
  sql="UPDATE app.tenants SET status='active' WHERE id='"+PARTNER+"'; INSERT INTO app.users(id,oidc_issuer,oidc_subject) VALUES ('"+member+"','http://localhost:18080/realms/fincopilot-dev','p231-owned-participant'); INSERT INTO app.tenant_memberships(tenant_id,user_id,role) VALUES ('"+PARTNER+"','"+member+"','tenant_user');"
 elif cmd['op']=='seed_portal':
  sql="INSERT INTO app.projects(id,tenant_id,name) VALUES ('HOSTED_PROJECT','"+tenant+"','Financial Copilot review'); INSERT INTO app.project_memberships(tenant_id,project_id,user_id,role) SELECT '"+tenant+"','HOSTED_PROJECT',id,'owner' FROM app.users WHERE oidc_subject='"+SUBJECT+"'; INSERT INTO app.feedback_notes(tenant_id,project_id,author_id,target,kind,title,body,visibility) SELECT '"+tenant+"','HOSTED_PROJECT',id,'project','implementation_note','Internal hosted sentinel','Synthetic internal implementation note.','internal' FROM app.users WHERE oidc_subject='"+SUBJECT+"';"
 elif cmd['op']=='portal_reviewer':
  sql="UPDATE app.project_memberships SET role='reviewer',version=version+1 WHERE project_id='HOSTED_PROJECT';"
 elif cmd['op']=='seed_finance':
  workspace=cmd['workspace']
  assert re.fullmatch(r'[a-f0-9-]{36}',workspace)
  namespace='HOSTED_NAMESPACE'
  account=json.dumps({'external_id':'hosted-cash','name':'Synthetic hosted cash','currency':'USD','currency_exponent':2,'account_type':'checking','ownership':'individual','usage':'personal'})
  facts=json.dumps({'amount_minor':'-9007199254740993','source_amount_minor':'-9007199254740993','source_sign':'debit_negative','currency':'USD','currency_exponent':2,'transaction_date':'2026-11-25','status':'posted','merchant_name':None,'provider_category':None})
  balance=json.dumps({'currency':'USD','currency_exponent':2,'current_minor':'100','available_minor':None,'credit_limit_minor':None,'available_credit_minor':None,'observed_at':None})
  sql="BEGIN; INSERT INTO app.provider_namespaces(id,tenant_id,provider,environment,configuration_ref) VALUES ('"+namespace+"','"+tenant+"','mock','synthetic','reviewed_hosted'); SET LOCAL ROLE fincopilot_app; "
  sql+="SELECT set_config('fincopilot.user_id',(SELECT id::text FROM app.users WHERE oidc_issuer='http://localhost:18080/realms/fincopilot-dev' AND oidc_subject='"+SUBJECT+"'),true); SELECT * FROM app.verify_tenant('"+tenant+"'); SELECT set_config('fincopilot.tenant_id','"+tenant+"',true); "
  sql+="DO $$ DECLARE link uuid; account uuid; BEGIN link=app.finance_connection('"+workspace+"','"+namespace+"','hosted-link'); account=app.finance_account('"+workspace+"',link,'"+account+"'::jsonb); PERFORM app.finance_import('"+workspace+"',account,'hosted-source',0,'"+facts+"'::jsonb); PERFORM app.finance_balance('"+workspace+"',account,'hosted-observation','"+balance+"'::jsonb); END $$; COMMIT;"
 elif cmd['op']=='share_business':
  workspace,business,recipient=[cmd[x] for x in ('workspace','business','recipient')]
  assert all(re.fullmatch(r'[a-f0-9-]{36}',x) for x in (workspace,business,recipient))
  facts=json.dumps({'amount_minor':'-120000','source_amount_minor':'-120000','source_sign':'debit_negative','currency':'USD','currency_exponent':2,'transaction_date':'2026-11-25','status':'posted','merchant_name':'Synthetic shared business merchant','provider_category':None})
  classification=json.dumps({'purpose':'unknown','category':None,'economic_type':'expense','tax_review_status':'not_reviewed','source_revision':1,'classification_revision':0,'provenance':'user_confirmed','confidence':None,'model_version':None})
  parts=json.dumps([{'workspace_id':business,'amount_minor':'-84000','currency':'USD','currency_exponent':2,'purpose':'business'},{'workspace_id':workspace,'amount_minor':'-36000','currency':'USD','currency_exponent':2,'purpose':'personal'}])
  # Maintenance enrolls a synthetic fixture only. Every financial operation and
  # grant below runs as the real Owner through the accepted restricted functions.
  sql="BEGIN; INSERT INTO app.tenant_memberships(tenant_id,user_id,role) VALUES ('"+tenant+"','"+recipient+"','tenant_user'); INSERT INTO app.memberships(id,tenant_id,workspace_id,user_id,role) VALUES (gen_random_uuid(),'"+tenant+"','"+business+"','"+recipient+"','Accountant'); SET LOCAL ROLE fincopilot_app; "
  sql+="SELECT set_config('fincopilot.user_id',(SELECT id::text FROM app.users WHERE oidc_subject='"+SUBJECT+"'),true); SELECT * FROM app.verify_tenant('"+tenant+"'); SELECT set_config('fincopilot.tenant_id','"+tenant+"',true); "
  sql+="DO $$ DECLARE account uuid; target uuid; snapshot jsonb; BEGIN SELECT id INTO STRICT account FROM app.accounts WHERE source_workspace_id='"+workspace+"' AND external_id='hosted-cash'; target=app.finance_import('"+workspace+"',account,'hosted-business-portion',0,'"+facts+"'::jsonb); PERFORM app.finance_classify('"+workspace+"',target,'"+classification+"'::jsonb); snapshot=app.attribution_snapshot(target); PERFORM app.attribution_review(target,snapshot->>'input_token',(snapshot->>'review_revision')::integer,'mixed','confirmed',gen_random_uuid(),'"+parts+"'::jsonb); snapshot=app.attribution_snapshot(target); PERFORM app.business_projection_grant(target,snapshot->>'input_token','"+business+"','"+recipient+"',gen_random_uuid()); END $$; COMMIT;"
 elif cmd['op']=='revoke': sql="UPDATE app.tenant_memberships SET status='revoked' WHERE tenant_id='"+tenant+"';"
 else: sql="UPDATE app.tenants SET status='suspended' WHERE id='"+PARTNER+"';"
 compose('exec','-T','postgres','psql','-U','fincopilot_admin','-d','fincopilot_demo','-X','-v','ON_ERROR_STOP=1',stdin=sql)
elif cmd['op']=='expire':
 assert re.fullmatch(r'[a-f0-9]{64}',cmd['cookie'])
 key='fc:'+nonce+':auth:session:'+hashlib.sha256(cmd['cookie'].encode()).hexdigest()
 assert compose('exec','-T','redis','sh','-ec','REDISCLI_AUTH="$REDIS_PASSWORD" redis-cli EXPIRE '+key+' 1').strip()=='1'
else: raise ValueError('Unsupported fixture action')
print('ok')
""".replace("ROOT", repr(str(S.ROOT)))
                .replace("project=PROJECT", "project=" + repr(project))
                .replace("NONCE", repr(nonce))
                .replace("ENV", repr(str(env_file)))
                .replace("COMPOSE", repr(str(compose_file)))
                .replace("PARTNER", repr(str(uuid4())))
                .replace("SUBJECT", repr(subject))
                .replace("HOSTED_NAMESPACE", str(uuid4()))
                .replace("HOSTED_PROJECT", str(uuid4()))
            )
            control.chmod(0o600)
            compile(control.read_text(), str(control), "exec")
            # Private, generated synthetic metric DTOs only. Never auth/session
            # material or raw diagnostics on stdout; preserve for adapter replay.
            diagnostic_dir = Path(
                tempfile.mkdtemp(prefix="p21727-synthetic-ui-", dir=private.parent)
            )
            diagnostic_dir.chmod(0o700)
            (diagnostic_dir / "identity-provider.json").write_text(
                json.dumps(catalog), encoding="utf-8"
            )
            (diagnostic_dir / "identity-provider.json").chmod(0o600)
            payload = {
                "web": "http://" + ports[0],
                "idp": "http://" + ports[1],
                "control": str(control),
                "password": values["FINCOPILOT_DEMO_PASSWORD"],
                "registration_password": secrets.token_hex(32),
                "username": "tenant-review-" + secrets.token_hex(8),
                "diagnostic_path": str(diagnostic_dir / "unified.json"),
            }
            if capture is not None:
                payload["capture_control"] = str(capture.start_supervisor())
            result = subprocess.run(
                ["node", "apps/web/tests/tenant-identity.mjs"],
                cwd=S.ROOT,
                input=json.dumps(payload),
                text=True,
                capture_output=True,
                # Additional real Business/Unified activation and presentation
                # cutover/parity flows; SQL and per-request deadlines stay fixed.
                timeout=600 if capture_delivery else 360,
            )
            if result.returncode:
                # Closed diagnostic categories and static SQL function names;
                # never persist/print raw PostgreSQL logs, statements or values.
                database_logs = compose("logs", "--no-color", "--tail", "500", "postgres")
                database_categories = [
                    category
                    for category, marker in (
                        ("statement-timeout", "due to statement timeout"),
                        ("lock-timeout", "due to lock timeout"),
                        ("deadlock", "deadlock detected"),
                        ("ambiguous-column", "is ambiguous"),
                        ("missing-object", "does not exist"),
                        ("multiple-rows", "returned more than one row"),
                        ("invalid-transaction", "current transaction is aborted"),
                    )
                    if marker in database_logs
                ]
                database_functions = sorted(
                    set(
                        re.findall(
                            r"PL/pgSQL function ([a-z_][a-z0-9_.]{0,79})\([^\n)]*\) line [0-9]+",
                            database_logs,
                        )
                    )
                )[:12]
                database_summary = {
                    "categories": database_categories,
                    "functions": database_functions,
                }
                (diagnostic_dir / "database.json").write_text(
                    json.dumps(database_summary), encoding="utf-8"
                )
                (diagnostic_dir / "database.json").chmod(0o600)
                message = result.stderr.strip()
                safe = re.search(
                    r"Tenant identity check failed at: [a-zA-Z0-9 /-]{1,240}\.", message
                )
                if safe:
                    message = safe.group(0)
                    diagnostic = compose("logs", "--no-color", "--tail", "100", "api")
                    rejected = re.findall(
                        r"callback_rejected stage=(state|exchange|access|id_token)\b",
                        diagnostic,
                    )
                    if rejected:
                        message = message[:-1] + " server " + rejected[-1].replace("_", " ") + "."
                    provider_logs = compose("logs", "--no-color", "--tail", "100", "keycloak")
                    provider_errors = re.findall(r'error="?([a-z_]+)"?', provider_logs)
                    if provider_errors:
                        message = (
                            message[:-1]
                            + " provider "
                            + provider_errors[-1].replace("_", " ")
                            + "."
                        )
                    raise S.StackError(message)
                raise S.StackError(
                    "Isolated hosted identity browser check failed; sensitive output suppressed."
                )
            summary = json.loads(result.stdout)
            if not summary.get("passed"):
                raise S.StackError("Incomplete hosted identity evidence.")
            if capture_delivery:
                if not capture.cleanup_verified or not capture.logs_verified:
                    raise S.StackError("Missing owned capture cleanup/secret-log verification")
                evidence = {
                    **validated_capture_summary(summary.get("identity_capture")),
                    "secret_log_leak_detected": False,
                }
                proof = diagnostic_dir / "identity-capture.json"
                proof.write_text(json.dumps(evidence, sort_keys=True))
                proof.chmod(0o600)
                print("IDENTITY_CAPTURE " + json.dumps(evidence, sort_keys=True), flush=True)
            print(
                "PASS actual isolated Keycloak OIDC/PKCE, registration, immutable principal and no automatic enrollment.",
                flush=True,
            )
            print(
                "PASS explicit A/B sessions, stale proofs/CSRF/foreign scope denial, revocation and suspension.",
                flush=True,
            )
            print(
                "PASS tenant-isolated Owner creation/personal/household/two businesses, selector/Unified/settings, stale versions/drafts and cross-tenant denial.",
                flush=True,
            )
            print(
                "PASS actual nine-phase repository snapshot, persisted project feedback after reload and internal-note denial after reviewer role change.",
                flush=True,
            )
            print(
                "PASS real tenant financial reads/exact huge money/null balance/user classification and cross-tenant/admin denial; hosted logout/replay and actual Redis TTL expiry.",
                flush=True,
            )
            if summary.get("privacy_lifecycle") is not True:
                raise S.StackError("Missing hosted privacy lifecycle evidence.")
            if (
                summary.get("context_dashboards") is not True
                or summary.get("modern_presentation") is not True
            ):
                raise S.StackError("Missing actual context dashboard/presentation evidence.")
            print(
                "PASS actual recipient granted summary/minimization/revocation; isolated multi-business Owner/Unified dashboards with separate currencies.",
                flush=True,
            )
            print(
                "PASS actual Modern persistence/canonical transaction parity, protected rollout fallback and new-principal default.",
                flush=True,
            )
            print(
                "PASS actual Keycloak forced reauthentication, signed fresh action proof, one-use queued export and mobile privacy controls.",
                flush=True,
            )
            if summary.get("platform_management") is not True:
                raise S.StackError("Missing actual separate manual management authority evidence")
            print(
                "PASS actual current management grant without financial selection, no role inference, exact capability and revocation denial.",
                flush=True,
            )
            if summary.get("tenant_member_management") is not True:
                raise S.StackError("Missing actual tenant member administration evidence.")
            print(
                "PASS actual administrator directory, confirmed membership changes, last-admin rejection, self-demotion and stale browser denial.",
                flush=True,
            )
            if summary.get("data_access_privacy") is not True:
                raise S.StackError(
                    "Missing actual customer access transparency/withdrawal evidence."
                )
            print(
                "PASS actual customer review transparency, confirmed withdrawal, retained Owner access and mobile privacy layout.",
                flush=True,
            )
        finally:
            original_failure = sys.exc_info()[0] is not None
            capture_cleanup_failed = False
            if capture is not None:
                try:
                    capture.close()
                except Exception:
                    capture_cleanup_failed = True
                print(
                    "IDENTITY_CAPTURE_LIFECYCLE "
                    + json.dumps(capture.lifecycle_proof(), sort_keys=True),
                    flush=True,
                )
                print(
                    "IDENTITY_CAPTURE_LOG_FINDINGS "
                    + json.dumps(capture.log_findings(), sort_keys=True),
                    flush=True,
                )
            ownership()
            compose("down", "--timeout", "15", timeout=60)
            if S.docker(
                "ps", "-aq", "--filter", "label=com.docker.compose.project=" + project
            ).strip():
                raise S.StackError("Isolated identity cleanup incomplete.")
            print(
                "Removed only disposable identity resources; shared realm/users/DB/runtime untouched.",
                flush=True,
            )
            if capture_cleanup_failed and not original_failure:
                raise S.StackError("Owned identity capture cleanup could not be verified")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--capture-delivery",
        action="store_true",
        help="Approved private capture fixture; no external delivery",
    )
    arguments = parser.parse_args()
    try:
        import fcntl

        with (S.ROOT.parent / "deployment-records/backend-verification.lock").open("a") as lock:
            try:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                raise S.StackError(
                    "Another verification run owns the compact-VM resource lock."
                ) from None
            main(capture_delivery=arguments.capture_delivery)
    except S.StackError as error:
        raise SystemExit(str(error)) from None
    except Exception:
        raise SystemExit(
            "Isolated identity verification failed; credentials/diagnostics suppressed."
        ) from None
