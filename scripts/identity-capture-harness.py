"""Fixed private controls for the approved nonce-owned identity capture fixture.

No import or constructor starts a service. The identity verifier owns this
supervisor, its capture subprocess and its eventual cleanup. Message content
travels only through private process/socket pipes, never configuration files.
"""

import hmac
import json
import os
import re
import secrets
import socket
import socketserver
import stat
import subprocess
import threading
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from uuid import UUID, uuid4


class CaptureHarnessError(Exception):
    pass


def deny():
    raise CaptureHarnessError("Owned capture fixture is unavailable") from None


def capture_service(image_id, nonce):
    if not re.fullmatch(r"sha256:[a-f0-9]{64}", image_id) or not re.fullmatch(
        r"[a-f0-9]{32}", nonce
    ):
        deny()
    return {
        "image": image_id,
        "user": "10001:10001",
        "profiles": ["capture"],
        "command": ["python", "-m", "fincopilot_api.identity_capture_protocol"],
        "environment": {
            "FINCOPILOT_APP_ENV": "development",
            "FINCOPILOT_DATA_MODE": "synthetic",
            "FINCOPILOT_INSTANCE_ID": nonce,
        },
        "stdin_open": True,
        "tty": False,
        "read_only": True,
        "mem_limit": "64m",
        "cpus": 0.25,
        "pids_limit": 32,
        "cap_drop": ["ALL"],
        "security_opt": ["no-new-privileges:true"],
        "restart": "no",
        "logging": {"driver": "none"},
        "labels": {"cv.fincopilot.test-run": nonce},
        "networks": ["private"],
        "tmpfs": ["/tmp/identity-capture:rw,noexec,nosuid,size=2m,mode=0700,uid=10001,gid=10001"],
    }


def validate_capture_container(item, *, project, nonce, image_id):
    try:
        if project != "fincopilot-p005-" + nonce[:12]:
            deny()
        labels = item["Config"]["Labels"]
        env = dict(value.split("=", 1) for value in item["Config"]["Env"])
        host = item["HostConfig"]
        if (
            labels.get("com.docker.compose.project") != project
            or labels.get("com.docker.compose.service") != "capture"
            or labels.get("cv.fincopilot.test-run") != nonce
            or item["Image"] != image_id
            or item["Config"].get("User") != "10001:10001"
            or env.get("FINCOPILOT_APP_ENV") != "development"
            or env.get("FINCOPILOT_DATA_MODE") != "synthetic"
            or env.get("FINCOPILOT_INSTANCE_ID") != nonce
            or host.get("Memory") != 67108864
            or host.get("NanoCpus") != 250000000
            or host.get("PidsLimit") != 32
            or host.get("ReadonlyRootfs") is not True
            or host.get("Privileged", False) is not False
            or host.get("Binds")
            or host.get("PortBindings")
            or set(host.get("CapDrop") or []) != {"ALL"}
            or not {"no-new-privileges", "no-new-privileges:true"}.intersection(
                host.get("SecurityOpt") or []
            )
            or host.get("LogConfig", {}).get("Type") != "none"
            or set(item["NetworkSettings"]["Networks"]) != {project + "_private"}
            or any(
                value is not None for value in (item["NetworkSettings"].get("Ports") or {}).values()
            )
        ):
            deny()
    except Exception:
        deny()


def _uuid(value):
    try:
        if not isinstance(value, str) or str(UUID(value)) != value:
            deny()
    except Exception:
        deny()


def validate_command(value):
    fields = {
        "begin": set(),
        "register": {"actor_handle", "purpose"},
        "captures": {"actor_handle"},
        "read": {"actor_handle", "request_id", "consume"},
        "issuer_state": {"actor_handle"},
        "profile": {"mode"},
        "transport_checks": set(),
        "finish": set(),
    }
    if (
        not isinstance(value, dict)
        or not isinstance(value.get("op"), str)
        or value["op"] not in fields
    ):
        deny()
    allowed = fields[value["op"]] | {"op"}
    required = allowed - ({"consume"} if value["op"] == "read" else set())
    if not required <= value.keys() or not value.keys() <= allowed:
        deny()
    for name in ("actor_handle", "request_id"):
        if name in value:
            _uuid(value[name])
    if "purpose" in value and value["purpose"] != "email_verification":
        deny()
    if "mode" in value and value["mode"] not in {"normal", "expiry"}:
        deny()
    if "consume" in value and type(value["consume"]) is not bool:
        deny()
    return dict(value)


