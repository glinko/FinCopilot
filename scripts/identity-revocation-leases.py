"""Private owned-fixture code/PKCE leases; delivery and application authority are separate.

Construction performs no I/O. The executable CLIENT uses existing API Settings,
OIDC signature validation and the same confidential BFF client. No administrator
credential, direct grant, fabricated token, public inbox or token artifact exists.
"""

import asyncio
import hashlib
import hmac
import inspect
import json
import math
import re
import secrets
import threading
import time
from base64 import urlsafe_b64encode
from urllib.parse import parse_qsl, urlencode, urlsplit
from uuid import UUID, uuid4

ISSUER = "http://localhost:18080/realms/fincopilot-dev"
CALLBACK = "http://localhost:13000/api/auth/callback"
CLIENT_ID = "fincopilot-bff"


class LeaseFailure(Exception):
    pass


def require(value):
    if not value:
        raise LeaseFailure("Owned credential lease unavailable") from None


def identifier(value):
    try:
        require(type(value) is str and str(UUID(value)) == value)
    except Exception:
        raise LeaseFailure("Owned credential lease unavailable") from None
    return value


def secret_token(value):
    require(
        type(value) is str
        and 32 <= len(value) <= 8192
        and re.fullmatch(r"[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+", value)
    )
    return value


def unique(pairs):
    value = {}
    for key, item in pairs:
        require(key not in value)
        value[key] = item
    return value


def invalid_constant(_value):
    raise LeaseFailure("Owned credential lease unavailable") from None


def callback_code(value, state):
    require(type(value) is str and 1 <= len(value) <= 8192)
    require(all(33 <= ord(char) <= 126 for char in value))
    parsed = urlsplit(value)
    require(
        parsed.scheme == "http"
        and parsed.netloc == "localhost:13000"
        and parsed.path == "/api/auth/callback"
        and not parsed.fragment
        and parsed.username is None
        and parsed.password is None
    )
    pairs = parse_qsl(parsed.query, keep_blank_values=True, strict_parsing=True, max_num_fields=4)
    fields = unique(pairs)
    require(set(fields) in ({"code", "state", "iss"}, {"code", "state", "iss", "session_state"}))
    require(fields["iss"] == ISSUER and hmac.compare_digest(fields["state"], state))
    code = fields["code"]
    require(1 <= len(code) <= 4096 and all(33 <= ord(char) <= 126 for char in code))
    if "session_state" in fields:
        require(1 <= len(fields["session_state"]) <= 255)
    return code


