# FastAPI foundation

P1-20 source adds the bounded local financial history/review/readiness API and
ADR-022 read-only recipient projections. Existing grant/consent/membership proofs
remain authoritative; source Owner APIs do not gain an Accountant bypass.
See [financial browser contracts](../../docs/architecture/FINANCIAL_BROWSER.md).
Source verification and runtime deployment remain separate.

CR-0001 current source adds active browser tenant sessions and generation-bound
metadata. P0-06 workspace routes require verified tenant/browser generation and
Owner permission.0007 replaces financial writers/repositories with verified
tenant scope, explicit namespace and cookie/session-generation/CSRF enforcement.
Independent07 acceptance remains pending; Historical modules/migrations remain preserved. Shared07 runtime is
unchanged. Use isolated tests, never deploy this partial stack. See
[session contract](../../docs/api/TENANTS.md).

Python3.12 package `fincopilot-api` uses the shared root uv workspace/lock.
Factory: `fincopilot_api.app.create_app`. The actual API provides liveness,
bounded readiness, sanitized errors/request IDs, hosted OIDC identity and protected
routes, encrypted BFF sessions and guarded Alembic migrations. P0-06 adds Owner
workspaces, service/source policies and RLS. P0-07 adds exact financial types,
scoped reads, atomic splits and separate classifications. See
[financial contracts](../../docs/api/FINANCIAL_DOMAIN.md),
[identity](../../docs/development/IDENTITY.md) and
[workspace contracts](../../docs/api/WORKSPACES.md).

Use the [backend runbook](../../docs/development/BACKEND.md) and
[API contracts](../../docs/api/CONVENTIONS.md). Runtime and migration identities
are separate. Sessions never commit in dependency teardown; explicit transaction
blocks must finish before success is returned. API/DB tests use isolated real
PostgreSQL, not SQLite or a reset of the live development database.

Authoritative exact financial logic lives in the Python financial-domain package.
Source ingestion is an internal synthetic-only repository seam; no live bank,
financial aggregates, matching, tax engine or source-write HTTP API is available.

P0-13 adds [private technical observability](../../docs/development/OBSERVABILITY.md)
and the [telemetry field/access contract](../../docs/security/TELEMETRY.md).
It preserves the public API/OpenAPI contract: the optional metrics listener is
separate and has no published Compose port or tenant/customer route.

CR-0001 P0-03 adds verified organization context and safe metadata alongside the preserved legacy workspace/financial boundary. See [tenant foundation](../../docs/development/TENANT_FOUNDATION.md). This partial stack is isolated-test only; no shared DB migration or live image replacement yet.

P1-14 adds the bounded internal `balance_sync.synchronize` service and independent
balance-source selection. See [balance semantics and freshness](../../docs/architecture/BALANCE_SYNCHRONIZATION.md)
for exact signs, replay, time provenance, synthetic/Sandbox limits and migration
ordering. Balance history exposes additive source/time metadata; no scheduled
fetcher or public financial write API is activated by this step.
