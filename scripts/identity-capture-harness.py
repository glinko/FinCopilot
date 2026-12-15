"""Fixed private controls for the approved nonce-owned identity capture fixture.

No import or constructor starts a service. The identity verifier owns this
supervisor, its capture subprocess and its eventual cleanup. Message content
travels only through private process/socket pipes, never configuration files.
"""

import hmac
import importlib.util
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
from email import policy
from email.parser import BytesParser
from pathlib import Path
from uuid import UUID, uuid4


class CaptureHarnessError(Exception):
    pass


def deny():
    raise CaptureHarnessError("Owned capture fixture is unavailable") from None


def verify_old_contact_notice(content, alias):
    """Check the single-part notice privately. No arbitrary mail reaches the browser."""
    mail = BytesParser(policy=policy.strict).parsebytes(content.encode("utf-8"))
    allowed = {
        "from",
        "reply-to",
        "to",
        "date",
        "subject",
        "message-id",
        "mime-version",
        "content-type",
    }
    if (
        mail.get_content_type() != "multipart/alternative"
        or not mail.is_multipart()
        or mail.preamble
        or (mail.epilogue or "").strip()
        or mail.get("MIME-Version") != "1.0"
        or mail.get("Subject") != "FinCopilot security notice"
        or mail.get("To") != alias
        or mail.get("From") != "noreply@example.invalid"
        # Keycloak 26.8.2 adds the sender as Reply-To even without an override.
        or mail.get("Reply-To", mail.get("From")) != "noreply@example.invalid"
        or set(mail["Content-Type"].params) != {"boundary"}
    ):
        deny()
    parts = list(mail.iter_parts())
    if len(parts) != 1:
        deny()
    part = parts[0]
    for item, names in (
        (mail, allowed),
        (part, {"content-type", "content-transfer-encoding", "mime-version"}),
    ):
        keys = [key.lower() for key in item.keys()]
        if (
            len(set(keys)) != len(keys)
            or not set(keys) <= names
            or item.defects
            or any(header.defects or "://" in str(header) for header in item.values())
        ):
            deny()
    if (
        part.get_content_type() != "text/plain"
        or part.get_content_charset() != "utf-8"
        or set(part["Content-Type"].params) != {"charset"}
        or part.get("Content-Transfer-Encoding", "7bit").lower()
        not in {"7bit", "8bit", "quoted-printable", "base64"}
    ):
        deny()
    body = part.get_payload(decode=True)
    expected = b"Your FinCopilot email address changed. If this was unexpected, contact support."
    if part.defects or body not in (expected, expected + b"\n", expected + b"\r\n"):
        deny()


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


def validate_command(value, *, email_lifecycle=False):
    if type(email_lifecycle) is not bool:
        deny()
    fields = {
        "begin": set(),
        "register": {"actor_handle", "purpose"},
        "captures": {"actor_handle"},
        "read": {"actor_handle", "request_id", "consume"},
        "issuer_state": {"actor_handle"},
        "profile": {"mode"},
        "transport_checks": set(),
        "remaining_checks": set(),
        "finish": set(),
    }
    if email_lifecycle:
        fields["advance"] = {"actor_handle", "purpose"}
        fields["observe_notice"] = {"actor_handle"}
        fields["revocation_snapshot"] = {"actor_handle", "cookie"}
        fields["revocation_probe"] = {"credential_handle"}
        fields["contact_offline_prepare"] = {"actor_handle"}
        fields["contact_membership_begin"] = {"actor_handle"}
        fields["contact_membership_finish"] = {"actor_handle"}
        fields["contact_identity"] = {"actor_handle", "cookie", "recipient_handle"}
        fields["revocation_policy"] = {"mode"}
        fields["lease_begin"] = {"actor_handle"}
        fields["lease_finish"] = {"lease_handle", "callback_url"}
        fields["lease_refresh"] = {"lease_handle"}
        fields["lease_probe"] = {"lease_handle"}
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
    for name in (
        "actor_handle",
        "request_id",
        "credential_handle",
        "recipient_handle",
        "lease_handle",
    ):
        if name in value:
            _uuid(value[name])
    if "callback_url" in value and (
        type(value["callback_url"]) is not str or not 1 <= len(value["callback_url"]) <= 8192
    ):
        deny()
    if "cookie" in value and (
        type(value["cookie"]) is not str or re.fullmatch(r"[a-f0-9]{64}", value["cookie"]) is None
    ):
        deny()
    if "purpose" in value:
        purposes = {"email_verification"}
        if email_lifecycle:
            purposes = (
                {"password_recovery", "security_notice"}
                if value["op"] == "advance"
                else {"email_verification", "contact_change"}
            )
        if value["purpose"] not in purposes:
            deny()
    if "mode" in value:
        modes = (
            {"observe", "before_remove", "after_remove", "off"}
            if value["op"] == "revocation_policy"
            else {"normal", "expiry"}
        )
        if type(value["mode"]) is not str or value["mode"] not in modes:
            deny()
    if "consume" in value and type(value["consume"]) is not bool:
        deny()
    return dict(value)


def revocation_policy_receipt(value):
    if type(value) is not dict or set(value) != {
        "ok",
        "policy_version",
        "password_policy",
        "before_remove_faults",
        "after_remove_faults",
        "fault_mode",
    }:
        deny()
    if (
        value["ok"] is not True
        or value["policy_version"] != "owned-credential-revocation-v1"
        or value["password_policy"] != "length(12)"
    ):
        deny()
    for name in ("before_remove_faults", "after_remove_faults"):
        if type(value[name]) is not int or not 0 <= value[name] <= 32:
            deny()
    if value["fault_mode"] is not None and (
        type(value["fault_mode"]) is not str
        or value["fault_mode"] not in {"before_remove", "after_remove"}
    ):
        deny()
    return dict(value)


