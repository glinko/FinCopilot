"""Memory-only, fixed native bearer probes for the owned ADR-031 fixture.

No constructor performs I/O. Tokens travel only in existing private process
pipes and are never returned to the browser control client or persisted.
"""

import re
import time
from uuid import UUID, uuid4


class RevocationFixtureError(Exception):
    pass


def deny():
    raise RevocationFixtureError("Owned credential revocation check unavailable") from None


def identifier(value):
    try:
        if type(value) is not str or str(UUID(value)) != value:
            deny()
    except Exception:
        deny()
    return value


class RevocationSnapshots:
    def __init__(self, execute, *, clock=time.monotonic):
        self._execute, self._clock = execute, clock
        self._records = {}
        self._issued = 0

    def snapshot(self, actor_handle, cookie, subject, local_user_id):
        try:
            for value in (actor_handle, subject, local_user_id):
                identifier(value)
            if type(cookie) is not str or re.fullmatch(r"[a-f0-9]{64}", cookie) is None:
                deny()
            if self._issued >= 4:
                deny()
            self._issued += 1
            value = self._execute(
                {
                    "op": "snapshot",
                    "cookie": cookie,
                    "subject": subject,
                    "local_user_id": local_user_id,
                }
            )
            if type(value) is not dict or set(value) != {
                "ok",
                "token",
                "subject",
                "local_user_id",
                "expires_at",
            }:
                deny()
            token = value["token"]
            if (
                value["ok"] is not True
                or value["subject"] != subject
                or value["local_user_id"] != local_user_id
            ):
                deny()
            if (
                type(token) is not str
                or not 32 <= len(token) <= 16384
                or re.fullmatch(r"[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+", token) is None
            ):
                deny()
            if (
                type(value["expires_at"]) is not int
                or not 1 <= value["expires_at"] - time.time() <= 300
            ):
                deny()
            if any(row[0] == token for row in self._records.values()):
                deny()
            handle = str(uuid4())
            self._records[handle] = (
                token,
                subject,
                local_user_id,
                self._clock() + min(300, value["expires_at"] - time.time()),
                value["expires_at"],
            )
            return {"ok": True, "credential_handle": handle}
        except Exception:
            deny()

    def probe(self, credential_handle):
        try:
            identifier(credential_handle)
            row = self._records.get(credential_handle)
            if row is None or self._clock() + 30 >= row[3] or time.time() + 30 >= row[4]:
                self._records.pop(credential_handle, None)
                deny()
            value = self._execute(
                {
                    "op": "probe",
                    "token": row[0],
                    "subject": row[1],
                    "local_user_id": row[2],
                    "expires_at": row[4],
                }
            )
            if type(value) is not dict or set(value) != {
                "ok",
                "bearer_status",
                "subject_matches",
                "expiry_valid",
            }:
                deny()
            if (
                value["ok"] is not True
                or type(value["bearer_status"]) is not int
                or value["bearer_status"] not in {200, 401}
                or value["subject_matches"] is not True
                or value["expiry_valid"] is not True
                or self._clock() + 30 >= row[3]
                or time.time() + 30 >= row[4]
            ):
                deny()
            return value
        except Exception:
            deny()

    def clear(self):
        self._records.clear()


CLIENT = r"""
import asyncio,json,os,re,sys,time
from uuid import UUID
async def main():
 from redis.asyncio import Redis
 from sqlalchemy import text
 from fincopilot_api.settings import load_settings
 from fincopilot_api.sessions import Sessions
 from fincopilot_api.oidc import OIDC
 from fincopilot_api.database import create_database
 import httpx
 p=json.loads(sys.stdin.read(32769));s=load_settings()
 assert s.app_env=='development' and s.data_mode=='synthetic' and s.instance_id==p['instance_id'] and s.sandbox_credential_revocation is True
 assert os.environ['FINCOPILOT_APP_ENV']=='development' and os.environ['FINCOPILOT_DATA_MODE']=='synthetic'
 assert p['op'] in {'snapshot','probe'}
 assert set(p)==({'op','cookie','subject','local_user_id','instance_id'} if p['op']=='snapshot' else {'op','token','subject','local_user_id','instance_id','expires_at'})
 assert all(type(p[k]) is str and str(UUID(p[k]))==p[k] for k in ('subject','local_user_id'))
 database=create_database(s);cache=None;oidc=None
 try:
  async with database.connect() as c:
   guard=(await c.execute(text('SELECT environment,data_mode,project,instance_id FROM infra.environment_guard'))).one()
   assert tuple(guard)==('development','synthetic','fincopilot-dev',s.instance_id)
   row=(await c.execute(text('SELECT id FROM app.users WHERE oidc_issuer=:issuer AND oidc_subject=:subject'),{'issuer':'http://localhost:18080/realms/fincopilot-dev','subject':p['subject']})).one()
   assert str(row.id)==p['local_user_id']
  if p['op']=='snapshot':
   assert type(p['cookie']) is str and re.fullmatch('[a-f0-9]{64}',p['cookie'])
   cache=Redis.from_url(s.redis_url.get_secret_value(),decode_responses=False)
   store=Sessions(cache,s);record=await store.get('session',p['cookie'])
   assert record and type(record.get('expires_at')) is int and 0<record['expires_at']-time.time()<=300
   token=record['token'];assert type(token) is str and 32<=len(token)<=16384
   oidc=OIDC(s);identity=await oidc.access(token)
   assert identity.issuer=='http://localhost:18080/realms/fincopilot-dev' and identity.subject==p['subject'] and not await store.revoked(identity.token_id)
   assert identity.expires_at==record['expires_at']
   return {'ok':True,'token':token,'subject':identity.subject,'local_user_id':p['local_user_id'],'expires_at':identity.expires_at}
  token=p['token'];assert type(token) is str and 32<=len(token)<=16384 and re.fullmatch(r'[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+',token)
  assert type(p['expires_at']) is int and 30<p['expires_at']-time.time()<=300
  async with httpx.AsyncClient(trust_env=False,follow_redirects=False,timeout=5) as client:
   async with client.stream('GET','http://api:8000/api/v1/tenants',headers={'Authorization':'Bearer '+token,'Accept':'application/json'}) as response:
    count=0
    async for chunk in response.aiter_bytes():
     count+=len(chunk);assert count<=65536
    assert response.status_code in {200,401}
    assert p['expires_at']-time.time()>30
    return {'ok':True,'bearer_status':response.status_code,'subject_matches':True,'expiry_valid':True}
 finally:
  if oidc is not None:await oidc.close()
  if cache is not None:await cache.aclose()
  await database.dispose()
try:print(json.dumps(asyncio.run(main())))
except Exception:raise SystemExit('Owned credential revocation check unavailable') from None
"""
