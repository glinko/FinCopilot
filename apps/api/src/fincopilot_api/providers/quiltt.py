"""Server-only, read-only Quiltt Sandbox transport; never an authorization grant."""

import asyncio
import base64
import json
import re
from collections.abc import Awaitable, Callable
from datetime import date, datetime, timezone
from decimal import Decimal
from email.utils import parsedate_to_datetime
from enum import StrEnum
from math import ceil
from typing import Annotated, Any, Literal
from uuid import UUID

import httpx2 as httpx
from pydantic import (
    AwareDatetime,
    BaseModel,
    ConfigDict,
    Field,
    SecretStr,
    StrictBool,
    StrictInt,
    StrictStr,
    ValidationError,
    field_validator,
    model_validator,
)

from fincopilot_api.provider_usage import attempt as measured_attempt
from fincopilot_api.providers.contracts import ErrorCode, ProviderError, Support

VERSION: Literal["2026-04-01"] = "2026-04-01"
SCHEMA_SHA256 = "c9e8fa059d3c2328f7a3a272e46b8e74f86e956032e58cf4966e69f62d06dac1"
ConnectivityOrigin = Literal["MOCK", "PLAID", "MX", "FINICITY"]
MAX_BYTES = 2_097_152
Identifier = Annotated[str, Field(strict=True, min_length=1, max_length=128)]
SCHEMA = """query { transaction: __type(name:"TransactionRemoteDataFingoalEnrichment") {
 fields {name type {kind name ofType {kind name ofType {kind name}}}}}
 response: __type(name:"RemoteDataFingoalEnrichedTransaction") {fields {name type {kind name ofType {kind name ofType {kind name}}}}} }"""
ACCOUNTS = """query {profile {id} accounts {id kind currencyCode provider
 balance {id at source available current limit}}}"""
CONNECTOR = """query {profile {id} connections {id provider status at}
 accounts {id kind currencyCode provider connection {id}}}"""
TRANSACTIONS = """query($after:String) {profile {id} transactions(first:25,after:$after,sort:DATE_ASC) {
 count edges {node {id amount currencyCode date description entryType status provider account {id}
 remoteData {fingoal {enrichment {timestamp response {category isRecurring transactionTags}}}}}}
 pageInfo {hasNextPage endCursor}}}"""
BANK_TRANSACTIONS = """query($after:String) {profile {id} transactions(first:25,after:$after,sort:DATE_ASC) {
 edges {node {id amount currencyCode date description entryType status provider account {id}}}
 pageInfo {hasNextPage endCursor}}}"""
ENRICHMENT_TRANSACTION = """query($id:ID!) {profile {id} transaction(id:$id) {
 id amount currencyCode date entryType status provider account {id}
 remoteData {fingoal {enrichment {timestamp response {category isRecurring transactionTags}}}}}}"""


class QuilttTransientReason(StrEnum):
    """Closed diagnostic for the last failed read. Never copy transport data."""

    RATE_LIMITED = "rate_limited"
    SERVICE_UNAVAILABLE = "service_unavailable"
    TRANSPORT_TIMEOUT = "transport_timeout"
    TRANSPORT_ERROR = "transport_error"
    REQUEST_DEADLINE = "request_deadline"


class QuilttFailure(ProviderError):
    def __init__(
        self,
        code: ErrorCode,
        retry_after_seconds: int | None = None,
        *,
        transient_reason: QuilttTransientReason | None = None,
    ):
        self.transient_reason = transient_reason
        super().__init__(code)
        self.retry_after_seconds = retry_after_seconds


class QuilttSchemaUnavailable(QuilttFailure):
    """Selected metadata is unavailable; distinct from malformed wire responses."""

    def __init__(self) -> None:
        super().__init__(ErrorCode.INVALID_RESPONSE)


class DataModel(BaseModel):
    model_config = ConfigDict(extra="ignore", frozen=True, hide_input_in_errors=True)

    def __repr__(self) -> str:
        return f"{type(self).__name__}(provider_data=suppressed)"

    def __str__(self) -> str:
        return self.__repr__()


