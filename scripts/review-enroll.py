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
  if method=="POST" and path=="/users":
   return {"created_subject":str(UUID(response.headers["Location"].rstrip("/").rsplit("/",1)[1]))}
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
password_actions={};identities={}
for account in p["accounts"]:
 assert account["role"] in {"administrator","developer","owner","reviewer","viewer"}
 matches=request("GET","/users?"+urllib.parse.urlencode({"username":account["username"],"exact":"true"}))
 if matches:
  assert len(matches)==1
  user=matches[0]
  assert p.get("known_subjects",{}).get(account["username"])==user["id"]
 else:
  created=request("POST","/users",{"username":account["username"],"enabled":False,"firstName":account["role"].title(),"lastName":"Review",
    "email":account["username"]+"@example.invalid","emailVerified":False,
    "attributes":{"fincopilot.review.managed":["INFRA-REVIEW-01"]},
    "credentials":[{"type":"password","value":account["temporary_password"],"temporary":True}]})
  user=request("GET","/users/"+created["created_subject"])
  assert user["username"]==account["username"]
 if not user.get("email"):
  request("PUT","/users/"+user["id"],{"email":account["username"]+"@example.invalid","emailVerified":False})
 subject=str(UUID(user["id"]))
 identities[account["username"]]=subject
 with engine.begin() as db:
  principal=db.execute(text("INSERT INTO app.users(id,oidc_issuer,oidc_subject) VALUES(:u,:i,:s) ON CONFLICT(oidc_issuer,oidc_subject) DO UPDATE SET oidc_subject=EXCLUDED.oidc_subject RETURNING id"),
    {"u":uuid4(),"i":"https://fincopilot.rootnode.cv/identity/realms/fincopilot-review","s":subject}).scalar_one()
  old=db.execute(text("SELECT role,status FROM app.project_memberships WHERE project_id=:p AND user_id=:u"),{"p":project,"u":principal}).one_or_none()
  if old is None:
   db.execute(text("INSERT INTO app.project_memberships(tenant_id,project_id,user_id,role) VALUES(:t,:p,:u,:r)"),
     {"t":tenant,"p":project,"u":principal,"r":account["role"]})
  else:assert tuple(old)==(account["role"],"active")
 if p.get("require_password_change"):
  actions=request("GET","/users/"+subject).get("requiredActions",[])
  request("PUT","/users/"+subject,{"requiredActions":sorted(set(actions)|{"UPDATE_PASSWORD"})})
 request("PUT","/users/"+subject,{"enabled":True})
 password_actions[account["role"]]="UPDATE_PASSWORD" in request("GET","/users/"+subject).get("requiredActions",[])
engine.dispose()
print(json.dumps({"accounts_verified":len(p["accounts"]),"financial_memberships_created":0,"password_change_required":password_actions,"identities":identities}))
'''


def enroll(output, require_password_change=False):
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
    receipt=R.BASE/"enrollment-identities.private.json"
    if require_password_change and not receipt.exists():
        raise ValueError("Password-change rearming requires existing pinned identities")
    known={}
    if receipt.exists():
        if receipt.is_symlink() or receipt.stat().st_uid!=os.getuid() or receipt.stat().st_mode&0o077:
            raise ValueError("Unsafe enrollment identity receipt")
        previous=json.loads(receipt.read_text())
        if previous["project_id"]!=payload["project_id"]:
            raise ValueError("Enrollment identity project differs")
        known=previous["identities"]
    result=json.loads(R.compose("run", "--rm", "-T", "migrate", "python", "-c", ENROLL,
        v=v, stdin=json.dumps({**payload, "known_subjects":known,
            "require_password_change":require_password_change,
            "admin_password": v["KEYCLOAK_ADMIN_PASSWORD"]}), timeout=120).strip())
    identities=result.pop("identities")
    R.private_write(receipt,json.dumps({"project_id":payload["project_id"],"identities":identities}))
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--escrow", type=Path, required=True)
    parser.add_argument("--require-password-change", action="store_true")
    args = parser.parse_args()
    try:
        with (R.BASE / "operation.lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            result = enroll(args.escrow, args.require_password_change)
        print(json.dumps(result))
    except Exception:
        raise SystemExit("Enrollment refused/failed; private credentials and diagnostics suppressed.") from None
