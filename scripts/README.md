# Development scripts

`bootstrap-tools.py` installs verified, pinned Node/pnpm/uv in the designated
Linux operator's home; it never uses sudo or installs application services.
`check_repository.py` checks repository hygiene, links and current metadata;
its doctor/syntax modes check real tools/source. This is task validation, not
a scheduler, task dispatcher, acceptance agent or deployment orchestrator.

`dev-stack.py` manages only the fixed local synthetic infrastructure project,
with private environment, host/resource ownership and database target guards.
`verify-infra.py` checks actual protocols/permissions and restarts that stack for
a synthetic table persistence check. See the
[runbook](../docs/development/INFRASTRUCTURE.md); these are operator-invoked tools,
not a task scheduler or a production deployment interface.

P0-03 extends the fixed stack with API build/migrate commands. `verify-backend.py`
uses a separate labelled disposable PostgreSQL/Redis project for real migration,
transaction and DB-loss checks; its cleanup never targets live development data.
`export-openapi.py` extracts the actual schema offline, with `--check` for drift.

P0-05 adds `configure-oidc.py` for a guarded managed-client/registration extension
and `dev-stack.py configure-identity` for an atomic private-environment upgrade.
`verify-identity.py` exercises actual hosted identity and four authenticated shell
regressions without credential recordings; see [identity](../docs/development/IDENTITY.md).

P0-07 extends backend verification with exact financial integrity/concurrency,
source permissions, safe-money HTTP/CSRF and preserved P0-06 upgrade evidence on
fresh isolated PostgreSQL. Failed runs stop at the first error so bounded sanitized
diagnostics retain the cause. Hosted browser verification checks empty scoped
financial reads without persisting money in the live development DB.

CR-0001 `verify-tenant-frontend.py` builds a separate test-only web tag and runs
Chromium against a nonce-owned private internal network/synthetic metadata API
with a separate web loopback bridge and a random loopback port. It reads no `.env`, uses no DB/provider credentials, checks ownership
before cleanup and shares the backend verification resource lock. It never replaces
live images or joins live networks. The fake session is UI contract evidence only.
See [frontend runbook](../docs/development/FRONTEND.md) for source/runtime gates.