def credential(value: SecretStr) -> SecretStr:
    text = value.get_secret_value()
    if not 16 <= len(text) <= 4096 or any(ord(c) < 33 or ord(c) > 126 for c in text):
        raise ValueError("Invalid credential")
    return value


class ReviewedSandbox(DataModel):
    """Operator-only attestation pinned to one new origin, never client input."""

    model_config = ConfigDict(
        extra="forbid", frozen=True, hide_input_in_errors=True, revalidate_instances="always"
    )
    tenant_id: UUID
    configuration_id: UUID
    reference: str
    environment_id: str = Field(pattern=r"^env_[A-Za-z0-9]{1,100}$")
    connector_id: str = Field(pattern=r"^[a-z0-9]{6,30}$")
    origin: Literal["MX", "FINICITY"]
    schema_sha256: str
    dashboard_rechecked: StrictBool
    rights_confirmed: StrictBool
    no_charge_confirmed: StrictBool
    mx_enrichment: StrictBool

    @model_validator(mode="after")
    def approved(self) -> "ReviewedSandbox":
        if not (
            self.dashboard_rechecked
            and self.rights_confirmed
            and self.no_charge_confirmed
            and not self.mx_enrichment
            and self.schema_sha256 == SCHEMA_SHA256
        ):
            raise ValueError("Unapproved Sandbox capability")
        return self


class QuilttConfig(DataModel):
    model_config = ConfigDict(extra="forbid", frozen=True, hide_input_in_errors=True)
    reference: Annotated[str, Field(pattern=r"^[a-z][a-z0-9_-]{0,62}$")]
    api_key: SecretStr = Field(repr=False)
    environment: Literal["sandbox"] = "sandbox"
    api_version: Literal["2026-04-01"] = VERSION
    expected_connectivity_origin: ConnectivityOrigin = "MOCK"

    reviewed_sandbox: ReviewedSandbox | None = Field(default=None, repr=False)

    @model_validator(mode="after")
    def origin_pin(self) -> "QuilttConfig":
        pin = self.reviewed_sandbox
        if self.expected_connectivity_origin in ("MX", "FINICITY"):
            if (
                not pin
                or pin.reference != self.reference
                or pin.origin != self.expected_connectivity_origin
            ):
                raise ValueError("Missing Sandbox capability")
        elif pin is not None:
            raise ValueError("Unexpected Sandbox capability")
        return self

    def require_reviewed_scope(
        self,
        tenant_id: UUID,
        environment_id: str,
        connector_id: str | None = None,
        configuration_id: UUID | None = None,
    ) -> None:
        pin = QuilttConfig.model_validate(self.model_dump()).reviewed_sandbox
        if pin and (
            tenant_id != pin.tenant_id
            or environment_id != pin.environment_id
            or (connector_id is not None and connector_id != pin.connector_id)
            or (configuration_id is not None and configuration_id != pin.configuration_id)
        ):
            raise ValueError("Sandbox capability scope mismatch")

    @field_validator("api_key")
    @classmethod
    def secret(cls, value: SecretStr) -> SecretStr:
        return credential(value)


class ProfileSession(DataModel):
    model_config = ConfigDict(extra="forbid", frozen=True, hide_input_in_errors=True)
    configuration_ref: str
    profile_id: Annotated[str, Field(pattern=r"^p_[A-Za-z0-9]{1,120}$")]
    token: SecretStr = Field(repr=False)

    @field_validator("token")
    @classmethod
    def secret(cls, value: SecretStr) -> SecretStr:
        return credential(value)


class ServerProfile(DataModel):
    """Server-resolved Profile identity; never a browser token or public input."""

    configuration_ref: str
    profile_id: Annotated[str, Field(pattern=r"^p_[A-Za-z0-9]{1,120}$")]


def exact(value: object) -> Decimal | None:
    if value is None:
        return None
    if type(value) is int:
        return Decimal(value)
    if isinstance(value, Decimal) and value.is_finite():
        return value
    raise ValueError("Invalid exact number")


class Balance(DataModel):
    id: Identifier | None = None
    source: Annotated[str, Field(strict=True, min_length=1, max_length=64)] | None = None
    at: AwareDatetime | None
    available: Decimal | None
    current: Decimal | None
    limit: Decimal | None

    @field_validator("available", "current", "limit", mode="before")
    @classmethod
    def numbers(cls, value: object) -> Decimal | None:
        return exact(value)


