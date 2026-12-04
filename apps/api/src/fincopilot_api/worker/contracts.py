import json
from dataclasses import dataclass, field
from typing import Literal
from urllib.parse import urlsplit
from uuid import UUID

from pydantic import BaseModel, ConfigDict, StrictInt, ValidationError, field_validator


class InvalidEnvelope(Exception):
    def __init__(self) -> None:
        super().__init__("invalid_envelope")


class Envelope(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    version: Literal[1]
    tenant_id: UUID
    scope_ref: UUID
    scope_version: StrictInt
    operation_id: UUID
    correlation_id: UUID

    @field_validator("version", mode="before")
    @classmethod
    def exact_version(cls, value: object) -> object:
        if type(value) is not int or value != 1:
            raise ValueError("Unsupported envelope version")
        return value

    @field_validator("scope_version")
    @classmethod
    def bounded_version(cls, value: int) -> int:
        if not 1 <= value <= 2147483647:
            raise ValueError("Invalid scope version")
        return value

    @classmethod
    def parse(cls, value: object) -> "Envelope":
        try:
            # Celery deserializes JSON first. Strict bounded allowlist below never
            # echoes its input or the original Pydantic validation exception.
            if not isinstance(value, dict) or len(value) != 6:
                raise InvalidEnvelope()
            if len(json.dumps(value, default=str)) > 2048:
                raise InvalidEnvelope()
            return cls.model_validate(value)
        except (ValueError, TypeError, ValidationError):
            raise InvalidEnvelope() from None


@dataclass(frozen=True)
class WorkerConfig:
    broker_url: str = field(repr=False)
    database_url: str = field(repr=False)
    principal_id: UUID
    instance_id: str

    def __post_init__(self) -> None:
        import re
        try:
            for raw, scheme, user, hosts, path in (
                (self.broker_url, "amqp", "fincopilot", {"rabbitmq", "127.0.0.1", "localhost"}, "/fincopilot_demo"),
                (self.database_url, "postgresql+psycopg", "fincopilot_worker", {"postgres", "127.0.0.1", "localhost"}, "/fincopilot_demo"),
            ):
                parsed = urlsplit(raw)
                if (parsed.scheme != scheme or parsed.username != user or parsed.hostname not in hosts
                        or parsed.path != path or parsed.query or parsed.fragment
                        or any(ord(character) < 33 for character in raw)
                        or parsed.port is not None and not 1 <= parsed.port <= 65535
                        or not re.fullmatch("[a-f0-9]{64}", parsed.password or "")):
                    raise ValueError
            if not isinstance(self.principal_id, UUID) or not re.fullmatch("[a-f0-9]{32}", self.instance_id):
                raise ValueError
        except (ValueError, TypeError):
            raise ValueError("Worker configuration invalid; values suppressed") from None
