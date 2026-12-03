# Financial API — P0-07

**CR-0001 current-source availability:** P0-05 now binds explicit browser tenant
sessions/generations and06 workspace permissions. Financial HTTP authenticates then
returns501 until07;0006 revokes EXECUTE on all six old runtime financial writers.
No admin/flag bypass. The contract below preserves
the original07 runtime/modules, which remain deployed unchanged. See the
[current tenant/session contract](TENANTS.md).

Generated [OpenAPI](openapi.json) and `packages/api-client/src/schema.d.ts` are the
contract. Regenerate with `make generate-api-client`; `make check-api-client` detects
drift without contacting an identity provider or database.

All routes require existing authenticated identity and fresh Owner scope. Query
`mode=workspace&workspace_id=<uuid>` selects one workspace; `mode=unified` resolves
all authorized workspaces, optionally narrowed with repeated `workspace_id`. Foreign
or unsupported access fails closed, without revealing source existence. Lists accept
`limit` 1–100 and `offset` 0–10000. Default mode requires one workspace ID.

| Method/path under `/api/v1` | Result |
|---|---|
| GET `/accounts` | Bounded source-scoped accounts |
| GET `/accounts/{id}` | Account metadata, independent ownership/usage |
| GET `/accounts/{id}/balances` | Observations with nullable money/time and separate credit fields |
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