def revocation_diagnostic_receipt(value):
    stages = {
        "none",
        "event_ownership",
        "event_setup",
        "event_policy",
        "event_sessions",
        "event_enlist",
        "event_remove",
        "event_auth_note",
        "prepare_ownership",
        "prepare_policy",
        "prepare_roots",
        "intentional_before_remove",
        "intentional_after_remove",
    }
    if (
        type(value) is not dict
        or set(value) != {"ok", "policy_version", "failure_stage", "failure_count"}
        or value["ok"] is not True
        or value["policy_version"] != "owned-credential-revocation-v1"
        or type(value["failure_stage"]) is not str
        or value["failure_stage"] not in stages
        or type(value["failure_count"]) is not int
        or not 0 <= value["failure_count"] <= 32
        or (value["failure_count"] == 0) != (value["failure_stage"] == "none")
    ):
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
 if p.get('op')=='revocation_policy':
  assert set(p)=={'op','mode','instance_id','password'} and s.sandbox_credential_revocation is True and p['mode'] in ('observe','before_remove','after_remove','off')
 if p.get('op')=='lease_policy':
  assert set(p)=={'op','instance_id','password'} and s.sandbox_credential_revocation is True
 if p.get('op')=='revocation_diagnostic':
  assert set(p)=={'op','instance_id','password'} and s.sandbox_credential_revocation is True
 base='http://keycloak:8080';realm='/admin/realms/fincopilot-dev'
 opener=urllib.request.build_opener(urllib.request.ProxyHandler({}),NoRedirect())
 def request(path,method='GET',body=None,token=None,maximum=262144):
  headers={}
  if token:headers['Authorization']='Bearer '+token
  if body is not None:headers['Content-Type']='application/json';body=json.dumps(body).encode()
  with opener.open(urllib.request.Request(base+path,data=body,headers=headers,method=method),timeout=5) as r:data=r.read(maximum+1)
  assert len(data)<=maximum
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
 if op=='refresh_overlap':
  assert set(p)=={'op','instance_id','password'} and s.sandbox_credential_revocation is True
  assert current['id']=='fc-'+p['instance_id'] and current['attributes']['fincopilot.capture.instance']==p['instance_id']
  info=request('/admin/serverinfo',token=token,maximum=2000000)
  assert info['systemInfo']['version']=='26.8.2'
  details=info['providers']['eventsListener']['providers']['fincopilot-credential-revocation']['operationalInfo']
  assert details['policy_version']=='owned-credential-revocation-v1'
  result={'ok':True,'stage':details['refresh_overlap']}
 elif op=='notice_diagnostic':
  assert set(p)=={'op','instance_id','password'} and s.sandbox_credential_revocation is True
  info=request('/admin/serverinfo',token=token,maximum=2000000)
  assert info['systemInfo']['version']=='26.8.2'
  details=info['providers']['eventsListener']['providers']['fincopilot-contact-notice']['operationalInfo']
  assert set(details)=={'notice_stage'}
  result={'ok':True,'stage':details['notice_stage']}
 elif op in ('revocation_policy','lease_policy','revocation_diagnostic'):
  assert s.sandbox_credential_revocation is True
  if op=='revocation_policy':
   assert set(p)=={'op','mode','instance_id','password'} and p['mode'] in ('observe','before_remove','after_remove','off')
  else:assert set(p)=={'op','instance_id','password'}
  key='fincopilot.capture.revocationFault';nonce=p['instance_id']
  def realm_mode(value):
   assert value['id']=='fc-'+nonce and value['realm']=='fincopilot-dev' and value['enabled'] is True
   attrs=value.get('attributes');assert type(attrs) is dict and attrs.get('fincopilot.capture.instance')==nonce
   assert value.get('passwordPolicy')=='length(12)'
   fault=attrs.get(key)
   assert key not in attrs or fault in (nonce+':before_remove',nonce+':after_remove')
   return None if fault is None else fault.split(':',1)[1]
  def policy():
   info=request('/admin/serverinfo',token=token,maximum=2000000)
   assert info['systemInfo']['version']=='26.8.2'
   details=info['providers']['eventsListener']['providers']['fincopilot-credential-revocation']['operationalInfo']
   if 'refresh_overlap' in details:
    assert details.pop('refresh_overlap') in ('IDLE','WAITING','MISSED','MATCHED')
   assert type(details) is dict and set(details)=={'policy_version','before_remove_faults','after_remove_faults','failure_stage','failure_count'}
   assert details['policy_version']=='owned-credential-revocation-v1'
   counters={}
   for name in ('before_remove_faults','after_remove_faults','failure_count'):
    value=details[name];assert type(value) is str and re.fullmatch('(0|[1-9][0-9]?)',value) and 0<=int(value)<=32
    counters[name]=int(value)
   stage=details['failure_stage'];assert type(stage) is str and stage in {'none','event_ownership','event_setup','event_policy','event_sessions','event_enlist','event_remove','event_auth_note','prepare_ownership','prepare_policy','prepare_roots','intentional_before_remove','intentional_after_remove'}
   assert (counters['failure_count']==0)==(stage=='none');counters['failure_stage']=stage
   return counters
  prior=realm_mode(current);baseline=policy()
  clients=request(realm+'/clients?clientId=fincopilot-bff',token=token)
  assert type(clients) is list and len(clients)==1 and clients[0]['clientId']=='fincopilot-bff' and re.fullmatch('[a-f0-9-]{36}',clients[0]['id'])
  client=request(realm+'/clients/'+clients[0]['id'],token=token)
  assert client['clientId']=='fincopilot-bff' and client.get('enabled') is True and client.get('protocol')=='openid-connect'
  assert client.get('publicClient') is False and client.get('standardFlowEnabled') is True and client.get('fullScopeAllowed') is False
  assert all(client.get(name) is False for name in ('directAccessGrantsEnabled','serviceAccountsEnabled','implicitFlowEnabled'))
  assert client.get('clientAuthenticatorType')=='client-secret' and client.get('redirectUris')==['http://localhost:13000/api/auth/callback']
  assert (client.get('attributes') or {}).get('pkce.code.challenge.method')=='S256'
  for name in ('defaultClientScopes','optionalClientScopes'):
   scopes=client.get(name);assert type(scopes) is list and all(type(value) is str for value in scopes) and 'offline_access' not in scopes
  mappers=client.get('protocolMappers');assert type(mappers) is list
  for audience in ('fincopilot-api','fincopilot-bff'):
   matches=[value for value in mappers if value.get('protocol')=='openid-connect' and value.get('protocolMapper')=='oidc-audience-mapper' and (value.get('config') or {}).get('included.client.audience')==audience]
   assert len(matches)==1 and matches[0]['config'].get('access.token.claim')=='true'
   if audience=='fincopilot-bff':assert matches[0]['config'].get('introspection.token.claim')=='true'
  if op=='revocation_diagnostic':
   result={'ok':True,'policy_version':'owned-credential-revocation-v1','failure_stage':baseline['failure_stage'],'failure_count':baseline['failure_count']}
  elif op=='lease_policy':
   lifespan=current.get('accessCodeLifespan');assert type(lifespan) is int and 3<=lifespan<=86400
   result={'ok':True,'access_code_lifespan':lifespan}
  else:
   if p['mode'] in ('before_remove','after_remove'):
    assert prior is None
    current['attributes'][key]=nonce+':'+p['mode'];request(realm,'PUT',current,token)
    observed=request(realm,token=token);assert realm_mode(observed)==p['mode']
   elif p['mode']=='off':
    if prior is not None:
     del current['attributes'][key];request(realm,'PUT',current,token)
    observed=request(realm,token=token);assert realm_mode(observed) is None and key not in observed['attributes']
   else:observed=current
   observed_policy=policy()
   result={'ok':True,'policy_version':'owned-credential-revocation-v1','password_policy':'length(12)','before_remove_faults':observed_policy['before_remove_faults'],'after_remove_faults':observed_policy['after_remove_faults'],'fault_mode':realm_mode(observed)}
 elif op=='snapshot':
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
 elif op=='offline_fixture':
  assert set(p)=={'op','instance_id','password','subject','enabled'} and s.sandbox_credential_revocation is True
  assert current['id']=='fc-'+p['instance_id'] and current['attributes']['fincopilot.capture.instance']==p['instance_id']
  assert type(p['enabled']) is bool and re.fullmatch('[a-f0-9-]{36}',p['subject'])
  key='fincopilot.capture.offlineSubject';attrs=current['attributes']
  if p['enabled']:
   assert key not in attrs
   attrs[key]=p['subject']
  else:
   assert attrs.pop(key)==p['subject']
  request(realm,'PUT',current,token)
  assert request(realm,token=token)['attributes'].get(key)==(p['subject'] if p['enabled'] else None)
  result={'ok':True}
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
  if s.sandbox_credential_revocation is True:
   assert current['id']=='fc-'+p['instance_id']
   current['attributes'].pop('fincopilot.capture.offlineSubject',None)
  current.update(verifyEmail=False,actionTokenGeneratedByUserLifespan=old['ttl_seconds'],smtpServer={})
  request(realm,'PUT',current,token);observed=request(realm,token=token)
  assert not observed.get('smtpServer') and observed['verifyEmail'] is False
  assert 'fincopilot.capture.offlineSubject' not in (observed.get('attributes') or {})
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


