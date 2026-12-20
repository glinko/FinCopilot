"""Explicit owned-fixture import actions; never mounted by the product app.

The human request retains genuine BFF/Owner authority. Only transaction pages use
the separate restricted worker login. No broker, Profile creation or identity
construction is supplied by this carrier. All provider material stays private.
"""

import asyncio
import hashlib
import json
import os
import re
import secrets
import stat
import sys
import time
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit
from uuid import UUID

PREFIX = "/api/__owned/p225/import"
MAX_BYTES = 32768
MAX_PAGES = 20
MAX_ROWS = 2000
MAX_MX_PAGES = MAX_ROWS // 25  # fixed BANK_TRANSACTIONS page size
MAX_SECONDS = 120
MAX_LIFETIME = 600


class ImportUnavailable(Exception):
    def __init__(self):
        super().__init__("Owned Sandbox import unavailable")


class ImportInterrupted(ImportUnavailable):
    def __init__(self, reason):
        super().__init__()
        self.reason = reason


def require(value):
    if not value:
        raise ImportUnavailable() from None


def helper_failure_diagnostic(operation, error):
    """Private fixed-enum diagnostics; no exception text, input or SQL material."""
    from pydantic import ValidationError
    from sqlalchemy.exc import DBAPIError

    require(operation in {"html", "script", "initial", "replay", "status"})
    category, state = "unexpected", None
    if isinstance(error, DBAPIError):
        category = "DBAPIError"
        candidate = getattr(error.orig, "sqlstate", None)
        if type(candidate) is str and candidate in {
            "08001",
            "08003",
            "08006",
            "21000",
            "23503",
            "23505",
            "23514",
            "25P02",
            "40001",
            "42501",
            "42703",
            "42883",
            "42P01",
            "55P03",
            "57014",
        }:
            state = candidate
    elif isinstance(error, ValidationError):
        category = "model_validation"
    source = os.path.normcase(os.path.abspath(__file__))
    trace, lines = BaseException.__getattribute__(error, "__traceback__"), []
    for _ in range(64):
        if trace is None:
            break
        if os.path.normcase(os.path.abspath(trace.tb_frame.f_code.co_filename)) == source:
            line = trace.tb_lineno
            if type(line) is int and 1 <= line <= 100000 and line not in lines:
                lines = [*lines, line][-4:]
        trace = trace.tb_next
    return {
        "event": "owned_import_failure",
        "operation": operation,
        "category": category,
        "sqlstate": state,
        "source": "quiltt-hosted-import.py",
        "lines": lines,
    }


def print_helper_failure(operation, error):
    try:
        print(json.dumps(helper_failure_diagnostic(operation, error), sort_keys=True), flush=True)
    except Exception:
        pass  # A failed diagnostic must never mask or authorize the failed action.


def identifier(value):
    try:
        require(type(value) is str and str(UUID(value)) == value)
        return UUID(value)
    except Exception:
        raise ImportUnavailable() from None


def unique(pairs):
    value = {}
    for key, item in pairs:
        require(key not in value)
        value[key] = item
    return value


def invalid_constant(_value):
    raise ImportUnavailable()


