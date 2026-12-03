# Financial schema, migration and recovery — CR-0001

Current07 source is being verified for independent review. Shared VM is unchanged:
original p007_0004, seven private services,4GiB/20GiB, owner-deferred ongoing backup.
Do not run shared make build/migrate/up or replace live tags. Integrated review,
protected shared snapshot/restore approval and cutover are separate gates.

## Scope and identity

Applied0001–0006 remain immutable. New p0cr_0007 appends tenant roots to all eight
financial tables and compound versions/parent/target/currency links, historical
actor membership FKs, immutable tenant associations and selected-tenant Owner RLS.
No existing UUID, bank fact, amount, revision, null or attribution is rewritten.
Source actor namespace stays the original user UUID. New provider_namespaces rows
bind tenant/mock/synthetic/configuration reference; configuration is not a secret,
upstream profile, consent, permission or automatic enrollment. Namespace revocation
stops ingestion while independent Owner history/decision access remains possible.

## Future approved operator upgrade (not authorization to execute now)

1. Verify the target guard, exact reviewed application revision, all-synthetic data,
   approved protected shared snapshot/restore procedure and maintenance/cutover plan.
   Unknown/customer data or missing recovery evidence stops the operation.
2. Follow [workspace mapping](WORKSPACES.md) through explicit0005 enrollment and0006
   root mapping. CLI supports --target p0cr_0006. No legacy user auto-enrollment.
3. Prepare a private bounded JSON array for --financial-namespace-map, each object
   exactly connection_id, tenant_id, namespace_id, provider=mock,
   environment=synthetic, configuration_ref (lowercase opaque label1–63).
   Every existing connection must appear exactly once and match its authoritative
   workspace tenant. One namespace ID cannot alias tenants/configurations; one
   tenant/provider/environment/configuration identity cannot use conflicting IDs.
   No defaults, URLs, credentials, inferred profile or matching by email/name.
4. Verify existing connection actor/allocation/classification historical user
   memberships in the authoritative tenant. Inactive historical evidence may be
   retained; missing evidence fails migration instead of creating blanket grants.
5. Only on the separately approved target run
   `uv run fincopilot-api migrate --financial-namespace-map /private/reviewed.json`.
  0007 locks the affected tables, checks complete mapping/actors before DDL/backfill,
   flushes old deferred trigger events before ALTER, adds tenant-consistent FKs,
   replaces RLS/writers and drops the old two-argument connection entry point.
6. Compare stable IDs, row counts, all prior fields, currency/source revision totals,
   allocations, classifications/null balances and allowed/denied access. Do not
   pair old unscoped application code with the new schema or infer a safe downgrade.

A failed migration rolls back its transaction. Correct evidence and retry; no
reset, applied migration rewrite or unsafe tenant reassignment. Completed0007 is
idempotent, not a remapping operation. Destructive downgrade refuses. Recovery is
reviewed forward repair or approved protected restore preserving financial history.

## Isolated checks

`make verify`, `python3 scripts/verify-backend.py`,
`python3 scripts/verify-tenant-frontend.py`, `python3 scripts/verify-tenant-identity.py`.
Use only the nonce-owned disposable test containers/fresh secrets/tmpfs and test
image tags. Never target shared DB/realm/data. The non-bypass app role runs queries;
trusted fixture/migration maintenance is not an application permission.

Backend harness runs current0007, empty install and a separate recovery profile.
The representative0006 source has personal/business metadata, exact financial
correction/history, allocation/classification and huge/null balance values. The
recovery profile writes a custom pg_dump archive mode0600 inside owned tmpfs,
restores into a fresh second isolated DB, verifies guard/roles/data, upgrades only
that restored DB to0007, compares exact snapshots/totals and tests app RLS.
The source0006 DB remains unchanged. All resources/archive disappear with that
owned test project; no shared backup/restore or ongoing backup service is implied.
Actual pass/fail evidence belongs in the07 remediation report, not this procedure.

All original financial assertions must run against current0007. Preserve exact
Money/sign/currency/null/source/decision/revision/atomic allocation behavior. Add
same-actor A/B, namespace collisions, unsupported/admin permissions, stale session,
missing context, compound FK/immutable root, revocation, concurrency and pool tests.
Hosted browser tests use the actual isolated Keycloak/BFF workspace protocol;
synthetic theme previews alone do not prove financial authorization.

No provider SDK/call, banking, financial dashboard, tax approval, analytics, AI,
sharing grant or commercial tenant lifecycle is introduced.08 remains gated until
independent07 acceptance and explicit recorded CR closure.
