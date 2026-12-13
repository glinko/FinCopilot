"""Default-off Sandbox transport and volatile complete-update staging, not authority."""

import asyncio
import hmac
import json
import re
from datetime import date as Date
from decimal import Decimal
from typing import Annotated, Any, Literal, Self, TypeVar
from uuid import UUID

import httpx2 as httpx
from pydantic import (
    AwareDatetime,
    BaseModel,
    ConfigDict,
    Field,
    SecretStr,
    StrictBool,
    ValidationError,
    field_validator,
    model_validator,
)

from fincopilot_api.providers.contracts import ErrorCode, ProviderError

VERSION: Literal["2020-09-14"] = "2020-09-14"
BASE = "https://sandbox.plaid.com"
MAX_BYTES = 2_097_152
MAX_ROWS = 2_000
Identifier = Annotated[str, Field(strict=True, min_length=1, max_length=128)]
Currency = Annotated[str, Field(strict=True, pattern=r"^[A-Z]{3}$")]
UpdateStatus = Literal[
    "TRANSACTIONS_UPDATE_STATUS_UNKNOWN",
    "NOT_READY",
    "INITIAL_UPDATE_COMPLETE",
    "HISTORICAL_UPDATE_COMPLETE",
]
Reason = Literal[
    "unavailable",
    "denied",
    "disconnected",
    "invalid_request",
    "invalid_response",
    "mutation",
    "not_ready",
    "rate_limit",
    "page_limit",
    "disabled",
    "item_not_found",
    "item_expired",
]
PATHS = frozenset(
    {
        "/link/token/create",
        "/link/token/get",
        "/item/public_token/exchange",
        "/item/get",
        "/accounts/get",
        "/transactions/sync",
        "/item/remove",
    }
)


class PlaidFailure(ProviderError):
    def __init__(
        self, code: ErrorCode, reason: Reason = "invalid_response", *, outcome_unknown: bool = False
    ):
        super().__init__(code)
        self.reason = reason
        self.outcome_unknown = outcome_unknown


class DataModel(BaseModel):
    model_config = ConfigDict(extra="ignore", frozen=True, hide_input_in_errors=True)

    def __repr__(self) -> str:
        return f"{type(self).__name__}(provider_data=suppressed)"

    def __str__(self) -> str:
        return self.__repr__()


_Model = TypeVar("_Model", bound=DataModel)


def _secret(value: SecretStr, prefix: str | None = None, maximum: int = 4096) -> SecretStr:
    if not isinstance(value, SecretStr):
        raise ValueError("Invalid protected value")
    text = value.get_secret_value()
    if not 1 <= len(text) <= maximum or any(ord(c) < 33 or ord(c) > 126 for c in text):
        raise ValueError("Invalid protected value")
    if prefix is not None and not text.startswith(prefix):
        raise ValueError("Invalid Sandbox token")
    return value


def _number(value: object) -> Decimal | None:
    if value is None:
        return None
    if type(value) is int:
        value = Decimal(value)
    if type(value) is not Decimal or not value.is_finite():
        raise ValueError("Invalid exact number")
    parts = value.as_tuple()
    if (
        len(parts.digits) > 64
        or not isinstance(parts.exponent, int)
        or not -32 <= parts.exponent <= 32
    ):
        raise ValueError("Exact number exceeds bounds")
    return value


class PlaidConfig(DataModel):
    model_config = ConfigDict(extra="forbid", frozen=True, hide_input_in_errors=True)
    reference: Annotated[str, Field(pattern=r"^[a-z][a-z0-9_-]{0,62}$")]
    client_id: SecretStr = Field(repr=False)
    secret: SecretStr = Field(repr=False)
    environment: Literal["sandbox"] = "sandbox"
    enabled: StrictBool = False
    api_version: Literal["2020-09-14"] = VERSION

    @field_validator("client_id", "secret")
    @classmethod
    def credentials(cls, value: SecretStr) -> SecretStr:
        return _secret(value, maximum=256)