def validate_control(value, expected_nonce, *, now=None):
    """Pure intake; no credential/network/file operation or reflected errors."""
    try:
        require(type(expected_nonce) is str and re.fullmatch(r"[a-f0-9]{32}", expected_nonce))
        names = {
            "schema_version",
            "nonce",
            "tenant_id",
            "actor_id",
            "workspace_id",
            "configuration_id",
            "context_id",
            "profile_id",
            "remote_profile_uuid",
            "external_profile_id",
            "binding_id",
            "worker_principal_id",
            "request_id",
            "replay_request_id",
            "provider",
            "environment_id",
            "cursor_key",
            "worker_database_url",
            "expires_at",
        }
        require(type(value) is dict and set(value) == names)
        require(type(value["schema_version"]) is int and value["schema_version"] == 1)
        require(value["nonce"] == expected_nonce)
        for name in names - {
            "schema_version",
            "nonce",
            "external_profile_id",
            "provider",
            "environment_id",
            "cursor_key",
            "worker_database_url",
            "expires_at",
        }:
            identifier(value[name])
        require(value["request_id"] != value["replay_request_id"])
        for name, pattern in (
            ("external_profile_id", r"p_[A-Za-z0-9]{1,120}"),
            ("environment_id", r"env_[A-Za-z0-9]{1,100}"),
            ("cursor_key", r"[a-f0-9]{64}"),
        ):
            require(type(value[name]) is str and re.fullmatch(pattern, value[name]))
        provider = value["provider"]
        require(type(provider) is dict)
        fields = {
            "reference",
            "api_key",
            "environment",
            "api_version",
            "expected_connectivity_origin",
        }
        require(provider["environment"] == "sandbox" and provider["api_version"] == "2026-04-01")
        origin = provider["expected_connectivity_origin"]
        if origin in ("MX", "FINICITY"):
            from fincopilot_api.providers.quiltt import QuilttConfig

            fields.add("reviewed_sandbox")
            QuilttConfig.model_validate(provider).require_reviewed_scope(
                UUID(value["tenant_id"]),
                value["environment_id"],
                configuration_id=UUID(value["configuration_id"]),
            )
        else:
            require(origin == "PLAID")
        require(set(provider) == fields)
        require(
            type(provider["reference"]) is str
            and re.fullmatch(r"[a-z][a-z0-9_-]{0,62}", provider["reference"])
        )
        require(
            type(provider["api_key"]) is str
            and 22 <= len(provider["api_key"]) <= 4096
            and re.fullmatch(r"[!-~]+", provider["api_key"])
        )
        require(type(value["worker_database_url"]) is str)
        url = urlsplit(value["worker_database_url"])
        require(
            url.scheme == "postgresql+psycopg"
            and url.username == "fincopilot_worker"
            and url.hostname == "postgres"
            and url.port in (None, 5432)
            and url.path == "/fincopilot_demo"
            and not url.query
            and not url.fragment
            and re.fullmatch(r"[a-f0-9]{64}", url.password or "")
        )
        now = time.time() if now is None else now
        require(
            type(value["expires_at"]) is int and now < value["expires_at"] <= now + MAX_LIFETIME
        )
        # Return a deep JSON copy; subsequent caller mutation cannot change pins.
        return json.loads(
            json.dumps(value), object_pairs_hook=unique, parse_constant=invalid_constant
        )
    except Exception:
        raise ImportUnavailable() from None


def load_control(path, expected_nonce):
    """Only an existing private POSIX file; absence never authorizes discovery."""
    descriptor = None
    try:
        path = Path(path)
        require(hasattr(os, "O_NOFOLLOW") and path.is_absolute() and ".." not in path.parts)
        require(path.name == "quiltt-import.private.json" and not path.is_symlink())
        descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW)
        info = os.fstat(descriptor)
        require(
            stat.S_ISREG(info.st_mode)
            and info.st_nlink == 1
            and stat.S_IMODE(info.st_mode) == 0o600
            and info.st_uid in {0, os.geteuid()}
            and info.st_size <= MAX_BYTES
        )
        with os.fdopen(descriptor, "rb", closefd=False) as stream:
            raw = stream.read(MAX_BYTES + 1)
        require(len(raw) <= MAX_BYTES)
        fields = (
            "st_dev",
            "st_ino",
            "st_size",
            "st_mode",
            "st_uid",
            "st_nlink",
            "st_mtime_ns",
            "st_ctime_ns",
        )
        after = os.fstat(descriptor)
        require(
            tuple(getattr(info, key) for key in fields)
            == tuple(getattr(after, key) for key in fields)
        )
        current = path.lstat()
        require(
            not stat.S_ISLNK(current.st_mode)
            and tuple(getattr(info, key) for key in fields)
            == tuple(getattr(current, key) for key in fields)
        )
        value = json.loads(raw, object_pairs_hook=unique, parse_constant=invalid_constant)
        return validate_control(value, expected_nonce), hashlib.sha256(raw).digest()
    except Exception:
        raise ImportUnavailable() from None
    finally:
        if descriptor is not None:
            try:
                os.close(descriptor)
            except OSError:
                raise ImportUnavailable() from None