def _private(path, mode):
    try:
        info = path.lstat()
        if path.is_symlink() or info.st_uid != os.getuid() or stat.S_IMODE(info.st_mode) != mode:
            deny()
        return info
    except Exception:
        deny()


def _write_private(path, value):
    descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    with os.fdopen(descriptor, "w") as stream:
        stream.write(value)


CONTROL_CLIENT = r"""
import json,os,socket,sys
try:
 p=json.loads(sys.stdin.read(262145));assert set(p)=={'instance_id','command'}
 assert os.environ.get('FINCOPILOT_APP_ENV')=='development'
 assert os.environ.get('FINCOPILOT_DATA_MODE')=='synthetic'
 assert os.environ.get('FINCOPILOT_INSTANCE_ID')==p['instance_id']
 with socket.socket(socket.AF_UNIX,socket.SOCK_STREAM) as s:
  s.settimeout(5);s.connect('/tmp/identity-capture/control.sock')
  s.sendall(json.dumps(p['command'],ensure_ascii=False).encode()+b'\n')
  data=bytearray()
  while not data.endswith(b'\n') and len(data)<=262144:
   part=s.recv(min(8192,262145-len(data)));assert part;data.extend(part)
 assert len(data)<=262144
 result=json.loads(data);assert isinstance(result,dict)
 print(json.dumps(result,ensure_ascii=False))
except Exception:
 raise SystemExit('Private capture control unavailable') from None
"""


