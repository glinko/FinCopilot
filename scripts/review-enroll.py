#!/usr/bin/env python3
"""Explicit review-only individual accounts; protected password escrow, no stdout."""
import argparse
import fcntl
import importlib.util
import json
import os
from pathlib import Path
import secrets

spec = importlib.util.spec_from_file_location("review_stack", Path(__file__).with_name("review-stack.py"))
R = importlib.util.module_from_spec(spec)
spec.loader.exec_module(R)
ROLES = {"administrator", "developer", "owner", "reviewer", "viewer"}
MARKER = "INFRA-REVIEW-01"

# This runs only inside the owned private migration image. Admin credentials enter
# via stdin; no password or token appears in argv, container logs or API responses.
ENROLL = r'''
import json,sys,os,urllib.request,urllib.parse
from uuid import UUID,uuid4
from sqlalchemy import create_engine,text
from fincopilot_api.settings import load_migration_settings
p=json.load(sys.stdin);settings=load_migration_settings()
assert settings.app_env=="review" and settings.data_mode=="synthetic"
opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
base="http://keycloak:8080/identity"
form=urllib.parse.urlencode({"client_id":"admin-cli","grant_type":"password","username":"fc-review-admin","password":p["admin_password"]}).encode()
with opener.open(urllib.request.Request(base+"/realms/master/protocol/openid-connect/token",data=form),timeout=10) as response:
 token=json.load(response)["access_token"]
def request(method,path,body=None):
 req=urllib.request.Request(base+"/admin/realms/fincopilot-review"+path,method=method,
  data=json.dumps(body).encode() if body is not None else None,
  headers={"Authorization":"Bearer "+token,"Content-Type":"application/json"})
 with opener.open(req,timeout=10) as response:
  raw=response.read(262144);return json.loads(raw) if raw else None
engine=create_engine(settings.migration_database_url.get_secret_value(),hide_parameters=True)
with engine.begin() as db:
 assert tuple(db.execute(text("SELECT environment,data_mode,project,instance_id FROM infra.environment_guard")).one())==("review","synthetic","fincopilot-review",settings.instance_id)
 assert db.execute(text("SELECT current_user")).scalar_one()=="fincopilot_migrator"
 tenant=db.execute(text("SELECT id FROM app.tenants WHERE slug='fincopilot' AND status='active'")).scalar_one()
 project=UUID(p["project_id"])
 existing=db.execute(text("SELECT tenant_id FROM app.projects WHERE id=:p"),{"p":project}).scalar_one_or_none()
 if existing is None:
  db.execute(text("INSERT INTO app.projects(id,tenant_id,name) VALUES(:p,:t,'Financial Copilot')"),{"p":project,"t":tenant})
 else:assert existing==tenant
for account in p["accounts"]:
 assert account["role"] in {"administrator","developer","owner","reviewer","viewer"}
 matches=request("GET","/users?"+urllib.parse.urlencode({"username":account["username"],"exact":"true"}))
 if matches:
  assert len(matches)==1
  user=matches[0]
  assert user.get("attributes",{}).get("fincopilot.review.managed")==["INFRA-REVIEW-01"]
 else:
  request("POST","/users",{"username":account["username"],"enabled":False,"firstName":account["role"].title(),"lastName":"Review",
    "attributes":{"fincopilot.review.managed":["INFRA-REVIEW-01"]},
    "credentials":[{"type":"password","value":account["temporary_password"],"temporary":True}]})
  matches=request("GET","/users?"+urllib.parse.urlencode({"username":account["username"],"exact":"true"}))
  assert len(matches)==1
  user=matches[0]
 subject=str(UUID(user["id"]))
 with engine.begin() as db:
  principal=db.execute(text("INSERT INTO app.users(id,oidc_issuer,oidc_subject) VALUES(:u,:i,:s) ON CONFLICT(oidc_issuer,oidc_subject) DO UPDATE SET oidc_subject=EXCLUDED.oidc_subject RETURNING id"),
    {"u":uuid4(),"i":"https://fincopilot.rootnode.cv/identity/realms/fincopilot-review","s":subject}).scalar_one()
  assert db.execute(text("SELECT count(*) FROM app.tenant_memberships WHERE user_id=:u"),{"u":principal}).scalar_one()==0
  old=db.execute(text("SELECT role,status FROM app.project_memberships WHERE project_id=:p AND user_id=:u"),{"p":project,"u":principal}).one_or_none()
  if old is None:
   db.execute(text("INSERT INTO app.project_memberships(tenant_id,project_id,user_id,role) VALUES(:t,:p,:u,:r)"),
     {"t":tenant,"p":project,"u":principal,"r":account["role"]})
  else:assert tuple(old)==(account["role"],"active")
 request("PUT","/users/"+subject,{"enabled":True})
engine.dispose()
print(json.dumps({"accounts_verified":len(p["accounts"]),"financial_memberships_created":0,"password_change_required":True}))
'''


def enroll(output):
    if not output.is_absolute() or output.is_symlink() or output.parent != R.BASE:
        raise ValueError("Escrow must be an absolute private review file")
    v = R.values()
    R.ownership(v)
    if output.exists():
        if output.stat().st_uid != os.getuid() or output.stat().st_mode & 0o077:
            raise ValueError("Unsafe enrollment escrow")
        payload = json.loads(output.read_text())
    else:
        payload = {"project_id": secrets.token_hex(16), "accounts": [
            {"username": "review-" + role, "role": role,
             "temporary_password": secrets.token_urlsafe(32)} for role in sorted(ROLES)]}
        # Durable escrow precedes account creation; failed partial runs can resume.
        fd = os.open(output, os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW, 0o600)
        with os.fdopen(fd, "w") as stream:
            json.dump(payload, stream)
            stream.flush()
            os.fsync(stream.fileno())
    if (set(a["role"] for a in payload["accounts"]) != ROLES
            or len(payload["accounts"]) != 5
            or any(a["username"] != "review-" + a["role"] for a in payload["accounts"])):
        raise ValueError("Enrollment escrow scope differs")
    return json.loads(R.compose("run", "--rm", "-T", "migrate", "python", "-c", ENROLL,
        v=v, stdin=json.dumps({**payload, "admin_password": v["KEYCLOAK_ADMIN_PASSWORD"]}), timeout=120).strip())


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--escrow", type=Path, required=True)
    args = parser.parse_args()
    try:
        with (R.BASE / "operation.lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            result = enroll(args.escrow)
        print(json.dumps(result))
    except Exception:
        raise SystemExit("Enrollment refused/failed; private credentials and diagnostics suppressed.") from None