def environment(settings, expected_nonce):
    require(type(expected_nonce) is str and re.fullmatch(r"[a-f0-9]{32}", expected_nonce))
    require(
        settings.app_env == "development"
        and settings.data_mode == "synthetic"
        and settings.instance_id == expected_nonce
        and settings.app_origin == "http://localhost:13000"
    )
    require(
        os.environ.get("FINCOPILOT_OWNED_QUILTT_IMPORT") == expected_nonce
        and os.environ.get("FINCOPILOT_INSTANCE_ID") == expected_nonce
        and os.environ.get("FINCOPILOT_APP_ENV") == "development"
        and os.environ.get("FINCOPILOT_DATA_MODE") == "synthetic"
    )


def runtime(config):
    from fincopilot_api.providers.quiltt import QuilttConfig
    from fincopilot_api.providers.sync_runtime import SyncRuntime, SyncSource
    from pydantic import SecretStr

    return SyncRuntime(
        cursor_key=SecretStr(config["cursor_key"]),
        sources=(
            SyncSource(
                tenant_id=config["tenant_id"],
                binding_id=config["binding_id"],
                environment_id=config["environment_id"],
                provider=QuilttConfig.model_validate(config["provider"]),
            ),
        ),
    )


def check_claim(claim, config):
    require(
        (claim.tenant, claim.binding, claim.workspace, claim.profile_uuid)
        == (
            UUID(config["tenant_id"]),
            UUID(config["binding_id"]),
            UUID(config["workspace_id"]),
            UUID(config["remote_profile_uuid"]),
        )
    )
    require(
        (
            claim.adapter,
            claim.environment,
            claim.connectivity_origin,
            claim.configuration_ref,
            claim.profile_id,
        )
        == (
            "quiltt",
            "sandbox",
            config["provider"]["expected_connectivity_origin"].lower(),
            config["provider"]["reference"],
            config["external_profile_id"],
        )
    )


async def execute_import(
    control_path, expected_nonce, run_id, *, checkpoint=0, expected_digest=None
):
    """One fixed private DB-only delivery; no Celery/broker construction or claim."""
    from fincopilot_api.initial_sync import SyncHint, SyncTemporaryFailure, execute_page
    from fincopilot_api.settings import load_settings
    from fincopilot_api.worker.contracts import WorkerConfig
    from fincopilot_api.worker.store import database
    from sqlalchemy import text

    engine = None
    try:
        environment(load_settings(), expected_nonce)
        config, digest = load_control(control_path, expected_nonce)
        run = identifier(run_id)
        mx = config["provider"]["expected_connectivity_origin"] == "MX"
        require(type(checkpoint) is int and 0 <= checkpoint < MAX_MX_PAGES)
        require(not checkpoint or (mx and expected_digest is not None))
        if expected_digest is not None:
            require(digest.hex() == expected_digest)
        # WorkerConfig is shared with broker carriers. Its required broker field
        # is unused here, as in test_mock_scenarios.service; no broker is contacted.
        worker = WorkerConfig(
            "amqp://fincopilot:" + secrets.token_hex(32) + "@localhost:5672/fincopilot_demo",
            config["worker_database_url"],
            UUID(config["worker_principal_id"]),
            expected_nonce,
        )
        engine = database(worker)
        with engine.connect() as connection:
            row = connection.execute(
                text(
                    "SELECT current_user,rolsuper,rolbypassrls,rolcreatedb,rolcreaterole,rolreplication,rolinherit "
                    "FROM pg_roles WHERE rolname=current_user"
                )
            ).one()
            require(tuple(row) == ("fincopilot_worker", False, False, False, False, False, False))
        engine.dispose()
        engine = None
        source = runtime(config)
        hint = SyncHint(tenant_id=config["tenant_id"], run_id=run, kind="initial")

        @asynccontextmanager
        async def readers(claim):
            check_claim(claim, config)
            if mx:
                require(claim.id == run and claim.revision == checkpoint + pages)
                require((claim.cursor is not None) == (claim.revision > 0))
            async with source.reader(claim) as reader:
                yield reader

        def check_control():
            require(loop.time() < deadline)
            require(time.time() < config["expires_at"])
            require(load_control(control_path, expected_nonce)[1] == digest)

        pages, retried = 0, False
        loop = asyncio.get_running_loop()
        deadline = loop.time() + MAX_SECONDS
        # Space MX environment probes without skipping any checks or holding a lease.
        # This is a local fixture budget, not an asserted vendor quota.
        interval = 5 if mx else 0
        next_start = loop.time() + (interval if checkpoint else 0)
        async with asyncio.timeout_at(deadline):
            for attempt in range(1, MAX_PAGES + 1):
                check_control()
                if mx and checkpoint + pages >= MAX_MX_PAGES:
                    raise ImportInterrupted("page_limit")
                remaining = next_start - loop.time()
                if remaining > 0:
                    require(
                        next_start < deadline and time.time() + remaining < config["expires_at"]
                    )
                    await asyncio.sleep(remaining)
                    check_control()
                next_start = loop.time() + interval
                vault = source.vault()
                try:
                    result = await execute_page(worker, hint, vault, readers)
                except SyncTemporaryFailure as error:
                    # Reclaim the same durable run through the worker's lease and
                    # checkpoint checks. Failed calls consume the page budget.
                    delay = error.delay
                    require(type(delay) is int and delay > 0)
                    if (
                        retried
                        or attempt == MAX_PAGES
                        or loop.time() + delay >= deadline
                        or time.time() + delay >= config["expires_at"]
                    ):
                        raise ImportInterrupted(error.reason) from None
                    retried = True
                    await asyncio.sleep(delay)
                    continue
                require(result in {"more", "complete"})
                pages += 1
                if result == "complete":
                    check_control()
                    require(await execute_page(worker, hint, source.vault(), readers) == "idle")
                    return {
                        "phase": "complete",
                        "pages": pages,
                        "duplicate_delivery_idle": True,
                        "transport": "restricted_db_direct",
                        "broker_tested": False,
                    }
        if mx and checkpoint + pages < MAX_MX_PAGES:
            check_control()
            return {"phase": "paused", "pages": pages, "checkpoint": checkpoint + pages}
        raise ImportInterrupted("page_limit")
    except ImportInterrupted:
        raise
    except Exception:
        raise ImportUnavailable() from None
    finally:
        if engine is not None:
            engine.dispose()


