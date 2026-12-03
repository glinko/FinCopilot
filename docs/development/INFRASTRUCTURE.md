# Synthetic development infrastructure

P0-02 provides four dependencies and a local gateway on the existing Linux VM.
P0-03 adds the actual API and a tools-profile migration job; see the
[backend runbook](BACKEND.md). P0-04 adds the private web preview; see the
[frontend runbook](FRONTEND.md). Worker is not implemented. Its owning
task must add a real build/readiness and only relevant non-admin credentials.
This runbook does not enable live banking.

## Setup and operations

The designated VM is reached with the owner's `ssh fincopilot-dev` configuration.
Run as the unprivileged operator in `/srv/fincopilot/source`:

```sh
make bootstrap       # generates private .env, or verifies it without rotating
make config          # validates required settings and existing resource ownership
make build           # API and web runtime images built sequentially from frozen dependencies
make up              # pulls missing pinned images, waits for dependencies/gateway
make migrate         # separate short-lived migration identity; then check API /ready
make status
make logs            # last100 lines/service, generated passwords redacted
make verify-infra    # real protocol/permission/persistence tests; restarts services
make down            # removes containers/network, retains all named volumes
make up              # reuses the existing secrets and data
```

Prerequisites: Python3.12, Git, Docker Engine with Compose supporting `--wait`,
an unprivileged Linux operator with `sudo -n` Docker, an ignored `.env`, and
sufficient RAM/disk. The tested versions are recorded in the task report.
Never grant untrusted users Docker access; it controls the host. No Docker
group membership is required. Commands always select the local Unix socket,
explicit Compose file and `fincopilot-dev` project; ambient Docker/Compose/env
overrides are not inherited. Do not use raw Compose commands to bypass guards.

On a separately authorized Linux developer workstation, select that machine
explicitly with `python3 scripts/dev-stack.py bootstrap --expected-hostname
"$(hostname)"`. This only generates a distinct host-bound environment; it does
not authorize a new remote VM, resize or public route. Fixed project/port names
support one development stack per host. Do not copy a VM's `.env` to another host.

`make migrate` applies the guarded Alembic head through P0-07 financial schema;
see [financial migration](FINANCIAL_DOMAIN.md). `make seed` remains unavailable
without its owning demo-data task. `make reset-demo` validates
development/synthetic scope, local resource ownership and the database's instance
marker, then reports **Unavailable** without deleting data. P0-10 must implement
the scoped application reset and its confirmation/transaction rules. These
commands must not be replaced with `down -v` or a whole-cluster database reset.
`make verify` runs current repository/tool/lock/unit checks; it does not start
containers. `make verify-infra` requires a healthy stack, creates one randomly
named synthetic probe table, verifies default grants and denied DDL, restarts all
active services (seven after P0-04), confirms its marker, and drops only its own table in `finally`.
An interrupted run can leave an `_p002_probe_*` table; inspect ownership before
removing that single test table. It never removes volumes or application data.

## Connections and identity

| Dependency | Container-only address | Identity / boundary |
|---|---|---|
| PostgreSQL application | `postgres:5432/fincopilot_demo` | `fincopilot_app`, no superuser/DDL/bypass-RLS privileges |
| PostgreSQL migrations | Same database, `app` schema | `fincopilot_migrator`, separate password; schema/database ownership |
| PostgreSQL operator | Local `postgres` container | `fincopilot_admin`, provisioning/inspection only; never inject into API/worker |
| Keycloak database | `postgres:5432/keycloak_dev` | `keycloak_dev`, cannot connect to the application database |
| Redis | `redis:6379`, logical DB0 | Generated password, 64MiB maxmemory, `noeviction`, AOF every second |
| RabbitMQ | `rabbitmq:5672`, vhost `fincopilot_demo` | `fincopilot`, generated password, no admin tag or guest user |
| Keycloak discovery | `http://keycloak:8080/realms/fincopilot-dev/.well-known/openid-configuration` | Internal transport; canonical issuer is below |

There are no host bindings for PostgreSQL, Redis, RabbitMQ or Keycloak management
port9000. The dependency bridge is internal: PostgreSQL, Redis, RabbitMQ and
Keycloak have no external network attachment. A separate Caddy gateway bridges
that private network to the loopback port through a normal Docker bridge. Its
fixed upstreams are Keycloak, the P0-03 API and P0-04 web; it has no injected passwords, admin API, access log,
writable root filesystem or certificate/ACME configuration. That gateway network
has normal host egress; do not treat it as an egress firewall. Docker29 silently
discarded port publishing when Keycloak was attached only to an internal bridge,
so the gateway provides a real loopback listener without attaching dependencies
to an external network. Checks inspect actual published ports and perform HTTP.
API and web also stay internal-only, with separate gateway listeners bound to
VM127.0.0.1:18000 and127.0.0.1:13000. Web receives no credentials. API receives
only app/cache credentials plus the scoped BFF client/session keys; the migration job is
excluded from default startup and receives its own DB credential. No API or
migration container receives the PostgreSQL admin credential.
The Docker daemon downloads images separately over the host's normal network.
Internal plaintext connections are development-only. Future multi-tenant access
controls and TLS are not established by infrastructure alone. P0-06 adds
[Owner authorization/RLS](../security/WORKSPACE_ACCESS.md); future financial
consent/sharing and queue/cache isolation remain with their owning tasks.

For local browser access, open an owner-key tunnel from the control computer:

```sh
ssh -N -L 18080:127.0.0.1:18080 fincopilot-dev
```

