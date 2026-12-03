# CR-0001 tenant foundation and isolated verification

Current P0-05 source wires verified active BFF tenant sessions and generation-bound
settings requests. Read the [identity runbook](IDENTITY.md#cr-0001-active-tenant-sessions)
and [tenant API](../api/TENANTS.md). P0-06 adds0006 workspace roots/mapping/RLS,
reconnects scoped Owner routes and revokes legacy finance SQL writers.0007 replaces
those writers and scopes financial HTTP; independent07 acceptance remains pending; see [workspace runbook](WORKSPACES.md). Earlier03
wording below describes the foundation, not a claim that session wiring is missing.

P0-03 adds migration `p0cr_0005` after the immutable `p007_0004`. It creates tenants,
tenant_memberships, safe versioned tenant_settings, fixed verification/context helpers
and FORCE RLS. All three new tables are read-only to the app. The first-party root
and settings are explicit ordinary rows; **no existing/new user is enrolled** by
the migration. Financial/workspace rows and applied migration files are unchanged.

Use existing pinned tools. `make verify` covers lint/types/unit/hygiene/lock/contracts;
`make generate-api-client` exports metadata DTOs offline. `make test-integration`
builds only the owned test image and uses disposable labelled PostgreSQL/Redis/tmpfs,
fresh random secrets and the actual non-bypass app role. It never targets the live DB.
The upgraded fixture preserves P0-06 owner data and a nonempty P0-07 ledger with a
correction, preserved split history/classification and a large/null balance snapshot
before adding tenant roots. Actual case counts and outcomes belong in the task report.

No shared `make migrate`, `make up`, runtime image replacement or partial tenant UI
deployment belongs to this slice. Live runtime remains P0-07 while the source checkout
contains the approved remediation. Source migration head/readiness expectations can
differ deliberately from that unchanged installed image until the approved cutover.
Do not "repair" that difference by migrating the shared DB or editing its guard.

P0-04/05 are accepted;06 workspace adaptation awaits review and07 finance remains blocked.
Keep legacy workspace helpers distinct from verified organization context. No provider
namespace/SDK, finance backfill, consent engine, administrative HTTP writes, invitations
or partner management is implemented here. Full tenant financial isolation is pending.

Recovery for the new schema is reviewed forward-fix; automatic downgrade refuses
identity/history removal. Shared cutover still requires the approved concrete protected
snapshot/restore procedure and integrated acceptance. Routine backups remain deferred
by the owner. No4GiB/20GiB resize, public access or unrelated service is changed.

See [API/context](../api/TENANTS.md), [security boundary](../security/TENANT_FOUNDATION.md)
and [current task report](../implementation/phase-00/reports/P0-03_CR-0001_REMEDIATION.md).
