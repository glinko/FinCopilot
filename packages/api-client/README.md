# Generated API client

`@fincopilot/api-client` exports a typed openapi-fetch client and declarations
generated from the actual [backend OpenAPI](../../docs/api/openapi.json).
Use `createApiClient({baseUrl})` with an explicitly configured origin. P0-05 uses
same-origin HttpOnly BFF cookies; never add persistent browser JWT storage.
No default production URL or credential exists.

Run `make generate-api-client` from the repository root to export and regenerate
offline, then `make check-api-client` and `make typecheck`. Both schema and
declaration drift are checked. Never edit generated declarations or invent API
types; `/users/me` requires authentication and returns the current internal
principal. P0-06 adds typed workspace CRUD/scope DTOs with independent Owner
authorization, cookie CSRF and conflict preconditions. Scope IDs are requests,
not grants. See [workspace API](../../docs/api/WORKSPACES.md).
P0-07 adds [financial reads/classification/allocation contracts](../../docs/api/FINANCIAL_DOMAIN.md).
Minor amounts and known confidence are exact strings; do not convert money to JS
Number. Nullable balances remain unknown; attribution is not a source grant.
The package uses the shared pnpm lockfile and pinned compatible TypeScript tools.

CR-0001 P0-03 adds typed own-tenant metadata/configuration reads. P0-04 consumes
these through strict runtime validators and a session-local versioned controller;
P0-05 adds generated browser-session generation/active-tenant DTOs and explicit
selection/clear. Settings requests carry selected tenant and session generation,
validated by the server. P0-06 workspace DTOs add tenant_id and every operation
requires cookie identity plus tenant/session generation; writes also fresh CSRF.
Financial integration remains07 work and its HTTP paths stay501. See
[tenant API](../../docs/api/TENANTS.md) and [frontend handoff](../../docs/development/FRONTEND.md).


P0-07 current financial DTOs include tenant_id; account/transaction/balance requests
require cookie-only selected-tenant and session-generation proofs, writes additionally
fresh CSRF/Origin. Bearer identity alone is not a financial service principal.
Generated headers describe selectors, never authorization. Large money remains
canonical strings. Financial ingestion/namespace management have no public HTTP API.