class RevocationLeases:
    def __init__(
        self, execute, *, access_code_lifespan, clock=time.monotonic, wall_clock=time.time
    ):
        # Supplied only by the protected issuer-policy reader, never by a browser.
        # Two seconds reserve integer-clock granularity/scheduling; the short
        # cap is a proof bound, not a change to the issuer's actual code lifetime.
        require(type(access_code_lifespan) is int and 3 <= access_code_lifespan <= 86400)
        self._code_window = min(30.0, access_code_lifespan - 2.0)
        self._execute, self._clock, self._wall = execute, clock, wall_clock
        self._leases = {}
        self._issued = 0
        self._last_finish = (0, "none")
        self._closed = False
        self._last = float("-inf")
        self._lock = threading.RLock()

    def __repr__(self):
        return "RevocationLeases(owned, private)"

    def _now(self):
        value = self._clock()
        if not (type(value) in {int, float} and math.isfinite(value) and value >= self._last):
            self._leases.clear()
            self._closed = True
            require(False)
        self._last = value
        return value

    def _get(self, handle):
        identifier(handle)
        require(not self._closed)
        record = self._leases.get(handle)
        require(record is not None)
        if self._now() >= record["deadline"]:
            self._leases.pop(handle, None)
            require(False)
        return record

    def begin(self, actor, subject, local_user_id):
        try:
            for value in (actor, subject, local_user_id):
                identifier(value)
            with self._lock:
                require(not self._closed and self._issued < 2)
                self._issued += 1
                state, nonce, verifier = (secrets.token_hex(32) for _ in range(3))
                handle = str(uuid4())
                authorization_started = self._now()
                self._leases[handle] = {
                    "ordinal": self._issued,
                    "actor": actor,
                    "subject": subject,
                    "local_user_id": local_user_id,
                    "state": state,
                    "nonce": nonce,
                    "verifier": verifier,
                    "deadline": authorization_started + 300,
                    "code_deadline": authorization_started + self._code_window,
                    "finished": False,
                    "refreshes": 0,
                    "refresh_token": None,
                    "tokens": [],
                    "intervals": [],
                }
            challenge = (
                urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).decode().rstrip("=")
            )
            url = (
                ISSUER
                + "/protocol/openid-connect/auth?"
                + urlencode(
                    {
                        "client_id": CLIENT_ID,
                        "redirect_uri": CALLBACK,
                        "response_type": "code",
                        "scope": "openid email",
                        "state": state,
                        "nonce": nonce,
                        "code_challenge": challenge,
                        "code_challenge_method": "S256",
                    }
                )
            )
            return {"ok": True, "lease_handle": handle, "authorization_url": url}
        except Exception:
            raise LeaseFailure("Owned credential lease unavailable") from None

    def _result(self, handle, record, value, *, refresh):
        with self._lock:
            require(self._get(handle) is record)
            if not refresh:
                # A native invalid_grant after this point could be ordinary code
                # expiry. It must not become evidence of credential revocation.
                if self._now() >= record["code_deadline"]:
                    self._last_finish = (record["ordinal"], "expired_after_exchange")
                    require(False)
            require(type(value) is dict and value.get("ok") is True)
            interval = {"request_started", "request_finished"}
            for name in interval:
                require(type(value.get(name)) in {int, float} and math.isfinite(value[name]))
            require(0 <= value["request_finished"] - value["request_started"] <= 3)
            if refresh:
                require(all(expires - self._wall() > 30 for _, expires in record["tokens"]))
            if value.get("outcome") == "invalid_grant":
                require(set(value) == {"ok", "outcome", *interval})
                if refresh:
                    record["intervals"].append(
                        (value["request_started"], value["request_finished"])
                    )
                return {"ok": True, "outcome": "invalid_grant"}
            require(
                set(value)
                == {
                    "ok",
                    "outcome",
                    "access_token",
                    "refresh_token",
                    "expires_at",
                    "api_status",
                    "subject_matches",
                    "expiry_valid",
                    *interval,
                }
            )
            require(value["outcome"] in {"issued", "issued_api_denied"})
            require(type(value["api_status"]) is int and value["api_status"] in {200, 401})
            require(
                value["outcome"]
                == ("issued" if value["api_status"] == 200 else "issued_api_denied")
            )
            require(value["subject_matches"] is True and value["expiry_valid"] is True)
            require(
                type(value["expires_at"]) is int and 30 < value["expires_at"] - self._wall() <= 300
            )
            access, refresh_token = (
                secret_token(value["access_token"]),
                secret_token(value["refresh_token"]),
            )
            require(len(record["tokens"]) < 3)
            record["tokens"].append((access, value["expires_at"]))
            record["refresh_token"] = refresh_token
            if refresh:
                record["intervals"].append((value["request_started"], value["request_finished"]))
            return {
                "ok": True,
                "outcome": value["outcome"],
                "api_status": value["api_status"],
                "subject_matches": True,
                "expiry_valid": True,
            }

    def finish_diagnostic(self):
        """Controller-only stage, retained through private credential cleanup."""
        with self._lock:
            return self._last_finish

    def finish(self, handle, callback):
        try:
            with self._lock:
                record = self._get(handle)
                require(not record["finished"])
                record["finished"] = True  # An unknown exchange is never blindly retried.
                ordinal = record["ordinal"]
                if self._now() >= record["code_deadline"]:
                    self._last_finish = (ordinal, "expired_before_exchange")
                    require(False)
                self._last_finish = (ordinal, "callback_validation")
                code = callback_code(callback, record["state"])
                payload = {
                    "op": "exchange",
                    "subject": record["subject"],
                    "local_user_id": record["local_user_id"],
                    "code": code,
                    "verifier": record["verifier"],
                    "nonce": record["nonce"],
                }
                self._last_finish = (ordinal, "private_exchange")
            value = self._execute(payload)
            with self._lock:
                self._last_finish = (ordinal, "result_validation")
                result = self._result(handle, record, value, refresh=False)
                self._last_finish = (ordinal, result["outcome"])
                return result
        except Exception:
            raise LeaseFailure("Owned credential lease unavailable") from None

    def refresh(self, handle):
        try:
            with self._lock:
                record = self._get(handle)
                require(record["finished"] and record["refresh_token"] is not None)
                require(record["refreshes"] < 2 and record["tokens"])
                require(all(expires - self._wall() > 30 for _, expires in record["tokens"]))
                record["refreshes"] += 1
                payload = {
                    "op": "refresh",
                    "subject": record["subject"],
                    "local_user_id": record["local_user_id"],
                    "nonce": record["nonce"],
                    "refresh_token": record["refresh_token"],
                }
            return self._result(handle, record, self._execute(payload), refresh=True)
        except Exception:
            raise LeaseFailure("Owned credential lease unavailable") from None

    def probe(self, handle):
        try:
            with self._lock:
                record = self._get(handle)
                require(record["tokens"])
                tokens = tuple(record["tokens"])
            statuses = []
            for access, expires in tokens:
                require(expires - self._wall() > 30)
                value = self._execute(
                    {
                        "op": "probe",
                        "subject": record["subject"],
                        "local_user_id": record["local_user_id"],
                        "access_token": access,
                        "expires_at": expires,
                    }
                )
                with self._lock:
                    require(self._get(handle) is record and expires - self._wall() > 30)
                require(
                    type(value) is dict
                    and set(value) == {"ok", "api_status", "subject_matches", "expiry_valid"}
                )
                require(
                    value["ok"] is True
                    and value["subject_matches"] is True
                    and value["expiry_valid"] is True
                )
                require(type(value["api_status"]) is int and value["api_status"] in {200, 401})
                statuses.append(value["api_status"])
            return {"ok": True, "statuses": statuses, "subject_matches": True, "expiry_valid": True}
        except Exception:
            raise LeaseFailure("Owned credential lease unavailable") from None

    def intervals(self, handle):
        """Trusted controller only: actual token-HTTP timings, not a race verdict."""
        with self._lock:
            return tuple(self._get(handle)["intervals"])

    def clear(self):
        with self._lock:
            self._closed = True
            self._leases.clear()  # Lifetime issuance/refesh budgets are never reset.


