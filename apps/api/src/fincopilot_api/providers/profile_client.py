"""Server-only Profile ports and fixed-host Quiltt Sandbox metadata transport."""

import asyncio
import json
import re
from datetime import datetime, timezone
from decimal import Decimal
from typing import Any, Protocol
from uuid import UUID

import httpx2 as httpx
from pydantic import AwareDatetime, Field, SecretStr, StrictInt, ValidationError

from fincopilot_api.provider_usage import attempt as measured_attempt
from fincopilot_api.providers.contracts import ErrorCode, ProviderError
from fincopilot_api.providers.quiltt import (
    VERSION,
    DataModel,
    ProfileReceipt,
    QuilttConfig,
    QuilttTransientReason,
    no_constant,
    retry_after,
    unique_object,
)


class UpstreamSession(DataModel):
    token: SecretStr
    user_id: str = Field(alias="userId", pattern=r"^p_[A-Za-z0-9]+$", max_length=128)
    user_uuid: UUID = Field(alias="userUuid")
    environment_id: str = Field(alias="environmentId", pattern=r"^env_[A-Za-z0-9]+$")
    expiration: StrictInt
    expires_at: AwareDatetime = Field(alias="expiresAt")


class ProfilePort(Protocol):
    def configuration(self) -> tuple[str, str, str]: ...
    async def create(self, remote_uuid: UUID) -> ProfileReceipt: ...
    async def get(self, remote_uuid: UUID) -> ProfileReceipt: ...
    async def issue(self, receipt: ProfileReceipt) -> UpstreamSession: ...
    async def check(self, session: UpstreamSession) -> None: ...
    async def revoke(self, session: UpstreamSession) -> None: ...


class ProfileTransportFailure(ProviderError):
    """Closed failure; never include response bodies, URLs or request credentials."""

    def __init__(
        self,
        code: ErrorCode,
        retry_after_seconds: int | None = None,
        *,
        transient_reason: QuilttTransientReason | None = None,
    ):
        super().__init__(code)
        self.transient_reason = transient_reason
        self.retry_after_seconds = retry_after_seconds


class SessionInvalid(ProfileTransportFailure):
    """Auth rejected a known session with HTTP401; not a Profile deletion proof."""

    def __init__(self) -> None:
        super().__init__(ErrorCode.DENIED)


