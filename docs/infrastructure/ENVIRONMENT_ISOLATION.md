# Environment isolation and production proposal

Implemented baseline: one private, synthetic-only development stack on the
approved Proxmox VM. The separate approved INFRA-REVIEW-01 work is preparing an
isolated review profile; implementation and deployment acceptance are pending.
No production or AWS resource has been provisioned. Review is not production.

| Environment | Permitted data | Isolation requirement |
|---|---|---|
| Local | Synthetic | Independent host-bound secrets, data volumes and test realm |
| Development | Synthetic; approved provider sandbox only in its task | Current stack accepts synthetic only; no provider credentials or ingestion |
| Review | Synthetic financial data and authorized project feedback | Independent Compose project, database, realm, credentials, cache and blob storage; no automatic financial memberships; source-bound release and ingress gates |
| Staging | Synthetic and separately approved sandbox | Separate deployment, DB instance, identity tenant, secrets and provider settings |
| Production | Authorized real-user financial data after release gates | Separate infrastructure/account boundary, identity, secrets, provider entitlements and access policy |

Do not repurpose this Compose project for staging/production, copy its `.env`
or seed credentials into another environment, or connect the runtime role to a
production database. Its scripts reject non-development/non-synthetic values,
foreign resource labels and host mismatch. Reset remains unavailable pending
P0-10 and cannot remove data now. Real authorization, tenant/RLS policies,
consent, retention and incident response must be delivered by their owning tasks.

The Phase0 AWS proposal is retained: ECS Fargate for containers, RDS PostgreSQL,
ElastiCache, SQS, Cognito, S3, KMS/Secrets Manager, ECR, CloudWatch, an Application
Load Balancer and WAF, with OpenTofu for infrastructure. This is a mapping of the
existing phase proposal, not a verified service selection, cost quote or live
deployment plan. Deployment/network/security ADRs, regional availability, costs,
backup/restore tests, data policy and explicit provisioning approval are required
before implementation. No cloud account or paid resource was used for P0-02.

RabbitMQ-to-SQS and Keycloak-to-Cognito are not transparent replacements. P0-12
must verify transport behavior (acknowledgments, visibility, retry/DLQ, ordering,
idempotency) before any queue decision is accepted. P0-05 must verify identity
claims, sessions and provisioning before a production provider change. Local
readiness is not evidence for either production contract.

The guest's4GiB/20GiB limit and owner-deferred backups apply to development only.
No reduced production sizing or backup waiver follows. Current measured headroom
belongs in the [P0-02 report](../implementation/phase-00/reports/P0-02_REPORT.md);
reassess with real app and worker loads before capacity claims. Review feedback has
a separate encrypted Proxmox backup repository and recovery gates; the development
backup deferral does not waive them. See [ADR-015](../decisions/ADR-015-project-collaboration.md).