async def native_operation(payload, *, settings, oidc, verify_actor, mark=lambda _: None):
    """Actual fixed wire operations; tests inject the real OIDC MockTransport."""
    import httpx2
    from fincopilot_api.oidc import AccessIdentity

    require(
        settings.app_env == "development"
        and settings.data_mode == "synthetic"
        and settings.sandbox_credential_revocation is True
        and settings.app_origin == "http://localhost:13000"
        and settings.oidc_issuer == ISSUER
        and settings.internal_issuer == "http://keycloak:8080/realms/fincopilot-dev"
        and type(payload) is dict
        and payload.get("instance_id") == settings.instance_id
    )
    common = {"op", "subject", "local_user_id", "instance_id"}
    extra = {
        "exchange": {"code", "verifier", "nonce"},
        "refresh": {"refresh_token", "nonce"},
        "probe": {"access_token", "expires_at"},
    }
    require(payload.get("op") in extra and set(payload) == common | extra[payload["op"]])
    identifier(payload["subject"])
    identifier(payload["local_user_id"])
    require(await verify_actor(payload["subject"], payload["local_user_id"]) is True)

    async def checked_access(access):
        secret_token(access)
        claims = await oidc.decode(access, "fincopilot-api")
        require(claims["sub"] == payload["subject"] and claims.get("azp") == CLIENT_ID)
        require(
            claims.get("typ") == "Bearer"
            and type(claims.get("jti")) is str
            and 1 <= len(claims["jti"]) <= 128
        )
        audience = claims["aud"] if isinstance(claims["aud"], list) else [claims["aud"]]
        require(CLIENT_ID in audience and claims["exp"] - time.time() > 30)
        return AccessIdentity(claims["iss"], claims["sub"], None, claims["exp"], claims["jti"])

    async def probe(access, expires):
        identity = await checked_access(access)
        require(type(expires) is int and identity.expires_at == expires)
        async with asyncio.timeout(2):
            async with oidc.http.stream(
                "GET",
                "http://api:8000/api/v1/tenants",
                headers={"Authorization": "Bearer " + access, "Accept": "application/json"},
            ) as response:
                require(response.status_code in {200, 401})
                require(
                    response.headers.get("content-type", "").split(";", 1)[0].strip().lower()
                    == "application/json"
                )
                count = 0
                async for chunk in response.aiter_bytes():
                    count += len(chunk)
                    require(count <= 65536)
                require(expires - time.time() > 30)
                return response.status_code

    if payload["op"] == "probe":
        status = await probe(payload["access_token"], payload["expires_at"])
        return {"ok": True, "api_status": status, "subject_matches": True, "expiry_valid": True}
    require(type(payload["nonce"]) is str and re.fullmatch(r"[a-f0-9]{64}", payload["nonce"]))
    if payload["op"] == "exchange":
        require(
            type(payload["verifier"]) is str and re.fullmatch(r"[a-f0-9]{64}", payload["verifier"])
        )
        require(
            type(payload["code"]) is str
            and 1 <= len(payload["code"]) <= 4096
            and all(33 <= ord(c) <= 126 for c in payload["code"])
        )
        form = {
            "grant_type": "authorization_code",
            "code": payload["code"],
            "code_verifier": payload["verifier"],
            "redirect_uri": CALLBACK,
        }
    else:
        secret_token(payload["refresh_token"])
        form = {"grant_type": "refresh_token", "refresh_token": payload["refresh_token"]}
    mark("token_http")
    started = time.monotonic()
    async with asyncio.timeout(2):
        async with oidc.http.stream(
            "POST",
            settings.internal_issuer + "/protocol/openid-connect/token",
            auth=httpx2.BasicAuth(CLIENT_ID, settings.oidc_client_secret.get_secret_value()),
            data=form,
            headers={"Accept": "application/json"},
        ) as response:
            mark("token_ok" if response.status_code == 200 else "token_rejected")
            require(
                response.headers.get("content-type", "").split(";", 1)[0].strip().lower()
                == "application/json"
            )
            raw = bytearray()
            async for chunk in response.aiter_bytes():
                raw.extend(chunk)
                require(len(raw) <= 16384)
            value = json.loads(raw, object_pairs_hook=unique, parse_constant=invalid_constant)
            require(type(value) is dict)
            finished = time.monotonic()
            timing = {"request_started": started, "request_finished": finished}
            if response.status_code == 400 and value.get("error") == "invalid_grant":
                return {"ok": True, "outcome": "invalid_grant", **timing}
            require(response.status_code == 200 and "error" not in value)
    mark("token_shape")
    require(type(value.get("token_type")) is str and value["token_type"].lower() == "bearer")
    require(type(value.get("expires_in")) is int and 1 <= value["expires_in"] <= 300)
    access, refresh = (
        secret_token(value.get("access_token")),
        secret_token(value.get("refresh_token")),
    )
    mark("signature")
    identity = await checked_access(access)
    require(identity.expires_at - time.time() <= 300)
    if payload["op"] == "exchange" or "id_token" in value:
        mark("id_signature")
        secret_token(value.get("id_token"))
        # OIDC Core 12.2: a refresh ID token normally omits the login nonce.
        # It is never used to establish a login. Require both signed tokens to
        # agree on the session and verify the RS256 access-token hash instead.
        refreshed = (
            await oidc.decode(value["id_token"], CLIENT_ID) if payload["op"] == "refresh" else None
        )
        if refreshed is None or "nonce" in refreshed:
            mark("id_nonce")
            await oidc.id_token(value["id_token"], payload["nonce"], access, identity)
        else:
            import base64
            import hashlib
            import hmac

            signed = await oidc.decode(access, "fincopilot-api")
            mark("id_session")
            # A Keycloak session ID is opaque, unlike the local user UUID.
            sid = signed.get("sid")
            require(type(sid) is str and re.fullmatch(r"[A-Za-z0-9_-]{1,128}", sid))
            mark("id_binding")
            digest = base64.urlsafe_b64encode(hashlib.sha256(access.encode()).digest()[:16])
            require(
                refreshed.get("typ") == "ID"
                and refreshed.get("sub") == payload["subject"]
                and refreshed.get("azp") == CLIENT_ID
                and refreshed.get("sid") == sid
                and type(refreshed.get("at_hash")) is str
                and hmac.compare_digest(refreshed["at_hash"], digest.decode().rstrip("="))
            )
    mark("api_probe")
    status = await probe(access, identity.expires_at)
    return {
        "ok": True,
        "outcome": "issued" if status == 200 else "issued_api_denied",
        "access_token": access,
        "refresh_token": refresh,
        "expires_at": identity.expires_at,
        "api_status": status,
        "subject_matches": True,
        "expiry_valid": True,
        **timing,
    }


