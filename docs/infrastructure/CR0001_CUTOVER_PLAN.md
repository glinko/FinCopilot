# CR-0001 shared cutover proposal — not executed

Status: **proposed for separate maintainer approval**. This document grants no
deployment, shared snapshot, data copy or CR closure permission. Ongoing automated
backups remain owner-deferred. The isolated recovery proof is different from a
backup of the working development system.

Target remains VM109/fincopilot-dev,4GiB RAM/20GiB disk, private loopback ingress,
source `/srv/fincopilot/source`. Preserve the deployed original07 image digests,
shared p007_0004 DB, realm, identity issuer/subject and protected existing secrets.

## Approval package before any shared operation

- Pin independently accepted07 source/receipt, matched API/web images and tests.
- Re-run read-only ownership/environment guard, role, image, capacity and health
  discovery; inventory synthetic rows, stable IDs, current/historical currency
  totals, exact source revisions/allocations/classifications/null balances.
  Unknown/customer data stops the operation; no inference from names/email.
- Review complete workspace/owner→tenant and connection→provider namespace mapping,
  including every historical actor membership. Keep mapping private outside Git.
  Explicit membership preparation is separate from migration; no blanket grant.
- Approve an owner-only directory outside checkout under deployment-records,
  mode0700 with snapshot/map/receipt files0600. Measure DB/dump/restore space first;
  refuse inadequate capacity, no automatic resize or unrelated image/volume pruning.
- Approve the maintenance window, protected financial DB pg_dump/restore rehearsal,
  old/new image transition and concrete recovery checkpoint. Record reviewer and
  exact authorized paths/retention, not merely a general statement that backup works.

## Proposed ordered procedure

1. Stop application writes/ingestion and drain sessions/jobs for this service only;
   no live providers/jobs currently exist. Keep private ingress unavailable during
   the transition. Do not modify Keycloak realm/users, parent-site access policy,
   networking, sizing or unrelated services. Retain original image digests/config.
2. Produce a consistent custom-format financial DB dump through the existing
   guarded operator channel, with credentials supplied privately and no SQL/row/
   token output. Preserve permissions/checksum/guard/schema/version receipt. Do
   not export PostgreSQL global role secrets or put the archive in source/logs.
3. Restore that protected synthetic snapshot into separately owned disposable
   resources. Verify guard/roles, counts/stable IDs/all old fields/exact currency
   totals/history/nulls; apply the reviewed maps and0005→0006→0007 sequence there.
   Prove old-data recovery and upgraded permission/invariant checks before touching
   the working DB. The existing fixture-only recovery proof is not a substitute
   for this target-specific approval and rehearsal.
4. During the approved window expand shared DB through0005, apply only explicit
   verified tenant memberships/settings, then0006 workspace map and0007 namespace
   map using migration-only credentials. Never rewrite applied SQL, reset data,
   run unscoped old writers or silently map an ambiguous record.
5. Start only the matching accepted API/web images. Preserve global issuer/sub,
   client configuration, encryption keys and global revocation. Old incompatible
   browser sessions must fail closed and reauthenticate; do not copy/replay tokens
   or globally purge another service's Redis data. Verify readiness/head and scoped
   sign-in/selection/Owner/denial flows before restoring private ingress.
6. Compare all financial integrity/ownership/history evidence. Record exact
   deployed source/images/head, acceptance and recovery location privately. No
   public access, provider connection or automatic P0-08 dispatch follows.

On any mapping, schema, financial or authorization discrepancy, keep ingress
closed and stop affected writes. Use reviewed forward repair or the approved
protected restore with the original matching images. Destructive downgrade is
unsupported. Never call a partial or untested rollback successful. Snapshot
retention/deletion is an explicit maintainer decision; no indefinite backup
service or unapproved data lifecycle is introduced.

Independent07 implementation acceptance, explicit CR gate closure and this shared
cutover approval are separate recorded decisions. See the [financial runbook](../development/FINANCIAL_DOMAIN.md)
and [07 report](../implementation/phase-00/reports/P0-07_CR-0001_REMEDIATION.md).