def complete_receipt(state):
    """Return the counters for a nonempty read of all available provider pages."""
    if (
        state["stage"] == "complete"
        and state["available_pages_exhausted"] is True
        and all(
            type(state[key]) is int and 0 <= state[key] <= MAX_ROWS
            for key in ("pages", "accepted", "created", "issues")
        )
        and state["pages"] > 0
        and state["accepted"] > 0
        and state["created"] <= state["accepted"]
        and state["issues"] == 0
    ):
        return state["pages"], state["accepted"], state["created"]
    return None


class HostedImport:
    def __init__(self, app, control_path, nonce):
        self.app, self.path, self.nonce = app, Path(control_path), nonce
        self._digest = None
        self._runs = {}
        self._actions = {}
        self._baseline = None
        self._lock = asyncio.Lock()
        self._closed = False
        self._last_time = float("-inf")

    def __repr__(self):
        return "HostedImport(owned, private)"

    def config(self):
        require(not self._closed)
        environment(self.app.state.settings, self.nonce)
        now = time.time()
        require(now >= self._last_time)
        self._last_time = now
        value, digest = load_control(self.path, self.nonce)
        if self._digest is None:
            self._digest = digest
        require(digest == self._digest)
        return value

    async def guard(self, context, config):
        from fincopilot_api import balance_sync
        from sqlalchemy import text

        context.require_scope(context.scope)
        require(
            context.scope.user_id == UUID(config["actor_id"])
            and context.scope.tenant_id == UUID(config["tenant_id"])
        )
        guard = (
            await context.session.execute(
                text(
                    "SELECT environment,data_mode,project,instance_id FROM infra.environment_guard"
                )
            )
        ).one()
        require(tuple(guard) == ("development", "synthetic", "fincopilot-dev", self.nonce))
        profile = await context.session.scalar(
            text("SELECT app.profile_resolve(:context,:workspace)"),
            {"context": UUID(config["context_id"]), "workspace": UUID(config["workspace_id"])},
        )
        require(type(profile) is dict and profile.get("state") == "active")
        for field, expected in {
            "id": config["context_id"],
            "tenant_id": config["tenant_id"],
            "actor_user_id": config["actor_id"],
            "configuration_id": config["configuration_id"],
            "profile_id": config["profile_id"],
            "remote_uuid": config["remote_profile_uuid"],
            "external_id": config["external_profile_id"],
            "adapter": "quiltt",
            "environment": "sandbox",
            "configuration_ref": config["provider"]["reference"],
        }.items():
            require(str(profile.get(field)) == expected)
        identity = await context.session.scalar(
            text(
                "SELECT b.id FROM app.provider_source_bindings b "
                "WHERE b.tenant_id=:tenant AND b.id=:binding AND b.configuration_id=:configuration "
                "AND b.workspace_id=:workspace AND b.profile_id=:profile AND b.status='verified' "
                "AND b.connectivity_origin=:origin"
            ),
            {
                "tenant": UUID(config["tenant_id"]),
                "binding": UUID(config["binding_id"]),
                "configuration": UUID(config["configuration_id"]),
                "workspace": UUID(config["workspace_id"]),
                "profile": UUID(config["profile_id"]),
                "origin": config["provider"]["expected_connectivity_origin"].lower(),
            },
        )
        require(identity == UUID(config["binding_id"]))
        scope = await balance_sync.prepare(context, UUID(config["binding_id"]))
        require(
            (
                scope.adapter,
                scope.environment,
                scope.connectivity_origin,
                scope.configuration_ref,
                scope.profile_id,
            )
            == (
                "quiltt",
                "sandbox",
                config["provider"]["expected_connectivity_origin"].lower(),
                config["provider"]["reference"],
                config["external_profile_id"],
            )
        )
        return scope

    async def action(self, request, principal, pass_number):
        from fincopilot_api import balance_sync, initial_sync
        from fincopilot_api.browser_tenants import browser_tenant_transaction
        from fincopilot_api.provider_usage import OwnerMeter, metered
        from sqlalchemy import text

        require(type(pass_number) is int and pass_number in (1, 2))
        config = self.config()
        require(principal.id == UUID(config["actor_id"]))
        tenant, binding = UUID(config["tenant_id"]), UUID(config["binding_id"])
        async with self._lock:
            async with browser_tenant_transaction(request, principal, tenant) as context:
                scope = await self.guard(context, config)
                if pass_number in self._actions:
                    require(self._actions[pass_number] == "scheduled")
                    return {"phase": "already_scheduled", "pass": pass_number}
                if pass_number == 2:
                    require(self._baseline is not None and 1 in self._runs)
                    first = await initial_sync.status(context, self._runs[1])
                    require(complete_receipt(first) == self._baseline[2])
                self._actions[pass_number] = "unknown"
                # Durable acquisition fence: a previous API process may have
                # committed schedule but lost its balance outcome. Never reacquire.
                prior = await context.session.scalar(
                    text(
                        "SELECT EXISTS(SELECT 1 FROM app.sync_runs WHERE tenant_id=:tenant "
                        "AND binding_id=:binding AND idempotency_key=:key)"
                    ),
                    {
                        "tenant": tenant,
                        "binding": binding,
                        "key": UUID(
                            config["request_id" if pass_number == 1 else "replay_request_id"]
                        ),
                    },
                )
                require(prior is False)
                require(
                    (
                        scope.tenant,
                        scope.binding,
                        scope.profile_id,
                        scope.connectivity_origin,
                        scope.adapter,
                        scope.environment,
                        scope.configuration_ref,
                    )
                    == (
                        tenant,
                        binding,
                        config["external_profile_id"],
                        config["provider"]["expected_connectivity_origin"].lower(),
                        "quiltt",
                        "sandbox",
                        config["provider"]["reference"],
                    )
                )
                run = await initial_sync.schedule(
                    context,
                    binding,
                    UUID(config["worker_principal_id"]),
                    "initial",
                    UUID(config["request_id" if pass_number == 1 else "replay_request_id"]),
                )

                async def current(proof_context):
                    await self.guard(proof_context, config)
                    require(
                        (await balance_sync.prepare(proof_context, binding)).proof == scope.proof
                    )

                meter = await OwnerMeter.for_binding(
                    context, request.app.state.sessions, principal, binding, current
                )
            self._runs[pass_number] = run
            async with asyncio.timeout(MAX_SECONDS):
                with metered(meter):
                    async with runtime(config).balance_reader(scope) as reader:
                        rows = await reader.fetch(scope)
            self.config()
            async with browser_tenant_transaction(request, principal, tenant) as context:
                await self.guard(context, config)
                observations = await balance_sync.commit(
                    context, scope, rows, datetime.now(timezone.utc)
                )
            self._actions[pass_number] = "scheduled"
            return {
                "phase": "scheduled",
                "pass": pass_number,
                "balance_observations": len(observations),
            }

    async def status(self, request, principal):
        from fincopilot_api import initial_sync
        from fincopilot_api.browser_tenants import browser_tenant_transaction
        from sqlalchemy import text

        config = self.config()
        require(principal.id == UUID(config["actor_id"]))
        async with self._lock:
            async with browser_tenant_transaction(
                request, principal, UUID(config["tenant_id"])
            ) as context:
                await self.guard(context, config)
                results = []
                for number, run in sorted(self._runs.items()):
                    state = await initial_sync.status(context, run)
                    require(
                        state["stage"] in {"pending", "running", "complete", "failed", "cancelled"}
                    )
                    for key in ("pages", "accepted", "created", "issues"):
                        require(type(state[key]) is int and 0 <= state[key] <= MAX_ROWS)
                    require(type(state["available_pages_exhausted"]) is bool)
                    results.append(
                        {
                            "pass": number,
                            "stage": state["stage"],
                            **{
                                key: state[key]
                                for key in (
                                    "pages",
                                    "accepted",
                                    "created",
                                    "issues",
                                    "available_pages_exhausted",
                                )
                            },
                        }
                    )
                # Keep one statement snapshot. Bound RLS-visible headers first, then
                # probe each current version by workspace, transaction and revision.
                # OFFSET 0 prevents flattening the indexed lateral lookup.
                # One server cursor keeps a single statement snapshot. Avoid a blocking
                # database sort before the first batch. Sort only the bounded result below.
                stream = await context.session.stream(
                    text("""
                            WITH verified_accounts AS MATERIALIZED (
                                SELECT account_id FROM app.account_external_refs
                                WHERE tenant_id=:tenant AND workspace_id=:workspace
                                  AND binding_id=:binding
                            ), headers AS MATERIALIZED (
                                SELECT t.id,t.tenant_id,t.source_workspace_id,t.source_revision
                                FROM app.transactions t
                                WHERE t.tenant_id=:tenant AND t.source_workspace_id=:workspace
                                  AND t.account_id IN (
                                      SELECT account_id FROM verified_accounts
                                  )
                                LIMIT :limit
                            )
                            SELECT t.id,t.source_revision,v.amount_minor,v.source_amount_minor,
                                   v.source_sign,v.currency,v.currency_exponent,v.transaction_date,
                                   v.status,v.merchant_name,v.provider_category
                            FROM headers t LEFT JOIN LATERAL (
                                SELECT v.amount_minor,v.source_amount_minor,v.source_sign,
                                       v.currency,v.currency_exponent,v.transaction_date,v.status,
                                       v.merchant_name,v.provider_category
                                FROM app.transaction_versions v
                                WHERE v.tenant_id=t.tenant_id
                                  AND v.source_workspace_id=t.source_workspace_id
                                  AND v.transaction_id=t.id AND v.revision=t.source_revision
                                OFFSET 0
                            ) v ON true
                        """).execution_options(yield_per=64),
                    {
                        "tenant": UUID(config["tenant_id"]),
                        "workspace": UUID(config["workspace_id"]),
                        "binding": UUID(config["binding_id"]),
                        "limit": MAX_ROWS + 1,
                    },
                )
                try:
                    rows = [row async for row in stream]
                finally:
                    await stream.close()
                rows.sort(key=lambda row: row[0])
                # amount_minor is NOT NULL. A missing/hidden current revision
                # invalidates the entire receipt instead of shortening the read.
                require(len(rows) <= MAX_ROWS and all(row[2] is not None for row in rows))
                fingerprint = hashlib.sha256(
                    json.dumps([tuple(row) for row in rows], default=str).encode()
                ).digest()
                first = next((row for row in results if row["pass"] == 1), None)
                second = next((row for row in results if row["pass"] == 2), None)
                receipt = complete_receipt(first) if first else None
                # The worker can finish after its schedule commits even when the
                # separate balance read failed. Keep those runs visible for
                # reconciliation, but never use them as successful import evidence.
                if (
                    receipt is not None
                    and rows
                    and self._actions.get(1) == "scheduled"
                    and self._baseline is None
                    and second is None
                ):
                    self._baseline = fingerprint, len(rows), receipt
                # Omitted source rows leave history intact. An unchanged local
                # fingerprint alone therefore cannot establish a full replay.
                unchanged = bool(
                    receipt is not None
                    and self._baseline == (fingerprint, len(rows), receipt)
                    and second
                    and self._actions.get(2) == "scheduled"
                    and complete_receipt(second) is not None
                    and second["created"] == 0
                    and second["accepted"] == first["accepted"]
                )
                return {
                    "phase": "observed",
                    "runs": results,
                    "canonical_count": len(rows),
                    "canonical_second_read_unchanged": unchanged,
                    "broker_tested": False,
                }

    async def close(self):
        # Stop new actions and prevent an in-flight balance read from committing
        # through its fresh config check. Parent separately stops/revokes the
        # restricted worker and source before upstream cleanup; this is local.
        self._closed = True
        async with self._lock:
            self._runs.clear()
            self._actions.clear()
            self._baseline = None
            self._digest = None


