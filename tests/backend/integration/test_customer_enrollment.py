"""Restricted PostgreSQL customer admission and capture-only invitation lifecycle."""

import asyncio
import json
import time
from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import pytest
from fincopilot_api import customer_enrollment as enrollment
from fincopilot_api.browser_tenants import ActiveTenant
from fincopilot_api.database import session_scope
from fincopilot_api.identity_enrollment import DeliveryResult
from fincopilot_api.migrations.versions import (
    p241_0058_enrollment_restore_fence as document_migration,
)
from fincopilot_api.oidc import AccessIdentity
from fincopilot_api.settings import load_settings
from fincopilot_api.tenancy import tenant_context, verified_tenant_transaction
from pydantic import SecretStr
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from test_finance import imported
from test_finance import ledger as ledger
from test_platform_management import browser, browser_headers
from test_public_brand import auth, command, enroll, write
from test_public_brand import management_db as management_db
from test_public_brand import portal as portal
from test_public_brand import tenant_db as tenant_db

pytestmark = pytest.mark.integration

LEGACY_DOCUMENTS = {
    "terms": {
        "kind": "terms",
        "version": 1,
        "digest": "c10294bdf333b429ec438af972de10657f2af8c76251c697cec08511f45b6154",
    },
    "privacy": {
        "kind": "privacy",
        "version": 1,
        "digest": "7b0ae6b2a50bff3e7fedb4e779b75bc8cdf0e19351a1da77aeb5e928c0fc02bf",
    },
}


@pytest.fixture
async def customer_db(management_db):
    fixture = management_db
    try:
        yield fixture
    finally:
        with fixture.migration_engine.begin() as database:
            parameters = {"ids": fixture.tenants}
            database.execute(
                text(
                    "DELETE FROM app.memberships WHERE workspace_id IN(SELECT workspace_id FROM app.customer_enrollments WHERE tenant_id=ANY(CAST(:ids AS uuid[])))"
                ),
                parameters,
            )
            database.execute(
                text(
                    "DELETE FROM app.workspaces WHERE id IN(SELECT workspace_id FROM app.customer_enrollments WHERE tenant_id=ANY(CAST(:ids AS uuid[])))"
                ),
                parameters,
            )
            for table in (
                "customer_enrollment_contexts",
                "customer_enrollment_commands",
                "customer_invitations",
                "customer_enrollments",
            ):
                database.execute(
                    text(f"DELETE FROM app.{table} WHERE tenant_id=ANY(CAST(:ids AS uuid[]))"),
                    parameters,
                )


class Capture:
    def __init__(self):
        self.private = []

    async def send(self, request, *, recipient, content):
        self.private.append((request, recipient, content))
        return DeliveryResult(request_id=request.request_id, mode="capture", outcome="captured")


def service(capture=None):
    return enrollment.EnrollmentService(
        SecretStr("8" * 64), uuid4(), "http://localhost:13000", capture
    )