`verify-tenant-identity.py` reviews actual hosted OIDC and generation-bound tenant
sessions on a separate nonce-owned PG/Redis/Keycloak/API/web/gateway stack. It uses
fresh synthetic secrets, separate source-bound review image tags, readiness gating,
random loopback ports and canonical-origin browser transport interception. It reads
no live environment/realm data. Temporary fixture controls verify project/nonce
before synthetic enrollment/revocation/suspension and owned-session TTL expiry.
No trace/video/hosted screenshot, secret log or storage-state file is produced.
Cleanup is scoped; compact-VM verification is serialized with the same resource
lock. See [identity runbook](../docs/development/IDENTITY.md#cr-0001-active-tenant-sessions).


P0-06 `verify-backend.py` now runs separately recreated legacy0005, current0006 and
empty-install0006 test databases under the same bounded resource lock. Legacy
financial assertions are explicitly historical;0006 financial writers stay revoked.
`verify-tenant-identity.py` extends actual isolated hosted authentication with Owner
workspace create/switch/Unified/settings and tenant/session security checks. No
shared deploy/migration or credential output. See the workspace runbook/current06
report for mapping, constraints and evidence.


P0-07 current backend harness replaces historical financial profiles with current
0007, clean install and protected isolated pg_dump/restore/re-upgrade checks.
Only nonce-owned containers/test DBs/tmpfs are used. Original and restored currency
totals/history are compared; live DB/realm and app images are untouched. Namespace
migration accepts explicit reviewed --financial-namespace-map, never defaults.

P0-12 `verify-workers.py` uses generated test-only credentials, nonce-labelled
PG/Redis/RabbitMQ containers, a private internal network and the shared backend
verification lock. It checks installed worker source hashes and actual runtime
CLI, duplicate delivery, post-commit crash, queued restart, bounded retries,
failed queue and tenant/service/source revocation. No live `.env` or shared image
replacement. `verify-backend.py --isolated-only` generates independent secrets and
also checks clean/upgrade/protected restore with source DB owner/ACL fidelity.

`configure-worker.py` is a guarded operator action on the owned development DB,
requiring separate deployment authorization. It creates only a worker login and
ignored mode0600 `.env.worker`; it refuses existing role/configuration and does
not enroll a tenant/principal/scope or start a worker. See the
[worker contract/setup/recovery runbook](../docs/development/WORKERS.md).

P0-13 `telemetry-view.py` renders a one-shot fixed summary from explicit loopback
metrics URLs; no proxy, redirect, credential, external destination or persistent
collector. See the [observability runbook](../docs/development/OBSERVABILITY.md).
`verify-workers.py` now audits installed telemetry as well as worker source and
tests actual prefork metrics/correlation and the local view on isolated resources.

`probe-plaid-sandbox.py --synthetic-disposable` is the separate opt-in P0-09/P2-25
investigation helper. Interactive input requires a real TTY and refuses any
echo fallback. `--synthetic-disposable --use-local` instead decrypts the existing
current-user Windows DPAPI Sandbox fixture in memory, without a new prompt or
plaintext file. Both modes use only the fixed Sandbox host, create/remove only
their own synthetic Item and emit sanitized counts/status. Ambiguous creation or
exchange keeps cleanup unknown; it is never retried blindly or called unnecessary.
No provider adapter or deployment is enabled. See the
[sandbox runbook](../docs/development/PLAID_SANDBOX.md).

P2-25's `verify-plaid-sandbox-client.py --synthetic-disposable --use-local` exercises
the new default-off transport, ephemeral credential kernel and shared normalizer.
It does not import into SQL or activate a product route. Both Plaid operator CLIs
honor the fixed CurrentUser cleanup-hold marker before credentials/network; a
known unresolved Item cleanup blocks new creation without blocking removal.
The current hold, exact recovery handoff and bounded fixture-readiness behavior
are documented in the same runbook. No override or automatic clear exists.

`probe-quiltt-sandbox.py --verified-sandbox --save-local` verifies an existing
Dashboard-confirmed Sandbox key with a read-only401/404 auth pair against a
fresh random absent Profile. No listing, creation, financial-data query or cleanup.
Hidden interactive input; successful checks may save current-user Windows DPAPI
ciphertext in ignored artifacts. No raw credentials, payloads or IDs in output.
See the [Quiltt access runbook](../docs/development/QUILTT_SANDBOX.md).

`experiment-quiltt-sandbox.py` is the separate opt-in synthetic P0-09 helper.
It creates two nonce-owned Profiles/Sessions, offers a temporary loopback-only
Connector harness with only Profile A's Session, reads bounded MOCK data and tests
Profile isolation, refresh, repair, revoke/disconnect and owned deletion/purge.
Encrypted recovery journal; no financial payload/amount/ID output. Cleanup is
mandatory even on failure. See the same runbook for exact staged commands and
observed provider limitations. No product integration or public service enabled.

`seed-demo.py generate` exports deterministic fictional app-visible source data
with an explicit reference date/version, never evaluation truth. `activate` and
`reset` call the scoped authenticated demo API using owner-protected ignored
current BFF session inputs; they never connect as database administrator. Make
seed/reset-demo forward those same parameters. No proxy/redirect/unscoped reset
or secret output. See the [synthetic data guide](../docs/development/SYNTHETIC_DATA.md)
for allowed personas/bounds, truth isolation, registry/migration and recovery.

P0-11 activation requires the explicit `--consent-version phase0-synthetic-v1`
acknowledgment (Make `CONSENT_VERSION`). No old source is auto-granted through
Owner/membership, repeat activation never regrants revoked authority, and reset
remains separately authorized cleanup. See the [privacy/test guide](../docs/development/PRIVACY.md).

`verify-api-native.py` is the Linux/Docker API runtime native/TLS check invoked
by `ci-check.py build` after the API build. It resolves the fixed local CI tag to
an immutable image ID and uses a nonce-owned, bounded, network-disabled/read-only
non-root container with private tmpfs. It checks real TLS1.2/1.3, CA/hostname
rejection, native links and distinct system/cryptography/psycopg SSL versions.
The Debian C-driver candidate additionally requires C selection, no binary
package/private wheel libraries, loaded Debian-owned libpq/SSL paths and exact
package versions. It exercises real Psycopg/libpq TLS against a synthetic
loopback PostgreSQL-protocol peer, including actual CA-chain and hostname
rejection; that peer deliberately never authenticates a database connection.
No provider data/credentials or external TLS endpoint is used; output is sanitized
JSON only. It shares the existing verification resource lock and never deploys or
replaces live containers. See [CI guidance](../docs/operations/CI.md).