HTML = """<!doctype html><html lang="en"><meta charset="utf-8"><title>Owned Sandbox import</title>
<h1>Owned Sandbox import test</h1><p>Isolated synthetic test carrier. This is not the product import interface.</p>
<p>Import transactions and balance observations for the connected accounts in your owned workspace.</p>
<button id="initial">Import Sandbox transactions</button><button id="replay">Read the same Sandbox source again</button>
<button id="status">Check import status</button><pre id="result" role="status"></pre>
<script src="/api/__owned/p225/import/client.js" defer></script></html>"""
JAVASCRIPT = """'use strict';
const base='/api/__owned/p225/import'; let busy=false;
async function action(kind){if(busy)return;busy=true;const out=document.getElementById('result');
try{const session=await fetch('/api/auth/session',{credentials:'same-origin',cache:'no-store',redirect:'error'});
if(session.status!==200)throw 0;const s=await session.json();if(!s.active_tenant)throw 0;
const headers={'X-Tenant-ID':s.active_tenant.tenant_id,'X-Session-Generation':s.session_generation};
if(kind!=='status'){headers['X-CSRF-Token']=s.csrf_token;headers['Content-Type']='application/json';}
const r=await fetch(base+'/'+kind,{method:kind==='status'?'GET':'POST',headers,credentials:'same-origin',cache:'no-store',redirect:'error',...(kind==='status'?{}:{body:'{}'})});
if(r.status!==200)throw 0;out.textContent=JSON.stringify(await r.json());
}catch{out.textContent='Import outcome unavailable. Do not blindly retry; reconcile this owned run.';}finally{busy=false;}}
for(const kind of ['initial','replay','status'])document.getElementById(kind).addEventListener('click',()=>action(kind));
"""