Visit `http://localhost:18080`. Canonical issuer:
`http://localhost:18080/realms/fincopilot-dev`. Development client:
`fincopilot-web`, public authorization-code flow with required S256 PKCE;
redirects/web origin are restricted to `http://localhost:3000` for this protocol
fixture only. P0-05 adds a separate managed confidential BFF and API audience,
canonical app origin localhost13000 and exact redirects, preserving this client.
Use the [identity runbook](IDENTITY.md) for the required two-port tunnel and
guarded existing-environment upgrade. Canonical issuer validation stays enabled
while discovery/JWKS/token transport uses the fixed private Keycloak address.

Fictional user: `demo` / `demo@example.invalid`; its generated password is the
local `FINCOPILOT_DEMO_PASSWORD`. Bootstrap admin: `fc-dev-admin`, password in
`KEYCLOAK_ADMIN_PASSWORD`. Retrieve these only in the owner's private VM terminal
when needed; never paste `.env`, expanded Compose config or tokens into chat,
logs or Git. P0-05 enables hosted synthetic self-registration. Email delivery,
external identity providers, implicit flow, application password grant and service
accounts are disabled. The realm is
imported only when absent; changing its JSON does not overwrite a live realm.
Real application login/session integration is implemented by P0-05; the reviewed
configuration extension updates only its managed clients and registration flags.

The protocol verifier models the browser Secure-cookie exception only for its
fixed `http://localhost:18080` origin; Python's default CookieJar omits that
exception and initially rejected Keycloak's cookies. Keycloak's flags remain
unchanged. See [SecureContextResolver](https://www.keycloak.org/docs-api/26.7.3/javadocs/org/keycloak/utils/SecureContextResolver.html)
and [browser cookie behavior](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Set-Cookie).
This verifies the real protocol, not a frontend/browser integration test.

## Data and secrets

Bootstrap exclusively creates `.env` with mode0600, independent random passwords
and an instance ID. Existing files are not overwritten; invalid permissions,
unknown keys, a different host, missing/non-generated secrets or non-synthetic
environments fail closed before starting services. The file is never evaluated
as shell. Do not generate replacements over existing volumes: initialization
settings do not rotate existing PostgreSQL/RabbitMQ/Keycloak credentials.
Losing `.env` requires recovering the original private file or a separately
reviewed recovery plan. `bootstrap` refuses when its environment is missing but
project volumes/containers already exist.

Secrets are supplied through container environment variables; the operator and
Docker/root administrators can inspect them. Redis writes a private mode0600
configuration inside its volume. This is a local development boundary, not a
production secret-management solution. No actual environment is committed.

Named volumes `fincopilot-dev_postgres-data`, `fincopilot-dev_redis-data` and
`fincopilot-dev_rabbitmq-data` retain development state. Keycloak state lives in
its separate PostgreSQL database. Volume/container labels and the admin-owned
`infra.environment_guard` bind operations to the instance. Runtime and migration
roles may read the marker but cannot modify it. SQL initialization runs only on
an empty database volume; future application changes require reviewed migrations.
Backups remain deferred by the owner; no backup job or retention claim is added.

## Compact capacity and troubleshooting

The approved guest remains4vCPU/4GiB RAM/20GiB disk. Compose caps are PostgreSQL
512MiB, Redis128MiB, RabbitMQ512MiB, Keycloak1024MiB and gateway64MiB:2240MiB
combined, with3.5 vCPU aggregate quota for the dependency/gateway baseline. P0-03
adds256MiB/0.5vCPU for API, totaling2496MiB/4vCPU for the six persistent services;
P0-04 adds256MiB/0.5vCPU for web, totaling2752MiB/4.5vCPU quotas shared on the
unchanged4vCPU guest. The separate256MiB migration job is temporary.
Keycloak heap is128–512MiB, PostgreSQL has40 connection
slots and small buffers, RabbitMQ has a256MiB memory alarm and2GB free-disk alarm.
Those alarms throttle publishers; they do not replace container memory limits.
Container logs use the local driver, at most two5MB segments/service (compression
and transient buffers may affect exact on-disk size). Data volumes themselves
have no size quota. Check `df -h /`, `free -m` and `sudo -n docker stats --no-stream`
before adding workload. Current measurements and limitations are in the report.

This is a sequential, small synthetic development environment. The phase's
4vCPU/8GB minimum and8vCPU/16GB comfortable sizes remain planning assumptions;
the owner explicitly selected the smaller guest. Dependency health alone does
not establish capacity for app builds, API/web/worker concurrency or large data.
Measure again in P0-03/04/12 and propose adjustments if needed; do not resize
silently. Maintain disk headroom for WAL, AOF, broker data and image updates.

On a failed start inspect `make status`, `make logs` and host headroom. Health
checks include PostgreSQL's guard table, Redis authenticated ping, RabbitMQ node/
alarm/listener checks and Keycloak management readiness. Future API/worker must
depend on relevant `service_healthy` conditions and still handle dependency loss
at runtime. Failed init, ownership mismatch, OOM or unavailable dependencies stay
Error/Unavailable; never delete an existing volume to make a health check green.

Upstream behavior references: [PostgreSQL image initialization](https://hub.docker.com/_/postgres),
[Keycloak container](https://www.keycloak.org/server/containers),
[realm import](https://www.keycloak.org/server/importExport),
[readiness](https://www.keycloak.org/observability/health),
[RabbitMQ memory alarm](https://www.rabbitmq.com/docs/memory).