class ItemCredential(DataModel):
    model_config = ConfigDict(extra="forbid", frozen=True, hide_input_in_errors=True)
    configuration_ref: str
    item_id: Identifier
    access_token: SecretStr = Field(repr=False)

    @field_validator("access_token")
    @classmethod
    def token(cls, value: SecretStr) -> SecretStr:
        return _secret(value, "access-sandbox-")


class LinkToken(DataModel):
    link_token: SecretStr = Field(repr=False)
    expiration: AwareDatetime

    @field_validator("link_token")
    @classmethod
    def token(cls, value: SecretStr) -> SecretStr:
        return _secret(value, "link-sandbox-")


class LinkSession(DataModel):
    link_session_id: Identifier
    finished_at: AwareDatetime | None
    public_tokens: Annotated[tuple[SecretStr, ...], Field(max_length=1)] = ()
    account_ids: Annotated[tuple[Identifier, ...], Field(max_length=100)] = ()
    institution_id: Identifier | None = None

    @model_validator(mode="after")
    def unique_accounts(self) -> Self:
        if len(set(self.account_ids)) != len(self.account_ids):
            raise ValueError("Ambiguous Link accounts")
        return self


class LinkSnapshot(DataModel):
    sessions: Annotated[tuple[LinkSession, ...], Field(max_length=10)]

    @model_validator(mode="after")
    def unique_sessions(self) -> Self:
        if len({row.link_session_id for row in self.sessions}) != len(self.sessions):
            raise ValueError("Ambiguous Link sessions")
        return self


class Item(DataModel):
    item_id: Identifier
    institution_id: Identifier | None
    available_products: Annotated[tuple[Identifier, ...], Field(max_length=32)] = ()
    billed_products: Annotated[tuple[Identifier, ...], Field(max_length=32)] = ()
    consent_expiration_time: AwareDatetime | None = None


class Balance(DataModel):
    current: Decimal | None
    available: Decimal | None
    limit: Decimal | None
    iso_currency_code: Currency | None
    unofficial_currency_code: (
        Annotated[str, Field(strict=True, min_length=1, max_length=64)] | None
    ) = None
    last_updated_datetime: AwareDatetime | None = None

    @field_validator("current", "available", "limit", mode="before")
    @classmethod
    def number(cls, value: object) -> Decimal | None:
        return _number(value)

    @model_validator(mode="after")
    def exclusive_currency(self) -> Self:
        if self.iso_currency_code is not None and self.unofficial_currency_code is not None:
            raise ValueError("Conflicting currency observations")
        return self


class Account(DataModel):
    account_id: Identifier
    type: Annotated[str, Field(strict=True, min_length=1, max_length=64)]
    subtype: Annotated[str, Field(strict=True, min_length=1, max_length=64)] | None
    balances: Balance


class AccountsSnapshot(DataModel):
    item: Item
    accounts: Annotated[tuple[Account, ...], Field(max_length=100)]

    @model_validator(mode="after")
    def unique_accounts(self) -> Self:
        if len({row.account_id for row in self.accounts}) != len(self.accounts):
            raise ValueError("Duplicate account")
        return self


class Transaction(DataModel):
    transaction_id: Identifier
    account_id: Identifier
    amount: Decimal
    iso_currency_code: Currency | None
    unofficial_currency_code: (
        Annotated[str, Field(strict=True, min_length=1, max_length=64)] | None
    ) = None
    date: Date
    authorized_date: Date | None = None
    datetime: AwareDatetime | None = None
    authorized_datetime: AwareDatetime | None = None
    pending: StrictBool
    pending_transaction_id: Identifier | None
    name: Annotated[str, Field(strict=True, max_length=512)] | None = None

    @field_validator("amount", mode="before")
    @classmethod
    def number(cls, value: object) -> Decimal:
        result = _number(value)
        if result is None:
            raise ValueError("Missing amount")
        return result

    @field_validator("date", "authorized_date", mode="before")
    @classmethod
    def date_only(cls, value: object) -> object:
        if value is None:
            return value
        if type(value) is Date or type(value) is str and re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
            return value
        raise ValueError("Expected a date-only scalar")

    @model_validator(mode="after")
    def exclusive_currency(self) -> Self:
        if self.iso_currency_code is not None and self.unofficial_currency_code is not None:
            raise ValueError("Conflicting currency observations")
        return self