ADMIN_CLIENT = r"""
import json,re,sys,urllib.request,urllib.parse
from fincopilot_api.settings import load_settings
class NoRedirect(urllib.request.HTTPRedirectHandler):
 def redirect_request(self,*args,**kwargs):raise ValueError('No redirects')
try:
 p=json.loads(sys.stdin.read(16385));s=load_settings()
 assert s.app_env=='development' and s.data_mode=='synthetic' and s.instance_id==p['instance_id']
 assert re.fullmatch('[a-f0-9]{32}',p['instance_id']) and re.fullmatch('[a-f0-9]{64}',p['password'])
 base='http://keycloak:8080';realm='/admin/realms/fincopilot-dev'
 opener=urllib.request.build_opener(urllib.request.ProxyHandler({}),NoRedirect())
 def request(path,method='GET',body=None,token=None):
  headers={}
  if token:headers['Authorization']='Bearer '+token
  if body is not None:headers['Content-Type']='application/json';body=json.dumps(body).encode()
  with opener.open(urllib.request.Request(base+path,data=body,headers=headers,method=method),timeout=5) as r:data=r.read(262145)
  assert len(data)<=262144
  return json.loads(data) if data else None
 form=urllib.parse.urlencode({'client_id':'admin-cli','grant_type':'password','username':'p238-owned-operator','password':p['password']}).encode()
 with opener.open(urllib.request.Request(base+'/realms/master/protocol/openid-connect/token',data=form),timeout=5) as r:raw=r.read(16385)
 assert len(raw)<=16384;token=json.loads(raw)['access_token']
 current=request(realm,token=token);assert current['realm']=='fincopilot-dev' and current['enabled']
 assert not (current.get('attributes') or {}).get('actionTokenGeneratedByUserLifespan.verify-email')
 action=request(realm+'/authentication/required-actions/VERIFY_EMAIL',token=token)
 configured=(action.get('config') or {}).get('emailResendCooldownSeconds')
 cooldown=int(configured) if configured is not None else 30
 assert 1<=cooldown<=60
 op=p['op']
 if op=='snapshot':
  assert not current.get('smtpServer') and current.get('verifyEmail') is False
  result={'ok':True,'original':{'verify_email':False,'ttl_seconds':current['actionTokenGeneratedByUserLifespan']}}
 elif op=='configure':
  assert not current.get('smtpServer') and current.get('verifyEmail') is False
  original={'verify_email':False,'ttl_seconds':current['actionTokenGeneratedByUserLifespan']}
  assert type(original['ttl_seconds']) is int and 1<=original['ttl_seconds']<=86400
  for key in ('smtp_user','smtp_password'):assert re.fullmatch('[A-Za-z0-9_-]{22,128}',p[key])
  current.update(verifyEmail=True,actionTokenGeneratedByUserLifespan=300,smtpServer={'host':'capture','port':'2525','from':'noreply@example.invalid','auth':'true','user':p['smtp_user'],'password':p['smtp_password'],'ssl':'false','starttls':'false'})
  request(realm,'PUT',current,token)
  observed=request(realm,token=token)
  assert observed['verifyEmail'] is True and observed['smtpServer']['host']=='capture' and observed['smtpServer']['port']=='2525'
  result={'ok':True,'original':original,'cooldown_seconds':cooldown,'cooldown_provenance':'configured' if configured is not None else 'pinned-provider-default','ttl_seconds':300}
 elif op=='profile':
  assert p['mode'] in ('normal','expiry') and current['smtpServer']['host']=='capture'
  ttl=300 if p['mode']=='normal' else 10
  current['actionTokenGeneratedByUserLifespan']=ttl;request(realm,'PUT',current,token)
  observed=request(realm,token=token);assert observed['actionTokenGeneratedByUserLifespan']==ttl
  result={'ok':True,'ttl_seconds':ttl,'cooldown_seconds':cooldown}
 elif op=='observe':
  assert re.fullmatch('capture-[a-f0-9]{32}',p['username'])
  users=request(realm+'/users?'+urllib.parse.urlencode({'username':p['username'],'exact':'true'}),token=token)
  assert isinstance(users,list) and len(users)<=1
  if users:
   user=users[0];assert user['username']==p['username'] and re.fullmatch('[a-f0-9-]{36}',user['id'])
   assert type(user.get('emailVerified')) is bool
   result={'ok':True,'subject':user['id'],'email_verified':user['emailVerified']}
  else:result={'ok':True,'subject':None,'email_verified':None}
 elif op=='restore':
  old=p['original'];assert set(old)=={'verify_email','ttl_seconds'} and old['verify_email'] is False and type(old['ttl_seconds']) is int and 1<=old['ttl_seconds']<=86400
  assert not current.get('smtpServer') or current['smtpServer']['host']=='capture'
  current.update(verifyEmail=False,actionTokenGeneratedByUserLifespan=old['ttl_seconds'],smtpServer={})
  request(realm,'PUT',current,token);observed=request(realm,token=token)
  assert not observed.get('smtpServer') and observed['verifyEmail'] is False
  result={'ok':True,'restored':True}
 else:raise ValueError('Unknown operation')
 print(json.dumps(result))
except Exception:
 raise SystemExit('Owned capture issuer operation unavailable') from None
"""


SMTP_CLIENT = r"""
import json,smtplib,sys
try:
 p=json.loads(sys.stdin.read(16385))
 def connect(password=None):
  s=smtplib.SMTP('capture',2525,timeout=5);s.ehlo();s.login(p['user'],password or p['password']);return s
 result={}
 try:connect('invalid-private-fixture-password')
 except smtplib.SMTPAuthenticationError:result['smtp_wrong_password_denied']=True
 with connect() as s:
  try:s.sendmail('noreply@example.invalid',['unknown-owned@example.invalid'],'Subject: synthetic\r\n\r\nno challenge')
  except smtplib.SMTPRecipientsRefused:result['unknown_alias_denied']=True
 with connect() as s:
  try:s.sendmail('noreply@example.invalid',[p['alias']],'Subject: synthetic\r\n\r\n'+'x'*65537)
  except (smtplib.SMTPSenderRefused,smtplib.SMTPDataError):result['oversized_message_denied']=True
 with connect() as s:s.sendmail('noreply@example.invalid',[p['alias']],'Subject: synthetic transport\r\n\r\n'+p['sentinel'])
 result['smtp_capture_sent']=True
 print(json.dumps(result))
except Exception:
 raise SystemExit('Owned capture SMTP probe unavailable') from None
"""


