# API foundation conventions

CR-0001 source now adds explicit BFF tenant selection/session generations and
requires them for settings and06 workspace operations, in addition to Owner rights.
0007 financial HTTP now requires the same verified tenant/browser proof plus
source permissions. Admin/feature metadata cannot bypass that boundary. The
table below preserves historical07 behavior; see [current contracts](TENANTS.md).
No shared migration/runtime replacement is performed.

Implemented through P0-07, synthetic development only. Hosted OIDC/BFF identity
is described in [identity](../development/IDENTITY.md). Financial schema/scoped
writes use [financial contracts](FINANCIAL_DOMAIN.md); provider consent remains
future work. No unauthenticated financial access.

## Routes and generated contract

| Endpoint | Implemented result |
|---|---|
| `GET /health` |200 `{"status":"healthy"}` without dependency I/O |
| `GET /ready` |200 `{"status":"ready"}` only with verified runtime DB guard/role/migration, Redis and valid cached/refreshed OIDC metadata/keys; otherwise sanitized503 |
| `GET /api/v1/meta` |Actual foundation version/capability metadata, no records or configuration |
| `GET /api/v1/users/me` |200 current UUID/optional verified email with validated cookie/access token;401 otherwise |
| `/api/v1/workspaces`, `/{workspace_id}`, `/scope` |Owner list/create/read/update and computed authorized scope; see [workspace API](WORKSPACES.md) |
| `/api/auth/*` |BFF login/callback/session/logout; exact contract in identity runbook |
| `/api/v1/accounts*`, `/api/v1/transactions*` |Scoped financial reads, user classifications and exact allocations; see [financial API](FINANCIAL_DOMAIN.md) |
| `GET /api/v1/openapi.json` |Actual generated OpenAPI schema |

Other future routes are absent and return404. Never replace unavailable identity,
bank, financial or workspace results with fabricated successful data. New
financial routes must be authenticated and authorized before registration, using
server-side object/list/aggregate scopes. Caller workspace IDs are not permission.
No Swagger/Redoc CDN pages or external documentation assets are enabled.

OpenAPI is generated from registered backend models/routes. Explicit operation
IDs are stable inputs for the generated TypeScript types. `make generate-api-client`
exports schema offline to [openapi.json](openapi.json), then generates
`packages/api-client/src/schema.d.ts` with pinned openapi-typescript. No service,
credential or network schema fetch is required once dependencies are installed.
`make check-api-client` independently compares current backend-to-JSON and
JSON-to-TypeScript contracts. TypeScript compilation checks real valid calls and
rejects nonexistent routes/wrong pagination types. Do not edit generated files.

The package exports `createApiClient({baseUrl})`, based on openapi-fetch. A caller
must explicitly configure its origin and later authentication. There is no
production URL, credential or fake financial response in the package. HTTP error
responses are typed separately from successful responses; transport failures
still require handling by the consuming application.

## Errors, request IDs and privacy

Application errors use:

```json
{"error":{"code":"not_ready","message":"Service is not ready.","request_id":"550e8400-e29b-41d4-a716-446655440000"}}
```

Codes/statuses are fixed:400 bad_request,401 unauthorized,403 forbidden,
404 not_found,405 method_not_allowed,422 validation_error,500 internal_error,
409 conflict,501 feature_unavailable,503 not_ready. Messages do not reflect exception details,
SQL, URLs, validation inputs, headers or body values. Request validation does not
include submitted values. Unknown HTTP exception statuses collapse to sanitized500.
Infrastructure/proxy errors outside the application and CORS preflight responses
may use their protocol-native format; clients must not assume all non-JSON
transport responses are application envelopes.

Each request receives a fresh server-generated UUIDv4 in `X-Request-ID`; the same
ID appears in error bodies. Caller-supplied IDs are ignored to prevent log/echo
injection. Responses have `Cache-Control: no-store` and `X-Content-Type-Options:
nosniff`. The error boundary logs only a static event and generated request ID,
without traceback, exception object, SQL, body, query, authorization or cookies.
Uvicorn access logs and SQL/driver diagnostics are disabled at the service CLI.
This is foundation-level redaction, not P0-13's complete observability design.

Only `http://localhost:13000` is currently allowed by CORS, with explicit GET/POST/PATCH,
Authorization, Content-Type and X-CSRF-Token support, no wildcard or cross-origin cookie mode.
The request ID is exposed to that origin. New origins/methods/session credentials
must be reviewed with their owning flow; never weaken CORS to resolve a failing
request. CORS is not authentication. The API has only loopback host access through
the development gateway/SSH tunnel, and trusts no forwarded proxy identity header.