def identity(user, email="customer@example.invalid", **changes):
    return AccessIdentity(
        **{
            "issuer": load_settings().oidc_issuer,
            "subject": "tenant-" + user.id.hex,
            "email": email,
            "expires_at": int(time.time()) + 300,
            "token_id": uuid4().hex,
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


async def publish(fixture, mode, expected=0):
    actor, tenant = fixture.users[0], fixture.tenants[0]
    if expected == 0:
        enroll(fixture, actor, capability="configuration_publish", tenant=tenant)
    await write(fixture, actor, tenant, command(expected=expected, enrollment_mode=mode))
    return await auth(fixture, tenant)


async def admit(fixture, svc, binding, value, *, user=None, proof=None):
    user = user or fixture.users[2]
    async with session_scope(fixture.factory) as session, session.begin():
        return await svc.join(session, user, proof or identity(user), binding, value)


@asynccontextmanager
async def admin(fixture, *, user=None, tenant=None):
    user, tenant = user or fixture.users[0], tenant or fixture.tenants[0]
    with fixture.migration_engine.connect() as database:
        row = database.execute(
            text(
                "SELECT t.version,m.version FROM app.tenants t JOIN app.tenant_memberships m ON m.tenant_id=t.id WHERE t.id=:tenant AND m.user_id=:actor"
            ),
            {"tenant": tenant, "actor": user.id},
        ).one()
    active = ActiveTenant(tenant_id=tenant, tenant_version=row[0], membership_version=row[1])
    async with session_scope(fixture.factory) as session, session.begin():
        await session.execute(
            text("SELECT set_config('fincopilot.user_id',:actor,true)"), {"actor": str(user.id)}
        )
        await session.execute(
            text("SELECT app.tenant_members_write_lock(CAST(:value AS jsonb))"),
            {"value": json.dumps(active.model_dump(mode="json"))},
        )
        async with tenant_context(session, user, tenant) as context:
            yield context, active


def counts(fixture):
    user, tenant = fixture.users[2], fixture.tenants[0]
    with fixture.migration_engine.connect() as database:
        values = [
            database.scalar(text(query), {"user": user.id, "tenant": tenant})
            for query in (
                "SELECT count(*) FROM app.tenant_memberships WHERE user_id=:user AND tenant_id=:tenant",
                "SELECT count(*) FROM app.workspaces WHERE owner_user_id=:user AND tenant_id=:tenant",
                "SELECT count(*) FROM app.accounts WHERE tenant_id=:tenant",
                "SELECT count(*) FROM app.customer_enrollment_contexts WHERE actor_id=:user",
                "SELECT count(*) FROM app.platform_management_grants WHERE user_id=:user",
            )
        ]
        return tuple(values)


def membership_audit(fixture):
    """Protected inspection of actor/target metadata, never contacts or finances."""
    with fixture.migration_engine.connect() as database:
        return tuple(
            database.execute(
                text(
                    "SELECT action,actor_kind,actor_user_id,tenant_id,target_id "
                    "FROM app.security_audit_events WHERE tenant_id=:tenant AND actor_user_id=:actor "
                    "AND action IN('tenant_membership_changed','workspace_membership_changed') "
                    "ORDER BY action,target_id"
                ),
                {"tenant": fixture.tenants[0], "actor": fixture.users[2].id},
            ).all()
        )


async def test_open_explicit_join_replay_concurrency_and_no_financial_authority(customer_db):
    fixture, svc = customer_db, service()
    binding = await publish(fixture, "open_customer")
    user, value = fixture.users[2], join()
    async with session_scope(fixture.factory) as session, session.begin():
        assert await svc.status(session, user, identity(user), binding) is None
    assert counts(fixture) == (0, 0, 0, 0, 0)
    assert membership_audit(fixture) == ()
    results = await asyncio.gather(*(admit(fixture, svc, binding, value) for _ in range(2)))
    assert results[0] == results[1] and results[0].state == "completed"
    assert results[0].workspace_id is not None
    assert counts(fixture) == (1, 1, 0, 0, 0)
    with fixture.migration_engine.connect() as database:
        tenant_member = database.scalar(
            text(
                "SELECT id FROM app.tenant_memberships WHERE tenant_id=:tenant AND user_id=:actor"
            ),
            {"tenant": binding.tenant_id, "actor": user.id},
        )
        workspace_member = database.scalar(
            text(
                "SELECT id FROM app.memberships WHERE tenant_id=:tenant AND workspace_id=:workspace AND user_id=:actor"
            ),
            {"tenant": binding.tenant_id, "workspace": results[0].workspace_id, "actor": user.id},
        )
    expected_audit = (
        ("tenant_membership_changed", "user", user.id, binding.tenant_id, tenant_member),
        ("workspace_membership_changed", "user", user.id, binding.tenant_id, workspace_member),
    )
    assert membership_audit(fixture) == expected_audit
    async with verified_tenant_transaction(fixture.factory, user, binding.tenant_id) as context:
        assert context.scope.role == "tenant_user"
        assert (await context.session.scalar(text("SELECT count(*) FROM app.accounts"))) == 0
        assert (await context.session.scalar(text("SELECT count(*) FROM app.transactions"))) == 0
    with pytest.raises(DBAPIError):
        await admit(fixture, svc, binding, join())
    with pytest.raises(DBAPIError):
        await admit(fixture, svc, binding, value.model_copy(update={"expected_revision": 1}))
    assert counts(fixture) == (1, 1, 0, 0, 0)
    assert membership_audit(fixture) == expected_audit


@pytest.mark.parametrize(
    "attack", ["terms_version", "privacy_version", "terms_digest", "privacy_digest"]
)
async def test_direct_sql_join_rejects_noncurrent_document_version_or_digest(customer_db, attack):
    fixture, svc = customer_db, service()
    bound = await publish(fixture, "open_customer")
    value = join().model_dump(mode="json")
    value["invitation_digest"] = None
    kind, field = attack.split("_")
    value[kind][field] = 1 if field == "version" else "0" * 64
    with pytest.raises(DBAPIError) as denied:
        async with session_scope(fixture.factory) as session, session.begin():
            async with svc._identity(session, fixture.users[2], identity(fixture.users[2]), bound):
                await enrollment._call(session, "join", value)
    assert denied.value.orig.sqlstate == "23514"
    assert counts(fixture) == (0, 0, 0, 0, 0)


@pytest.mark.parametrize("previous_state", ["pending", "approved"])
async def test_v2_document_upgrade_expires_old_pending_consent_and_requires_explicit_renewal(
    customer_db, previous_state
):
    fixture, svc = customer_db, service()
    bound, value = await publish(fixture, "approval_required"), join()
    prior = await admit(fixture, svc, bound, value)
    if previous_state == "approved":
        async with admin(fixture) as (context, _):
            prior = await enrollment.review(
                context,
                fixture.users[2].id,
                enrollment.ReviewDecision(
                    request_id=uuid4(), expected_revision=prior.revision, decision="approve"
                ),
            )
    current = await admit(
        fixture,
        svc,
        bound,
        join(),
        user=fixture.users[1],
        proof=identity(fixture.users[1], email="current@example.invalid"),
    )
    with fixture.migration_engine.begin() as database:
        # Exact legacy fixture payload models an already persisted v1 decision;
        # the forward migration must not rewrite it as an accepted v2 decision.
        database.execute(
            text(
                "UPDATE app.customer_enrollments SET terms=CAST(:terms AS jsonb),privacy=CAST(:privacy AS jsonb) WHERE tenant_id=:tenant AND user_id=:user"
            ),
            {
                "tenant": bound.tenant_id,
                "user": fixture.users[2].id,
                **{kind: json.dumps(document) for kind, document in LEGACY_DOCUMENTS.items()},
            },
        )
        current_before = database.scalar(
            text(
                "SELECT to_jsonb(e) FROM app.customer_enrollments e WHERE tenant_id=:tenant AND user_id=:user"
            ),
            {"tenant": bound.tenant_id, "user": fixture.users[1].id},
        )
        database.execute(text(document_migration.EXPIRE_OLD_DOCUMENTS))
        old = database.execute(
            text(
                "SELECT state,revision,terms,privacy,expires_at<=clock_timestamp() FROM app.customer_enrollments WHERE tenant_id=:tenant AND user_id=:user"
            ),
            {"tenant": bound.tenant_id, "user": fixture.users[2].id},
        ).one()
        assert tuple(old) == (
            previous_state,
            prior.revision + 1,
            LEGACY_DOCUMENTS["terms"],
            LEGACY_DOCUMENTS["privacy"],
            True,
        )
        assert (
            database.scalar(
                text(
                    "SELECT to_jsonb(e) FROM app.customer_enrollments e WHERE tenant_id=:tenant AND user_id=:user"
                ),
                {"tenant": bound.tenant_id, "user": fixture.users[1].id},
            )
            == current_before
        )
    async with session_scope(fixture.factory) as session, session.begin():
        expired = await svc.status(session, fixture.users[2], identity(fixture.users[2]), bound)
    assert expired.state == "expired" and expired.revision == prior.revision + 1
    renewed = await admit(fixture, svc, bound, join(expected_revision=expired.revision))
    assert renewed.state == "pending" and renewed.request_id != value.request_id
    assert current.state == "pending" and counts(fixture) == (0, 0, 0, 0, 0)
    with fixture.migration_engine.connect() as database:
        stored = database.execute(
            text(
                "SELECT terms,privacy FROM app.customer_enrollments WHERE tenant_id=:tenant AND user_id=:user"
            ),
            {"tenant": bound.tenant_id, "user": fixture.users[2].id},
        ).one()
        assert tuple(stored) == tuple(
            enrollment.document(kind).model_dump(exclude={"content"})
            for kind in ("terms", "privacy")
        )
        archived = database.scalar(
            text(
                "SELECT payload FROM app.customer_enrollment_commands WHERE tenant_id=:tenant AND actor_id=:actor AND request_id=:request"
            ),
            {"tenant": bound.tenant_id, "actor": fixture.users[2].id, "request": value.request_id},
        )
        assert (
            archived["terms"] == LEGACY_DOCUMENTS["terms"]
            and archived["privacy"] == LEGACY_DOCUMENTS["privacy"]
        )


async def test_v2_document_upgrade_preserves_completed_v1_receipt_and_membership(customer_db):
    fixture, svc = customer_db, service()
    bound, value = await publish(fixture, "open_customer"), join()
    completed = await admit(fixture, svc, bound, value)
    with fixture.migration_engine.begin() as database:
        initial = database.execute(
            text(
                "SELECT terms,privacy FROM app.customer_enrollments WHERE tenant_id=:tenant AND user_id=:user"
            ),
            {"tenant": bound.tenant_id, "user": fixture.users[2].id},
        ).one()
        assert tuple(initial) == tuple(
            enrollment.document(kind).model_dump(exclude={"content"})
            for kind in ("terms", "privacy")
        )
        database.execute(
            text(
                "UPDATE app.customer_enrollments SET terms=CAST(:terms AS jsonb),privacy=CAST(:privacy AS jsonb) WHERE tenant_id=:tenant AND user_id=:user"
            ),
            {
                "tenant": bound.tenant_id,
                "user": fixture.users[2].id,
                **{kind: json.dumps(document) for kind, document in LEGACY_DOCUMENTS.items()},
            },
        )
        before = database.execute(
            text(
                "SELECT to_jsonb(e),to_jsonb(m) FROM app.customer_enrollments e JOIN app.tenant_memberships m ON(m.tenant_id,m.user_id)=(e.tenant_id,e.user_id) WHERE e.tenant_id=:tenant AND e.user_id=:user"
            ),
            {"tenant": bound.tenant_id, "user": fixture.users[2].id},
        ).one()
        database.execute(text(document_migration.EXPIRE_OLD_DOCUMENTS))
        after = database.execute(
            text(
                "SELECT to_jsonb(e),to_jsonb(m) FROM app.customer_enrollments e JOIN app.tenant_memberships m ON(m.tenant_id,m.user_id)=(e.tenant_id,e.user_id) WHERE e.tenant_id=:tenant AND e.user_id=:user"
            ),
            {"tenant": bound.tenant_id, "user": fixture.users[2].id},
        ).one()
        assert after == before
    assert await admit(fixture, svc, bound, value) == completed
    assert counts(fixture) == (1, 1, 0, 0, 0)


@pytest.mark.parametrize("mode", ["closed", "invite_only"])
async def test_closed_or_missing_invitation_never_grants(customer_db, mode):
    fixture = customer_db
    binding = await publish(fixture, mode)
    with pytest.raises(DBAPIError) as denied:
        await admit(fixture, service(), binding, join())
    assert denied.value.orig.sqlstate == "42501"
    assert counts(fixture) == (0, 0, 0, 0, 0)


@pytest.mark.parametrize(
    "changes", [{"email": None}, {"subject": "foreign"}, {"issuer": "https://foreign.invalid"}]
)
async def test_only_current_verified_canonical_identity_can_join(customer_db, changes):
    fixture = customer_db
    binding = await publish(fixture, "open_customer")
    with pytest.raises((DBAPIError, enrollment.EnrollmentUnavailable)):
        await admit(
            fixture, service(), binding, join(), proof=identity(fixture.users[2], **changes)
        )
    assert counts(fixture) == (0, 0, 0, 0, 0)


async def test_approval_requires_current_admin_decision_and_second_explicit_join(customer_db):
    fixture, svc = customer_db, service()
    binding, value = await publish(fixture, "approval_required"), join()
    pending = await admit(fixture, svc, binding, value)
    assert pending.state == "pending" and counts(fixture) == (0, 0, 0, 0, 0)
    assert await admit(fixture, svc, binding, value) == pending
    async with admin(fixture) as (context, _):
        queue = await enrollment.review_page(context)
        assert len(queue.items) == 1 and queue.items[0].user_id == fixture.users[2].id
        decision = enrollment.ReviewDecision(
            request_id=uuid4(), expected_revision=pending.revision, decision="approve"
        )
        approved = await enrollment.review(context, fixture.users[2].id, decision)
        assert await enrollment.review(context, fixture.users[2].id, decision) == approved
    assert approved.state == "approved" and counts(fixture) == (0, 0, 0, 0, 0)
    with pytest.raises(DBAPIError):
        await admit(fixture, svc, binding, value)
    completed = await admit(
        fixture, svc, binding, value.model_copy(update={"expected_revision": approved.revision})
    )
    assert completed.state == "completed" and counts(fixture) == (1, 1, 0, 0, 0)


@pytest.mark.parametrize("decision", ["reject", "revoke"])
async def test_rejected_or_revoked_approval_never_grants(customer_db, decision):
    fixture, svc = customer_db, service()
    binding, value = await publish(fixture, "approval_required"), join()
    pending = await admit(fixture, svc, binding, value)
    async with admin(fixture) as (context, _):
        changed = await enrollment.review(
            context,
            fixture.users[2].id,
            enrollment.ReviewDecision(
                request_id=uuid4(), expected_revision=pending.revision, decision=decision
            ),
        )
    with pytest.raises(DBAPIError):
        await admit(
            fixture, svc, binding, value.model_copy(update={"expected_revision": changed.revision})
        )
    assert counts(fixture) == (0, 0, 0, 0, 0)


async def test_invitation_capture_get_prefetch_contact_replay_and_revocation(customer_db):
    fixture, capture = customer_db, Capture()
    svc = service(capture)
    binding = await publish(fixture, "invite_only")
    issue = enrollment.InvitationIssue(
        request_id=uuid4(), recipient=SecretStr("customer@example.invalid")
    )
    async with admin(fixture) as (context, active):
        invitation = await svc.issue_invitation(context, issue)
        assert await svc.issue_invitation(context, issue) == invitation
    assert "customer@example.invalid" not in invitation.model_dump_json()
    result = await svc.deliver(fixture.factory, fixture.users[0], active, invitation.invitation_id)
    assert result.outcome == "captured" and len(capture.private) == 1
    token = capture.private[0][2].get_secret_value().split("#invitation=")[1]
    user = fixture.users[2]
    async with session_scope(fixture.factory) as session, session.begin():
        assert await svc.status(session, user, identity(user), binding) is None
    assert counts(fixture) == (0, 0, 0, 0, 0)
    value = join(invitation_token=SecretStr(token))
    with pytest.raises(DBAPIError):
        await admit(
            fixture, svc, binding, value, proof=identity(user, email="foreign@example.invalid")
        )
    assert counts(fixture) == (0, 0, 0, 0, 0)
    completed = await admit(fixture, svc, binding, value)
    assert completed.state == "completed"
    assert await admit(fixture, svc, binding, value) == completed
    with pytest.raises(DBAPIError):
        await admit(
            fixture,
            svc,
            binding,
            join(invitation_token=token),
            user=fixture.users[1],
            proof=identity(fixture.users[1]),
        )
    with pytest.raises(DBAPIError):
        await svc.deliver(fixture.factory, fixture.users[0], active, invitation.invitation_id)
    assert len(capture.private) == 1 and counts(fixture) == (1, 1, 0, 0, 0)


async def test_policy_change_suspension_and_revoked_membership_cannot_resurrect(customer_db):
    fixture, svc = customer_db, service()
    old, value = await publish(fixture, "open_customer"), join()
    current = await publish(fixture, "open_customer", expected=1)
    with pytest.raises(DBAPIError) as stale:
        await admit(fixture, svc, old, value)
    assert stale.value.orig.sqlstate == "40001"
    completed = await admit(fixture, svc, current, value)
    with fixture.migration_engine.begin() as database:
        database.execute(
            text(
                "UPDATE app.tenant_memberships SET status='revoked' WHERE tenant_id=:tenant AND user_id=:user"
            ),
            {"tenant": current.tenant_id, "user": fixture.users[2].id},
        )
    with pytest.raises(DBAPIError):
        await admit(fixture, svc, current, value)
    assert completed.workspace_id is not None and counts(fixture) == (1, 1, 0, 0, 0)
    with fixture.migration_engine.begin() as database:
        database.execute(
            text("UPDATE app.tenants SET status='suspended' WHERE id=:tenant"),
            {"tenant": current.tenant_id},
        )
    with pytest.raises(DBAPIError):
        await admit(fixture, svc, current, value)


async def test_no_partial_membership_can_commit_without_workspace_completion(customer_db):
    fixture, svc = customer_db, service()
    bound, value, user = await publish(fixture, "open_customer"), join(), fixture.users[2]
    with pytest.raises(DBAPIError) as incomplete:
        async with session_scope(fixture.factory) as session, session.begin():
            async with svc._identity(session, user, identity(user), bound):
                payload = value.model_dump(mode="json")
                payload["invitation_digest"] = None
                actual = await enrollment._call(session, "join", payload)
                assert actual["state"] == "joining"
    assert incomplete.value.orig.sqlstate == "23514"
    assert counts(fixture) == (0, 0, 0, 0, 0)
    assert membership_audit(fixture) == ()


@pytest.mark.parametrize("ambient", ["unset", "other_tenant"])
async def test_private_join_audit_restores_caller_tenant_and_nested_failure_rolls_back(
    customer_db, ambient
):
    fixture, svc = customer_db, service()
    bound, value, user = await publish(fixture, "open_customer"), join(), fixture.users[2]
    previous = None if ambient == "unset" else uuid4()

    class AbortProvisioning(Exception):
        pass

    async with session_scope(fixture.factory) as session, session.begin():
        await session.execute(
            text("SELECT set_config('fincopilot.tenant_id',:tenant,true)"),
            {"tenant": "" if previous is None else str(previous)},
        )
        with pytest.raises(AbortProvisioning):
            async with svc._identity(session, user, identity(user), bound):
                payload = value.model_dump(mode="json")
                payload["invitation_digest"] = None
                actual = await enrollment._call(session, "join", payload)
                assert actual["state"] == "joining"
                assert await session.scalar(text("SELECT app.current_tenant_id()")) == previous
                # A handled provisioning failure must not commit the membership
                # or its audit event, and must retain the original outer scope.
                raise AbortProvisioning
        assert await session.scalar(text("SELECT app.current_tenant_id()")) == previous
        assert await svc.status(session, user, identity(user), bound) is None
    assert counts(fixture) == (0, 0, 0, 0, 0)
    assert membership_audit(fixture) == ()


async def test_private_storage_and_pre_membership_context_are_not_raw_app_writes(customer_db):
    fixture = customer_db
    async with session_scope(fixture.factory) as session, session.begin():
        for table in (
            "customer_enrollment_contexts",
            "customer_enrollments",
            "customer_invitations",
            "customer_enrollment_commands",
        ):
            grants = (
                await session.execute(
                    text(
                        "SELECT has_table_privilege(current_user,:table,'SELECT'),has_table_privilege(current_user,:table,'INSERT'),has_table_privilege(current_user,:table,'UPDATE'),has_table_privilege(current_user,:table,'DELETE')"
                    ),
                    {"table": "app." + table},
                )
            ).one()
            assert tuple(grants) == (False, False, False, False)
        with pytest.raises(DBAPIError):
            async with session.begin_nested():
                await enrollment._call(session, "join", {})
    assert counts(fixture) == (0, 0, 0, 0, 0)


@pytest.mark.parametrize("disposition", ["expired", "revoked", "reissued"])
async def test_old_invitation_never_survives_expiry_revocation_or_reissue(customer_db, disposition):
    fixture, capture = customer_db, Capture()
    svc, user = service(capture), fixture.users[2]
    bound = await publish(fixture, "invite_only")
    async with admin(fixture) as (context, active):
        issued = await svc.issue_invitation(
            context,
            enrollment.InvitationIssue(
                request_id=uuid4(), recipient=SecretStr("customer@example.invalid")
            ),
        )
    await svc.deliver(fixture.factory, fixture.users[0], active, issued.invitation_id)
    token = capture.private[0][2].get_secret_value().split("#invitation=")[1]
    if disposition == "expired":
        with fixture.migration_engine.begin() as database:
            database.execute(
                text(
                    "UPDATE app.customer_invitations SET issued_at=statement_timestamp()-interval '11 minutes',expires_at=statement_timestamp()-interval '1 minute' WHERE id=:id"
                ),
                {"id": issued.invitation_id},
            )
    elif disposition == "revoked":
        async with admin(fixture) as (context, _):
            changed = await enrollment.revoke_invitation(
                context,
                issued.invitation_id,
                enrollment.InvitationRevoke(request_id=uuid4(), expected_revision=issued.revision),
            )
            assert changed.state == "revoked"
    else:
        async with admin(fixture) as (context, _):
            changed = await svc.issue_invitation(
                context,
                enrollment.InvitationIssue(
                    request_id=uuid4(), recipient=SecretStr("customer@example.invalid")
                ),
            )
            assert changed.invitation_id != issued.invitation_id
    with pytest.raises(DBAPIError) as denied:
        await admit(fixture, svc, bound, join(invitation_token=token), proof=identity(user))
    assert denied.value.orig.sqlstate == "42501"
    assert counts(fixture) == (0, 0, 0, 0, 0)


@pytest.mark.parametrize("unconfigured", [False, True])
async def test_capture_outage_is_truthful_and_does_not_retry_or_grant(customer_db, unconfigured):
    class FailingCapture:
        async def send(self, *args, **kwargs):
            raise RuntimeError("Closed capture outage")

    fixture, svc = customer_db, service(None if unconfigured else FailingCapture())
    await publish(fixture, "invite_only")
    async with admin(fixture) as (context, active):
        issued = await svc.issue_invitation(
            context,
            enrollment.InvitationIssue(
                request_id=uuid4(), recipient=SecretStr("customer@example.invalid")
            ),
        )
    result = await svc.deliver(fixture.factory, fixture.users[0], active, issued.invitation_id)
    expected = "unavailable" if unconfigured else "unknown"
    assert result.mode == "capture" and result.outcome == expected
    with pytest.raises(DBAPIError):
        await svc.deliver(fixture.factory, fixture.users[0], active, issued.invitation_id)
    with fixture.migration_engine.connect() as database:
        stored = database.execute(
            text("SELECT delivery_state,ciphertext FROM app.customer_invitations WHERE id=:id"),
            {"id": issued.invitation_id},
        ).one()
        assert tuple(stored) == (expected, None)
    assert counts(fixture) == (0, 0, 0, 0, 0)


async def test_expired_approval_and_foreign_admin_cannot_grant(customer_db):
    fixture, svc = customer_db, service()
    bound, value = await publish(fixture, "approval_required"), join()
    pending = await admit(fixture, svc, bound, value)
    foreign = fixture.tenants[1]
    enroll(fixture, fixture.users[1], capability="configuration_publish", tenant=foreign)
    await write(fixture, fixture.users[1], foreign, command(enrollment_mode="approval_required"))
    with pytest.raises(DBAPIError):
        async with admin(fixture, user=fixture.users[1], tenant=foreign) as (context, _):
            await enrollment.review(
                context,
                fixture.users[2].id,
                enrollment.ReviewDecision(
                    request_id=uuid4(), expected_revision=pending.revision, decision="approve"
                ),
            )
    async with admin(fixture) as (context, _):
        approved = await enrollment.review(
            context,
            fixture.users[2].id,
            enrollment.ReviewDecision(
                request_id=uuid4(), expected_revision=pending.revision, decision="approve"
            ),
        )
    with fixture.migration_engine.begin() as database:
        database.execute(
            text(
                "UPDATE app.customer_enrollments SET expires_at=clock_timestamp()-interval '1 second' WHERE tenant_id=:tenant AND user_id=:user"
            ),
            {"tenant": bound.tenant_id, "user": fixture.users[2].id},
        )
    async with session_scope(fixture.factory) as session, session.begin():
        assert (
            await svc.status(session, fixture.users[2], identity(fixture.users[2]), bound)
        ).state == "expired"
    with pytest.raises(DBAPIError):
        await admit(
            fixture, svc, bound, value.model_copy(update={"expected_revision": approved.revision})
        )
    assert counts(fixture) == (0, 0, 0, 0, 0)
    resumed = await admit(fixture, svc, bound, join(expected_revision=approved.revision))
    assert resumed.state == "pending" and resumed.revision > approved.revision
    with pytest.raises(DBAPIError):
        await admit(fixture, svc, bound, value)
    with fixture.migration_engine.connect() as database:
        archived = database.scalar(
            text(
                "SELECT receipt FROM app.customer_enrollment_commands WHERE tenant_id=:tenant AND actor_id=:actor AND request_id=:request"
            ),
            {"tenant": bound.tenant_id, "actor": fixture.users[2].id, "request": value.request_id},
        )
        assert (
            archived["state"] == "expired" and archived["policy_revision"] == bound.policy_revision
        )


@pytest.mark.parametrize("published", [True, False])
async def test_expired_unattempted_outbox_is_explicitly_disposed_without_grant(
    customer_db, published
):
    fixture, svc = customer_db, service()
    await publish(fixture, "invite_only")
    async with admin(fixture) as (context, _):
        invitation = await svc.issue_invitation(
            context,
            enrollment.InvitationIssue(
                request_id=uuid4(), recipient=SecretStr("customer@example.invalid")
            ),
        )
    with fixture.migration_engine.begin() as database:
        database.execute(
            text(
                "UPDATE app.customer_invitations SET issued_at=statement_timestamp()-interval '11 minutes',expires_at=statement_timestamp()-interval '1 minute' WHERE id=:id"
            ),
            {"id": invitation.invitation_id},
        )
    if not published:
        await write(
            fixture,
            fixture.users[0],
            fixture.tenants[0],
            command(expected=1, published=False, enrollment_mode="invite_only"),
        )
    async with admin(fixture) as (context, active):
        for field in ("tenant_version", "membership_version"):
            invalid = {**active.model_dump(mode="json"), "action": "dispose_expired"}
            invalid.pop("tenant_id")
            invalid[field] += 1
            with pytest.raises(DBAPIError) as stale:
                async with context.session.begin_nested():
                    await context.session.scalar(
                        text("SELECT app.customer_enrollment_admin(CAST(:value AS jsonb))"),
                        {"value": json.dumps(invalid)},
                    )
            assert stale.value.orig.sqlstate == "40001"
        assert await enrollment.dispose_expired(context) == 1
        assert await enrollment.dispose_expired(context) == 0
        if not published:
            with pytest.raises(DBAPIError) as unavailable:
                async with context.session.begin_nested():
                    await svc.issue_invitation(
                        context,
                        enrollment.InvitationIssue(
                            request_id=uuid4(),
                            recipient=SecretStr("another@example.invalid"),
                        ),
                    )
            assert unavailable.value.orig.sqlstate == "42501"
    with fixture.migration_engine.connect() as database:
        row = database.execute(
            text("SELECT ciphertext,delivery_state FROM app.customer_invitations WHERE id=:id"),
            {"id": invitation.invitation_id},
        ).one()
        assert tuple(row) == (None, "unavailable")
    assert counts(fixture) == (0, 0, 0, 0, 0)


async def test_delivery_interruption_preserves_committed_unknown_claim_without_resend(customer_db):
    class InterruptedCapture:
        calls = 0

        async def send(self, *args, **kwargs):
            self.calls += 1
            raise asyncio.CancelledError

    fixture, capture = customer_db, InterruptedCapture()
    svc = service(capture)
    await publish(fixture, "invite_only")
    async with admin(fixture) as (context, active):
        invitation = await svc.issue_invitation(
            context,
            enrollment.InvitationIssue(
                request_id=uuid4(), recipient=SecretStr("customer@example.invalid")
            ),
        )
    with pytest.raises(asyncio.CancelledError):
        await svc.deliver(fixture.factory, fixture.users[0], active, invitation.invitation_id)
    with fixture.migration_engine.connect() as database:
        assert (
            database.scalar(
                text("SELECT delivery_state FROM app.customer_invitations WHERE id=:id"),
                {"id": invitation.invitation_id},
            )
            == "sending"
        )
    with pytest.raises(DBAPIError):
        await svc.deliver(fixture.factory, fixture.users[0], active, invitation.invitation_id)
    assert capture.calls == 1 and counts(fixture) == (0, 0, 0, 0, 0)


async def test_review_pages_cannot_hide_current_requests_behind_expired_prefix(customer_db):
    fixture = customer_db
    bound = await publish(fixture, "approval_required")
    users = [uuid4() for _ in range(32)]
    now = datetime.now(timezone.utc)
    try:
        # Small owned queue fixture, no financial records or granted memberships.
        with fixture.migration_engine.begin() as database:
            for index, user in enumerate(users):
                database.execute(
                    text(
                        "INSERT INTO app.users(id,oidc_issuer,oidc_subject) VALUES(:id,:issuer,:subject)"
                    ),
                    {
                        "id": user,
                        "issuer": load_settings().oidc_issuer,
                        "subject": "tenant-" + user.hex,
                    },
                )
                database.execute(
                    text(
                        "INSERT INTO app.customer_enrollments(tenant_id,user_id,request_id,revision,state,policy_revision,contact_digest,terms,privacy,created_at,expires_at) VALUES(:tenant,:actor,:request,1,'pending',:policy,:contact,CAST(:terms AS jsonb),CAST(:privacy AS jsonb),:created,:expires)"
                    ),
                    {
                        "tenant": bound.tenant_id,
                        "actor": user,
                        "request": uuid4(),
                        "policy": bound.policy_revision,
                        "contact": service().contact_digest("queue@example.invalid"),
                        "terms": json.dumps(
                            enrollment.document("terms").model_dump(exclude={"content"})
                        ),
                        "privacy": json.dumps(
                            enrollment.document("privacy").model_dump(exclude={"content"})
                        ),
                        "created": now - timedelta(minutes=2) + timedelta(milliseconds=index),
                        "expires": now - timedelta(minutes=1)
                        if index < 26
                        else now + timedelta(minutes=5),
                    },
                )
        async with admin(fixture) as (context, _):
            first = await enrollment.review_page(context)
            second = await enrollment.review_page(context, offset=25)
            empty = await enrollment.review_page(context, offset=50)
            assert (
                first.offset == 0
                and first.limit == 25
                and first.has_more
                and len(first.items) == 25
            )
            assert all(item.state == "expired" for item in first.items)
            assert second.offset == 25 and not second.has_more and len(second.items) == 7
            assert sum(item.state == "pending" for item in second.items) == 6
            assert {item.user_id for item in first.items + second.items} == set(users)
            assert empty.items == [] and empty.offset == 50 and not empty.has_more
            for offset in (-1, 10001, True):
                with pytest.raises(DBAPIError):
                    async with context.session.begin_nested():
                        await enrollment._call(
                            context.session,
                            "admin",
                            enrollment._admin(context, action="list_requests", offset=offset),
                        )
        foreign = fixture.tenants[1]
        enroll(fixture, fixture.users[1], capability="configuration_publish", tenant=foreign)
        await write(
            fixture, fixture.users[1], foreign, command(enrollment_mode="approval_required")
        )
        async with admin(fixture, user=fixture.users[1], tenant=foreign) as (context, _):
            assert (await enrollment.review_page(context, offset=25)).items == []
            with pytest.raises(DBAPIError) as injection:
                async with context.session.begin_nested():
                    await enrollment._call(
                        context.session,
                        "admin",
                        enrollment._admin(
                            context,
                            action="list_requests",
                            offset=25,
                            tenant_id=str(bound.tenant_id),
                        ),
                    )
            assert injection.value.orig.sqlstate == "23514"
    finally:
        with fixture.migration_engine.begin() as database:
            database.execute(
                text("DELETE FROM app.users WHERE id=ANY(CAST(:ids AS uuid[]))"), {"ids": users}
            )


@pytest.mark.parametrize("kind", ["invitation", "approval"])
async def test_restored_pending_admission_snapshot_is_quarantined_at_equal_privacy_head(
    customer_db, kind
):
    """Real SQL old-row replay, not a claim of pg_dump/pg_restore execution."""
    fixture, capture = customer_db, Capture()
    svc = service(capture)
    bound = await publish(fixture, "invite_only" if kind == "invitation" else "approval_required")
    user = fixture.users[2]
    with fixture.migration_engine.connect() as database:
        head = tuple(
            database.execute(text("SELECT seq,mac FROM app.privacy_authority_head()")).one()
        )
    if kind == "invitation":
        async with admin(fixture) as (context, active):
            issued = await svc.issue_invitation(
                context,
                enrollment.InvitationIssue(
                    request_id=uuid4(), recipient=SecretStr("customer@example.invalid")
                ),
            )
        with fixture.migration_engine.connect() as database:
            snapshot = (
                database.execute(
                    text(
                        "SELECT state,revision,ciphertext,delivery_state FROM app.customer_invitations WHERE id=:id"
                    ),
                    {"id": issued.invitation_id},
                )
                .mappings()
                .one()
            )
        assert snapshot["state"] == "pending" and snapshot["ciphertext"] is not None
        await svc.deliver(fixture.factory, fixture.users[0], active, issued.invitation_id)
        token = capture.private[0][2].get_secret_value().split("#invitation=")[1]
        value = join(invitation_token=SecretStr(token))
        async with admin(fixture) as (context, _):
            revoked = await enrollment.revoke_invitation(
                context,
                issued.invitation_id,
                enrollment.InvitationRevoke(request_id=uuid4(), expected_revision=issued.revision),
            )
        assert revoked.state == "revoked"
        with fixture.migration_engine.begin() as database:
            # Restore only this owned record to its exact pre-revocation snapshot.
            database.execute(
                text(
                    "UPDATE app.customer_invitations SET state=:state,revision=:revision,ciphertext=:ciphertext,delivery_state=:delivery_state WHERE id=:id"
                ),
                {**dict(snapshot), "id": issued.invitation_id},
            )
            restored = (
                database.execute(
                    text(
                        "SELECT state,revision,ciphertext,delivery_state FROM app.customer_invitations WHERE id=:id"
                    ),
                    {"id": issued.invitation_id},
                )
                .mappings()
                .one()
            )
            assert restored == snapshot
    else:
        value = join()
        pending = await admit(fixture, svc, bound, value)
        async with admin(fixture) as (context, _):
            approved = await enrollment.review(
                context,
                user.id,
                enrollment.ReviewDecision(
                    request_id=uuid4(), expected_revision=pending.revision, decision="approve"
                ),
            )
        with fixture.migration_engine.connect() as database:
            snapshot = (
                database.execute(
                    text(
                        "SELECT state,revision FROM app.customer_enrollments WHERE tenant_id=:tenant AND user_id=:user"
                    ),
                    {"tenant": bound.tenant_id, "user": user.id},
                )
                .mappings()
                .one()
            )
        assert snapshot["state"] == "approved"
        value = value.model_copy(update={"expected_revision": approved.revision})
        async with admin(fixture) as (context, _):
            revoked = await enrollment.review(
                context,
                user.id,
                enrollment.ReviewDecision(
                    request_id=uuid4(), expected_revision=approved.revision, decision="revoke"
                ),
            )
        assert revoked.state == "revoked"
        with fixture.migration_engine.begin() as database:
            database.execute(
                text(
                    "UPDATE app.customer_enrollments SET state=:state,revision=:revision WHERE tenant_id=:tenant AND user_id=:user"
                ),
                {**dict(snapshot), "tenant": bound.tenant_id, "user": user.id},
            )
            assert (
                database.execute(
                    text(
                        "SELECT state,revision FROM app.customer_enrollments WHERE tenant_id=:tenant AND user_id=:user"
                    ),
                    {"tenant": bound.tenant_id, "user": user.id},
                )
                .mappings()
                .one()
                == snapshot
            )
    assert counts(fixture) == (0, 0, 0, 0, 0)
    with fixture.migration_engine.begin() as database:
        assert (
            tuple(database.execute(text("SELECT seq,mac FROM app.privacy_authority_head()")).one())
            == head
        )
        database.execute(text("SELECT app.customer_enrollment_restore_quarantine()"))
        if kind == "invitation":
            row = database.execute(
                text("SELECT state,revision,ciphertext FROM app.customer_invitations WHERE id=:id"),
                {"id": issued.invitation_id},
            ).one()
            assert tuple(row) == ("revoked", snapshot["revision"] + 1, None)
        else:
            row = database.execute(
                text(
                    "SELECT state,revision FROM app.customer_enrollments WHERE tenant_id=:tenant AND user_id=:user"
                ),
                {"tenant": bound.tenant_id, "user": user.id},
            ).one()
            assert tuple(row) == ("revoked", snapshot["revision"] + 1)
        assert (
            tuple(database.execute(text("SELECT seq,mac FROM app.privacy_authority_head()")).one())
            == head
        )
    with pytest.raises(DBAPIError) as denied:
        await admit(fixture, svc, bound, value)
    assert denied.value.orig.sqlstate == ("42501" if kind == "invitation" else "40001")
    assert counts(fixture) == (0, 0, 0, 0, 0)
    if kind == "invitation":
        with pytest.raises(DBAPIError) as delivery_denied:
            await svc.deliver(fixture.factory, fixture.users[0], active, issued.invitation_id)
        assert delivery_denied.value.orig.sqlstate == "42501" and len(capture.private) == 1


async def test_enrollment_restore_quarantine_preserves_completed_receipts_and_foreign_bank_facts(
    customer_db, ledger
):
    fixture, svc = customer_db, service()
    bound, value = await publish(fixture, "open_customer"), join()
    completed = await admit(fixture, svc, bound, value)
    bank = await imported(ledger, amount=-9007199254740993)

    def snapshot():
        with fixture.migration_engine.connect() as database:
            result = []
            for query in (
                "SELECT to_jsonb(e) FROM app.customer_enrollments e WHERE tenant_id=:tenant AND user_id=:user",
                "SELECT to_jsonb(m) FROM app.tenant_memberships m WHERE tenant_id=:tenant AND user_id=:user",
                "SELECT to_jsonb(w) FROM app.workspaces w WHERE id=:workspace",
                "SELECT jsonb_build_object('bank_transaction',to_jsonb(t),'bank_version',to_jsonb(v)) FROM app.transactions t JOIN app.transaction_versions v ON v.tenant_id=t.tenant_id AND v.transaction_id=t.id AND v.revision=t.source_revision WHERE t.id=:transaction",
            ):
                result.append(
                    database.scalar(
                        text(query),
                        {
                            "tenant": bound.tenant_id,
                            "user": fixture.users[2].id,
                            "workspace": completed.workspace_id,
                            "transaction": bank.id,
                        },
                    )
                )
            return result

    before = snapshot()
    assert all(value is not None for value in before)
    assert before[-1]["bank_version"]["amount_minor"] == -9007199254740993
    with fixture.migration_engine.begin() as database:
        database.execute(text("SELECT app.customer_enrollment_restore_quarantine()"))
        database.execute(text("SELECT app.customer_enrollment_restore_quarantine()"))
    assert snapshot() == before
    assert await admit(fixture, svc, bound, value) == completed
    assert counts(fixture) == (1, 1, 0, 0, 0)


async def test_enrollment_restore_quarantine_is_private_to_protected_operator(customer_db):
    fixture = customer_db
    with fixture.migration_engine.connect() as database:
        security, configuration, owner, public = database.execute(
            text(
                "SELECT p.prosecdef,p.proconfig,r.rolname,EXISTS(SELECT 1 FROM aclexplode(COALESCE(p.proacl,acldefault('f',p.proowner))) a WHERE a.grantee=0 AND a.privilege_type='EXECUTE') FROM pg_proc p JOIN pg_roles r ON r.oid=p.proowner WHERE p.oid='app.customer_enrollment_restore_quarantine()'::regprocedure"
            )
        ).one()
    assert security is True and owner == "fincopilot_migrator" and public is False
    assert {value.replace(" ", "") for value in configuration} == {"search_path=pg_catalog,pg_temp"}
    async with session_scope(fixture.factory) as session, session.begin():
        assert not await session.scalar(
            text(
                "SELECT has_function_privilege(current_user,'app.customer_enrollment_restore_quarantine()','EXECUTE')"
            )
        )
        with pytest.raises(DBAPIError) as denied:
            async with session.begin_nested():
                await session.execute(text("SELECT app.customer_enrollment_restore_quarantine()"))
        assert denied.value.orig.sqlstate == "42501"


async def test_bff_review_get_needs_current_generation_and_admin_not_origin(customer_db):
    fixture = customer_db
    bound = await publish(fixture, "approval_required")
    await admit(fixture, service(), bound, join())
    async with browser(fixture, fixture.users[0]) as actor:
        selected = await actor.client.post(
            "/api/auth/tenant",
            headers=browser_headers(actor.proof),
            json={
                "tenant_id": str(bound.tenant_id),
                "session_generation": actor.proof["session_generation"],
            },
        )
        assert selected.status_code == 200
        auth = selected.json()
        headers = {
            "X-Session-Generation": auth["session_generation"],
            "X-Tenant-ID": str(bound.tenant_id),
        }
        path = f"/api/v1/tenants/{bound.tenant_id}/customer-enrollment/requests"
        response = await actor.client.get(path, headers=headers)
        assert response.request.headers.get("origin") is None
        assert response.status_code == 200 and len(response.json()["items"]) == 1
        assert (
            await actor.client.get(path, headers={"X-Tenant-ID": str(bound.tenant_id)})
        ).status_code == 404
        assert (
            await actor.client.get(path, headers={**headers, "X-Session-Generation": "0" * 64})
        ).status_code == 409
    async with browser(fixture, fixture.users[1]) as foreign:
        auth = foreign.proof
        path = f"/api/v1/tenants/{bound.tenant_id}/customer-enrollment/requests"
        # A genuine OIDC principal with broad role-looking claims still has no
        # selected own-tenant admin snapshot for this endpoint.
        response = await foreign.client.get(
            path,
            headers={
                "X-Tenant-ID": str(bound.tenant_id),
                "X-Session-Generation": auth["session_generation"],
            },
        )
        assert response.status_code == 404