REMAINING_CLIENT = r"""
import concurrent.futures,json,os,secrets,smtplib,socket,sys,time
try:
 p=json.loads(sys.stdin.read(16385))
 assert os.environ.get('FINCOPILOT_APP_ENV')=='development' and os.environ.get('FINCOPILOT_DATA_MODE')=='synthetic'
 assert os.environ.get('FINCOPILOT_INSTANCE_ID')==p['instance_id']
 authority=p['authority'];binding=p['binding'];alias=p['alias']
 def control(op,**fields):
  command={'op':op,'authority':authority,**fields}
  with socket.socket(socket.AF_UNIX,socket.SOCK_STREAM) as s:
   s.settimeout(3);s.connect('/tmp/identity-capture/control.sock');s.sendall(json.dumps(command).encode()+b'\n')
   data=bytearray()
   while not data.endswith(b'\n') and len(data)<=262144:
    part=s.recv(min(8192,262145-len(data)));assert part;data.extend(part)
  assert len(data)<=262144
  result=json.loads(data);assert isinstance(result,dict);return result
 def issue(recipient):
  started=time.monotonic()
  try:
   with smtplib.SMTP('127.0.0.1',2525,timeout=3) as s:
    s.ehlo();s.login(p['user'],p['password'])
    s.sendmail('noreply@example.invalid',[recipient],'Subject: synthetic bounded probe\r\n\r\n'+secrets.token_urlsafe(16))
   code=250
  except smtplib.SMTPResponseException as error:code=error.smtp_code
  return code,time.monotonic()-started
 def stats():
  value=control('stats');assert value.get('ok') is True;return value
 assert control('register',binding=binding,recipient=alias).get('ok') is True
 checks={}
 modes=[('delay','captured','delay_bounded'),('drop','unknown','drop_unknown_no_capture'),('failure','unavailable','failure_unavailable_no_capture'),('rate_limit','rate_limited','rate_limit_bounded'),('unknown','unknown','unknown_bounded_no_capture')]
 for mode,outcome,label in modes:
  before=stats();old_ids=control('status',binding=binding)['request_ids']
  assert control('simulate',kind=mode).get('ok') is True
  assert stats()['used_attempts']==before['used_attempts']
  code,elapsed=issue(alias);after=stats();ids=control('status',binding=binding)['request_ids']
  assert after['used_attempts']==before['used_attempts']+1
  assert after['outcome_counts'][outcome]==before['outcome_counts'][outcome]+1
  if mode=='delay':assert code==250 and .8<=elapsed<5 and len(ids)==len(old_ids)+1
  else:assert code==451 and elapsed<5 and ids==old_ids and after['current_capture_count']==before['current_capture_count']
  checks[label]=True
 assert control('simulate',kind='capture').get('ok') is True
 before=stats();remaining=before['remaining_attempts'];assert 1<=remaining<=32
 with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
  results=list(pool.map(issue,[alias]*(remaining+2)))
 accepted=sum(code==250 for code,elapsed in results);after=stats()
 assert accepted<=remaining and all(code in (250,451,421) for code,elapsed in results)
 assert after['used_attempts']==before['used_attempts']+accepted and after['used_attempts']<=after['limit']
 checks['concurrent_issue_bounded']=True
 for unused in range(32):
  if stats()['remaining_attempts']==0:break
  code,elapsed=issue(alias);assert code in (250,421)
 full=stats();assert full['used_attempts']==full['limit']==32 and full['remaining_attempts']==0
 for request in control('status',binding=binding)['request_ids']:
  assert control('read',binding=binding,request_id=request).get('ok') is True
 assert control('simulate',kind='drop').get('ok') is True
 assert control('simulate',kind='capture').get('ok') is True
 assert control('register',binding=p['next_binding'],recipient=p['next_alias']).get('ok') is True
 code,elapsed=issue(p['next_alias']);assert code==451
 assert stats()['used_attempts']==32 and stats()['remaining_attempts']==0
 checks['aggregate_attempt_budget_enforced']=True
 # Guessing is last: no later proof depends on non-close private controls.
 for unused in range(32):
  assert control('stats',authority=secrets.token_urlsafe(32)).get('ok') is False
 assert control('stats').get('ok') is False
 checks['guess_budget_across_connections']=True
 print(json.dumps(checks))
except Exception:
 raise SystemExit('Owned capture additional probe unavailable') from None
"""