class Account(DataModel):
    id: Identifier
    kind: Annotated[str, Field(strict=True, min_length=1, max_length=64)]
    currency_code: StrictStr | None = Field(alias="currencyCode")
    provider: ConnectivityOrigin
    balance: Balance | None


class AccountRef(DataModel):
    id: Identifier


class ConnectorConnection(DataModel):
    id: Annotated[str, Field(pattern=r"^conn_[A-Za-z0-9]{1,120}$")]
    provider: ConnectivityOrigin
    status: Annotated[str, Field(pattern=r"^[A-Z_]{1,64}$")]
    at: AwareDatetime | None = None


class ConnectorConnectionRef(DataModel):
    id: Annotated[str, Field(pattern=r"^conn_[A-Za-z0-9]{1,120}$")]


class ConnectorAccount(DataModel):
    id: Annotated[str, Field(pattern=r"^acct_[A-Za-z0-9]{1,120}$")]
    kind: Annotated[str, Field(pattern=r"^[A-Z_]{1,64}$")]
    currency: Annotated[str, Field(pattern=r"^[A-Z]{3}$")] | None = Field(alias="currencyCode")
    provider: ConnectivityOrigin
    connection: ConnectorConnectionRef


class ConnectorSnapshot(DataModel):
    connections: Annotated[tuple[ConnectorConnection, ...], Field(max_length=100)]
    accounts: Annotated[tuple[ConnectorAccount, ...], Field(max_length=100)]


class EnrichmentResponse(DataModel):
    category: StrictStr | None
    recurring: StrictBool | None = Field(alias="isRecurring")
    tags: tuple[StrictStr, ...] | None = Field(alias="transactionTags", max_length=100)


class Enrichment(DataModel):
    timestamp: AwareDatetime
    response: EnrichmentResponse | None


class Fingoal(DataModel):
    enrichment: Enrichment | None


class RemoteData(DataModel):
    fingoal: Fingoal | None


class Transaction(DataModel):
    id: Identifier
    amount: Decimal
    currency_code: StrictStr | None = Field(alias="currencyCode")
    date: date
    description: StrictStr | None = None
    entry_type: Literal["CREDIT", "DEBIT"] = Field(alias="entryType")
    status: Literal["PENDING", "POSTED"]
    provider: ConnectivityOrigin
    account: AccountRef
    remote_data: RemoteData | None = Field(alias="remoteData")

    @field_validator("date", mode="before")
    @classmethod
    def date_only(cls, value: object) -> object:
        if type(value) is date or (
            type(value) is str and re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", value)
        ):
            return value
        raise ValueError("Expected a date-only scalar")

    @field_validator("amount", mode="before")
    @classmethod
    def number(cls, value: object) -> Decimal:
        result = exact(value)
        if result is None:
            raise ValueError("Missing amount")
        return result

    @model_validator(mode="after")
    def sign(self) -> "Transaction":
        if self.amount != 0 and (self.amount > 0) != (self.entry_type == "CREDIT"):
            raise ValueError("Invalid entry sign")
        return self


class Edge(DataModel):
    node: Transaction


class PageInfo(DataModel):
    has_next: StrictBool = Field(alias="hasNextPage")
    end_cursor: Annotated[str, Field(strict=True, min_length=1, max_length=4096)] | None = Field(
        alias="endCursor"
    )


class TransactionPage(DataModel):
    count: Annotated[StrictInt, Field(ge=0)]
    edges: Annotated[tuple[Edge, ...], Field(max_length=25)]
    page_info: PageInfo = Field(alias="pageInfo")


class BankTransactionPage(DataModel):
    rows: Annotated[tuple[dict[str, Any] | None, ...], Field(max_length=25)]
    page_info: PageInfo


class ProfileReceipt(DataModel):
    id: Identifier
    uuid: UUID


class _Temporary(ProviderError):
    def __init__(self, reason: QuilttTransientReason, delay: int | None = None, retry: bool = True):
        self.reason = reason
        self.delay, self.retry = delay, retry
        super().__init__(ErrorCode.UNAVAILABLE)


