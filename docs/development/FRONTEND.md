# Frontend setup and verification

P2-16 CLASSIC Personal/Household Today: see the
[current presentation boundary and P2-15 integration handoff](../architecture/TODAY_PRESENTATION.md).
Current Owner analytics and saved-plan liquidity retain exact server values,
readiness and explicit unknown states. No frontend calculator or invented policy.
See the task report for actual verification/status; MODERN remains P2-27.

P1-20 source: see the [financial browser contract](../architecture/FINANCIAL_BROWSER.md)
for the current local-history and narrow recipient surfaces. Run
`python3 scripts/verify-tenant-identity.py` for real isolated OIDC/Owner/recipient
flows and `python3 scripts/verify-tenant-frontend.py` for strict synthetic preview
contracts. Both use disposable resources and never activate/deploy the app.

**P0-05 current-source amendment:** the organization chooser now performs an
explicit CSRF-protected server selection, and scope keys include server session
generation. Actor/generation/active-tenant snapshots are compared around reads;
cross-tab reset hints occur before and after switching/logout. Only an already
explicit server selection can resume on reload; no list-first/default selection.
The earlier04 metadata-only descriptions below are historical handoff context.
P0-06 mounts tenant-bound Owner workspace forms/selector.0007 financial HTTP is
scoped by the same browser proof; no financial dashboard/ingestion UI is added. See [workspace verification/migration](WORKSPACES.md).
See [current session contract](IDENTITY.md#cr-0001-active-tenant-sessions). No partial
deployment or financial-access claim follows.

**CR-0001 source/runtime split:** the commands below describe the historical
P0-07 private runtime. Do not build/up/migrate the shared stack from the partial
CR source. Use the isolated command at the end; the live runtime remains unchanged
until the integrated recovery/acceptance/cutover gates.

P0-04 adds Next.js/React route shells on the existing pnpm monorepo. See the
[UI route/state map](../design/UI_FOUNDATION.md). P0-05 adds hosted identity and
protected route shells. P0-06 adds [Owner workspace flows](WORKSPACES.md);
financial/delegated sharing workflows remain unavailable.
Use [identity setup](IDENTITY.md) to extend an existing P0-04 environment first.

On the designated Linux VM, from `/srv/fincopilot/source`:

```sh
make install
make bootstrap
make build
make up
make migrate
make verify
make test-browser
```

`make build` builds API then web sequentially. Next's standalone build uses pinned
Node/Next dependencies, one build CPU, Webpack memory optimizations and a768MiB
Node heap cap. Type checking remains enabled, including library declarations;
no build-error suppression is configured. Native `pnpm --filter @fincopilot/web
run build` is also available. Production images receive no build secrets.

Web runtime is non-root/read-only with a256MiB cap on the internal bridge. It
listens only inside Docker; the existing gateway exposes VM127.0.0.1:13000.
There is no public route, DNS, Portal card or external-access change. Open an
owner-key tunnel from the control computer:

```sh
ssh -N -L 13000:127.0.0.1:13000 -L 18080:127.0.0.1:18080 fincopilot-dev
```

Visit `http://localhost:13000/login`. The UI proxies `/api/auth/*` and `/api/v1/*`
to the fixed private API service, preserving the generated contract; it has no
browser/public secret environment. Hosted identity works independently of future
bank/AI permissions. Owner workspaces use independent membership/RLS checks.
Unavailable/error responses remain explicit.

For local iteration use `pnpm --filter @fincopilot/web dev --port 13000`. The fixed
API rewrite expects Docker's private `api` service, so use the container preview
for complete integration or an explicitly reviewed development-network setup.
Never change it to a production URL or arbitrary caller-controlled proxy target.

## Checks and dependencies

`make verify` includes ESLint/TypeScript/components for web, existing backend and
repository tests, frozen locks and generated API drift checks. Package-level
commands: `lint`, `typecheck`, `test`, `build`. Formatting is available through
`pnpm --filter @fincopilot/web format`, scoped to frontend and UI files.

The client generator retains TypeScript5 as required by openapi-typescript7.
The Next app uses TypeScript6 because Next16.4's published URLPattern declarations
need its DOM types. These are independent dev tool dependencies in one root lock.
ESLint9 is selected for the current Next plugin peer ranges; its upstream
deprecation is recorded in the task report, not hidden by overriding peers.

Real browser checks use pinned Playwright/Chromium. On a fresh authorized Linux
review VM, install its browser/runtime dependencies once:

```sh
pnpm --filter @fincopilot/web exec playwright install --with-deps --only-shell chromium
make test-browser
```

This installs browser prerequisites on that guest, not a production service.
Tests run sequentially against canonical localhost13000 using actual hosted
login/registration and an ephemeral opaque cookie for shell regressions. They
exercise desktop/mobile/keyboard navigation and simulate failure at the browser's
metadata request boundary. They never stop the shared API/database. See the
identity runbook for scoped QA-user cleanup and forced owned-session TTL checks.
Screenshots are synthetic preview artifacts under ignored `artifacts/frontend`;
they contain no real user/account data. Review desktop/mobile images in addition
to automated assertions. Browser traces/video/failing screenshots are disabled;
credentials and provider forms are never recorded.

Do not run parallel builds/browser/backend test stacks on the compact guest
without measuring headroom. P0-04's report records actual build/runtime/resource
evidence; later authenticated/financial flows need their own acceptance tests.

Official references: [Next standalone output](https://nextjs.org/docs/app/api-reference/config/next-config-js/output),
[build memory](https://nextjs.org/docs/app/guides/memory-usage),
[Tailwind integration](https://tailwindcss.com/docs/installation/framework-guides/nextjs),
[shadcn/ui](https://ui.shadcn.com/docs/components/button).

## CR-0001 organization metadata boundary

`TenantProvider` owns a memory-only `TenantController`, mounted under the session
guard. It reads the generated [tenant API](../api/TENANTS.md) through the fixed
same-origin proxy. Sign-in does not select/enroll a tenant. The chooser lists only
fresh eligible metadata, with explicit pagination; first-party is an ordinary row.
Selection is a local settings preview, not a BFF active-tenant session or permission.

Each operation clears prior content/theme immediately, aborts its predecessor,
increments a generation, and has a four-second deadline. Identity is checked before
and after metadata/config reads. Scope/query keys include a random store instance,
actor, tenant, tenant/membership/settings versions, generation and resource. A result
may be used only while `controller.accepts(scope)` remains true. Boundary descendants
are unmounted on verification/switch/error/revocation/logout, including their drafts.
No persistent cache, localStorage/sessionStorage, token or selected-ID persistence
is added. Focus/pageshow/visible-tab and15-second checks revalidate; BroadcastChannel
transmits only a reset hint to other tabs, never an identity, grant or configuration.
Session/tenant GET503 may be retried at most three times with150/300ms backoff
inside that same abort/deadline. This is pending verification, not an extended
session or cached authorization. Denials/conflicts, malformed responses, network
errors and writes are not replayed; cancellation prevents any later retry. Genuine
failure or expiry of the original deadline still removes protected content.
Browsers cannot retroactively retract previously served data; the API remains the
authorization boundary. A future financial read must add fresh server authorization.

Runtime config validation rejects unknown keys/flags, wrong identity versions,
executable/HTML/CSS/URL payloads, unsafe numbers and insufficient contrast. Only a
local `orbit` logo reference and three six-digit hex colors are supported. Brand
names render as escaped React text. Themes are scoped CSS variables; failed access
removes them. First-party blue and synthetic Harbor brown exercise the same contract.
`workspace_management` is metadata and never grants access or releases availability.

The protected source layout no longer mounts the global user-only WorkspaceProvider.
Original workspace components/tests are preserved, but onboarding/settings forms
stay unmounted behind an explicit unavailable gate. P0-05 must bind a verified
active tenant to the BFF/session; P0-06 must wire tenant-aware workspace APIs and
forms; P0-07 must integrate financial scopes/RLS. Do not bypass the gate or treat
UI selection as permission. No financial UI or new permissions are implemented here.

Run on the designated Linux VM, sequentially with other compact-VM verification:

```sh
python3 scripts/verify-tenant-frontend.py
```

This builds `fincopilot-web-tenant-test:dev`, not the live web tag, then uses an owned
nonce-labelled private internal network plus a separate web loopback bridge,
read-only non-root containers, a synthetic API fixture and a random loopback port. It reads no private `.env`, joins
no live network and has no DB/provider credentials. Cleanup verifies ownership.
The fixture deliberately supplies a fake session and metadata; these tests prove
UI behavior only, not hosted OIDC, financial access or DB tenant isolation. The
unchanged fixed API rewrite/SSR session check is exercised inside that network.
Browser traces/video/storage-state files are disabled. Synthetic screenshots are
ignored artifacts; review them as well as assertions. `make test-browser` is the
historical live identity harness and must be revised by P0-05/06 before CR cutover.
