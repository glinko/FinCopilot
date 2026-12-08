# Financial API — P0-07

Current extension: [P1-20 financial browser](../architecture/FINANCIAL_BROWSER.md)
adds bounded canonical history/filter/detail, protected category/purpose review and
explicit-policy local readiness under `/api/v1/financial`. Existing endpoints below
remain compatible. ADR-022 separately approves read/list `/api/v1/business-projections`
for existing narrow synthetic grants, without source access or sharing mutations;
its exact recipient contract is in the financial browser document above.
Foundational CR-0001 was [closed by the maintainer](../implementation/phase-00/CR-0001_CLOSURE.md);
the old draft checkpoint below is historical, not a current freeze or deployment claim.

**CR-0001 source work in progress:**0007 financial routes now use the verified
browser tenant transaction and06 Owner workspace scope. All requests require
cookie identity, exact X-Tenant-Id and current X-Session-Generation; writes require
fresh Origin/CSRF. Global bearer identity is not a financial service grant. The
new SQL writers require active tenant/membership and same-tenant source/target
Owner permission; connection creation additionally requires explicit active
mock/synthetic namespace.0007 tests/recovery and independent acceptance remain
in progress. Do not deploy/migrate this source into shared runtime. Its original
p007_0004 image/DB stays unchanged;08 and CR closure remain separately gated.

Generated [OpenAPI](openapi.json) and `packages/api-client/src/schema.d.ts` are the
contract. Regenerate with `make generate-api-client`; `make check-api-client` detects
drift without contacting an identity provider or database.

All routes require verified active browser tenant and fresh Owner scope. Response
Account/Transaction/Balance DTOs include authoritative tenant_id; client bodies
cannot assign tenant, actor, provider namespace or ownership. Query
`mode=workspace&workspace_id=<uuid>` selects one workspace; `mode=unified` resolves
all authorized workspaces, optionally narrowed with repeated `workspace_id`. Foreign
or unsupported access fails closed, without revealing source existence. Lists accept
`limit` 1–100 and `offset` 0–10000. Default mode requires one workspace ID.

| Method/path under `/api/v1` | Result |
|---|---|
| GET `/accounts` | Bounded source-scoped accounts |
| GET `/accounts/{id}` | Account metadata, independent ownership/usage |
| GET `/accounts/{id}/balances` | Observations with nullable money/time and separate credit fields |
| GET `/summary/cash` | Exact known cash observations, grouped by ownership and currency; coverage and freshness explicit |
| GET `/transactions` | Current source facts, status and decision generations |
| GET `/transactions/{id}` | Consistent current source plus effective classification and active split |
| POST `/transactions/{id}/allocations` | Atomically finalized exact set and updated detail |
| POST `/transactions/{id}/classification` | User-confirmed interpretation and updated detail |

Money is `{"amount_minor":"-120000","currency":"USD","currency_exponent":2}`.
Never parse amount strings into JS Number. Currency/exponent is explicit; USD/2 and
EUR/2 are supported. Confidence is an exact string or null, not an invented score.
Balance `available:null` means unknown, never zero. Observation time can be null;
recording time is actual local receipt. A debt balance is marked `balance_kind:debt`.

Allocation writes carry `source_revision`, `allocation_revision` and `entries` of
`workspace_id`, `purpose` and `amount`. Classification writes carry `source_revision`,
`classification_revision`, `purpose`, optional `category`, `economic_type` and
`tax_review_status`. Extra fields are rejected: clients cannot supply provenance,
confidence, model version, actor, source amount, roles or tax approval. Unsafe cookie
requests require the existing Origin/CSRF protection. Conflicts return409, invalid
financial constraints422, inaccessible sources404; authentication/CSRF remain401/403.

No source/account/connection import or balance-write HTTP route exists. Trusted mock
repositories are internal seams for later approved provider/demo work. No financial
UI, financial aggregates, tax decisions or seeded balances are added by this task.

## P0-15 integration candidate

`GET /summary/cash` uses the same verified tenant and Owner workspace scope as
the account list. It selects each unique canonical checking/savings account
once and its latest recorded balance observation. The response groups by
account ownership (`individual`, `joint`, `business`, `unknown`) and currency;
`known_current_minor` is a decimal string or null when no account has a current
observation; it never combines currencies or
ownership classes. `account_count` versus `valued_account_count` identifies
missing current balances; `observation_complete` and
`oldest_observed_at` identify missing or oldest observation times. Do not
interpret partial or stale values as spendable cash. Debt and available credit
are excluded. More than 10,000 cash accounts fails with 422 rather than
returning a silently truncated total.

`GET /api/v1/demo/profiles` returns the six existing synthetic generator keys
and display labels after active tenant verification. It carries no financial
records. `GET /api/v1/demo/current` returns only the active dataset ID (or
null) for the verified Owner/tenant, so the reset control survives refresh
without browser storage. It returns no source records, counts or balances.
`POST /api/v1/demo/activate` and `/reset` remain the existing scoped
synthetic lifecycle. See the [integration demo runbook](../development/INTEGRATION_DEMO.md).
## P1-14 balance observations

The balance-history response now includes source account/binding, selected-source
flag, retrieval time, provider timestamp source/precision and normalization rule.
Existing monetary fields retain exact minor-unit strings and null values. Cash
summary selects one authoritative observation by provider record time, preserving
ownership and currency groups; alternate source copies are never added together.
See [balance contract](../architecture/BALANCE_SYNCHRONIZATION.md). This is a
source change requiring `p114_0022`, not a claim about the deployed P1-10 runtime.

