"""No caller claims/contacts, bearer secrets or partial grants cross admission."""

import hashlib
import importlib.util
import json
import re
import time
from contextlib import asynccontextmanager
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import uuid4

import httpx2 as httpx
import pytest
from fastapi import FastAPI
from fincopilot_api import customer_enrollment as enrollment
from fincopilot_api import customer_enrollment_routes as routes
from fincopilot_api.identity import Principal
from fincopilot_api.oidc import AccessIdentity
from fincopilot_api.public_brand import AuthBrandBinding
from fincopilot_api.sessions import require_principal
from pydantic import SecretStr, ValidationError
from sqlalchemy import text


@pytest.mark.parametrize(
    "filename", ["p240_0056_public_brand.py", "p241_0057_customer_enrollment.py"]
)
def test_new_ddl_has_no_accidental_sqlalchemy_json_literal_parameters(filename):
    path = Path(enrollment.__file__).parent / "migrations" / "versions" / filename
    spec = importlib.util.spec_from_file_location("enrollment_ddl_bind_check", path)
    migration = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(migration)
    # Alembic op.execute converts strings to TextClause. Test that actual path,
    # not plain Python compilation, so colon-number JSON cannot become a bind.
    for sql in (migration.SCHEMA, migration.FUNCTIONS):
        statement = text(sql)
        assert not statement._bindparams
        assert not statement.compile().params


def binding(**changes):
    return AuthBrandBinding.model_validate(
        {
            "slug": "synthetic-harbor",
            "tenant_id": uuid4(),
            "tenant_version": 1,
            "publication_revision": 1,
            "policy_revision": 1,
            "enrollment_mode": "open_customer",
            "method": "username_password",
            "purpose": "login",
            **changes,
        }
    )


def join(**changes):
    return enrollment.JoinRequest.model_validate(
        {
            "request_id": uuid4(),
            "confirmed": True,
            **{
                kind: enrollment.document(kind).model_dump(exclude={"content"})
                for kind in ("terms", "privacy")
            },
            **changes,
        }
    )


def service(key="4" * 64):
    return enrollment.EnrollmentService(SecretStr(key), uuid4(), "http://localhost:13000")


def identity(**changes):
    return AccessIdentity(
        **{
            "issuer": "https://issuer.example.invalid",
            "subject": uuid4().hex,
            "email": "owner@example.invalid",
            "expires_at": int(time.time()) + 300,
            "token_id": uuid4().hex,
            **changes,
        }
    )


@pytest.mark.parametrize(
    "change",
    [
        {"confirmed": False},
        {"confirmed": 1},
        {"verified": True},
        {"role": "tenant_admin"},
        {"tenant_id": str(uuid4())},
        {"expected_revision": True},
        {"expected_revision": -1},
        {"invitation_token": "guess"},
        {"invitation_token": "a" * 65},
        {"terms": {"kind": "privacy", "version": 1, "digest": "1" * 64}},
        {"privacy": {"kind": "privacy", "version": True, "digest": "1" * 64}},
        {"privacy": {"kind": "privacy", "version": 2, "digest": "1" * 64}},
    ],
)
def test_join_cannot_supply_authority_or_skip_exact_documents(change):
    with pytest.raises(ValidationError):
        join(**change)


def test_current_document_digests_are_real_content_and_capability_is_private():
    current = enrollment.documents()
    for value in (current.terms, current.privacy):
        assert value.version == 2
        assert value.digest == hashlib.sha256(value.content.encode()).hexdigest()
    value = join(invitation_token="a" * 64)
    assert "a" * 64 not in repr(value)
    assert "invitation_token" not in value.model_dump()
    assert set(value.model_dump()) == {
        "request_id",
        "expected_revision",
        "confirmed",
        "terms",
        "privacy",
    }


def test_current_document_payload_and_forward_sql_verifier_cannot_drift():
    path = (
        Path(__file__).resolve().parents[3]
        / "apps/api/src/fincopilot_api/migrations/versions/p241_0058_enrollment_restore_fence.py"
    )
    spec = importlib.util.spec_from_file_location("enrollment_document_forward_migration", path)
    migration = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(migration)
    expected = {
        kind: enrollment.document(kind).model_dump(exclude={"content"})
        for kind in ("terms", "privacy")
    }
    for statement in (migration.DOCUMENTS, migration.EXPIRE_OLD_DOCUMENTS):
        descriptors = [
            json.loads(value) for value in re.findall(r"'(\{[^']+\})'::jsonb", statement)
        ]
        assert {value["kind"]: value for value in descriptors} == expected
        assert len(descriptors) == 2
        assert not text(statement).compile().params
    for kind in expected:
        with pytest.raises(ValidationError):
            join(**{kind: {**expected[kind], "version": 1}})


