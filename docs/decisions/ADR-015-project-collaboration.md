# ADR-015 — Separate project collaboration authorization and portable review storage

Status: **Accepted design scope**, 2026-12-03, from the maintainer's
«Подтверждаю» approving [INFRA-REVIEW-01](../infrastructure/REVIEW_ENVIRONMENT_PLAN.md).
Implementation and deployment acceptance remain independent, revision-bound gates.
ADR-013 remains reserved for provider selection; ADR-014 stays in force.

Reuse the modular application, global issuer/subject identity, BFF session and
PostgreSQL. Project collaboration has explicit project grants, roles and visibility;
these grants never create financial tenant membership, workspace access or consent.
A project belongs to an immutable tenant root. A collaboration transaction verifies
active actor, project grant, project and tenant state, locks them through commit,
and sets transaction-local actor/project context. It deliberately does not construct
a financial VerifiedTenantScope: project access must work without a financial grant.
Financial endpoints retain their existing verified tenant/workspace checks.

Use compound tenant/project references, FORCE RLS, a non-bypass runtime role and
service checks for notes, attachments and audit. Runtime cannot directly administer
projects/grants, rewrite audit history or mark files clean. Privileged grant,
redaction and scanner operations use narrow fixed-path functions or the guarded
migration operator. Redaction hides retained historical text from customer roles;
administrative recovery records remain protected pending approved retention/purge.

Git manifests and acceptance evidence remain authoritative. Publish only a bounded,
validated customer-safe snapshot with source revision/content digest, source state,
generation time and stale/failure markers. Feedback is untrusted data. It cannot
change specifications, manifests or agent instructions automatically.

Store file metadata in PostgreSQL and bytes behind a storage interface, using UUID
keys in protected persistent local storage today. Quarantine until bounded content
validation and real private malware scanning succeed; fail closed on errors. An
S3-compatible adapter is future work and introduces no current AWS dependency.

Run review in an independent synthetic-only Compose project, realm, database,
credentials, cache and volumes. Reuse existing ingress with host and path policies;
private candidates are not accepted stable deployments. Keep development intact.
Take encrypted off-guest consistent recovery sets covering DBs, files and private
configuration; prove restores and access controls before customer persistence.
The current Proxmox backup repository shares the physical host failure domain.
External independent disaster recovery remains a separately approved improvement.

Consequences: collaboration schema and operational lifecycle add bounded storage
and scanner capacity requirements on the approved 4 GiB/20 GiB guest. Sequential
operation and measured resource checks are required; no automatic resize or AWS
migration. See [architecture](../architecture/PROJECT_PROGRESS_PORTAL_ARCHITECTURE.md),
[access controls](../security/PORTAL_ACCESS_CONTROL.md) and
[runbook](../operations/REVIEW_DEPLOYMENT_RUNBOOK.md).