def retry_after(value: str) -> int | None:
    if len(value) > 128:
        return None
    try:
        if value.isascii() and value.isdigit():
            result = int(value)
            return result if result <= 86400 else None
        observed = parsedate_to_datetime(value)
        if observed.utcoffset() is None:
            return None
        result = max(0, ceil((observed - datetime.now(timezone.utc)).total_seconds()))
        return result if result <= 86400 else None
    except (ValueError, OverflowError, TypeError):
        return None


def no_constant(value: str) -> None:
    raise ValueError("Invalid JSON number")


def unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate JSON key")
        result[key] = value
    return result


class QuilttClient:
    """No credential, URL or financial response logging; no mutations or arbitrary queries."""

    def __init__(
        self,
        config: QuilttConfig,
        transport: httpx.AsyncBaseTransport | None = None,
        sleep: Callable[[float], Awaitable[None]] = asyncio.sleep,
    ):
        # Revalidate copied/internal models as well as operator-loaded config;
        # model_copy must not inject an unreviewed origin into a raw bank reader.
        self.config = QuilttConfig.model_validate(config.model_dump())
        # Use the transport directly: AsyncClient INFO logging includes Profile UUID URLs.
        self._http = transport or httpx.AsyncHTTPTransport(trust_env=False, retries=0)
        self._sleep = sleep
        self._enrichment_verified = False

    def __repr__(self) -> str:
        return "QuilttClient(sandbox, credentials=suppressed)"

    async def aclose(self) -> None:
        await self._http.aclose()

    async def _attempt(
        self,
        method: str,
        path: str,
        secret: SecretStr,
        payload: dict[str, Any] | None,
        auth: Literal["Bearer", "Basic"] = "Bearer",
    ) -> dict[str, Any]:
        operation = (
            "profile_read"
            if method == "GET"
            else {
                SCHEMA: "schema",
                ACCOUNTS: "balance",
                CONNECTOR: "inventory",
                TRANSACTIONS: "bank_page",
                BANK_TRANSACTIONS: "bank_page",
                ENRICHMENT_TRANSACTION: "enrichment_read",
            }.get(str(payload.get("query")) if payload else "")
        )
        if operation is None:
            raise QuilttFailure(ErrorCode.INVALID_REQUEST)
        async with measured_attempt(operation):
            return await self._attempt_impl(method, path, secret, payload, auth)

    async def _attempt_impl(
        self,
        method: str,
        path: str,
        secret: SecretStr,
        payload: dict[str, Any] | None,
        auth: Literal["Bearer", "Basic"] = "Bearer",
    ) -> dict[str, Any]:
        request = httpx.Request(
            method,
            "https://api.quiltt.io" + path,
            headers={
                "Authorization": auth + " " + secret.get_secret_value(),
                "Content-Type": "application/json",
                "Quiltt-Version": VERSION,
                "User-Agent": "FinCopilot-Quiltt-Sandbox/1.0",
            },
            json=payload,
            extensions={"timeout": {"connect": 2, "read": 5, "write": 3, "pool": 2}},
        )
        response = await self._http.handle_async_request(request)
        try:
            status = response.status_code
            if status in {401, 403}:
                raise QuilttFailure(ErrorCode.DENIED)
            if status in {404, 410}:
                raise QuilttFailure(ErrorCode.DISCONNECTED)
            if status in {429, 503}:
                header = response.headers.get("Retry-After")
                delay = retry_after(header) if header is not None else None
                raise _Temporary(
                    QuilttTransientReason.RATE_LIMITED
                    if status == 429
                    else QuilttTransientReason.SERVICE_UNAVAILABLE,
                    delay,
                    header is None or delay is not None and delay <= 2,
                )
            if status in {500, 502, 504}:
                raise _Temporary(QuilttTransientReason.SERVICE_UNAVAILABLE)
            if status != 200 or response.headers.get("Quiltt-Version") != VERSION:
                raise QuilttFailure(ErrorCode.INVALID_RESPONSE)
            raw = bytearray()
            async for chunk in response.aiter_bytes():
                if len(raw) + len(chunk) > MAX_BYTES:
                    raise QuilttFailure(ErrorCode.INVALID_RESPONSE)
                raw.extend(chunk)
            value = json.loads(
                raw,
                parse_float=Decimal,
                parse_constant=no_constant,
                object_pairs_hook=unique_object,
            )
            if not isinstance(value, dict):
                raise QuilttFailure(ErrorCode.INVALID_RESPONSE)
            return value
        finally:
            await response.aclose()

    async def _request(
        self,
        method: str,
        path: str,
        secret: SecretStr,
        payload: dict[str, Any] | None = None,
        *,
        auth: Literal["Bearer", "Basic"] = "Bearer",
    ) -> dict[str, Any]:
        if auth not in {"Bearer", "Basic"} or (
            auth == "Basic"
            and (
                method != "POST"
                or path != "/v1/graphql"
                or not payload
                or payload.get("query")
                not in {BANK_TRANSACTIONS, CONNECTOR, ACCOUNTS, ENRICHMENT_TRANSACTION}
            )
        ):
            raise QuilttFailure(ErrorCode.INVALID_REQUEST)
        if method == "GET":
            try:
                if path != "/v1/profiles/" + str(UUID(path.removeprefix("/v1/profiles/"))):
                    raise ValueError
            except ValueError:
                raise QuilttFailure(ErrorCode.INVALID_REQUEST) from None
        elif (
            method != "POST"
            or path != "/v1/graphql"
            or not payload
            or payload.get("query")
            not in {
                SCHEMA,
                ACCOUNTS,
                TRANSACTIONS,
                BANK_TRANSACTIONS,
                CONNECTOR,
                ENRICHMENT_TRANSACTION,
            }
        ):
            raise QuilttFailure(ErrorCode.INVALID_REQUEST)
        try:
            async with asyncio.timeout(12):
                for attempt in range(3):
                    try:
                        return await self._attempt(method, path, secret, payload, auth)
                    except (httpx.HTTPError, _Temporary) as error:
                        temporary = (
                            error
                            if isinstance(error, _Temporary)
                            else _Temporary(
                                QuilttTransientReason.TRANSPORT_TIMEOUT
                                if isinstance(error, httpx.TimeoutException)
                                else QuilttTransientReason.TRANSPORT_ERROR
                            )
                        )
                        if attempt == 2 or not temporary.retry:
                            raise QuilttFailure(
                                ErrorCode.UNAVAILABLE,
                                temporary.delay,
                                transient_reason=temporary.reason,
                            ) from None
                        await self._sleep(
                            temporary.delay if temporary.delay is not None else 0.1 * 2**attempt
                        )
        except TimeoutError:
            raise QuilttFailure(
                ErrorCode.UNAVAILABLE, transient_reason=QuilttTransientReason.REQUEST_DEADLINE
            ) from None
        except (ValueError, RecursionError, UnicodeError):
            raise QuilttFailure(ErrorCode.INVALID_RESPONSE) from None
        raise QuilttFailure(ErrorCode.UNAVAILABLE)

    async def verify_schema(self) -> None:
        self._enrichment_verified = False
        body = await self._request("POST", "/v1/graphql", self.config.api_key, {"query": SCHEMA})
        data = self._data(body)
        try:
            wrapper = {field["name"]: field["type"] for field in data["transaction"]["fields"]}
            fields = {field["name"]: field["type"] for field in data["response"]["fields"]}
            timestamp = wrapper["timestamp"]
            if timestamp["kind"] != "NON_NULL" or timestamp["ofType"]["name"] != "DateTime":
                raise ValueError
            if wrapper["response"]["name"] != "RemoteDataFingoalEnrichedTransaction":
                raise ValueError
            if fields["category"]["name"] != "String" or fields["isRecurring"]["name"] != "Boolean":
                raise ValueError
            tags = fields["transactionTags"]
            if (
                tags["kind"] != "LIST"
                or tags["ofType"]["kind"] != "NON_NULL"
                or tags["ofType"]["ofType"]["name"] != "String"
            ):
                raise ValueError
        except (KeyError, TypeError, ValueError):
            raise QuilttSchemaUnavailable() from None
        self._enrichment_verified = True

    @staticmethod
    def _data(body: dict[str, Any]) -> dict[str, Any]:
        if body.get("errors") or not isinstance(body.get("data"), dict):
            raise QuilttFailure(ErrorCode.INVALID_RESPONSE)
        return dict(body["data"])

    async def _query(
        self,
        session: ProfileSession | ServerProfile,
        query: str,
        variables: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        if session.configuration_ref != self.config.reference:
            raise QuilttFailure(ErrorCode.DENIED)
        auth: Literal["Bearer", "Basic"] = "Bearer"
        if isinstance(session, ServerProfile):
            auth = "Basic"
            secret = SecretStr(
                base64.b64encode(
                    (session.profile_id + ":" + self.config.api_key.get_secret_value()).encode()
                ).decode("ascii")
            )
        else:
            secret = session.token
        body = await self._request(
            "POST",
            "/v1/graphql",
            secret,
            {"query": query, "variables": variables or {}},
            auth=auth,
        )
        # Quiltt masks an absent/foreign transaction with a scoped GraphQL error
        # at HTTP200. Never mistake arbitrary errors or partial data for denial.
        errors, selected = body.get("errors"), body.get("data")
        if (
            query == ENRICHMENT_TRANSACTION
            and isinstance(errors, list)
            and errors
            and all(
                isinstance(error, dict)
                and error.get("path") == ["transaction"]
                and isinstance(error.get("extensions"), dict)
                and error["extensions"].get("code") == "NOT_FOUND"
                for error in errors
            )
            and isinstance(selected, dict)
            and "transaction" in selected
            and selected["transaction"] is None
            and isinstance(selected.get("profile"), dict)
            and selected["profile"].get("id") == session.profile_id
        ):
            raise QuilttFailure(ErrorCode.DENIED)
        data = self._data(body)
        if (
            not isinstance(data.get("profile"), dict)
            or data["profile"].get("id") != session.profile_id
        ):
            raise QuilttFailure(ErrorCode.DENIED)
        return data

    async def get_profile(self, identity: UUID) -> ProfileReceipt:
        if not isinstance(identity, UUID):
            raise QuilttFailure(ErrorCode.INVALID_REQUEST)
        body = await self._request("GET", "/v1/profiles/" + str(identity), self.config.api_key)
        try:
            result = ProfileReceipt.model_validate(body)
            if result.uuid != identity:
                raise QuilttFailure(ErrorCode.DENIED)
            return result
        except ValidationError:
            raise QuilttFailure(ErrorCode.INVALID_RESPONSE) from None

    def _require_origin(self, provider: object) -> None:
        # A parseable upstream is not authorization to use another configured
        # route. Never infer origin from callback hints, names or token contents.
        if type(provider) is not str or provider != self.config.expected_connectivity_origin:
            raise QuilttFailure(ErrorCode.DENIED)

    async def accounts(self, session: ProfileSession | ServerProfile) -> tuple[Account, ...]:
        data = await self._query(session, ACCOUNTS)
        try:
            rows = data["accounts"]
            if not isinstance(rows, list) or len(rows) > 100:
                raise ValueError
            result = tuple(Account.model_validate(row) for row in rows)
            if len({row.id for row in result}) != len(result):
                raise ValueError
            for account in result:
                self._require_origin(account.provider)
            return result
        except (KeyError, ValueError, TypeError):
            raise QuilttFailure(ErrorCode.INVALID_RESPONSE) from None

    async def connector_snapshot(
        self, session: ProfileSession | ServerProfile
    ) -> "ConnectorSnapshot":
        data = await self._query(session, CONNECTOR)
        try:
            result = ConnectorSnapshot.model_validate(data)
            if len({c.id for c in result.connections}) != len(result.connections) or len(
                {a.id for a in result.accounts}
            ) != len(result.accounts):
                raise ValueError
            for connection in result.connections:
                self._require_origin(connection.provider)
            for account in result.accounts:
                self._require_origin(account.provider)
            return result
        except (ValueError, ValidationError):
            raise QuilttFailure(ErrorCode.INVALID_RESPONSE) from None

    async def bank_transaction_page(
        self, session: ProfileSession | ServerProfile, after: str | None = None
    ) -> BankTransactionPage:
        """Bank-only acquisition; malformed enrichment never enters this projection."""
        if after is not None and (type(after) is not str or not 1 <= len(after) <= 4096):
            raise QuilttFailure(ErrorCode.INVALID_REQUEST)
        data = await self._query(session, BANK_TRANSACTIONS, {"after": after})
        try:
            page = data["transactions"]
            edges = page["edges"]
            if type(edges) is not list or len(edges) > 25:
                raise ValueError
            info = PageInfo.model_validate(page["pageInfo"])
            if info.has_next and (not edges or not info.end_cursor):
                raise ValueError
            result = BankTransactionPage(
                rows=tuple(
                    edge["node"] if type(edge) is dict and type(edge.get("node")) is dict else None
                    for edge in edges
                ),
                page_info=info,
            )
            for row in result.rows:
                if row is not None:
                    self._require_origin(row.get("provider"))
            return result
        except (KeyError, ValueError, TypeError):
            raise QuilttFailure(ErrorCode.INVALID_RESPONSE) from None

    async def enrichment_transaction(
        self, session: ProfileSession | ServerProfile, external_id: str
    ) -> Transaction | None:
        if not self._enrichment_verified:
            raise QuilttFailure(ErrorCode.UNSUPPORTED)
        if type(external_id) is not str or not 1 <= len(external_id) <= 128:
            raise QuilttFailure(ErrorCode.INVALID_REQUEST)
        data = await self._query(session, ENRICHMENT_TRANSACTION, {"id": external_id})
        try:
            row = data["transaction"]
            result = None if row is None else Transaction.model_validate(row)
            if result is not None:
                self._require_origin(result.provider)
            return result
        except (KeyError, ValueError, TypeError):
            raise QuilttFailure(ErrorCode.INVALID_RESPONSE) from None

    async def transaction_page(
        self, session: ProfileSession, after: str | None = None
    ) -> TransactionPage:
        if after is not None and (not isinstance(after, str) or not 1 <= len(after) <= 4096):
            raise QuilttFailure(ErrorCode.INVALID_REQUEST)
        data = await self._query(session, TRANSACTIONS, {"after": after})
        try:
            page = TransactionPage.model_validate(data["transactions"])
            if page.page_info.has_next and (not page.edges or not page.page_info.end_cursor):
                raise ValueError
            for edge in page.edges:
                self._require_origin(edge.node.provider)
            return page
        except (KeyError, ValueError, TypeError):
            raise QuilttFailure(ErrorCode.INVALID_RESPONSE) from None

    async def transactions(
        self, session: ProfileSession, max_pages: int = 80
    ) -> tuple[Transaction, ...]:
        if type(max_pages) is not int or not 1 <= max_pages <= 80:
            raise QuilttFailure(ErrorCode.INVALID_REQUEST)
        result: list[Transaction] = []
        seen: set[str] = set()
        cursors: set[str] = set()
        cursor = None
        total = None
        for _ in range(max_pages):
            page = await self.transaction_page(session, cursor)
            total = page.count if total is None else total
            if total != page.count:
                raise QuilttFailure(ErrorCode.INVALID_RESPONSE)
            for edge in page.edges:
                if edge.node.id in seen:
                    raise QuilttFailure(ErrorCode.INVALID_RESPONSE)
                seen.add(edge.node.id)
                result.append(edge.node)
            if not page.page_info.has_next:
                if len(result) != total:
                    raise QuilttFailure(ErrorCode.INVALID_RESPONSE)
                return tuple(result)
            cursor = page.page_info.end_cursor
            if cursor is None or cursor in cursors:
                raise QuilttFailure(ErrorCode.INVALID_RESPONSE)
            cursors.add(cursor)
        raise QuilttFailure(ErrorCode.UNAVAILABLE)

    def capability(self, operation: str) -> Support:
        if operation == "enrichment_read":
            return Support.SUPPORTED if self._enrichment_verified else Support.UNKNOWN
        if operation in {
            "schema_read",
            "profile_read",
            "accounts",
            "balances",
            "transactions",
            "enrichment_read",
        }:
            return Support.SUPPORTED
        if operation in {"transactions_refresh", "mutations", "incremental_checkpoint"}:
            return Support.UNSUPPORTED
        return Support.UNKNOWN