@pytest.mark.parametrize("version", [1, True, 2.0, "2", 3])
def test_current_document_version_is_exact_and_not_coerced(version):
    with pytest.raises(ValidationError):
        enrollment.EnrollmentDocument.model_validate(
            {**enrollment.document("terms").model_dump(), "version": version}
        )


@pytest.mark.parametrize("key", ["", "a" * 63, "a" * 65, "G" * 64])
def test_independent_key_is_exact(key):
    with pytest.raises(enrollment.EnrollmentUnavailable):
        service(key)


@pytest.mark.parametrize(
    "email", ["", "user", "x@a\n", "a b@c.invalid", "x<@c.invalid", "x@@c.invalid"]
)
def test_contact_cannot_inject_delivery_or_log_fields(email):
    with pytest.raises(enrollment.EnrollmentUnavailable):
        service().contact_digest(email)


def test_contact_binding_does_not_merge_plus_dots_or_contact_case():
    vault = service()
    contacts = [
        "a@example.invalid",
        "A@example.invalid",
        "a+b@example.invalid",
        "a.b@example.invalid",
    ]
    assert len({vault.contact_digest(value) for value in contacts}) == len(contacts)
    assert vault.contact_digest(contacts[0]) != service("5" * 64).contact_digest(contacts[0])


def test_outbox_cross_tenant_invitation_key_and_tamper_deny_without_payload():
    vault = service()
    tenant, invitation = uuid4(), uuid4()
    recipient, link = (
        SecretStr("a@example.invalid"),
        SecretStr("http://localhost:13000/join/a#invitation=" + "a" * 64),
    )
    sealed = vault._seal(tenant, invitation, recipient, link)
    assert recipient.get_secret_value() not in sealed and link.get_secret_value() not in sealed
    assert vault._open(tenant, invitation, sealed) == (recipient, link)
    for candidate, t, i, ciphertext in [
        (vault, uuid4(), invitation, sealed),
        (vault, tenant, uuid4(), sealed),
        (service("5" * 64), tenant, invitation, sealed),
        (vault, tenant, invitation, ("0" if sealed[0] != "0" else "1") + sealed[1:]),
        (vault, tenant, invitation, "nothex"),
    ]:
        with pytest.raises(enrollment.EnrollmentUnavailable) as failure:
            candidate._open(t, i, ciphertext)
        assert recipient.get_secret_value() not in str(failure.value)
        assert link.get_secret_value() not in str(failure.value)


class Session:
    def __init__(self, scalar=None):
        self.active = True
        self.execute = AsyncMock()
        self.scalar = AsyncMock(side_effect=scalar or [None, None, None])
        self.committed = False
        self.rolled_back = False

    def in_transaction(self):
        return self.active

    @asynccontextmanager
    async def begin_nested(self):
        try:
            yield
        except BaseException:
            self.rolled_back = True
            raise
        else:
            self.committed = True


@pytest.mark.parametrize(
    "changes",
    [
        {"email": None},
        {"expires_at": int(time.time()) - 1},
        {"expires_at": int(time.time()) + 1000},
        {"expires_at": True},
    ],
)
async def test_cached_principal_email_does_not_replace_fresh_verified_contact(changes):
    database = Session()
    principal = Principal(id=uuid4(), email="cached@example.invalid")
    with pytest.raises(enrollment.EnrollmentUnavailable):
        await service().status(database, principal, identity(**changes), binding())
    database.execute.assert_not_called()
    database.scalar.assert_not_called()


async def test_no_transaction_or_mutated_confirmation_never_reaches_sql():
    database = Session()
    principal = Principal(id=uuid4(), email=None)
    database.active = False
    with pytest.raises(enrollment.EnrollmentUnavailable):
        await service().status(database, principal, identity(), binding())
    database.active = True
    with pytest.raises(ValidationError):
        await service().join(
            database,
            principal,
            identity(),
            binding(),
            join().model_copy(update={"confirmed": False}),
        )
    database.execute.assert_not_called()