CONFIG_GUARD_CLIENT = r"""
import copy,json,os,subprocess,sys
try:
 p=json.loads(sys.stdin.read(16385))
 assert os.environ.get('FINCOPILOT_APP_ENV')=='development' and os.environ.get('FINCOPILOT_DATA_MODE')=='synthetic' and os.environ.get('FINCOPILOT_INSTANCE_ID')==p['instance_id']
 script='''import json,os,runpy,sys
counts={'bind':0,'capture_fs_write':0}
def audit(event,args):
 if event=='socket.bind':
  counts['bind']+=1;raise RuntimeError('Fixture listener forbidden')
 if event in {'os.mkdir','os.remove','os.rmdir','os.chmod','os.rename'} and args and str(args[0]).startswith('/tmp/identity-capture'):
  counts['capture_fs_write']+=1;raise RuntimeError('Fixture mutation forbidden')
 if event=='open' and args and str(args[0]).startswith('/tmp/identity-capture') and len(args)>2 and isinstance(args[2],int) and args[2]&(os.O_WRONLY|os.O_RDWR|os.O_CREAT):
  counts['capture_fs_write']+=1;raise RuntimeError('Fixture mutation forbidden')
sys.addaudithook(audit)
code=-1
try:runpy.run_module('fincopilot_api.identity_capture_protocol',run_name='__main__')
except SystemExit as error:code=error.code
except Exception:pass
print(json.dumps({'exit':code,**counts}))
'''
 before=[os.path.lexists(x) for x in ('/tmp/identity-capture','/tmp/identity-capture/control.sock')]
 results={}
 for mode in ('production','real'):
  config=copy.deepcopy(p['config']);environment={k:os.environ[k] for k in ('PATH','PYTHONDONTWRITEBYTECODE') if k in os.environ}
  environment.update(FINCOPILOT_APP_ENV='production' if mode=='production' else 'development',FINCOPILOT_DATA_MODE='synthetic',FINCOPILOT_INSTANCE_ID=p['instance_id'])
  if mode=='real':config['capture']['mode']='real'
  result=subprocess.run([sys.executable,'-c',script],input=json.dumps(config),text=True,capture_output=True,env=environment,timeout=5)
  assert result.returncode==0 and result.stderr=='Synthetic identity capture refused.\n'
  proof=json.loads(result.stdout);assert proof=={'exit':1,'bind':0,'capture_fs_write':0}
  assert [os.path.lexists(x) for x in ('/tmp/identity-capture','/tmp/identity-capture/control.sock')]==before
  results['production_config_rejected_before_bind' if mode=='production' else 'real_mode_unavailable_without_fallback']=True
 print(json.dumps(results))
except Exception:
 raise SystemExit('Owned capture release guard unavailable') from None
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
        email_lifecycle=False,
    ):
        if type(email_lifecycle) is not bool:
            deny()
        self._email_lifecycle = email_lifecycle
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
        self._controller_cleanup_verified = False
        self._private_inodes = {}
        self._capture_started_at = None
        self._capture_aliases = set()
        self._notice_stage = "unused"
        self._refresh_stage = "unused"
        self.logs_verified = False
        self.log_failure_category = "none"
        self._log_findings = set()
        self._contact_proof = None
        self._probe_pipe = None
        self._probe_container = None
        self._revocation = None
        self._leases = None
        self._policy_seen = False
        self._policy_mode = None
        self._policy_unknown = False
        self._policy_mutations = 0
        self._policy_cleanup_attempted = False
        self._policy_cleanup_verified = False

    def _docker(self, *args, stdin=None, timeout=20):
        try:
            return self.docker(*args, values=self.values, stdin=stdin, timeout=timeout)
        except Exception:
            deny()

    def _compose(self, *args, stdin=None, timeout=20):
        # Reuse the exact containers just inspected by this command's guard.
        # Avoid repeated Compose project resolution on the bounded action path.
        if args[:5] == ("exec", "-T", "--user", "10001:10001", "api"):
            target = getattr(self, "_guarded_ids", {}).get("api")
            if target:
                return self._docker(
                    "exec",
                    "-i",
                    "--user",
                    "10001:10001",
                    target,
                    *args[5:],
                    stdin=stdin,
                    timeout=timeout,
                )
        if args[:3] in {("exec", "-T", "api"), ("exec", "-T", "postgres")}:
            target = getattr(self, "_guarded_ids", {}).get(args[2])
            if target:
                return self._docker("exec", "-i", target, *args[3:], stdin=stdin, timeout=timeout)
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

    def _guard(self, *, issuer_down=False):
        self._guarded_ids = {}
        inspected = self.ownership()
        if not isinstance(inspected, list):
            ids = self._docker(
                "ps", "-q", "--filter", "label=com.docker.compose.project=" + self.project
            ).split()
            inspected = json.loads(self._docker("inspect", *ids)) if ids else []
        expected = {"postgres", "redis", "keycloak", "api", "web", "gateway"}
        if issuer_down:
            expected.remove("keycloak")
        observed = []
        verified = {}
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
            if name in {"api", "postgres"} and re.fullmatch("[a-f0-9]{64}", item.get("Id", "")):
                verified[name] = item["Id"]
        if len(observed) != len(set(observed)) or set(observed) not in (
            expected,
            expected | {"capture"},
        ):
            deny()
        image = json.loads(self._docker("image", "inspect", self.image_id))[0]
        if image["Config"]["Labels"].get("cv.fincopilot.review-source") != self.fingerprint:
            deny()

        self._guarded_ids = verified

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

    def start_probe_pipe(self):
        if (
            not self._email_lifecycle
            or not self._started
            or self._finished
            or self._probe_pipe is not None
        ):
            deny()
        self._guard()
        self._probe_container = self._guarded_ids["api"]
        spec = importlib.util.spec_from_file_location(
            "owned_probe_pipe", self.root / "scripts/identity-probe-pipe.py"
        )
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        fixture = self._credential_module()
        self._probe_pipe = module.ProbePipe(
            self._probe_container,
            {
                "admin": ADMIN_CLIENT,
                "contact": fixture.CONTACT_CLIENT,
                "credential": fixture.CLIENT,
            },
        )

    def _private_probe(self, name, source, payload):
        raw = json.dumps(payload)
        if self._probe_pipe is None:
            reply = self._compose("exec", "-T", "api", "python", "-c", source, stdin=raw)
        else:
            if self._probe_container != self._guarded_ids.get("api"):
                deny()
            reply = self._probe_pipe.request(name, raw)
        return json.loads(reply)

    def _admin(self, operation, **fields):
        payload = {
            "instance_id": self.nonce,
            "password": self.values["KEYCLOAK_ADMIN_PASSWORD"],
            "op": operation,
            **fields,
        }
        result = self._private_probe("admin", ADMIN_CLIENT, payload)
        if result.get("ok") is not True:
            deny()
        return result

    def _credential_module(self):
        spec = importlib.util.spec_from_file_location(
            "owned_credential_revocation",
            self.root / "scripts/credential-revocation-fixture.py",
        )
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module

    def _revocation_store(self):
        if self._revocation is None:
            module = self._credential_module()

            def execute(command):
                if command["op"] == "outage":
                    self._guard(issuer_down=True)
                else:
                    self._guard()
                contact = command["op"] == "contact"
                return self._private_probe(
                    "contact" if contact else "credential",
                    module.CONTACT_CLIENT if contact else module.CLIENT,
                    {**command, "instance_id": self.nonce},
                )

            self._revocation = module.RevocationSnapshots(execute)
        return self._revocation

    def _lease_store(self):
        if not self._email_lifecycle or not self._started or self._finished:
            deny()
        if self._leases is None:
            policy = self._admin("lease_policy")
            if (
                type(policy) is not dict
                or set(policy) != {"ok", "access_code_lifespan"}
                or policy["ok"] is not True
                or type(policy["access_code_lifespan"]) is not int
                or not 3 <= policy["access_code_lifespan"] <= 86400
            ):
                deny()
            spec = importlib.util.spec_from_file_location(
                "owned_identity_revocation_leases",
                self.root / "scripts/identity-revocation-leases.py",
            )
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)

            def execute(command):
                self._guard()
                if command["op"] == "refresh":
                    self._refresh_stage = "starting"
                result = json.loads(
                    self._compose(
                        "exec",
                        "-T",
                        "--user",
                        "10001:10001",
                        "api",
                        "python",
                        "-c",
                        module.CLIENT,
                        stdin=json.dumps({**command, "instance_id": self.nonce}),
                    )
                )

                if command["op"] == "refresh":
                    self._refresh_stage = "returned"
                    if result.get("ok") is False:
                        stage = result.get("stage")
                        if stage in (
                            "token_http",
                            "token_ok",
                            "token_rejected",
                            "token_shape",
                            "signature",
                            "id_signature",
                            "id_nonce",
                            "id_session",
                            "id_binding",
                            "api_probe",
                        ):
                            self._refresh_stage = stage
                        deny()
                return result

            self._leases = module.RevocationLeases(
                execute, access_code_lifespan=policy["access_code_lifespan"]
            )
        return self._leases

    def _clear_leases(self):
        if self._leases is not None:
            self._leases.clear()

    def lease_finish_diagnostic(self):
        """Private parent only. Never return code, token, handle or native error."""
        try:
            if not self._email_lifecycle:
                deny()
            self._guard()
            attempt, stage = (
                self._leases.finish_diagnostic() if self._leases is not None else (0, "none")
            )
            if (
                type(attempt) is not int
                or attempt not in {0, 1, 2}
                or type(stage) is not str
                or (attempt == 0) != (stage == "none")
                or stage
                not in {
                    "none",
                    "expired_before_exchange",
                    "callback_validation",
                    "private_exchange",
                    "expired_after_exchange",
                    "result_validation",
                    "invalid_grant",
                    "issued",
                    "issued_api_denied",
                }
            ):
                deny()
            return {"attempt": attempt, "stage": stage}
        except Exception:
            deny()

    def refresh_overlap(self):
        if not self._email_lifecycle:
            deny()
        self._guard()
        value = self._admin("refresh_overlap")
        if (
            type(value) is not dict
            or set(value) != {"ok", "stage"}
            or value["ok"] is not True
            or type(value["stage"]) is not str
            or value["stage"] not in ("IDLE", "WAITING", "MISSED", "MATCHED")
        ):
            deny()
        return value["stage"]

    def notice_diagnostic(self):
        if not self._email_lifecycle:
            deny()
        self._guard()
        value = self._admin("notice_diagnostic")
        if value.get("stage") not in {
            "IDLE",
            "EVENT",
            "DETAILS",
            "COMMITTED",
            "REALM",
            "USER",
            "SMTP",
            "SEND",
            "SENT",
        }:
            deny()
        return {"issuer": value["stage"], "capture": self._notice_stage}

    def revocation_diagnostic(self):
        """Private nonsecret failure projection; never arms a fault or grants authority."""
        try:
            if not self._email_lifecycle:
                deny()
            self._guard()
            return revocation_diagnostic_receipt(self._admin("revocation_diagnostic"))
        except Exception:
            deny()

    def _revocation_policy(self, mode, *, cleanup=False):
        if not self._email_lifecycle or mode not in {
            "observe",
            "before_remove",
            "after_remove",
            "off",
        }:
            deny()
        if cleanup and mode != "off":
            deny()
        if self._policy_cleanup_attempted and not cleanup:
            deny()
        if self._finished and not cleanup:
            deny()
        if self._policy_unknown and mode != "observe" and not cleanup:
            deny()
        if mode in {"before_remove", "after_remove"} and self._policy_mode is not None:
            deny()
        if mode != "observe":
            # Reserve one of eight total attempts for mandatory native cleanup.
            if self._policy_mutations >= (8 if cleanup else 7):
                deny()
            self._policy_mutations += 1
        self._policy_seen = True
        try:
            result = revocation_policy_receipt(self._admin("revocation_policy", mode=mode))
            if mode == "off" and result["fault_mode"] is not None:
                deny()
            if mode in {"before_remove", "after_remove"} and result["fault_mode"] != mode:
                deny()
        except Exception:
            if mode != "observe":
                self._policy_unknown = True
            deny()
        self._policy_mode = result["fault_mode"]
        if cleanup:
            self._policy_unknown = False
        return result

    def _disarm_policy(self):
        if not self._email_lifecycle or not (self._started or self._policy_seen):
            return
        if self._policy_cleanup_attempted:
            if not self._policy_cleanup_verified:
                deny()
            return
        self._policy_cleanup_attempted = True
        self._revocation_policy("off", cleanup=True)
        self._policy_cleanup_verified = True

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
            "email_lifecycle": self._email_lifecycle,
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
        names = (
            ("primary", "replacement")
            if self._email_lifecycle
            else ("primary", "resend", "cross_browser", "expiry")
        )
        for name in names:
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
            if name == "replacement":
                primary = self._actors[result["primary"]["actor_handle"]]
                row["username"] = primary["username"]
                binding["actor_id"] = primary["binding"]["actor_id"]
                binding["purpose"] = "contact_change"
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

    def _observe_notice(self, row, actor):
        self._notice_stage = "binding"
        # The browser needs only a receipt. Keep any old-address mail, including
        # unexpected action links, inside the private capture boundary.
        binding = row["binding"]
        if (
            not self._email_lifecycle
            or binding["purpose"] != "security_notice"
            or binding["run_id"] != self._run
            or binding["actor_id"] != actor
            or row["recipient"] not in self._capture_aliases
        ):
            deny()
        payload = {"authority": self._authority, "binding": binding}
        status = self._control({"op": "status", **payload})
        if set(status) != {"ok", "request_ids"} or status["ok"] is not True:
            deny()
        ids = status["request_ids"]
        if type(ids) is not list or len(ids) > 1:
            deny()
        self._notice_stage = "empty"
        if not ids:
            deny()
        self._notice_stage = "consume"
        _uuid(ids[0])
        message = self._control({"op": "read", **payload, "request_id": ids[0], "consume": True})
        if (
            set(message) != {"ok", "request_id", "recipient", "content"}
            or message["ok"] is not True
            or message["request_id"] != ids[0]
            or message["recipient"] != row["recipient"]
            or type(message["content"]) is not str
            or not 1 <= len(message["content"]) <= 65536
        ):
            deny()
        self._notice_stage = "mime"
        verify_old_contact_notice(message["content"], row["recipient"])
        self._notice_stage = "verified"
        return {"ok": True, "notice": "verified_old_contact_notice"}

    def dispatch(self, command):
        try:
            command = validate_command(command, email_lifecycle=self._email_lifecycle)
            op = command["op"]
            self._guard()
            if op == "begin":
                return self._begin()
            if op == "finish":
                return self.finish()
            if op == "revocation_policy":
                if not self._started and command["mode"] != "observe":
                    deny()
                return self._revocation_policy(command["mode"])
            if not self._started or self._finished:
                deny()
            if op in {"lease_finish", "lease_refresh", "lease_probe"}:
                if self._leases is None:
                    deny()
                if op == "lease_finish":
                    return self._leases.finish(command["lease_handle"], command["callback_url"])
                if op == "lease_refresh":
                    return self._leases.refresh(command["lease_handle"])
                return self._leases.probe(command["lease_handle"])
            if op == "profile":
                return self._admin("profile", mode=command["mode"])
            if op == "transport_checks":
                return self._transport_checks()
            if op == "remaining_checks":
                return self._remaining_checks()
            if op == "revocation_probe":
                if self._revocation is None:
                    deny()
                return self._revocation.probe(command["credential_handle"])
            row = self._actors.get(command["actor_handle"])
            if row is None:
                deny()
            if op in {
                "contact_offline_prepare",
                "contact_membership_begin",
                "contact_membership_finish",
            }:
                if self._contact_proof is None:
                    if op != "contact_offline_prepare":
                        deny()
                    spec = importlib.util.spec_from_file_location(
                        "owned_contact_proof", self.root / "scripts/identity-contact-proof.py"
                    )
                    module = importlib.util.module_from_spec(spec)
                    spec.loader.exec_module(module)
                    self._contact_proof = module.ContactProof(self)
                return self._contact_proof.advance(op, row)
            if op == "lease_begin":
                if (
                    row["binding"]["run_id"] != self._run
                    or row["recipient"] not in self._capture_aliases
                ):
                    deny()
                state = self._issuer_state(row)
                if (
                    state.get("ok") is not True
                    or state.get("email_verified") is not True
                    or type(state.get("memberships")) is not int
                    or state["memberships"] != 0
                ):
                    deny()
                _uuid(state.get("subject"))
                _uuid(state.get("local_user_id"))
                return self._lease_store().begin(
                    command["actor_handle"], state["subject"], state["local_user_id"]
                )
            if op == "contact_identity":
                recipient = self._actors.get(command["recipient_handle"])
                if (
                    recipient is None
                    or row["binding"]["run_id"] != self._run
                    or recipient["binding"]["run_id"] != self._run
                    or row["binding"]["actor_id"] != recipient["binding"]["actor_id"]
                    or row["username"] != recipient["username"]
                    or recipient["recipient"] not in self._capture_aliases
                ):
                    deny()
                state = self._issuer_state(row)
                if (
                    state.get("ok") is not True
                    or state.get("email_verified") is not True
                    or state.get("local_user_id") is None
                ):
                    deny()
                proof = self._revocation_store().contact_identity(
                    command["actor_handle"],
                    command["cookie"],
                    state["subject"],
                    state["local_user_id"],
                    recipient["recipient"],
                )
                return {**proof, "memberships": state["memberships"]}
            if op == "revocation_snapshot":
                state = self._issuer_state(row)
                if (
                    state.get("ok") is not True
                    or state.get("email_verified") is not True
                    or state.get("local_user_id") is None
                ):
                    deny()
                return self._revocation_store().snapshot(
                    command["actor_handle"],
                    command["cookie"],
                    state["subject"],
                    state["local_user_id"],
                )
            binding = row["binding"]
            payload = {"authority": self._authority, "binding": binding}
            if op == "observe_notice":
                return self._observe_notice(row, command["actor_handle"])
            if op in {"captures", "read"} and binding["purpose"] == "security_notice":
                deny()
            if op == "register":
                if command["purpose"] != binding["purpose"]:
                    deny()
                if self._email_lifecycle and command["purpose"] == "contact_change":
                    self.start_probe_pipe()
                return self._control({"op": "register", **payload, "recipient": row["recipient"]})
            if op == "advance":
                next_binding = {
                    **binding,
                    "purpose": command["purpose"],
                    "attempt_id": str(uuid4()),
                    "generation": str(uuid4()),
                    "issued_at": datetime.now(timezone.utc).isoformat(),
                }
                reply = self._control(
                    {
                        "op": "advance",
                        **payload,
                        "next_binding": next_binding,
                        "recipient": row["recipient"],
                    }
                )
                if reply != {"ok": True}:
                    deny()
                row["binding"] = next_binding
                return {"ok": True}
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
                return self._issuer_state(row)
            deny()
        except Exception as error:
            if self._email_lifecycle:
                trace = error.__traceback__
                lines = []
                while trace is not None:
                    if trace.tb_frame.f_code.co_filename == __file__:
                        lines.append(trace.tb_lineno)
                    trace = trace.tb_next
                print("IDENTITY_SUPERVISOR_FAILURE " + json.dumps(lines[-5:]), flush=True)
            return {"ok": False, "error": "capture_unavailable"}

    def _issuer_state(self, row):
        state = self._admin("observe", username=row["username"])
        if set(state) != {"ok", "subject", "email_verified"} or state["ok"] is not True:
            deny()
        subject = state["subject"]
        local = {"local_user_id": None, "memberships": 0}
        if subject is not None:
            _uuid(subject)
            if type(state["email_verified"]) is not bool:
                deny()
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
            assert set(local) == {"local_user_id", "memberships"}
            assert type(local["memberships"]) is int and local["memberships"] >= 0
            if local["local_user_id"] is not None:
                _uuid(local["local_user_id"])
        elif state["email_verified"] is not None:
            deny()
        return {**state, **local}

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
        before_disposal = self._control({"op": "stats", "authority": self._authority})
        if before_disposal.get("ok") is not True or before_disposal["current_capture_count"] < 1:
            deny()
        wait = max(
            0,
            (
                datetime.fromisoformat(binding["expires_at"]) - datetime.now(timezone.utc)
            ).total_seconds(),
        )
        time.sleep(wait + 1.2)
        after_disposal = self._control({"op": "stats", "authority": self._authority})
        if (
            after_disposal.get("ok") is not True
            or after_disposal["current_capture_count"]
            != before_disposal["current_capture_count"] - 1
        ):
            deny()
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

    def _remaining_checks(self):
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
        release = json.loads(
            self._compose(
                "exec",
                "-T",
                "api",
                "python",
                "-c",
                CONFIG_GUARD_CLIENT,
                stdin=json.dumps({"instance_id": self.nonce, "config": config}),
                timeout=12,
            )
        )
        if set(release) != {
            "production_config_rejected_before_bind",
            "real_mode_unavailable_without_fallback",
        }:
            deny()
        now = datetime.now(timezone.utc)
        template = next(iter(self._actors.values()))["binding"]
        binding = {
            **template,
            "actor_id": str(uuid4()),
            "attempt_id": str(uuid4()),
            "recipient_ref": str(uuid4()),
            "generation": str(uuid4()),
            "issued_at": now.isoformat(),
            "expires_at": (now + timedelta(seconds=120)).isoformat(),
        }
        next_binding = {**binding, "attempt_id": str(uuid4()), "generation": str(uuid4())}
        alias = "remaining-" + uuid4().hex + "@example.invalid"
        next_alias = "remaining-" + uuid4().hex + "@example.invalid"
        self._capture_aliases.update({alias, next_alias})
        identifier = self._capture_id()
        result = json.loads(
            self._docker(
                "exec",
                "-i",
                identifier,
                "python",
                "-c",
                REMAINING_CLIENT,
                stdin=json.dumps(
                    {
                        "instance_id": self.nonce,
                        "authority": self._authority,
                        "user": self._smtp_user,
                        "password": self._smtp_password,
                        "binding": binding,
                        "alias": alias,
                        "next_binding": next_binding,
                        "next_alias": next_alias,
                    }
                ),
                timeout=25,
            )
        )
        required = {
            "delay_bounded",
            "drop_unknown_no_capture",
            "failure_unavailable_no_capture",
            "rate_limit_bounded",
            "unknown_bounded_no_capture",
            "aggregate_attempt_budget_enforced",
            "concurrent_issue_bounded",
            "guess_budget_across_connections",
        }
        if set(result) != required or not all(
            value is True for value in (*result.values(), *release.values())
        ):
            deny()
        self._capture_id()
        return {"ok": True, **result, **release}

    def _check_secret_logs(self):
        self.logs_verified = False
        self.log_failure_category = "scan_unavailable"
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
        if len(logs.encode("utf-8")) > 1_000_000:
            deny()
        findings = set()
        for line in logs.splitlines():
            prefix, separator, _ = line.partition("|")
            matched = re.search(
                r"(?:^|[-_])(api|keycloak|web|gateway)(?:[-_]\d+)?$", prefix.strip()
            )
            service = matched.group(1) if separator and matched else "unknown"
            if any(secret in line for secret in (self._key, self._authority)):
                findings.add((service, "authority"))
            if any(secret in line for secret in (self._smtp_user, self._smtp_password)):
                findings.add((service, "smtp_credential"))
            if any(alias in line for alias in self._capture_aliases):
                findings.add((service, "recipient_alias"))
            if re.search(r"\beyJ[A-Za-z0-9_-]{5,}\.[A-Za-z0-9_-]{5,}\.[A-Za-z0-9_-]{8,}\b", line):
                findings.add((service, "signed_token"))
            if re.search(
                r"/login-actions/action-token(?:\?[^\s\"'<>]+|/[^\s\"'<>]+|%3[fF][^\s\"'<>]+)",
                line,
            ):
                findings.add((service, "action_route"))
        self._log_findings.update(findings)
        if self._log_findings:
            self.log_failure_category = "secret_material"
            deny()
        self.logs_verified = True
        self.log_failure_category = "none"

    def log_findings(self):
        """Only bounded service/kind enums may leave the in-memory log check."""
        services = {"api", "keycloak", "web", "gateway", "unknown"}
        kinds = {"authority", "smtp_credential", "recipient_alias", "signed_token", "action_route"}
        return [
            {"service": service, "kind": kind}
            for service, kind in sorted(self._log_findings)
            if service in services and kind in kinds
        ]

    def lifecycle_proof(self):
        """Closed evidence survives failed browser execution and repeated cleanup."""
        category = self.log_failure_category
        if category not in {"none", "secret_material", "scan_unavailable"}:
            category = "scan_unavailable"
        logs_verified = self.logs_verified is True and category == "none"
        if self._started and not logs_verified and category == "none":
            category = "scan_unavailable"
        return {
            "capture_started": self._started is True,
            "cleanup_verified": (
                self.cleanup_verified is True and self._controller_cleanup_verified is True
            ),
            "logs_verified": logs_verified,
            "log_failure_category": category,
        }

    def finish(self):
        result = None
        failed = False
        try:
            result = self._finish_capture()
        except Exception:
            failed = True
        finally:
            self._clear_leases()
            try:
                self._disarm_policy()
            except Exception:
                self.cleanup_verified = False
                failed = True
        if failed or result is None:
            deny()
        return result

    def verify_restart(self):
        if not (
            self._email_lifecycle
            and self._finished
            and self.cleanup_verified
            and self.logs_verified
            and self._revocation
        ):
            deny()
        spec = importlib.util.spec_from_file_location(
            "owned_identity_restart", self.root / "scripts/identity-issuer-restart.py"
        )
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)

        def restart(check):
            print("IDENTITY_RESTART baseline verified", flush=True)

            def unavailable():
                print("IDENTITY_RESTART issuer stopped", flush=True)
                result = check()
                print("IDENTITY_RESTART outage verified", flush=True)
                return result

            value = module.restart_issuer(self, unavailable)
            print("IDENTITY_RESTART issuer restored", flush=True)
            return value

        result = self._revocation.verify_restart(restart)
        self._check_secret_logs()
        if self._contact_proof is None or not self._contact_proof.after_restart():
            deny()
        return {**result, "offline_session_absent": True}

    def _finish_capture(self):
        if self._probe_pipe is not None:
            pipe, self._probe_pipe = self._probe_pipe, None
            pipe.close()
        if self._revocation is not None:
            self._revocation.retain_restart_pair()
        if self._finished:
            return {"ok": True, "cleanup_verified": self.cleanup_verified}
        self._guard()
        log_failure = False
        if self._contact_proof is not None:
            try:
                self._contact_proof.close()
            except Exception:
                log_failure = True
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
            + "),value,email_lifecycle="
            + repr(self._email_lifecycle)
            + ")\nexcept Exception:result={'ok':False,'error':'capture_unavailable'}\nprint(json.dumps(result,ensure_ascii=False))\n"
        )
        _write_private(wrapper, source)
        self._private_inodes[wrapper] = wrapper.lstat().st_ino
        return wrapper

    def close(self):
        self._controller_cleanup_verified = False
        error = False
        controller_error = False
        if self._revocation is not None:
            self._revocation.clear()
        result = None
        try:
            result = self.finish()
        except Exception:
            error = True
            # A failed SMTP/issuer begin must not strand its supervised process.
            if self.process is not None and self.process.poll() is None:
                try:
                    # A failed sibling (e.g. an OOM-killed API) must not strand
                    # capture. Validate the project and that exact inbox alone.
                    self.ownership()
                    identifier = self._capture_id()
                    self._docker("stop", "--time", "5", identifier)
                    self.process.wait(timeout=10)
                except Exception:
                    error = True
        finally:
            self._clear_leases()
            try:
                self._disarm_policy()
            except Exception:
                error = True
            if self.server is not None:
                self.server.shutdown()
                self.server.server_close()
                self.thread.join(timeout=5)
                if self.thread.is_alive():
                    error = True
                    controller_error = True
            if self._probe_pipe is not None:
                try:
                    self._probe_pipe.close()
                except Exception:
                    error = True
                    controller_error = True
                self._probe_pipe = None
            for path, inode in self._private_inodes.items():
                if path.exists():
                    info = _private(path, 0o600)
                    if info.st_ino != inode:
                        error = True
                        controller_error = True
                    else:
                        path.unlink()
            self._actors.clear()
            self._capture_aliases.clear()
            self._original = None
            self._controller_cleanup_verified = not controller_error
        if error or result is None or not result.get("cleanup_verified"):
            deny()
        return result


def client(socket_path, authority_file, command, *, email_lifecycle=False):
    _private(socket_path.parent, 0o700)
    if not stat.S_ISSOCK(_private(socket_path, 0o600).st_mode) or not stat.S_ISREG(
        _private(authority_file, 0o600).st_mode
    ):
        deny()
    command = validate_command(command, email_lifecycle=email_lifecycle)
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
