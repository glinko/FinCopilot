# Backend development and verification

Use the accepted private VM and [infrastructure runbook](INFRASTRUCTURE.md).
From a fresh source checkout on its unprivileged Linux operator account:

```sh
make bootstrap-tools
# Open a fresh login shell so ~/.local/bin is on PATH.
make install
make bootstrap
make build
make up
make migrate
make verify
make test-integration
```

`make build` builds the API then the P0-04 web runtime sequentially; worker is unavailable.
The Dockerfile pins Python3.12 and uv images by digest, installs frozen root uv
dependencies without dev tools, then copies the noneditable environment into a
non-root runtime. It receives no build secrets. The explicit Docker ignore rules
exclude Git, private environment/keys/artifacts, virtualenvs and node/build caches.
The API runs on the internal bridge, uid10001, read-only root, no capabilities,
one worker, 256MiB RAM cap and a bounded temporary directory.

`make up` starts containers and waits for their health checks; API health is
liveness. `make migrate` runs a short-lived, separately configured migration
container, validates the actual synthetic guard and role, locks and upgrades
Alembic to head. Runtime receives app/cache and scoped BFF/session secrets; the migration container
receives only migration configuration. A failed or missing migration leaves
`/ready` unavailable even while `/health` is healthy. Repeating migration is safe.

Current API access uses the existing Caddy gateway's second listener,
`127.0.0.1:18000` on the VM. Tunnel it from the owner's control computer:

```sh
ssh -N -L 18000:127.0.0.1:18000 fincopilot-dev
```

Then inspect `http://localhost:18000/health`, `/ready`, `/api/v1/meta` and
`/api/v1/openapi.json`. OIDC remains on the separate loopback18080 listener.
P0-04 adds the private synthetic frontend via loopback13000; no Portal card,
DNS or public route is added. Do not expose the
private gateway directly on a LAN/WAN address. Gateway transport errors before
API startup are distinct from the API's sanitized error envelope.

## Checks and generated client

`make verify` runs current repository/VM-bootstrap/stack safety tests, backend
unit tests, frozen locks, Ruff, strict mypy, TypeScript compilation and contract
drift checks. `make generate-api-client` updates the actual local OpenAPI and
generated TypeScript schema. Run `make check-api-client` before review; never
resolve drift by hand-editing generated declarations. Install uses the pinned
locks; generation itself is offline and needs no database or secrets.

`make test-integration` builds a separate test image from the same source/locks.
The guarded harness selects a random disposable Docker project and internal
network with fresh synthetic secrets, PostgreSQL/Redis tmpfs data, no host ports
and labelled ownership. It tests clean/idempotent migrations, the runtime role,
rollback/commit/session cleanup, actual ready/health and wrong-target migration
denial. It then stops **only that test database**, checks bounded readiness503
and liveness200, and removes its own test containers/network and private env file.
The live development DB/identity/volumes are untouched. Test dependencies are not
shipped in the runtime image. Checks run sequentially within the4GiB guest.

If verification is interrupted, inspect only `fincopilot-p003-*` resources with
their `cv.fincopilot.test-run` labels. Do not delete arbitrary stopped containers
or use a Docker prune command. The wrapper refuses foreign ownership during
cleanup; diagnose a mismatch instead of bypassing the check. Data is test-only
tmpfs, but resource identity still must be verified before removal.

No application demo dataset or reset exists yet. `make seed`, `reset-demo` and
the broader application/security workflows remain unavailable until their tasks.
The P0-03 baseline and P0-05 additive user migration contain no financial data;
see [identity migration/recovery](IDENTITY.md). Future domain migrations/rollback
plans belong with their owning task. Do not downgrade
or delete volumes to repair an application failure. `make down` retains named data.

Read [API conventions](../api/CONVENTIONS.md) and the P0-03 report for exact tested
versions, evidence, resource measurements and remaining integration work.

P0-06 adds workspace/source authorization and three RLS-protected tenant tables.
See [workspace API](../api/WORKSPACES.md) and [access policy](../security/WORKSPACE_ACCESS.md)
before adding tenant queries. Integration checks now cover actual Owner creation,
foreign/delegated denial, raw SQL privileges/RLS, version conflicts and same-PID
pool context cleanup; no superuser is used for application queries.

P0-07 adds the local financial-domain dependency, eight financial tables, scoped
reads and exact allocation/classification writers. See
[financial migration and verification](FINANCIAL_DOMAIN.md). Integration tests
also preserve a P0-06 sentinel through upgrade and exercise real concurrent
imports/corrections/finalizations, deferred integrity, financial RLS and HTTP/CSRF.

During approved CR-0001 P0-03 remediation use [isolated tenant foundation verification](TENANT_FOUNDATION.md). New source head p0cr_0005 is not applied to the live P0-07 database. Do not migrate/restart the shared partial tenant stack to match source head.
