"""Transport conventions only; financial domain semantics belong to P0-07."""
import re
from datetime import datetime, timezone
from decimal import Decimal
from typing import Annotated, Literal
from uuid import UUID

from pydantic import (
    AfterValidator,
    AwareDatetime,
    BaseModel,
    BeforeValidator,
    ConfigDict,
    Field,
    PlainSerializer,
    WithJsonSchema,
)


class ApiModel(BaseModel):
    model_config = ConfigDict(extra="forbid", hide_input_in_errors=True)


def exact_amount(value: object) -> Decimal:
    if isinstance(value, Decimal):
        result = value
    elif isinstance(value, str) and re.fullmatch(r"-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?", value):
        result = Decimal(value)
    else:
        raise ValueError("Amounts require exact decimal strings")
    if not result.is_finite():
        raise ValueError("Amount must be finite")
    return result


ExactAmount = Annotated[
    Decimal, BeforeValidator(exact_amount),
    PlainSerializer(lambda value: format(value, "f"), return_type=str),
    WithJsonSchema({"type": "string", "pattern": r"^-?(0|[1-9][0-9]*)(\.[0-9]+)?$"}),
]


def aware_input(value: object) -> object:
    if not isinstance(value, (str, datetime)):
        raise ValueError("Timestamp requires an explicit timezone")
    return value


UtcDatetime = Annotated[
    AwareDatetime, BeforeValidator(aware_input),
    AfterValidator(lambda value: value.astimezone(timezone.utc)),
    PlainSerializer(lambda value: value.isoformat().replace("+00:00", "Z"), return_type=str),
    WithJsonSchema({"type": "string", "format": "date-time"}),
]


class PaginationParams(ApiModel):
    limit: int = Field(default=50, ge=1, le=100)
    offset: int = Field(default=0, ge=0, le=10000)


class HealthResponse(ApiModel):
    status: Literal["healthy"] = "healthy"


class ReadyResponse(ApiModel):
    status: Literal["ready"] = "ready"


class ApiMetadata(ApiModel):
    api_version: Literal["v1"] = "v1"
    capabilities: tuple[Literal["foundation"], ...] = ("foundation",)


class ErrorInfo(ApiModel):
    code: Literal[
        "bad_request", "unauthorized", "forbidden", "not_found", "method_not_allowed",
        "validation_error", "rate_limited", "feature_unavailable", "not_ready", "internal_error", "conflict",
        "request_timeout", "payload_too_large", "unsupported_media_type",
    ]
    message: str
    request_id: UUID


class ErrorEnvelope(ApiModel):
    error: ErrorInfo
