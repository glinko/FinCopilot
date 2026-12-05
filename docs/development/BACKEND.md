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

`make build` builds API then web sequentially. The opt-in worker uses a separately
tagged API runtime target; see the [worker guide](WORKERS.md).
The Dockerfile pins Python3.12 and uv images by digest, installs frozen root uv
dependencies without dev tools, then copies the noneditable environment into a
non-root runtime. It receives no build secrets. The explicit Docker ignore rules
exclude Git, private environment/keys/artifacts, virtualenvs and node/build caches.
The API runs on the internal bridge, uid10001, read-only root, no capabilities,
one worker, 256MiB RAM cap and a bounded temporary directory.

### Debian-linked database driver (P0-14 candidate)

Runtime and Docker test images use exact Psycopg3.3.9 C extensions linked to
Debian `libpq5=17.12-0+deb13u1` and system OpenSSL3.5.10. The common pinned
slim-trixie base installs the six available installed-package security updates;
compiler/libc headers/libpq headers exist only in builder stages. No PostgreSQL
server or host prerequisite is upgraded by this Docker recipe.

| Profile | Frozen uv selection | Driver / tools |
|---|---|---|
| Operator default | `uv sync --frozen --all-packages` | Existing binary driver plus common development checks; no new host compiler requirement |
| Docker runtime | `--no-default-groups --group runtime --package fincopilot-api` | C-only driver, no operator binary or test tools |
| Docker test | `--no-default-groups --group runtime --group checks --all-packages` | Same C driver plus test/check tooling |

Both Docker sync commands also use `--frozen --no-editable`. The runtime sets
`PSYCOPG_IMPL=c`, so a missing C extension fails closed. Both build profiles
assert that the binary package is absent. Build isolation pins setuptools84.1.0,
wheel0.48.0 and packaging26.4; the one existing lock gains only psycopg-c3.3.9.
Native verification checks actual loaded Debian-owned libpq/SSL paths, absence
of the old Psycopg private libraries, complete native links and real TLS1.2/1.3
with CA/hostname negatives through Python and the actual Psycopg/libpq client.
The libpq TLS peer is a synthetic loopback PostgreSQL-protocol test endpoint;
successful database/auth/transaction behavior is verified separately on real PG.

The operator/host-CI binary wheel remains a known, synthetic-only native-library
limitation. Its metadata audit is not proof that its bundled OpenSSL is fixed.
No Windows compiler/libpq or Linux host OS package is silently installed. This
candidate must not be described as removing binary tooling from every environment
or as a deployed/accepted update; see the [P0-14 report](../implementation/phase-00/reports/P0-14_REPORT.md).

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
