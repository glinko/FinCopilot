"""Versioned synthetic-preview terms; no bank or staff-analysis consent implied."""

import hashlib
from typing import Annotated, Literal

from pydantic import BeforeValidator

from fincopilot_api.contracts import ApiModel


def current_version(value: object) -> object:
    if type(value) is not int or value != 2:
        raise ValueError("Enrollment document version unavailable")
    return value


class EnrollmentDocument(ApiModel):
    kind: Literal["terms", "privacy"]
    version: Annotated[Literal[2], BeforeValidator(current_version)] = 2
    content: str
    digest: str


def document(kind: Literal["terms", "privacy"]) -> EnrollmentDocument:
    content = {
        "terms": (
            "FinCopilot development preview uses synthetic financial records only. "
            "It provides financial information and decision support, not banking, "
            "payments, tax filing or investment execution. Creating an identity "
            "does not join an organization. Joining creates only customer membership "
            "and your own empty workspace. Bank access, data processing and human "
            "financial review require their separate applicable permissions and consent. "
            "Tenant administrators and authorized specialists may review identified "
            "eligible accounts and transactions only under your separate explicit "
            "human-review permission and current source, role, field and period rights. "
            "Accepting these registration terms does not grant that permission."
        ),
        "privacy": (
            "The preview associates your verified identity with explicit organization "
            "membership. It records the version of the terms and privacy notice you "
            "confirm. Organization membership does not reveal other customers' "
            "accounts or transactions. Contact verification, invitations and account "
            "recovery are separate from financial-data consent. Use only synthetic "
            "records. Identified review by tenant administrators and authorized "
            "specialists requires your own separate scoped permission and current "
            "data rights. You can refuse or withdraw that review permission in "
            "Privacy and permissions; this does not erase data or recall information "
            "already released. Privacy and permissions settings provide the available consent "
            "and data-lifecycle controls; no external delivery or production readiness "
            "is promised by this preview."
        ),
    }[kind]
    return EnrollmentDocument(
        kind=kind, content=content, digest=hashlib.sha256(content.encode("utf-8")).hexdigest()
    )