class RemovedTransaction(DataModel):
    transaction_id: Identifier
    account_id: Identifier


class TransactionPage(DataModel):
    added: Annotated[tuple[Transaction, ...], Field(max_length=100)]
    modified: Annotated[tuple[Transaction, ...], Field(max_length=100)]
    removed: Annotated[tuple[RemovedTransaction, ...], Field(max_length=100)]
    has_more: StrictBool
    next_cursor: SecretStr = Field(repr=False)
    transactions_update_status: UpdateStatus = "TRANSACTIONS_UPDATE_STATUS_UNKNOWN"

    @field_validator("next_cursor")
    @classmethod
    def cursor(cls, value: SecretStr) -> SecretStr:
        if value.get_secret_value() == "":
            return value  # Conditional initial NOT_READY observation, checked below.
        return _secret(value, maximum=256)

    @model_validator(mode="after")
    def bounded_page(self) -> Self:
        if len(self.added) + len(self.modified) + len(self.removed) > 100:
            raise ValueError("Page exceeds bound")
        identifiers = (
            [row.transaction_id for row in self.added]
            + [row.transaction_id for row in self.modified]
            + [row.transaction_id for row in self.removed]
        )
        if len(set(identifiers)) != len(identifiers):
            raise ValueError("Ambiguous transaction update")
        if not self.next_cursor.get_secret_value() and (
            self.has_more or identifiers or self.transactions_update_status != "NOT_READY"
        ):
            raise ValueError("Missing usable cursor")
        return self


class TransactionUpdate(DataModel):
    """Volatile result, including initial NOT_READY without a usable checkpoint.

    A usable cursor grants no commit authority or coverage proof. The caller must
    recheck authorization and atomically persist a complete update and its cursor.
    """

    added: Annotated[tuple[Transaction, ...], Field(max_length=MAX_ROWS)]
    modified: Annotated[tuple[Transaction, ...], Field(max_length=MAX_ROWS)]
    removed: Annotated[tuple[RemovedTransaction, ...], Field(max_length=MAX_ROWS)]
    initial_cursor: SecretStr | None = Field(repr=False)
    next_cursor: SecretStr = Field(repr=False)
    pages: Annotated[int, Field(strict=True, ge=1, le=20)]
    restarts: Annotated[int, Field(strict=True, ge=0, le=2)]
    transactions_update_status: UpdateStatus

    @property
    def checkpoint_available(self) -> bool:
        """A usable provider checkpoint, never persistence or financial authority."""
        return (
            bool(self.next_cursor.get_secret_value())
            and self.transactions_update_status != "NOT_READY"
        )

    @model_validator(mode="after")
    def initial_not_ready(self) -> Self:
        if not self.next_cursor.get_secret_value() and (
            self.added
            or self.modified
            or self.removed
            or self.initial_cursor is not None
            or self.pages != 1
            or self.transactions_update_status != "NOT_READY"
        ):
            raise ValueError("Missing usable cursor")
        return self


