# Financial package, migration and verification

From the source root, `uv sync --frozen --all-packages` installs the local pure
`fincopilot-financial-domain` workspace dependency. API/test Docker targets copy and
install the same package; it has no external runtime dependency. See
[domain](../architecture/FINANCIAL_DOMAIN.md) and [API](../api/FINANCIAL_DOMAIN.md).

`p007_0004` upgrades `p006_0003`, adds eight financial tables, fixed writers, RLS,
indexes and deferred exact-set/active constraints. It preserves P0-06 user/workspace/
membership/business data. Run existing target-guarded `make migrate` using the separate
migration role only after building the matching API image. `make up` starts the
application; it never runs a destructive reset. The existing runtime role remains
non-superuser/non-bypass without financial DML or schema privileges.

Recovery uses a reviewed forward fix preserving history. Automated downgrade is
deliberately refused because dropping financial history is destructive. This is not
a backup/recovery guarantee: owner deferred backup on the compact development VM.
Do not run integration tests against the live application database or alter guard
values to bypass fresh-database checks.

Relevant commands on `fincopilot-dev` at `/srv/fincopilot/source`:

```sh
make verify
make test-integration
make build
make migrate
make up
make verify-infra
make test-browser
```

`make verify` includes exact-money/API units, lint, types, lock and generated-contract
checks. `make test-integration` uses owned disposable PostgreSQL/Redis containers,
tmpfs data, separate random secrets and the real non-bypass runtime role. It exercises
baseline-to-P0-06 initialization, a preserved P0-06 sentinel through P0-07 migration,
idempotent migration, source idempotency/correction races, exact atomic split/rollback,
deferred constraints, provenance, null/credit semantics, negative scope/RLS/DML and
authenticated HTTP/CSRF behavior. Its stopped-test-DB scenario never stops live DB.

Browser checks use actual hosted development identity and temporary owned workspaces;
financial reads are empty rather than persisted synthetic money in the live DB.
Positive financial cases run only in the isolated test database. Source ingestion is
an internal synthetic-only repository seam; no provider credentials or customer data
are required. No bank integration, account matching, analytics or model inference is
validated here.