class QuilttProfileClient:
    """One attempt per call. Ambiguous writes are reconciled by the durable gateway."""

    def __init__(
        self,
        config: QuilttConfig,
        environment_id: str,
        transport: httpx.AsyncBaseTransport | None = None,
    ):
        if not re.fullmatch(r"env_[A-Za-z0-9]{1,100}", environment_id):
            raise ProfileTransportFailure(ErrorCode.INVALID_REQUEST)
        self.config = config
        self.environment_id = environment_id
        self._http = transport or httpx.AsyncHTTPTransport(trust_env=False, retries=0)

    def __repr__(self) -> str:
        return "QuilttProfileClient(sandbox, credentials=suppressed)"

    def configuration(self) -> tuple[str, str, str]:
        return "quiltt", "sandbox", self.config.reference

    async def aclose(self) -> None:
        await self._http.aclose()

    async def _send(
        self,
        host: str,
        method: str,
        path: str,
        secret: SecretStr,
        payload: dict[str, Any] | None,
        expected: int,
    ) -> dict[str, Any]:
        operation = {
            ("api.quiltt.io", "POST", "/v1/profiles"): "profile_create",
            ("auth.quiltt.io", "POST", "/v1/users/sessions"): "session_issue",
            ("auth.quiltt.io", "POST", "/v1/introspect/api_key"): "environment_check",
            ("auth.quiltt.io", "POST", "/v1/introspect/session_token"): "session_check",
            ("auth.quiltt.io", "DELETE", "/v1/users/session"): "privacy_revoke",
        }.get((host, method, path))
        if (
            host == "api.quiltt.io"
            and method == "GET"
            and re.fullmatch(
                r"/v1/profiles/[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}",
                path,
            )
        ):
            operation = "profile_read"
        if operation is None:
            raise ProfileTransportFailure(ErrorCode.INVALID_REQUEST)
        async with measured_attempt(operation):
            return await self._send_impl(host, method, path, secret, payload, expected)

    async def _send_impl(
        self,
        host: str,
        method: str,
        path: str,
        secret: SecretStr,
        payload: dict[str, Any] | None,
        expected: int,
    ) -> dict[str, Any]:
        # Callers below supply literal hosts/paths or a validated UUID suffix.
        if host not in {"api.quiltt.io", "auth.quiltt.io"}:
            raise ProfileTransportFailure(ErrorCode.INVALID_REQUEST)
        allowed = (
            host == "api.quiltt.io"
            and (
                method == "POST"
                and path == "/v1/profiles"
                or method == "GET"
                and re.fullmatch(
                    r"/v1/profiles/[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}",
                    path,
                )
                is not None
            )
            or host == "auth.quiltt.io"
            and (method, path)
            in {
                ("POST", "/v1/users/sessions"),
                ("POST", "/v1/introspect/api_key"),
                ("POST", "/v1/introspect/session_token"),
                ("DELETE", "/v1/users/session"),
            }
        )
        if not allowed:
            raise ProfileTransportFailure(ErrorCode.INVALID_REQUEST)
        try:
            async with asyncio.timeout(12):
                request = httpx.Request(
                    method,
                    "https://" + host + path,
                    headers={
                        "Authorization": "Bearer " + secret.get_secret_value(),
                        "Content-Type": "application/json",
                        "Quiltt-Version": VERSION,
                    },
                    json=payload,
                    extensions={"timeout": {"connect": 2, "read": 5, "write": 3, "pool": 2}},
                )
                response = await self._http.handle_async_request(request)
                try:
                    if (
                        response.status_code == 401
                        and host == "auth.quiltt.io"
                        and method == "DELETE"
                        and path == "/v1/users/session"
                    ):
                        raise SessionInvalid()
                    if response.status_code in {401, 403}:
                        raise ProfileTransportFailure(ErrorCode.DENIED)
                    if response.status_code in {404, 410}:
                        raise ProfileTransportFailure(ErrorCode.DISCONNECTED)
                    if response.status_code == 429 or response.status_code >= 500:
                        raise ProfileTransportFailure(
                            ErrorCode.UNAVAILABLE,
                            retry_after(response.headers.get("Retry-After", "")),
                            transient_reason=QuilttTransientReason.RATE_LIMITED
                            if response.status_code == 429
                            else QuilttTransientReason.SERVICE_UNAVAILABLE,
                        )
                    if response.status_code != expected:
                        raise ProfileTransportFailure(ErrorCode.INVALID_RESPONSE)
                    if expected == 204:
                        return {}
                    # The versioned financial API requires this header. Auth API
                    # omits it (verified live); its environment introspection body
                    # pins apiVersion before issuance. Reject a conflicting header.
                    response_version = response.headers.get("Quiltt-Version")
                    if (host == "api.quiltt.io" and response_version != VERSION) or (
                        response_version is not None and response_version != VERSION
                    ):
                        raise ProfileTransportFailure(ErrorCode.INVALID_RESPONSE)
                    raw = bytearray()
                    async for chunk in response.aiter_bytes():
                        if len(raw) + len(chunk) > 65536:
                            raise ProfileTransportFailure(ErrorCode.INVALID_RESPONSE)
                        raw.extend(chunk)
                    body = json.loads(
                        raw,
                        parse_float=Decimal,
                        parse_constant=no_constant,
                        object_pairs_hook=unique_object,
                    )
                    if not isinstance(body, dict):
                        raise ValueError
                    return body
                finally:
                    await response.aclose()
        except (httpx.TransportError, TimeoutError) as error:
            raise ProfileTransportFailure(
                ErrorCode.UNAVAILABLE,
                transient_reason=QuilttTransientReason.TRANSPORT_TIMEOUT
                if isinstance(error, (httpx.TimeoutException, TimeoutError))
                else QuilttTransientReason.TRANSPORT_ERROR,
            ) from None
        except (ValueError, UnicodeError, RecursionError):
            raise ProfileTransportFailure(ErrorCode.INVALID_RESPONSE) from None

    async def verify_environment(self) -> None:
        value = await self._send(
            "auth.quiltt.io", "POST", "/v1/introspect/api_key", self.config.api_key, None, 200
        )
        if value.get("apiVersion") != VERSION or not isinstance(value.get("environment"), dict):
            raise ProfileTransportFailure(ErrorCode.DENIED)
        environment = value["environment"]
        if environment.get("id") != self.environment_id or environment.get("mode") != "SANDBOX":
            raise ProfileTransportFailure(ErrorCode.DENIED)

    @staticmethod
    def _receipt(value: dict[str, Any], remote_uuid: UUID) -> ProfileReceipt:
        try:
            result = ProfileReceipt.model_validate(value)
            if result.uuid != remote_uuid or not re.fullmatch(r"p_[A-Za-z0-9]{1,120}", result.id):
                raise ValueError
            return result
        except (ValueError, ValidationError):
            raise ProfileTransportFailure(ErrorCode.INVALID_RESPONSE) from None

    async def create(self, remote_uuid: UUID) -> ProfileReceipt:
        if not isinstance(remote_uuid, UUID):
            raise ProfileTransportFailure(ErrorCode.INVALID_REQUEST)
        await self.verify_environment()
        value = await self._send(
            "api.quiltt.io",
            "POST",
            "/v1/profiles",
            self.config.api_key,
            {"uuid": str(remote_uuid)},
            201,
        )
        return self._receipt(value, remote_uuid)

    async def get(self, remote_uuid: UUID) -> ProfileReceipt:
        if not isinstance(remote_uuid, UUID):
            raise ProfileTransportFailure(ErrorCode.INVALID_REQUEST)
        await self.verify_environment()
        value = await self._send(
            "api.quiltt.io",
            "GET",
            "/v1/profiles/" + str(remote_uuid),
            self.config.api_key,
            None,
            200,
        )
        return self._receipt(value, remote_uuid)

    def _session(self, value: dict[str, Any], receipt: ProfileReceipt) -> UpstreamSession:
        try:
            session = UpstreamSession.model_validate(value)
            now = datetime.now(timezone.utc)
            if (
                session.user_id != receipt.id
                or session.user_uuid != receipt.uuid
                or session.environment_id != self.environment_id
                or session.expiration != int(session.expires_at.timestamp())
                or not 0 < (session.expires_at - now).total_seconds() <= 90000
                or not 16 <= len(session.token.get_secret_value()) <= 8192
                or any(ord(c) < 33 or ord(c) > 126 for c in session.token.get_secret_value())
            ):
                raise ValueError
            return session
        except (ValueError, ValidationError, OverflowError):
            raise ProfileTransportFailure(ErrorCode.INVALID_RESPONSE) from None

    async def issue(self, receipt: ProfileReceipt) -> UpstreamSession:
        await self.verify_environment()
        value = await self._send(
            "auth.quiltt.io",
            "POST",
            "/v1/users/sessions",
            self.config.api_key,
            {"userId": receipt.id},
            201,
        )
        try:
            return self._session(value, receipt)
        except ProviderError:
            token = value.get("token")
            if (
                isinstance(token, str)
                and 16 <= len(token) <= 8192
                and all(33 <= ord(c) <= 126 for c in token)
            ):
                await self._send(
                    "auth.quiltt.io", "DELETE", "/v1/users/session", SecretStr(token), None, 204
                )
            raise

    async def check(self, session: UpstreamSession) -> None:
        value = await self._send(
            "auth.quiltt.io", "POST", "/v1/introspect/session_token", session.token, None, 200
        )
        checked = self._session(value, ProfileReceipt(id=session.user_id, uuid=session.user_uuid))
        if checked.token != session.token or checked.expires_at != session.expires_at:
            raise ProfileTransportFailure(ErrorCode.DENIED)

    async def revoke(self, session: UpstreamSession) -> None:
        await self._send("auth.quiltt.io", "DELETE", "/v1/users/session", session.token, None, 204)
