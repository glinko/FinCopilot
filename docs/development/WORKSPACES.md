# Workspace verification and migration

Current source06 awaits independent review. Shared VM stays on original07 with
p007_0004,4GiB RAM/20GiB disk/private loopback access. Do not run shared `make build`,
`make migrate`, `make up` or deploy partial tenant images. Old live workspace UI is
not evidence of current tenant implementation. Integrated07 acceptance, approved
protected synthetic snapshot/restore, recovery proof and cutover approval are still
required. Ongoing automated backup remains owner-deferred.

For authorized isolated verification on the existing VM source checkout:

```sh
make verify
python3 scripts/verify-backend.py
python3 scripts/verify-tenant-frontend.py
python3 scripts/verify-tenant-identity.py
```

Use test-only image tags, nonce-labelled private resources/fresh secrets/tmpfs and
the existing shared resource lock. Cleanup verifies exact ownership, never deletes
live data/volumes or changes Keycloak's shared realm. The synthetic frontend fixture
proves UI contracts only. The hosted harness uses actual isolated Keycloak, encrypted
sessions, API, PostgreSQL and real browser workspace create/switch/edit/Unified.
Its canonical HTTP proxy proves transport isolation before any credentials; browser
cookies/redirects are handled normally. No session traces/recordings/secrets exported.

Backend verification has three independently recreated databases: legacy0005 runs
unchanged financial assertions with a test-only legacy workspace setup; current0006
runs actual current app, workspace/session/security and nonempty upgrade tests;
clean0006 tests empty installation/idempotence. No product profile or financial
privilege regrant exists. Source pure-money invariants run normally in `make verify`.

## Operator-only future migration procedure

The following is a reviewed source contract for a later approved cutover, **not
permission to execute it on shared DB now**. Never reset data or edit old migrations.

1. Verify exact environment guard, synthetic classification, protected backup,
   successful restore, row/ID/currency/history evidence, approved maintenance window
   and the integrated tested source. Stop if unknown/customer data or no recovery.
2. Expand through `uv run fincopilot-api migrate --target p0cr_0005` using only the
   guarded migrator credential. No workspace/financial mapping is inferred here.
3. Prepare an independently reviewed complete workspace-to-tenant map with existing
   workspace_id, tenant_id and owner_user_id UUIDs. Prove source provenance/ownership,
   all workspace member relationships and historical financial links. An owner may
   have several tenants; email/name is never evidence. Existing financial source and
   allocation destinations must map to the same tenant. Ambiguous mapping stops.
4. Explicitly prepare approved tenants/settings/tenant membership records through
   the operator channel; never grant membership merely because a global user exists.
   Retain inactive historical membership as needed; current use still requires active.
   Mapping must exactly cover existing workspace IDs; no duplicates or extra entries.
5. Keep a bounded private JSON file (outside source/logs, max1MiB) containing an array
   of objects with exactly `workspace_id`, `tenant_id`, `owner_user_id`. Run
   `uv run fincopilot-api migrate --workspace-tenant-map /approved/private/map.json`
   only on the approved isolated rehearsal/target. Its new0006 locks all workspace
   and financial tables, validates the entire mapping/member evidence/financial links
   before backfill, adds roots/compound FKs/RLS and revokes legacy financial writers.
6. Verify before/after IDs, all existing fields, source/decision/history/nulls/exact
   amounts and allocation conservation, permissions and non-bypass tests.0006 does
   not alter any of eight financial table rows;07 must separately adapt their schema.
7. Never pair new schema with unscoped old application code. Keep unavailable gates
   until integrated07 is accepted. Shared final cutover requires its own record.

Failed0006 preflight/DDL rolls back atomically to0005, with no tenant columns or
financial mutation. Explicit operator enrollment preparation is a separate reviewed
transaction; rollback of migration does not undo it. Fix evidence and retry, never
silently remap IDs. Once applied, roots cannot be reassigned; migration re-run is a
no-op, not a portability operation. Destructive downgrade refuses; recovery is a
reviewed forward fix or approved protected restore, never automatic deletion.

Read [API](../api/WORKSPACES.md), [RLS/source privacy](../security/WORKSPACE_ACCESS.md),
[ADR005](../decisions/ADR-005-workspace-model.md) and the current06 report. Provider,
finance, invitations, delegated access, consent and production deployment remain gated.
