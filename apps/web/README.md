# Next.js preview

P1-20 source adds canonical account/history/review/quality views and approved
read-only `/business-shares` pages for existing narrow grants. Recipient pages
require tenant/session scope without requiring ownership of a source workspace.
Grant/revoke/enrollment remain internal; privacy export/erasure remains P1-21.
See [financial browser contracts](../../docs/architecture/FINANCIAL_BROWSER.md).
The actual OIDC harness covers both Owner and recipient flows on synthetic data.

P0-05 source connects the Organization chooser to explicit CSRF-protected server
selection and generation-bound settings reads. Only a previously explicit server
selection may resume on reload. P0-06 reconnects Owner workspace forms/selector
through tenant+session-generation proof; finance remains gated.
Use `python3 scripts/verify-tenant-identity.py` for actual isolated hosted identity
and `verify-tenant-frontend.py` for synthetic UI contracts; neither deploys this
partial stack to the shared runtime. Earlier04 metadata-only wording is historical.

CR-0001 P0-04 source adds a safe organization metadata chooser and two themes,
with no implicit selection or flag-derived permission. Historical global workspace
forms below are now adapted by06, with tenant-bound state/drafts and fresh CSRF.
Feature metadata never authorizes foreign workspace or financial data. The shared
P0-07 runtime is unchanged: do not deploy this partial stack. Use
`python3 scripts/verify-tenant-frontend.py` from root for an isolated synthetic
contract preview; it does not prove hosted authentication or financial isolation.

P0-04 implements the responsive synthetic-only route shell, using the root pnpm
workspace/lock, shared `@fincopilot/ui` and generated API client. P0-05 adds hosted
OIDC sign-in/registration/logout and protected shells. P0-06 adds explicit Owner
workspace creation/settings and an authorized desktop/mobile selector. Bank
connections, financial analytics, delegated membership and AI remain unavailable.

See the [frontend runbook](../../docs/development/FRONTEND.md) and
[UI route/state conventions](../../docs/design/UI_FOUNDATION.md). The container
uses the private API rewrite and existing gateway loopback13000. Run package
`lint`, `typecheck`, `test`, `build` or root `make verify` / `make test-browser`.
Use `http://localhost:13000` through the two-port owner-key SSH tunnel in the
[identity runbook](../../docs/development/IDENTITY.md).