class CaptureHarness:
    def __init__(
        self,
        *,
        root,
        private,
        project,
        nonce,
        image_id,
        fingerprint,
        values,
        compose_file,
        env_file,
        docker,
        ownership,
    ):
        self.root, self.private = Path(root), Path(private)
        self.project, self.nonce, self.image_id = project, nonce, image_id
        self.fingerprint, self.values = fingerprint, values
        self.compose_file, self.env_file = Path(compose_file), Path(env_file)
        self.docker, self.ownership = docker, ownership
        capture_service(image_id, nonce)
        if project != "fincopilot-p005-" + nonce[:12]:
            deny()
        self.process = None
        self.server = self.thread = None
        self._key = secrets.token_urlsafe(32)
        self._authority = secrets.token_urlsafe(32)
        self._smtp_user, self._smtp_password = secrets.token_urlsafe(18), secrets.token_urlsafe(32)
        self._run = str(uuid4())
        self._actors = {}
        self._original = None
        self._started = False
        self._finished = False
        self.cleanup_verified = False
        self._private_inodes = {}
        self._capture_started_at = None
        self._capture_aliases = set()
        self.logs_verified = False

    def _docker(self, *args, stdin=None, timeout=20):
        try:
            return self.docker(*args, values=self.values, stdin=stdin, timeout=timeout)
        except Exception:
            deny()

    def _compose(self, *args, stdin=None, timeout=20):
        return self._docker(
            "compose",
            "--project-name",
            self.project,
            "--env-file",
            str(self.env_file),
            "-f",
            str(self.compose_file),
            *args,
            stdin=stdin,
            timeout=timeout,
        )

    def _guard(self):
        self.ownership()
        ids = self._docker(
            "ps", "-q", "--filter", "label=com.docker.compose.project=" + self.project
        ).split()
        inspected = json.loads(self._docker("inspect", *ids)) if ids else []
        expected = {"postgres", "redis", "keycloak", "api", "web", "gateway"}
        observed = []
        for item in inspected:
            labels = item["Config"]["Labels"]
            name = labels.get("com.docker.compose.service")
            if (
                labels.get("cv.fincopilot.test-run") != self.nonce
                or labels.get("com.docker.compose.project") != self.project
            ):
                deny()
            if name == "api" and item["Image"] != self.image_id:
                deny()
            observed.append(name)
        if len(observed) != len(set(observed)) or set(observed) not in (
            expected,
            expected | {"capture"},
        ):
            deny()
        image = json.loads(self._docker("image", "inspect", self.image_id))[0]
        if image["Config"]["Labels"].get("cv.fincopilot.review-source") != self.fingerprint:
            deny()

    def _capture_id(self):
        ids = self._docker(
            "ps",
            "-q",
            "--filter",
            "label=com.docker.compose.project=" + self.project,
            "--filter",
            "label=com.docker.compose.service=capture",
        ).split()
        if len(ids) != 1:
            deny()
        item = json.loads(self._docker("inspect", ids[0]))[0]
        validate_capture_container(
            item, project=self.project, nonce=self.nonce, image_id=self.image_id
        )
        return ids[0]

    def _control(self, command):
        identifier = self._capture_id()
        raw = self._docker(
            "exec",
            "-i",
            identifier,
            "python",
            "-c",
            CONTROL_CLIENT,
            stdin=json.dumps({"instance_id": self.nonce, "command": command}),
        )
        result = json.loads(raw)
        if not isinstance(result, dict):
            deny()
        return result

    def _admin(self, operation, **fields):
        payload = {
            "instance_id": self.nonce,
            "password": self.values["KEYCLOAK_ADMIN_PASSWORD"],
            "op": operation,
            **fields,
        }
        result = json.loads(
            self._compose(
                "exec", "-T", "api", "python", "-c", ADMIN_CLIENT, stdin=json.dumps(payload)
            )
        )
        if result.get("ok") is not True:
            deny()
        return result

    def _begin(self):
        if self._started or self._finished:
            deny()
        self._guard()
        self._capture_started_at = datetime.now(timezone.utc).isoformat()
        argv = [
            "sudo",
            "-n",
            "docker",
            "--host",
            "unix:///var/run/docker.sock",
            "compose",
            "--project-name",
            self.project,
            "--env-file",
            str(self.env_file),
            "-f",
            str(self.compose_file),
            "--profile",
            "capture",
            "run",
            "-T",
            "--rm",
            "--use-aliases",
            "--no-deps",
            "capture",
        ]
        config = {
            "capture": {
                "app_env": "development",
                "data_mode": "synthetic",
                "mode": "capture",
                "run_id": self._run,
                "instance_nonce": self.nonce,
                "fixture_authorized": True,
            },
            "authority": self._authority,
            "smtp_username": self._smtp_user,
            "smtp_password": self._smtp_password,
        }
        clean = {key: os.environ[key] for key in ("HOME", "PATH", "TERM") if key in os.environ}
        self.process = subprocess.Popen(
            argv,
            cwd=self.root,
            env=clean,
            stdin=subprocess.PIPE,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            text=True,
        )
        self._started = True
        self.process.stdin.write(json.dumps(config) + "\n")
        self.process.stdin.close()
        self.process.stdin = None
        deadline = time.monotonic() + 20
        while True:
            try:
                if self.process.poll() is not None:
                    deny()
                self._control({"op": "status", "authority": self._authority, "binding": {}})
                break
            except Exception:
                if time.monotonic() >= deadline:
                    deny()
                time.sleep(0.2)
        self._original = self._admin("snapshot")["original"]
        current = self._admin(
            "configure", smtp_user=self._smtp_user, smtp_password=self._smtp_password
        )
        now = datetime.now(timezone.utc)
        guard = self._compose(
            "exec",
            "-T",
            "postgres",
            "psql",
            "-U",
            "fincopilot_migrator",
            "-d",
            "fincopilot_demo",
            "-XAtqc",
            "SELECT environment||'|'||data_mode||'|'||project||'|'||instance_id FROM infra.environment_guard;",
        ).strip()
        if guard != "development|synthetic|fincopilot-dev|" + self.nonce:
            deny()
        tenant = self._compose(
            "exec",
            "-T",
            "postgres",
            "psql",
            "-U",
            "fincopilot_migrator",
            "-d",
            "fincopilot_demo",
            "-XAtqc",
            "SELECT id FROM app.tenants WHERE slug='fincopilot';",
        ).strip()
        _uuid(tenant)
        result = {}
        for name in ("primary", "resend", "cross_browser", "expiry"):
            actor = str(uuid4())
            alias = "owned-" + uuid4().hex + "@example.invalid"
            binding = {
                "run_id": self._run,
                "actor_id": actor,
                "tenant_id": tenant,
                "recipient_ref": str(uuid4()),
                "purpose": "email_verification",
                "attempt_id": str(uuid4()),
                "browser_binding": secrets.token_hex(32),
                "generation": str(uuid4()),
                "issued_at": now.isoformat(),
                "expires_at": (now + timedelta(seconds=580)).isoformat(),
            }
            row = {
                "actor_handle": actor,
                "username": "capture-" + uuid4().hex,
                "recipient": alias,
                "binding": binding,
            }
            self._actors[actor] = row
            self._capture_aliases.add(alias)
            result[name] = {key: row[key] for key in ("actor_handle", "username", "recipient")}
        return {
            "ok": True,
            "actors": result,
            "cooldown_seconds": current["cooldown_seconds"],
            "cooldown_provenance": current["cooldown_provenance"],
            "ttl_seconds": 300,
            "internal_only": True,
            "no_host_ports": True,
        }

    def dispatch(self, command):
        try:
            command = validate_command(command)
            op = command["op"]
            self._guard()
            if op == "begin":
                return self._begin()
            if op == "finish":
                return self.finish()
            if not self._started or self._finished:
                deny()
            if op == "profile":
                return self._admin("profile", mode=command["mode"])
            if op == "transport_checks":
                return self._transport_checks()
            row = self._actors.get(command["actor_handle"])
            if row is None:
                deny()
            binding = row["binding"]
            payload = {"authority": self._authority, "binding": binding}
            if op == "register":
                return self._control({"op": "register", **payload, "recipient": row["recipient"]})
            if op == "captures":
                return self._control({"op": "status", **payload})
            if op == "read":
                return self._control(
                    {
                        "op": "read",
                        **payload,
                        "request_id": command["request_id"],
                        "consume": command.get("consume", True),
                    }
                )
            if op == "issuer_state":
                state = self._admin("observe", username=row["username"])
                subject = state["subject"]
                local = {"local_user_id": None, "memberships": 0}
                if subject is not None:
                    _uuid(subject)
                    sql = (
                        "BEGIN READ ONLY; SELECT COALESCE((SELECT json_build_object('local_user_id',u.id,'memberships',(SELECT count(*) FROM app.tenant_memberships m WHERE m.user_id=u.id))::text FROM app.users u WHERE oidc_issuer='http://localhost:18080/realms/fincopilot-dev' AND oidc_subject='"
                        + subject
                        + '\'),\'{"local_user_id":null,"memberships":0}\'); COMMIT;'
                    )
                    text = self._compose(
                        "exec",
                        "-T",
                        "postgres",
                        "psql",
                        "-U",
                        "fincopilot_migrator",
                        "-d",
                        "fincopilot_demo",
                        "-XAtq",
                        "-v",
                        "ON_ERROR_STOP=1",
                        stdin=sql,
                    )
                    local = json.loads(text.strip())
                    assert type(local["memberships"]) is int
                    if local["local_user_id"] is not None:
                        _uuid(local["local_user_id"])
                return {**state, **local}
            deny()
        except Exception:
            return {"ok": False, "error": "capture_unavailable"}

    def _transport_checks(self):
        now = datetime.now(timezone.utc)
        actor = str(uuid4())
        template = next(iter(self._actors.values()))["binding"]
        binding = {
            **template,
            "actor_id": actor,
            "attempt_id": str(uuid4()),
            "recipient_ref": str(uuid4()),
            "issued_at": now.isoformat(),
            "expires_at": (now + timedelta(seconds=30)).isoformat(),
        }
        alias = "probe-" + uuid4().hex + "@example.invalid"
        self._capture_aliases.add(alias)
        sentinel = secrets.token_urlsafe(24)
        registered = self._control(
            {"op": "register", "authority": self._authority, "binding": binding, "recipient": alias}
        )
        if not registered.get("ok"):
            deny()
        result = self._control(
            {"op": "status", "authority": secrets.token_urlsafe(32), "binding": binding}
        )
        checks = {"wrong_authority_denied": result.get("ok") is False}
        sent = json.loads(
            self._compose(
                "exec",
                "-T",
                "api",
                "python",
                "-c",
                SMTP_CLIENT,
                stdin=json.dumps(
                    {
                        "user": self._smtp_user,
                        "password": self._smtp_password,
                        "alias": alias,
                        "sentinel": sentinel,
                    }
                ),
            )
        )
        checks.update(sent)
        status = self._control({"op": "status", "authority": self._authority, "binding": binding})
        if not status.get("ok") or len(status["request_ids"]) != 1:
            deny()
        request = status["request_ids"][0]
        wrong = {
            **binding,
            "actor_id": str(uuid4()),
            "attempt_id": str(uuid4()),
            "recipient_ref": str(uuid4()),
            "generation": str(uuid4()),
        }
        other_alias = "probe-" + uuid4().hex + "@example.invalid"
        self._capture_aliases.add(other_alias)
        authorized_other = self._control(
            {
                "op": "register",
                "authority": self._authority,
                "binding": wrong,
                "recipient": other_alias,
            }
        )
        if authorized_other.get("ok") is not True:
            deny()
        checks["wrong_scope_denied"] = (
            self._control(
                {
                    "op": "read",
                    "authority": self._authority,
                    "binding": wrong,
                    "request_id": request,
                }
            ).get("ok")
            is False
        )
        content = self._control(
            {
                "op": "read",
                "authority": self._authority,
                "binding": binding,
                "request_id": request,
                "consume": False,
            }
        )
        checks["smtp_capture_roundtrip"] = content.get("ok") is True and sentinel in content.get(
            "content", ""
        )
        del content
        wait = max(
            0,
            (
                datetime.fromisoformat(binding["expires_at"]) - datetime.now(timezone.utc)
            ).total_seconds(),
        )
        time.sleep(wait + 1.2)
        checks["expired_capture_denied"] = (
            self._control(
                {
                    "op": "read",
                    "authority": self._authority,
                    "binding": binding,
                    "request_id": request,
                }
            ).get("ok")
            is False
        )
        identifier = self._capture_id()
        observed = json.loads(self._docker("inspect", identifier))[0]
        network = json.loads(self._docker("network", "inspect", self.project + "_private"))[0]
        checks["internal_only"] = (
            network.get("Internal") is True
            and network.get("Labels", {}).get("cv.fincopilot.test-run") == self.nonce
            and set(observed["NetworkSettings"]["Networks"]) == {self.project + "_private"}
        )
        checks["no_host_ports"] = not observed["HostConfig"].get("PortBindings") and all(
            value is None for value in (observed["NetworkSettings"].get("Ports") or {}).values()
        )
        if not all(value is True for value in checks.values()):
            deny()
        return {"ok": True, **checks}

    def _check_secret_logs(self):
        if self._capture_started_at is None:
            deny()
        logs = self._compose(
            "logs",
            "--no-color",
            "--since",
            self._capture_started_at,
            "--tail",
            "1000",
            "api",
            "keycloak",
            "web",
            "gateway",
        )
        needles = [
            self._key,
            self._authority,
            self._smtp_user,
            self._smtp_password,
            *self._capture_aliases,
        ]
        if len(logs.encode("utf-8")) > 1_000_000 or any(needle in logs for needle in needles):
            deny()
        if re.search(
            r"\beyJ[A-Za-z0-9_-]{5,}\.[A-Za-z0-9_-]{5,}\.[A-Za-z0-9_-]{8,}\b|/login-actions/action-token",
            logs,
        ):
            deny()
        self.logs_verified = True

    def finish(self):
        if self._finished:
            return {"ok": True, "cleanup_verified": self.cleanup_verified}
        self._guard()
        log_failure = False
        if self._started:
            try:
                self._check_secret_logs()
            except Exception:
                log_failure = True
            if self._original is not None:
                self._admin("restore", original=self._original)
            try:
                self._control({"op": "close", "authority": self._authority})
            except Exception:
                pass
            try:
                self.process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                identifier = self._capture_id()
                self._docker("stop", "--time", "5", identifier)
                self.process.wait(timeout=10)
            if self._docker(
                "ps",
                "-aq",
                "--filter",
                "label=com.docker.compose.project=" + self.project,
                "--filter",
                "label=com.docker.compose.service=capture",
            ).strip():
                deny()
        self._finished = True
        self.cleanup_verified = True
        self._actors.clear()
        self._capture_aliases.clear()
        self._original = None
        if log_failure:
            deny()
        return {
            "ok": True,
            "cleanup_verified": True,
            "issuer_restored": True,
            "component_removed": True,
            "logs_verified": self.logs_verified,
        }

    def start_supervisor(self):
        _private(self.private, 0o700)
        path = self.private / "capture-supervisor.sock"
        key = self.private / "capture-supervisor.key"
        wrapper = self.private / "capture-control.py"
        _write_private(key, self._key)
        self._private_inodes[key] = key.lstat().st_ino
        owner = self

        class Handler(socketserver.StreamRequestHandler):
            def handle(self):
                try:
                    self.connection.settimeout(45)
                    raw = self.rfile.readline(16385)
                    if not 1 <= len(raw) <= 16384:
                        deny()
                    value = json.loads(raw)
                    if set(value) != {"key", "command"} or not hmac.compare_digest(
                        value["key"], owner._key
                    ):
                        deny()
                    result = owner.dispatch(value["command"])
                except Exception:
                    result = {"ok": False, "error": "capture_unavailable"}
                self.wfile.write(json.dumps(result, ensure_ascii=False).encode() + b"\n")

        class Server(socketserver.UnixStreamServer):
            def handle_error(self, request, client_address):
                # Private response-pipe errors must never emit tracebacks.
                pass

        self.server = Server(str(path), Handler)
        path.chmod(0o600)
        self._private_inodes[path] = path.lstat().st_ino
        self.thread = threading.Thread(
            target=self.server.serve_forever, name="owned-capture-control", daemon=True
        )
        self.thread.start()
        source = (
            "import importlib.util,json,sys\nfrom pathlib import Path\ns=importlib.util.spec_from_file_location('capture_harness',"
            + repr(str(self.root / "scripts/identity-capture-harness.py"))
            + ");m=importlib.util.module_from_spec(s);s.loader.exec_module(m)\ntry:\n value=json.loads(sys.stdin.read(16385));result=m.client(Path("
            + repr(str(path))
            + "),Path("
            + repr(str(key))
            + "),value)\nexcept Exception:result={'ok':False,'error':'capture_unavailable'}\nprint(json.dumps(result,ensure_ascii=False))\n"
        )
        _write_private(wrapper, source)
        self._private_inodes[wrapper] = wrapper.lstat().st_ino
        return wrapper

    def close(self):
        error = False
        result = None
        try:
            result = self.finish()
        except Exception:
            error = True
            # A failed SMTP/issuer begin must not strand its supervised process.
            if self.process is not None and self.process.poll() is None:
                try:
                    self._guard()
                    identifier = self._capture_id()
                    self._docker("stop", "--time", "5", identifier)
                    self.process.wait(timeout=10)
                except Exception:
                    error = True
        finally:
            if self.server is not None:
                self.server.shutdown()
                self.server.server_close()
                self.thread.join(timeout=5)
                if self.thread.is_alive():
                    error = True
            for path, inode in self._private_inodes.items():
                if path.exists():
                    info = _private(path, 0o600)
                    if info.st_ino != inode:
                        error = True
                    else:
                        path.unlink()
            self._actors.clear()
            self._capture_aliases.clear()
            self._original = None
        if error or result is None or not result.get("cleanup_verified"):
            deny()
        return result


def client(socket_path, authority_file, command):
    _private(socket_path.parent, 0o700)
    if not stat.S_ISSOCK(_private(socket_path, 0o600).st_mode) or not stat.S_ISREG(
        _private(authority_file, 0o600).st_mode
    ):
        deny()
    command = validate_command(command)
    key = authority_file.read_text()
    if not re.fullmatch(r"[A-Za-z0-9_-]{43}", key):
        deny()
    with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as connection:
        connection.settimeout(45)
        connection.connect(str(socket_path))
        connection.sendall(json.dumps({"key": key, "command": command}).encode() + b"\n")
        result = bytearray()
        while not result.endswith(b"\n") and len(result) <= 262144:
            part = connection.recv(min(8192, 262145 - len(result)))
            if not part:
                deny()
            result.extend(part)
    if len(result) > 262144:
        deny()
    return json.loads(result)