def _unique(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate JSON key")
        result[key] = value
    return result


def _constant(value: str) -> None:
    raise ValueError("Invalid JSON number")


class PlaidClient:
    def __init__(self, config: PlaidConfig, transport: httpx.AsyncBaseTransport | None = None):
        self.config = PlaidConfig.model_validate(config.model_dump())
        # AsyncClient INFO logs include request URLs; use the raw transport as Quiltt does.
        self._http = transport or httpx.AsyncHTTPTransport(trust_env=False, retries=0)

    def __repr__(self) -> str:
        return "PlaidClient(sandbox, credentials=suppressed)"

    async def aclose(self) -> None:
        await self._http.aclose()

    @staticmethod
    def _wire_payload(path: str, payload: dict[str, Any]) -> None:
        if path not in PATHS or not isinstance(payload, dict):
            raise ValueError("Unsupported request")
        fields = {
            "/link/token/get": {"link_token"},
            "/item/public_token/exchange": {"public_token"},
            "/item/get": {"access_token"},
            "/accounts/get": {"access_token"},
            "/item/remove": {"access_token"},
        }
        if path in fields:
            if set(payload) != fields[path]:
                raise ValueError("Unexpected request fields")
        elif path == "/transactions/sync":
            if (
                set(payload) not in ({"access_token", "count"}, {"access_token", "count", "cursor"})
                or type(payload["count"]) is not int
                or payload["count"] != 100
            ):
                raise ValueError("Unexpected sync request")
            if "cursor" in payload and (
                not isinstance(payload["cursor"], str) or payload["cursor"] == "now"
            ):
                raise ValueError("Invalid cursor")
            if "cursor" in payload:
                _secret(SecretStr(payload["cursor"]), maximum=256)
        else:
            common = {"client_name", "language", "country_codes", "user"}
            if (
                set(payload) not in (common | {"products"}, common | {"access_token"})
                or payload["client_name"] != "FinCopilot"
                or payload["language"] != "en"
                or payload["country_codes"] != ["US"]
                or not isinstance(payload["user"], dict)
                or set(payload["user"]) != {"client_user_id"}
            ):
                raise ValueError("Unexpected Link request")
            user = payload["user"]["client_user_id"]
            if not isinstance(user, str) or str(UUID(user)) != user:
                raise ValueError("Invalid opaque user")
            if "products" in payload and payload["products"] != ["transactions"]:
                raise ValueError("Unsupported products")
        for key, prefix in (
            ("access_token", "access-sandbox-"),
            ("public_token", "public-sandbox-"),
            ("link_token", "link-sandbox-"),
        ):
            if key in payload:
                if not isinstance(payload[key], str):
                    raise ValueError("Invalid protected value")
                _secret(SecretStr(payload[key]), prefix)

    async def _post(self, path: str, payload: dict[str, Any]) -> dict[str, Any]:
        if not self.config.enabled:
            raise PlaidFailure(ErrorCode.UNSUPPORTED, "disabled")
        try:
            self._wire_payload(path, payload)
        except (ValueError, TypeError):
            raise PlaidFailure(ErrorCode.INVALID_REQUEST, "invalid_request") from None
        mutating = path in {"/link/token/create", "/item/public_token/exchange", "/item/remove"}
        try:
            async with asyncio.timeout(12):
                request = httpx.Request(
                    "POST",
                    BASE + path,
                    headers={
                        "Content-Type": "application/json",
                        "Plaid-Version": VERSION,
                        "User-Agent": "FinCopilot-Plaid-Sandbox/1.0",
                    },
                    json={
                        "client_id": self.config.client_id.get_secret_value(),
                        "secret": self.config.secret.get_secret_value(),
                        **payload,
                    },
                    extensions={"timeout": {"connect": 2, "read": 5, "write": 3, "pool": 2}},
                )
                response = await self._http.handle_async_request(request)
                try:
                    raw = bytearray()
                    async for chunk in response.aiter_bytes():
                        if len(raw) + len(chunk) > MAX_BYTES:
                            raise PlaidFailure(ErrorCode.INVALID_RESPONSE, outcome_unknown=mutating)
                        raw.extend(chunk)
                    body = json.loads(
                        raw,
                        parse_float=Decimal,
                        parse_constant=_constant,
                        object_pairs_hook=_unique,
                    )
                    if not isinstance(body, dict):
                        raise ValueError("Expected object")
                    if response.status_code != 200:
                        self._error(response.status_code, body, mutating)
                    if "error_code" in body:
                        raise ValueError("Error-shaped success")
                    return body
                finally:
                    await response.aclose()
        except PlaidFailure:
            raise
        except (httpx.HTTPError, TimeoutError):
            raise PlaidFailure(
                ErrorCode.UNAVAILABLE, "unavailable", outcome_unknown=mutating
            ) from None
        except (ValueError, TypeError, RecursionError, UnicodeError):
            raise PlaidFailure(ErrorCode.INVALID_RESPONSE, outcome_unknown=mutating) from None
        except Exception:
            raise PlaidFailure(
                ErrorCode.UNAVAILABLE, "unavailable", outcome_unknown=mutating
            ) from None

    @staticmethod
    def _error(status: int, body: dict[str, Any], mutating: bool) -> None:
        code = body.get("error_code")
        if status in {301, 302, 303, 307, 308}:
            raise PlaidFailure(ErrorCode.DENIED, "denied", outcome_unknown=mutating)
        if code in {
            "INVALID_API_KEYS",
            "INVALID_ACCESS_TOKEN",
            "INVALID_PUBLIC_TOKEN",
            "INVALID_LINK_TOKEN",
        }:
            raise PlaidFailure(ErrorCode.DENIED, "denied")
        if code == "ITEM_NOT_FOUND":
            raise PlaidFailure(ErrorCode.DISCONNECTED, "item_not_found")
        if code == "SANDBOX_ITEM_EXPIRED":
            raise PlaidFailure(ErrorCode.DISCONNECTED, "item_expired")
        if code == "TRANSACTIONS_SYNC_MUTATION_DURING_PAGINATION":
            raise PlaidFailure(ErrorCode.UNAVAILABLE, "mutation")
        if code == "PRODUCT_NOT_READY":
            raise PlaidFailure(ErrorCode.UNAVAILABLE, "not_ready")
        if status == 429 or body.get("error_type") == "RATE_LIMIT_EXCEEDED":
            raise PlaidFailure(ErrorCode.UNAVAILABLE, "rate_limit")
        if code in {"ITEM_LOGIN_REQUIRED", "ITEM_LOCKED", "ACCESS_NOT_GRANTED"} or status in {
            401,
            403,
        }:
            raise PlaidFailure(ErrorCode.DENIED, "denied")
        if status >= 500 or code in {"INSTITUTION_DOWN", "INSTITUTION_NOT_RESPONDING"}:
            raise PlaidFailure(ErrorCode.UNAVAILABLE, "unavailable", outcome_unknown=mutating)
        raise PlaidFailure(ErrorCode.INVALID_RESPONSE, outcome_unknown=mutating)

    def _binding(self, credential: ItemCredential) -> ItemCredential:
        try:
            checked = ItemCredential.model_validate(credential.model_dump())
            if checked.configuration_ref != self.config.reference:
                raise ValueError("Configuration mismatch")
            return checked
        except (ValueError, TypeError):
            raise PlaidFailure(ErrorCode.DENIED, "denied") from None

    @staticmethod
    def _model(model: type[_Model], body: object, *, outcome_unknown: bool = False) -> _Model:
        try:
            return model.model_validate(body)
        except (ValidationError, ValueError, TypeError):
            raise PlaidFailure(
                ErrorCode.INVALID_RESPONSE, outcome_unknown=outcome_unknown
            ) from None

    async def create_link_token(
        self, client_user_id: UUID, *, access_token: SecretStr | None = None
    ) -> LinkToken:
        if type(client_user_id) is not UUID:
            raise PlaidFailure(ErrorCode.INVALID_REQUEST, "invalid_request")
        payload: dict[str, Any] = {
            "client_name": "FinCopilot",
            "language": "en",
            "country_codes": ["US"],
            "user": {"client_user_id": str(client_user_id)},
        }
        if access_token is None:
            payload["products"] = ["transactions"]
        else:
            try:
                payload["access_token"] = _secret(
                    access_token, "access-sandbox-"
                ).get_secret_value()
            except ValueError:
                raise PlaidFailure(ErrorCode.INVALID_REQUEST, "invalid_request") from None
        return self._model(
            LinkToken, await self._post("/link/token/create", payload), outcome_unknown=True
        )

    async def exchange_public_token(self, public_token: SecretStr) -> ItemCredential:
        try:
            token = _secret(public_token, "public-sandbox-")
        except ValueError:
            raise PlaidFailure(ErrorCode.INVALID_REQUEST, "invalid_request") from None
        body = await self._post(
            "/item/public_token/exchange", {"public_token": token.get_secret_value()}
        )
        return self._model(
            ItemCredential,
            {
                "configuration_ref": self.config.reference,
                "item_id": body.get("item_id"),
                "access_token": body.get("access_token"),
            },
            outcome_unknown=True,
        )

    async def get_link_token(self, link_token: SecretStr) -> LinkSnapshot:
        try:
            token = _secret(link_token, "link-sandbox-")
        except ValueError:
            raise PlaidFailure(ErrorCode.INVALID_REQUEST, "invalid_request") from None
        body = await self._post("/link/token/get", {"link_token": token.get_secret_value()})
        try:
            if not isinstance(body.get("link_token"), str) or not hmac.compare_digest(
                body["link_token"], token.get_secret_value()
            ):
                raise ValueError("Wrong Link token")
            rows = body["link_sessions"]
            if not isinstance(rows, list) or len(rows) > 10:
                raise ValueError("Invalid session inventory")
            selected = []
            for row in rows:
                results = row.get("results") or {}
                adds = results.get("item_add_results", [])
                legacy = row.get("on_success")
                if not isinstance(adds, list) or len(adds) > 1:
                    raise ValueError("Ambiguous Link result")
                if adds and legacy:
                    modern, prior = adds[0], legacy.get("metadata") or {}
                    if not hmac.compare_digest(modern["public_token"], legacy["public_token"]):
                        raise ValueError("Conflicting Link tokens")
                    modern_accounts = modern.get("accounts") or []
                    prior_accounts = prior.get("accounts") or []
                    if len({a["id"] for a in prior_accounts}) != len(prior_accounts):
                        raise ValueError("Ambiguous legacy Link accounts")
                    if (
                        modern_accounts
                        and prior_accounts
                        and {a["id"] for a in modern_accounts} != {a["id"] for a in prior_accounts}
                    ):
                        raise ValueError("Conflicting Link accounts")
                    modern_institution = (modern.get("institution") or {}).get("institution_id")
                    prior_institution = (prior.get("institution") or {}).get("institution_id")
                    if (
                        modern_institution
                        and prior_institution
                        and modern_institution != prior_institution
                    ):
                        raise ValueError("Conflicting Link institution")
                item = adds[0] if adds else legacy
                metadata = item if adds else item.get("metadata") if item else {}
                metadata = metadata or {}
                institution = metadata.get("institution") or {}
                accounts = metadata.get("accounts") or []
                public = (
                    _secret(SecretStr(item["public_token"]), "public-sandbox-") if item else None
                )
                selected.append(
                    LinkSession(
                        link_session_id=row["link_session_id"],
                        finished_at=row.get("finished_at"),
                        public_tokens=(public,) if public else (),
                        account_ids=tuple(account["id"] for account in accounts),
                        institution_id=institution.get("institution_id"),
                    )
                )
            return LinkSnapshot(sessions=tuple(selected))
        except (ValueError, TypeError, KeyError, AttributeError):
            raise PlaidFailure(ErrorCode.INVALID_RESPONSE) from None

    async def item(self, credential: ItemCredential) -> Item:
        checked = self._binding(credential)
        body = await self._post(
            "/item/get", {"access_token": checked.access_token.get_secret_value()}
        )
        item: Item = self._model(Item, body.get("item"))
        if item.item_id != checked.item_id:
            raise PlaidFailure(ErrorCode.DENIED, "denied")
        return item

    async def accounts(self, credential: ItemCredential) -> AccountsSnapshot:
        """Whole-Item inventory; no selected-account authorization is asserted here."""
        checked = self._binding(credential)
        result: AccountsSnapshot = self._model(
            AccountsSnapshot,
            await self._post(
                "/accounts/get", {"access_token": checked.access_token.get_secret_value()}
            ),
        )
        if result.item.item_id != checked.item_id:
            raise PlaidFailure(ErrorCode.DENIED, "denied")
        return result

    async def transactions_page(
        self, credential: ItemCredential, cursor: SecretStr | None = None
    ) -> TransactionPage:
        checked = self._binding(credential)
        payload: dict[str, Any] = {
            "access_token": checked.access_token.get_secret_value(),
            "count": 100,
        }
        if cursor is not None:
            try:
                payload["cursor"] = _secret(cursor, maximum=256).get_secret_value()
                if payload["cursor"] == "now":
                    raise ValueError("Migration-only cursor unsupported")
            except ValueError:
                raise PlaidFailure(ErrorCode.INVALID_REQUEST, "invalid_request") from None
        result = self._model(TransactionPage, await self._post("/transactions/sync", payload))
        if cursor is not None and not result.next_cursor.get_secret_value():
            raise PlaidFailure(ErrorCode.INVALID_RESPONSE)
        return result

    async def stage_update(
        self,
        credential: ItemCredential,
        initial_cursor: SecretStr | None = None,
        *,
        max_pages: int = 20,
        max_restarts: int = 2,
    ) -> TransactionUpdate:
        if (
            type(max_pages) is not int
            or not 1 <= max_pages <= 20
            or type(max_restarts) is not int
            or not 0 <= max_restarts <= 2
        ):
            raise PlaidFailure(ErrorCode.INVALID_REQUEST, "invalid_request")
        checked = self._binding(credential)
        try:
            async with asyncio.timeout(45):
                for restart in range(max_restarts + 1):
                    cursor = initial_cursor
                    added: list[Transaction] = []
                    modified: list[Transaction] = []
                    removed: list[RemovedTransaction] = []
                    seen: set[str] = set()
                    seen_transactions: set[str] = set()
                    try:
                        for index in range(max_pages):
                            page = await self.transactions_page(checked, cursor)
                            identifiers = (
                                {row.transaction_id for row in page.added}
                                | {row.transaction_id for row in page.modified}
                                | {row.transaction_id for row in page.removed}
                            )
                            if seen_transactions & identifiers:
                                raise PlaidFailure(ErrorCode.INVALID_RESPONSE)
                            seen_transactions.update(identifiers)
                            added.extend(page.added)
                            modified.extend(page.modified)
                            removed.extend(page.removed)
                            if len(added) + len(modified) + len(removed) > MAX_ROWS:
                                raise PlaidFailure(ErrorCode.INVALID_RESPONSE)
                            next_value = page.next_cursor.get_secret_value()
                            if page.has_more and (
                                next_value in seen
                                or cursor is not None
                                and next_value == cursor.get_secret_value()
                            ):
                                raise PlaidFailure(ErrorCode.INVALID_RESPONSE)
                            if not page.has_more:
                                return TransactionUpdate(
                                    added=tuple(added),
                                    modified=tuple(modified),
                                    removed=tuple(removed),
                                    initial_cursor=initial_cursor,
                                    next_cursor=page.next_cursor,
                                    pages=index + 1,
                                    restarts=restart,
                                    transactions_update_status=page.transactions_update_status,
                                )
                            seen.add(next_value)
                            cursor = page.next_cursor
                        raise PlaidFailure(ErrorCode.UNAVAILABLE, "page_limit")
                    except PlaidFailure as error:
                        if error.reason != "mutation" or restart == max_restarts:
                            raise
        except TimeoutError:
            raise PlaidFailure(ErrorCode.UNAVAILABLE, "unavailable") from None
        raise PlaidFailure(ErrorCode.UNAVAILABLE, "unavailable")

    async def remove_item(self, credential: ItemCredential) -> None:
        checked = self._binding(credential)
        body = await self._post(
            "/item/remove", {"access_token": checked.access_token.get_secret_value()}
        )
        request_id = body.get("request_id")
        if (
            not isinstance(request_id, str)
            or not 1 <= len(request_id) <= 128
            or any(ord(character) < 33 or ord(character) > 126 for character in request_id)
        ):
            raise PlaidFailure(ErrorCode.INVALID_RESPONSE, outcome_unknown=True)