async def test_status_only_binds_real_identity_and_does_not_join():
    database = Session()
    principal, actual, bound = (
        Principal(id=uuid4(), email="stale@example.invalid"),
        identity(),
        binding(),
    )
    assert await service().status(database, principal, actual, bound) is None
    queries = [str(call.args[0]) for call in database.scalar.call_args_list]
    assert all("join" not in query and "complete" not in query for query in queries)
    payload = database.scalar.call_args_list[0].args[1]["value"]
    assert actual.email not in payload and principal.email not in payload
    assert actual.subject in payload and actual.issuer in payload
    assert database.committed and not database.rolled_back


async def test_partial_workspace_failure_rolls_back_membership_savepoint(monkeypatch):
    bound, principal = binding(), Principal(id=uuid4(), email=None)
    view = {
        "request_id": uuid4(),
        "revision": 1,
        "state": "joining",
        "tenant_id": bound.tenant_id,
        "policy_revision": 1,
        "workspace_id": None,
        "expires_at": None,
    }
    database = Session([None, view])

    @asynccontextmanager
    async def tenant(*args):
        yield SimpleNamespace()

    async def fail(*args):
        raise RuntimeError("closed fixture failure")

    monkeypatch.setattr(enrollment, "tenant_context", tenant)
    monkeypatch.setattr(enrollment, "create_workspace", fail)
    with pytest.raises(RuntimeError, match="closed fixture failure"):
        await service().join(database, principal, identity(), bound, join())
    assert database.rolled_back and not database.committed
    assert not any("complete" in str(call.args[0]) for call in database.scalar.call_args_list)


async def test_documents_are_public_fixed_and_authority_checked():
    app = FastAPI()
    app.state.settings = SimpleNamespace(app_env="development")
    app.include_router(routes.router)
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://localhost:13000"
    ) as client:
        response = await client.get("/api/v1/customer-enrollment/documents")
        assert response.status_code == 200 and set(response.json()) == {"terms", "privacy"}
        assert response.headers["cache-control"] == "no-store"
        assert (
            await client.get("/api/v1/customer-enrollment/documents?tenant=ignored")
        ).status_code == 400
        assert (
            await client.get(
                "/api/v1/customer-enrollment/documents", headers={"Host": "foreign.invalid"}
            )
        ).status_code == 400


def test_optional_adapter_is_unavailable_instead_of_fallback():
    request = SimpleNamespace(app=SimpleNamespace(state=SimpleNamespace()))
    with pytest.raises(routes.HTTPException) as failure:
        routes.service(request)
    assert failure.value.status_code == 503


async def test_review_pagination_is_only_allowed_query_and_bounded(monkeypatch):
    app = FastAPI()
    app.state.settings = SimpleNamespace(app_env="development")
    app.include_router(routes.router)
    app.dependency_overrides[require_principal] = lambda: Principal(id=uuid4(), email=None)
    observed = []

    @asynccontextmanager
    async def operation(*args, **kwargs):
        assert kwargs == {}
        assert args[0].headers.get("origin") is None
        yield object()

    async def page(context, offset=0):
        observed.append(offset)
        return enrollment.ReviewPage(items=[], has_more=False, offset=offset)

    monkeypatch.setattr(routes, "member_operation", operation)
    monkeypatch.setattr(enrollment, "review_page", page)
    path = f"/api/v1/tenants/{uuid4()}/customer-enrollment/requests"
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app), base_url="http://localhost:13000"
    ) as client:
        first, second = await client.get(path), await client.get(path + "?offset=25")
        assert first.json() == {"items": [], "has_more": False, "offset": 0, "limit": 25}
        assert second.json()["offset"] == 25
        for query in ("?offset=0&offset=25", "?offset=0&tenant_id=foreign", "?limit=25"):
            assert (await client.get(path + query)).status_code == 400
        for query in ("?offset=-1", "?offset=10001", "?offset=true"):
            assert (await client.get(path + query)).status_code == 422
        assert (await client.get("/api/v1/customer-enrollment/status?offset=0")).status_code == 400
    assert observed == [0, 25]


@pytest.mark.parametrize("offset", [-1, 10001, True, 1.0, "25"])
async def test_private_review_cannot_accept_coerced_unbounded_offset(offset):
    with pytest.raises(ValueError, match="Invalid enrollment page"):
        await enrollment.review_page(object(), offset=offset)