## Pagination, timestamps and exact values

Offset pagination currently defines `limit` default50, minimum1, maximum100;
`offset` default0, minimum0, maximum10000. Out-of-range/unknown parameters are
rejected with422. This bounds requests; future list queries must also have stable
ordering, authorization and appropriate indexed/cursor pagination for their
dataset. No totals, balances, record pages or financial aggregates exist yet.

`ExactAmount` is a transport utility for decimal **strings**, never JSON numbers
or JavaScript floats. It rejects numeric/bool inputs, exponent strings,
non-finite values, whitespace and ambiguous leading zeros. It preserves exact
precision without rounding or assuming a currency's scale. Internal `Decimal`
values serialize with fixed-point formatting. The owning P0-07 domain must define
currency validity, precision/rounding, signs, conversion and financial invariants;
do not aggregate currencies or create a competing TypeScript calculation engine.

`UtcDatetime` requires explicit timezone-aware ISO timestamps and normalizes
output to UTC with `Z`; naive datetimes and numeric epochs are rejected. Business
dates such as a statement date are dates, not implicit midnight UTC instants.
Later domain contracts must preserve provider/source timezone and date semantics.

## Persistence, readiness and transactions

Runtime uses only `fincopilot_app`. Its settings reject non-development/non-synthetic
environments, unexpected database host/name/driver/identity/query options,
missing generated passwords, unsafe cache URLs and wildcard CORS. Validation
fails with a generic CLI error before a listener is started. Secret URLs use
masked types and never appear in diagnostics. Actual `.env` is read only by the
guarded operator tooling; the application does not auto-load dotenv.

SQLAlchemy uses asynchronous psycopg, pool size3/no overflow, a bounded pool
wait and connection/statement/lock/idle-transaction timeouts. Connections use
UTC. A session belongs to one request/task; never share one AsyncSession across
concurrent tasks. `get_session`/`session_scope` close and roll back uncommitted
work. Services must explicitly enter `async with session.begin()` and finish
commit **before** returning successful data. Dependency teardown never commits.
Queries bind values; identifiers must be static or separately validated.

`/ready` checks PostgreSQL's environment/instance guard, non-superuser/non-bypass
runtime identity, installed migration head, authenticated Redis PING and OIDC
metadata/signing-key cache readiness within
one configured timeout (default2s, allowed0.5–5s). Failure cancels its concurrent
checks and reveals no dependency names or credentials. Broker is not a current
API dependency; its future integration must update readiness honestly.
Liveness makes no connection and remains successful when dependencies fail.
Docker's API health check is liveness; it does not assert migrated readiness.

Alembic runs only with the distinct migration role and verified target/role,
under a bounded transaction-scoped advisory lock. Its baseline records migration
metadata and removes runtime DML rights on `app.alembic_version`. P0-05 adds the
identity users table; P0-06 adds RLS-protected tenant tables. P0-07 adds the
[financial schema and safe-money API](FINANCIAL_DOMAIN.md). Future schemas require reviewed migrations with
upgrade/recovery evidence. No generic reset, schema deletion or production
migration command is provided.

Primary implementation references: [FastAPI composition](https://fastapi.tiangolo.com/tutorial/bigger-applications/),
[SQLAlchemy async sessions](https://docs.sqlalchemy.org/en/21/orm/extensions/asyncio.html),
[Alembic](https://alembic.sqlalchemy.org/en/latest/tutorial.html),
[Pydantic settings](https://docs.pydantic.dev/latest/concepts/pydantic_settings/),
[OpenAPI TypeScript](https://openapi-ts.dev/cli),
[openapi-fetch](https://openapi-ts.dev/openapi-fetch/).

CR-0001 P0-03 adds authenticated `/api/v1/tenants` and `/api/v1/tenants/{tenant_id}/settings` metadata reads. See [tenant contracts](TENANTS.md). These do not declare legacy financial endpoints tenant-aware; active sessions/workspaces are now connected through05/06; financial source implementation is now under07 review gates.


## P1-10 provider-authenticated receiver

`POST /webhooks/v1/quiltt/{endpoint_id}` is a default-off raw-body route with
subscription-specific verification, separate from browser/OIDC financial access.
Its OpenAPI header/body contract documents the wire shape; implementation verifies
bytes before parsing instead of allowing request-model decoding first. A204 means
the whole minimized scoped batch committed, never imported facts or complete
history. [Webhook security](../security/WEBHOOK_SECURITY.md) defines exact errors,
limits, resolution and enablement; actual generated JSON/TypeScript include the
additive route. No production/public subscription or direct Plaid endpoint exists.