def install(app, *, control_path, expected_nonce):
    """Explicit standalone-fixture opt-in only; the product never imports this."""
    from fastapi import Depends, HTTPException, Request
    from fastapi.responses import HTMLResponse, JSONResponse, Response
    from fincopilot_api.browser_tenants import locked_session, revalidate
    from fincopilot_api.identity import Principal
    from fincopilot_api.sessions import require_principal
    from fincopilot_api.tenancy import tenant_context

    environment(app.state.settings, expected_nonce)
    require(not any(getattr(route, "path", "").startswith(PREFIX) for route in app.routes))
    controller = HostedImport(app, control_path, expected_nonce)
    headers = {
        "Cache-Control": "no-store",
        "Content-Security-Policy": "default-src 'none'; script-src 'self'; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'",
    }

    async def page_guard(request, principal):
        config = controller.config()
        require(principal.id == UUID(config["actor_id"]))
        async with locked_session(request, principal) as locked:
            active = await revalidate(locked, principal)
            require(active is not None and active.tenant_id == UUID(config["tenant_id"]))
            async with tenant_context(locked.database, principal, active.tenant_id) as context:
                await controller.guard(context, config)

    @app.get(PREFIX, include_in_schema=False)
    async def helper(request: Request, principal: Principal = Depends(require_principal)):
        try:
            await page_guard(request, principal)
            return HTMLResponse(HTML, headers=headers)
        except ImportUnavailable:
            raise HTTPException(404) from None
        except HTTPException:
            raise
        except Exception as error:
            print_helper_failure("html", error)
            raise HTTPException(500) from None

    @app.get(PREFIX + "/client.js", include_in_schema=False)
    async def client(request: Request, principal: Principal = Depends(require_principal)):
        try:
            await page_guard(request, principal)
            return Response(JAVASCRIPT, media_type="application/javascript", headers=headers)
        except ImportUnavailable:
            raise HTTPException(404) from None
        except HTTPException:
            raise
        except Exception as error:
            print_helper_failure("script", error)
            raise HTTPException(500) from None

    async def perform(request, principal, number):
        try:
            require(request.headers.get("content-type", "").split(";", 1)[0] == "application/json")
            raw = bytearray()
            async for chunk in request.stream():
                raw.extend(chunk)
                require(len(raw) <= 128)
            require(
                json.loads(raw, object_pairs_hook=unique, parse_constant=invalid_constant) == {}
            )
            result = await controller.action(request, principal, number)
            return JSONResponse(result, headers={"Cache-Control": "no-store"})
        except ImportUnavailable:
            raise HTTPException(409) from None
        except HTTPException:
            raise
        except Exception as error:
            print_helper_failure("initial" if number == 1 else "replay", error)
            raise HTTPException(503) from None

    @app.post(PREFIX + "/initial", include_in_schema=False)
    async def initial(request: Request, principal: Principal = Depends(require_principal)):
        return await perform(request, principal, 1)

    @app.post(PREFIX + "/replay", include_in_schema=False)
    async def replay(request: Request, principal: Principal = Depends(require_principal)):
        return await perform(request, principal, 2)

    @app.get(PREFIX + "/status", include_in_schema=False)
    async def status(request: Request, principal: Principal = Depends(require_principal)):
        try:
            return JSONResponse(
                await controller.status(request, principal), headers={"Cache-Control": "no-store"}
            )
        except ImportUnavailable:
            raise HTTPException(404) from None
        except HTTPException:
            raise
        except Exception as error:
            print_helper_failure("status", error)
            raise HTTPException(503) from None

    return controller


