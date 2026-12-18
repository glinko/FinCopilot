# P2-33 — Organization settings and administrative history

**Maintainer accepted on 2026-12-17** for the isolated synthetic scope.

**Completed, implementer_verified** under the [step policy](../../STEP_ACCEPTANCE_POLICY.md) at 0a2412f8 on codex/p234-organization in p225-plaid from e3423570,
2026-12-17. The maintainer explicitly included this work with P2-34 and
approved [ADR-036](../../../decisions/ADR-036-isolated-organization-administration.md)
only for the isolated synthetic stack.

P2-31 already records membership changes. P2-49 publishes public assets.
Neither provides this internal editor. Reuse tenant_settings, its revision
trigger, session authorization, recovery generation and bundled asset.
P2-50 presets and public configuration cannot be written here.

TADM-TEST-01/05/06/07, PRIV-01. Migration p233_0069 follows p232_0068.
A locked comparison binds edits to the current actor, membership, tenant,
recovery generation and revision. Reject stale changes and unsupported
fields. A no-op preserves the revision. The same transaction records
actor, timestamp, field names and new revision. The activity endpoint
returns up to 25 settings, invitation and membership events at a time
without raw values, capabilities, private financial or operator activity.
See [retention](../../../security/DATA_RETENTION.md) for export, erasure,
access loss and restore. PostgreSQL exercises competing edits, rollback,
direct writes, stale regrant, cross-tenant denial, typed HTTP and paging.

Draft TAD-02/11/13 AC1–AC3 and OPD-11 apply only to safe internal identity
and tenant activity. No custom styles, support links, incident mutation,
privileged platform audit or public publishing rights are added.

## Verification and operations

Changes include the organization API, private database functions, generated
OpenAPI and TypeScript, UI routes, tests and required CI case identities.
See [joint evidence and exact checks](P2-34_REPORT.md#integrated-verification)
for TADM-TEST-03/08/09/10 and the test revision. Follow the
[operator guide](../../../operations/ORGANIZATION_OVERVIEW.md) for recovery.
Forward repair preserves attribution. No shared rollout, provider calls,
new broker jobs, phase acceptance or change to Phase 3 sequencing.
