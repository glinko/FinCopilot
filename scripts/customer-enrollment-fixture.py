"""Owned L1 invitation capture, not an HTTP endpoint or ordinary control logger.

The parent operator MUST verify its Docker project/service/image/nonce labels
before exec, and keep this dedicated stdin/stdout pipe private. No import starts
anything. This helper uses the actual API keyfile, OIDC, BFF sessions and SQL;
neither delivery capture nor fixture metadata verifies a customer's contact.
"""

import asyncio
import hashlib
import json
import re
import sys
from datetime import datetime, timezone
from types import SimpleNamespace
from uuid import UUID, uuid4, uuid5


class EnrollmentFixtureError(Exception):
    pass


def require(value):
    if not value:
        raise EnrollmentFixtureError("Owned customer enrollment fixture unavailable") from None


def canonical_uuid(value):
    require(isinstance(value, str))
    try:
        require(str(UUID(value)) == value)
    except ValueError:
        require(False)
    return value


def fixture_tenants(nonce):
    require(isinstance(nonce, str) and re.fullmatch(r"[a-f0-9]{32}", nonce))
    return [
        {
            "id": str(uuid5(UUID(nonce), "customer-enrollment/v1/" + mode)),
            "slug": "p241-" + short + "-" + nonce[:12],
            "mode": mode,
        }
        for short, mode in (
            ("closed", "closed"),
            ("open", "open_customer"),
            ("invite", "invite_only"),
            ("approval", "approval_required"),
        )
    ]


def validate_command(value):
    require(
        isinstance(value, dict)
        and set(value)
        == {
            "op",
            "instance_id",
            "project",
            "run_id",
            "admin_subject",
            "admin_cookie",
            "customer_cookie",
            "session_generation",
            "invitation_id",
            "tenant_id",
            "customer",
        }
    )
    require(value["op"] == "capture_invitation")
    tenants = fixture_tenants(value["instance_id"])
    require(value["project"] == "fincopilot-p005-" + value["instance_id"][:12])
    for key in ("run_id", "admin_subject", "invitation_id", "tenant_id"):
        canonical_uuid(value[key])
    for key in ("admin_cookie", "customer_cookie", "session_generation"):
        require(isinstance(value[key], str) and re.fullmatch(r"[a-f0-9]{64}", value[key]))
    require(value["admin_cookie"] != value["customer_cookie"])
    customer = value["customer"]
    require(
        isinstance(customer, dict) and set(customer) == {"subject", "local_user_id", "recipient"}
    )
    canonical_uuid(customer["subject"])
    canonical_uuid(customer["local_user_id"])
    require(customer["subject"] != value["admin_subject"])
    require(
        isinstance(customer["recipient"], str)
        and re.fullmatch(r"owned-[a-f0-9]{32}@example\.invalid", customer["recipient"])
    )
    require(value["tenant_id"] == next(t["id"] for t in tenants if t["mode"] == "invite_only"))
    return value