CLIENT = (
    "import asyncio,json,math,re,time\nfrom uuid import UUID\n"
    + f"ISSUER={ISSUER!r}\nCALLBACK={CALLBACK!r}\nCLIENT_ID={CLIENT_ID!r}\n"
    + "class LeaseFailure(Exception):\n pass\n"
    + "\n".join(
        inspect.getsource(value)
        for value in (
            require,
            identifier,
            secret_token,
            unique,
            invalid_constant,
            native_operation,
        )
    )
    + r"""
async def main():
 from sqlalchemy import text
 from fincopilot_api.database import create_database
 from fincopilot_api.oidc import OIDC
 from fincopilot_api.settings import load_settings
 raw=sys.stdin.buffer.read(32769);require(len(raw)<=32768)
 payload=json.loads(raw,object_pairs_hook=unique,parse_constant=invalid_constant)
 settings=load_settings();database=None;oidc=None
 try:
  require(settings.app_env=='development' and settings.data_mode=='synthetic' and settings.sandbox_credential_revocation is True)
  database=create_database(settings);oidc=OIDC(settings)
  async def verify_actor(subject,user):
   async with database.begin() as connection:
    require(tuple((await connection.execute(text('SELECT environment,data_mode,project,instance_id FROM infra.environment_guard'))).one())==('development','synthetic','fincopilot-dev',settings.instance_id))
    await connection.execute(text("SELECT set_config('fincopilot.user_id',:user,true)"),{'user':user})
    row=(await connection.execute(text('SELECT id FROM app.users WHERE id=CAST(:user AS uuid) AND oidc_issuer=:issuer AND oidc_subject=:subject'),{'user':user,'issuer':settings.oidc_issuer,'subject':subject})).one()
    return str(row.id)==user
  progress=[]
  try:
   return await native_operation(payload,settings=settings,oidc=oidc,verify_actor=verify_actor,mark=progress.append)
  except Exception:
   if payload.get("op")=="refresh" and progress:return {"ok":False,"stage":progress[-1]}
   raise
 finally:
  if oidc is not None:await oidc.close()
  if database is not None:await database.dispose()
import sys
try:print(json.dumps(asyncio.run(main()),allow_nan=False))
except Exception:raise SystemExit('Owned credential lease unavailable') from None
"""
)
