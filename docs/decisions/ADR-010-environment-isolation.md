# ADR-010 — Development and production isolation

Status: Proposed. Date:2026-12-02. Independent decision reviewer/revision: pending.

## Context

P0-02 requires reproducible synthetic development dependencies on the already
authorized compact VM. The phase requires independent environment secrets,
databases, identity and provider settings. Production has not been authorized.

## Alternatives

Sharing production services would cross the required data/credential boundary.
A separate cloud development stack would require new provisioning and cost
approval. The existing private VM supports the currently required dependencies.

## Decision

Propose the implemented development-only Compose boundary: fixed local Docker
target/project, internal network, host-bound generated secrets, instance-labelled
volumes and admin-owned DB guard. Publish only loopback OIDC through a small Caddy
gateway for SSH-tunnel use; the four dependencies retain only the internal bridge.
The gateway has normal host egress but no credentials or administrative endpoint.
P0-03 adds a separate loopback18000 API listener using the same gateway boundary;
the API remains internal-only and receives no migration/admin credential.
Separate runtime, migration and identity DB roles. Keep staging/production on
independent deployments, secrets, databases and identity/provider configurations.
See [environment isolation](../infrastructure/ENVIRONMENT_ISOLATION.md) and
[operator runbook](../development/INFRASTRUCTURE.md). This ADR records the scoped
implementation for review; it does not accept itself or authorize production.

## Consequences

No public administration or direct host access to data/broker/cache ports.
Docker/root operators remain trusted and can inspect container secrets. Host
pinning deliberately rejects copied `.env` files. Application migrations/reset,
tenant isolation and production TLS/secrets remain separate deliverables.
Rollback stops only this project's containers with `make down`, retaining data;
never recover by deleting volumes or replacing lost secrets.

## Reconsideration

Revisit with P0-05/11 identity/security evidence, a need for separate concurrent
environments, approved public review ingress, or a production deployment plan.

## CR-0001 approved amendment — 2026-12-02

Tenant-related scope is amended by accepted [ADR-014](ADR-014-tenancy.md) and the [CR approval](../implementation/phase-00/CR-0001_APPROVAL.md). Preserve all compatible original decisions and historical Proposed/review status; this amendment does not self-accept implementations. Use explicit tenant plus existing permissions, additive migrations and reviewed cutover; no first-party fallback, implicit admin finance, cross-tenant links or infrastructure expansion.

## P0-11 environment review

Consent/audit adds only an additive application migration and existing isolated
test harness use. No infrastructure, exposure, backup schedule, provider/data-mode
or deployed secret changes follow from it. Legacy consent-less sources and worker
scopes fail closed; a separately approved rollout must reconcile explicit grants
without inferring them from ownership. Existing protected synthetic recovery
checks do not establish customer erasure or authoritative revocation restore.
See [retention/recovery gates](../security/DATA_RETENTION.md). Historical Proposed
status remains; no production policy or shared migration is silently accepted.
