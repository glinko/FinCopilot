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
        self._contact_issued = 0

    def snapshot(self, actor_handle, cookie, subject, local_user_id):
        try:
            for value in (actor_handle, subject, local_user_id):
                identifier(value)
            if type(cookie) is not str or re.fullmatch(r"[a-f0-9]{64}", cookie) is None:
                deny()
            if self._issued >= 6:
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

    def retain_restart_pair(self):
        # Only the last pending and the fresh login survive browser cleanup.
        if self._issued != 6 or len(self._records) < 2:
            self.clear()
            return
        self._records = dict(list(self._records.items())[-2:])

    def verify_restart(self, restart):
        try:
            old, current = self._records
            if self._records[old][1:3] != self._records[current][1:3]:
                deny()

            def pair():
                if (
                    self.probe(old)["bearer_status"] != 401
                    or self.probe(current)["bearer_status"] != 200
                ):
                    deny()

            pair()
            if restart(lambda: self._probe(current, outage=True)["bearer_status"]) != 503:
                deny()
            pair()
            return {"before": [401, 200], "unavailable": 503, "after": [401, 200]}
        except Exception:
            deny()
        finally:
            self.clear()

    def probe(self, credential_handle):
        return self._probe(credential_handle, outage=False)

    def _probe(self, credential_handle, *, outage):
        try:
            identifier(credential_handle)
            row = self._records.get(credential_handle)
            if row is None or self._clock() + 30 >= row[3] or time.time() + 30 >= row[4]:
                self._records.pop(credential_handle, None)
                deny()
            value = self._execute(
                {
                    "op": "outage" if outage else "probe",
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
                or value["bearer_status"] not in ({503} if outage else {200, 401})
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

    def contact_identity(self, actor_handle, cookie, subject, local_user_id, contact):
        try:
            for value in (actor_handle, subject, local_user_id):
                identifier(value)
            if type(cookie) is not str or re.fullmatch(r"[a-f0-9]{64}", cookie) is None:
                deny()
            if (
                type(contact) is not str
                or re.fullmatch(r"owned-[a-f0-9]{32}@example\.invalid", contact) is None
            ):
                deny()
            if self._contact_issued >= 12:
                deny()
            self._contact_issued += 1
            result = self._execute(
                {
                    "op": "contact",
                    "cookie": cookie,
                    "subject": subject,
                    "local_user_id": local_user_id,
                    "contact": contact,
                }
            )
            if type(result) is not dict or set(result) != {
                "ok",
                "subject_matches",
                "local_id_matches",
                "contact_matches",
                "verified",
            }:
                deny()
            if any(value is not True for value in result.values()):
                deny()
            return dict(result)
        except Exception:
            deny()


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
 import httpx2 as httpx
 p=json.loads(sys.stdin.read(32769));s=load_settings()
 assert s.app_env=='development' and s.data_mode=='synthetic' and s.instance_id==p['instance_id'] and s.sandbox_credential_revocation is True
 assert os.environ['FINCOPILOT_APP_ENV']=='development' and os.environ['FINCOPILOT_DATA_MODE']=='synthetic'
 assert p['op'] in {'snapshot','probe','outage'}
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
   store=Sessions(s,cache);record=await store.get('session',p['cookie'])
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
    assert response.status_code in ({503} if p['op']=='outage' else {200,401})
    assert p['expires_at']-time.time()>30
    return {'ok':True,'bearer_status':response.status_code,'subject_matches':True,'expiry_valid':True}
 finally:
  if oidc is not None:await oidc.close()
  if cache is not None:await cache.aclose()
  await database.dispose()
try:print(json.dumps(asyncio.run(main())))
except Exception:raise SystemExit('Owned credential revocation check unavailable') from None
"""


CONTACT_CLIENT = r"""
import asyncio,json,os,re,sys,time
from types import SimpleNamespace
from uuid import UUID
async def main():
 from redis.asyncio import BlockingConnectionPool,Redis
 from sqlalchemy import text
 from sqlalchemy.ext.asyncio import async_sessionmaker
 from starlette.requests import Request
 from fincopilot_api.browser_tenants import locked_session
 from fincopilot_api.database import create_database
 from fincopilot_api.identity import Principal
 from fincopilot_api.oidc import OIDC
 from fincopilot_api.sessions import Sessions,SESSION_COOKIE,opaque_value
 from fincopilot_api.settings import load_settings
 p=json.loads(sys.stdin.read(16385));s=load_settings()
 assert type(p) is dict and set(p)=={'op','cookie','subject','local_user_id','contact','instance_id'} and p['op']=='contact'
 assert (s.app_env,s.data_mode,s.instance_id,s.app_origin)==('development','synthetic',p['instance_id'],'http://localhost:13000') and s.sandbox_credential_revocation is True
 assert os.environ['FINCOPILOT_APP_ENV']=='development' and os.environ['FINCOPILOT_DATA_MODE']=='synthetic'
 assert re.fullmatch('[a-f0-9]{32}',p['instance_id']) and opaque_value(p['cookie'])
 assert all(type(p[k]) is str and str(UUID(p[k]))==p[k] for k in ('subject','local_user_id'))
 assert type(p['contact']) is str and re.fullmatch(r'owned-[a-f0-9]{32}@example\.invalid',p['contact'])
 database=create_database(s);cache=None;oidc=None
 try:
  async with database.connect() as c:
   guard=(await c.execute(text('SELECT environment,data_mode,project,instance_id FROM infra.environment_guard'))).one()
   assert tuple(guard)==('development','synthetic','fincopilot-dev',s.instance_id)
  cache=Redis.from_pool(BlockingConnectionPool.from_url(s.redis_url.get_secret_value(),max_connections=3,timeout=1,socket_connect_timeout=1,socket_timeout=1,decode_responses=False))
  store=Sessions(s,cache);record=await store.get('session',p['cookie'])
  assert record and type(record.get('expires_at')) is int and 30<record['expires_at']-time.time()<=300
  assert opaque_value(record.get('generation')) and opaque_value(record.get('csrf')) and 'active_tenant' in record
  token=record.get('token');assert type(token) is str and 32<=len(token)<=16384
  oidc=OIDC(s);identity=await oidc.access(token)
  assert identity.issuer=='http://localhost:18080/realms/fincopilot-dev' and identity.subject==p['subject']
  assert identity.expires_at==record['expires_at'] and identity.token_id==record.get('jti') and not await store.revoked(identity.token_id)
  app=SimpleNamespace(state=SimpleNamespace(settings=s,sessions=async_sessionmaker(database,expire_on_commit=False),sessions_store=store,oidc=oidc))
  request=Request({'type':'http','method':'GET','path':'/api/auth/session','query_string':b'','scheme':'http','server':('localhost',13000),'client':('127.0.0.1',1),'headers':[(b'host',b'localhost:13000'),(b'cookie',(SESSION_COOKIE+'='+p['cookie']).encode())],'app':app})
  request.state.auth_identity=identity;request.state.auth_session=record
  async with locked_session(request,Principal(id=UUID(p['local_user_id']),email=None)) as locked:
   assert locked.data['generation']==record['generation']
   row=(await locked.database.execute(text('SELECT id FROM app.users WHERE oidc_issuer=:issuer AND oidc_subject=:subject'),{'issuer':identity.issuer,'subject':identity.subject})).one()
   assert str(row.id)==p['local_user_id']
   fresh=await oidc.access(token)
   assert (fresh.issuer,fresh.subject,fresh.token_id,fresh.expires_at)==(identity.issuer,identity.subject,identity.token_id,identity.expires_at)
   assert fresh.email==p['contact'] and fresh.expires_at-time.time()>30
   assert await cache.get(store.key('session',p['cookie']))==locked.encrypted and not await store.revoked(fresh.token_id)
   return {'ok':True,'subject_matches':True,'local_id_matches':True,'contact_matches':True,'verified':True}
 finally:
  failed=False
  for resource,operation in ((oidc,'identity'),(cache,'cache'),(database,'database')):
   if resource is None:continue
   try:
    if operation=='identity':await resource.close()
    elif operation=='cache':await resource.aclose()
    else:await resource.dispose()
   except Exception:failed=True
  assert not failed
try:print(json.dumps(asyncio.run(main())))
except Exception:raise SystemExit('Owned contact identity check unavailable') from None
"""
