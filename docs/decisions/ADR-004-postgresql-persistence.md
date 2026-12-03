# ADR-004 — PostgreSQL persistence and migration boundary

Status: Proposed. Date:2026-12-02. Independent decision reviewer/revision: pending.

## Context

The phase selects PostgreSQL as the local system of record. P0-02 has separate
runtime/migrator/identity roles and databases; P0-03 must add persistence tooling
without inventing financial schemas owned by later tasks.

## Alternatives

SQLite or mocked persistence would not verify PostgreSQL role/transaction
invariants. A separate analytical store or cloud database is outside this task.
Reusing the migration/admin credential at runtime would cross the existing role
boundary and is rejected.

## Decision

Propose SQLAlchemy/psycopg with exact Python transport conventions, UTC sessions,
small bounded pools and explicit transaction scope. Runtime remains non-superuser
and non-bypass. Alembic uses the migration role, target/instance verification and
an advisory transaction lock. The metadata-only baseline revokes runtime writes
to its version table; financial/identity tables remain unimplemented.

## Consequences

Fresh initialization and idempotent migration, real rollback/session cleanup and
DB-loss behavior must be tested on isolated PostgreSQL. Do not reset the live
development DB as a migration test. P0-07/11 must add domain constraints, RLS and
authorization; a runtime role alone does not implement tenant isolation.
PostgreSQL remains authoritative for locally retained app data; external providers
remain authoritative for their own reported facts under future approved contracts.

## Reconsideration

Future domain schema/migration requirements, data volume/load evidence, or an
approved production plan. Recovery preserves existing records and migration
history; no destructive reset or cross-environment connection is introduced.

## P0-07 compatible extension

Migration `p007_0004` adds eight financial tables, scoped unique identities, exact
bigint/currency FKs, append-only runtime history and ENABLE/FORCE RLS. Runtime
financial DML is revoked; six narrow, static security-definer writers owned by the
existing migration role enforce verified source/target permissions and versions.
PUBLIC execution and runtime helper execution are revoked. Deferred constraints
check complete exact allocation sets and active source consistency. This trusted
writer boundary does not grant general bypass privileges to the runtime role.
See [ADR-007](ADR-007-financial-domain.md) and
[domain contract](../architecture/FINANCIAL_DOMAIN.md). Existing P0-06 data is
preserved on upgrade; destructive downgrade remains unavailable. The historical
metadata-only context above describes P0-03, not the current schema.

## CR-0001 approved amendment — 2026-12-02

Tenant-related scope is amended by accepted [ADR-014](ADR-014-tenancy.md) and the [CR approval](../implementation/phase-00/CR-0001_APPROVAL.md). Preserve all compatible original decisions and historical Proposed/review status; this amendment does not self-accept implementations. Use explicit tenant plus existing permissions, additive migrations and reviewed cutover; no first-party fallback, implicit admin finance, cross-tenant links or infrastructure expansion.


## P0-07 CR-0001 implementation amendment

Accepted ADR014 is implemented by additive0007 after immutable0006. Eight financial
roots and all existing parent/target/version/currency references gain tenant FKs;
source/decision IDs and fields remain unchanged. Explicit reviewed provider
namespace mapping includes tenant/mock/synthetic/configuration and preserves the
original actor UUID. Missing/ambiguous lineage or historical membership evidence
fails the entire migration. No automatic tenant or user enrollment.

Current scoped writers preserve exact sums, row locks, revisions, confidence/nulls
and source privacy. Tenant/member locks serialize revocation; ingestion also holds
active namespace share locks. Namespace revocation stops ingestion, not independent
Owner history/decision access. Old unscoped overloads are not callable. HTTP and
repositories use the005 browser transaction and06 WorkspaceScope through commit.
Direct runtime financial DML remains denied, with FORCE RLS for reads. Test evidence
and independent implementation acceptance belong in the07 remediation report.
Shared snapshot/restore/cutover is separate; no new commercial/provider/consent policy.