async def capture_invitation(command):
    # Imports/configuration are intentionally lazy; importing this source is safe.
    from fincopilot_api.browser_tenants import ActiveTenant, generation_matches, locked_session
    from fincopilot_api.customer_enrollment import EnrollmentService
    from fincopilot_api.customer_enrollment_config import load_enrollment_control
    from fincopilot_api.database import create_database, database_ready, session_scope
    from fincopilot_api.identity_capture import (
        CaptureBinding,
        CaptureConfig,
        CaptureInbox,
        new_capture_authority,
    )
    from fincopilot_api.oidc import OIDC
    from fincopilot_api.sessions import SESSION_COOKIE, Sessions, require_principal
    from fincopilot_api.settings import load_settings
    from fincopilot_api.tenancy import tenant_context
    from redis.asyncio import BlockingConnectionPool, Redis
    from sqlalchemy import text
    from sqlalchemy.exc import DBAPIError
    from sqlalchemy.ext.asyncio import async_sessionmaker
    from starlette.requests import Request

    value = validate_command(command)
    settings = load_settings()
    require(
        (settings.app_env, settings.data_mode, settings.instance_id, settings.app_origin)
        == (
            "development",
            "synthetic",
            value["instance_id"],
            "http://localhost:13000",
        )
    )
    require(
        settings.customer_enrollment_control_file is not None
        and settings.sandbox_connector_file is None
        and settings.webhook_config_file is None
    )
    configured = load_enrollment_control(
        settings.customer_enrollment_control_file,
        settings,
        forbidden_keys=(settings.session_encryption_key, settings.oidc_client_secret),
    )
    require(str(configured.run_id) == value["run_id"])
    engine, cache, oidc, inbox = None, None, None, None
    authority = new_capture_authority()
    live = {"current": False, "binding": None}
    captured_token = None
    try:
        engine = create_database(settings)
        require(await database_ready(engine, settings.instance_id))
        factory = async_sessionmaker(engine, expire_on_commit=False)
        cache = Redis.from_pool(
            BlockingConnectionPool.from_url(
                settings.redis_url.get_secret_value(),
                max_connections=3,
                timeout=1,
                socket_connect_timeout=1,
                socket_timeout=1,
                decode_responses=False,
            )
        )
        oidc = OIDC(settings)
        store = Sessions(settings, cache)
        app = SimpleNamespace(
            state=SimpleNamespace(
                settings=settings, sessions=factory, sessions_store=store, oidc=oidc
            )
        )

        def request(cookie):
            return Request(
                {
                    "type": "http",
                    "method": "GET",
                    "path": "/api/auth/session",
                    "query_string": b"",
                    "scheme": "http",
                    "server": ("localhost", 13000),
                    "client": ("127.0.0.1", 1),
                    "headers": [
                        (b"host", b"localhost:13000"),
                        (b"cookie", (SESSION_COOKIE + "=" + cookie).encode()),
                    ],
                    "app": app,
                }
            )

        admin_request, customer_request = (
            request(value["admin_cookie"]),
            request(value["customer_cookie"]),
        )
        admin, customer = (
            await require_principal(admin_request),
            await require_principal(customer_request),
        )
        require(admin.id != customer.id and str(customer.id) == value["customer"]["local_user_id"])
        # Only opaque BFF advisory locks live across delivery. Tenant SHARE locks
        # here would block the service's separate tenant-first claim transaction.
        async with (
            locked_session(admin_request, admin) as admin_lock,
            locked_session(customer_request, customer) as customer_lock,
        ):
            generation_matches(admin_lock.data, value["session_generation"])
            active = ActiveTenant.model_validate(admin_lock.data["active_tenant"])
            require(str(active.tenant_id) == value["tenant_id"])

            async def current():
                live["current"] = False
                # Keep the two short-lived session locks live without changing
                # SQL limits or retaining any tenant lock across service.deliver.
                await admin_lock.database.execute(text("SELECT 1"))
                await customer_lock.database.execute(text("SELECT 1"))
                for incoming, held, expected in (
                    (admin_request, admin_lock, admin),
                    (customer_request, customer_lock, customer),
                ):
                    fresh = await require_principal(incoming)
                    raw = await cache.get(store.key("session", held.cookie))
                    require(raw == held.encrypted and fresh.id == expected.id)
                    require(incoming.state.auth_session["generation"] == held.data["generation"])
                require(admin_request.state.auth_identity.subject == value["admin_subject"])
                proof = customer_request.state.auth_identity
                require(
                    proof.subject == value["customer"]["subject"]
                    and proof.email == value["customer"]["recipient"]
                )
                require(proof.issuer == settings.oidc_issuer)
                async with session_scope(factory) as database, database.begin():
                    async with tenant_context(database, admin, active.tenant_id) as context:
                        require(
                            context.scope.role == "tenant_admin"
                            and context.scope.tenant_version == active.tenant_version
                            and context.scope.membership_version == active.membership_version
                        )
                        # A raw app-role SELECT cannot prove absence: membership
                        # RLS may hide another actor. Reuse the authorized exact
                        # tenant-admin metadata reader, under its current locks.
                        try:
                            async with database.begin_nested():
                                await database.scalar(
                                    text("SELECT app.tenant_members_read(CAST(:proof AS jsonb))"),
                                    {
                                        "proof": json.dumps(
                                            {
                                                "tenant_version": active.tenant_version,
                                                "membership_version": active.membership_version,
                                                "user_id": str(customer.id),
                                            }
                                        )
                                    },
                                )
                        except DBAPIError as error:
                            require(getattr(error.orig, "sqlstate", None) == "42501")
                        else:
                            require(False)
                live["current"] = True

            inbox = CaptureInbox(
                CaptureConfig(
                    app_env="development",
                    data_mode="synthetic",
                    mode="capture",
                    run_id=configured.run_id,
                    instance_nonce=settings.instance_id,
                    fixture_authorized=True,
                    ttl_seconds=600,
                    max_records=1,
                ),
                authority,
                is_current=lambda bound: (
                    live["current"] is True
                    and live["binding"] == bound
                    and bound.actor_id == admin.id
                    and bound.tenant_id == active.tenant_id
                    and bound.browser_binding
                    == hashlib.sha256(admin_lock.data["generation"].encode()).hexdigest()
                    and datetime.now(timezone.utc) < bound.expires_at
                ),
            )

            class Port:
                async def send(self, delivery, *, recipient, content):
                    await current()
                    require(
                        delivery.purpose == "tenant_invitation"
                        and delivery.mode == "capture"
                        and delivery.run_id == configured.run_id
                    )
                    require(
                        str(delivery.request_id) == value["invitation_id"]
                        and delivery.tenant_id == active.tenant_id
                    )
                    require(recipient.get_secret_value() == value["customer"]["recipient"])
                    bound = CaptureBinding(
                        run_id=delivery.run_id,
                        actor_id=admin.id,
                        tenant_id=active.tenant_id,
                        recipient_ref=delivery.recipient_ref,
                        purpose="tenant_invitation",
                        attempt_id=delivery.attempt_id,
                        browser_binding=hashlib.sha256(
                            admin_lock.data["generation"].encode()
                        ).hexdigest(),
                        generation=uuid4(),
                        issued_at=delivery.issued_at,
                        expires_at=delivery.expires_at,
                    )
                    live["binding"] = bound
                    await inbox.register(bound, recipient=recipient, authority=authority)
                    await current()
                    return await inbox.delivery_port(bound, authority=authority).send(
                        delivery, recipient=recipient, content=content
                    )

            service = EnrollmentService(
                configured.master_key, configured.run_id, settings.app_origin, Port()
            )
            result = await service.deliver(factory, admin, active, UUID(value["invitation_id"]))
            require(result.outcome == "captured" and live["binding"] is not None)
            await current()
            message = await inbox.read(
                UUID(value["invitation_id"]),
                binding=live["binding"],
                authority=authority,
                consume=True,
            )
            await current()
            require(message.recipient.get_secret_value() == value["customer"]["recipient"])
            slug = next(
                t["slug"]
                for t in fixture_tenants(settings.instance_id)
                if t["id"] == value["tenant_id"]
            )
            prefix = settings.app_origin + "/join/" + slug + "#invitation="
            link = message.content.get_secret_value()
            require(link.startswith(prefix) and re.fullmatch(r"[a-f0-9]{64}", link[len(prefix) :]))
            captured_token = link[len(prefix) :]
    finally:
        live["current"] = False
        cleanup_failed = False
        for resource, operation in (
            (inbox, "capture"),
            (oidc, "identity"),
            (cache, "cache"),
            (engine, "database"),
        ):
            if resource is None:
                continue
            try:
                if operation == "capture":
                    await resource.close(authority=authority)
                elif operation == "identity":
                    await resource.close()
                elif operation == "cache":
                    await resource.aclose()
                else:
                    await resource.dispose()
            except Exception:
                cleanup_failed = True
        require(not cleanup_failed)
    require(captured_token is not None)
    # Dedicated owned-process IPC ONLY; parent never logs or persists this value.
    return {"ok": True, "invitation_token": captured_token, "capture_closed": True}


def main():
    try:
        raw = sys.stdin.buffer.read(16385)
        require(len(raw) <= 16384)

        def unique(pairs):
            result = {}
            for key, value in pairs:
                require(key not in result)
                result[key] = value
            return result

        command = json.loads(raw, object_pairs_hook=unique)
        result = asyncio.run(capture_invitation(command))
        sys.stdout.write(json.dumps(result, separators=(",", ":")))
    except Exception:
        sys.stderr.write("Owned customer enrollment fixture unavailable\n")
        raise SystemExit(1) from None


if __name__ == "__main__":
    main()