def main():
    try:
        raw = sys.stdin.buffer.read(1025)
        require(len(raw) <= 1024)
        value = json.loads(raw, object_pairs_hook=unique, parse_constant=invalid_constant)
        require(type(value) is dict)
        if value.get("op") == "resume":
            require(set(value) == {"op", "run_id", "checkpoint", "digest"})
            require(type(value["checkpoint"]) is int and 0 < value["checkpoint"] < MAX_MX_PAGES)
            require(type(value["digest"]) is str and re.fullmatch("[a-f0-9]{64}", value["digest"]))
        else:
            require(set(value) == {"op", "run_id"} and value["op"] == "execute")
        result = asyncio.run(
            execute_import(
                Path(os.environ["FINCOPILOT_QUILTT_IMPORT_CONTROL_FILE"]),
                os.environ["FINCOPILOT_INSTANCE_ID"],
                value["run_id"],
                checkpoint=value.get("checkpoint", 0),
                expected_digest=value.get("digest"),
            )
        )
        print(json.dumps(result, sort_keys=True))
        return 0
    except ImportInterrupted as error:
        # The private command succeeded in identifying a stop, not a completed import.
        print(json.dumps({"phase": "operation_unconfirmed", "reason": error.reason}))
        return 0
    except Exception:
        print('{"phase":"operation_unconfirmed"}')
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
