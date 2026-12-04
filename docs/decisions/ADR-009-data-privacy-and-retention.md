# ADR-009 — Explicit processing consent and data lifecycle

Status: Proposed. Date:2026-12-04. P0-11 implementation record; independent
maintainer decision/acceptance pending. Accepted ADR-014 remains authoritative.

## Context and alternatives

Identity, tenant membership and workspace ownership do not establish purpose
consent. Role inference or silent backfill conflates independent boundaries.
Service-only checks leave raw database access and queued jobs uncovered. A full
live-provider privacy/deletion platform is outside Phase0.

## Proposed decision and implementation

Use explicit versioned grantor/tenant/source-workspace/purpose consent for
synthetic financial_data and synthetic_demo. No default/migration grants.
Financial RLS and narrow source writers require active consent; protected writes
hold shared consent locks through commit, while revoke takes an exclusive lock.
Worker scopes bind exact immutable consent ID/revision. Regrant creates a new
record and cannot revive an old queued scope. Closed audit schemas cover consent,
tenant/Owner/provider/service lifecycle controls with truthful DB-derived actors.

Keep revocation, disconnect, deletion and offboarding distinct. Preserve exact
owned-demo cleanup and prior protected-backup scope. No production retention
period, legal hold, deletion SLA or provider-data right is approved. See the
[consent contract](../security/CONSENT_MODEL.md) and
[retention record](../security/DATA_RETENTION.md).

## Consequences and reconsideration

Legacy sources/unbound workers are inert until explicitly authorized. Shared
rollout needs independent approval/recovery evidence; historical migrations stay
immutable. This contract does not establish live account/profile consent,
employee sharing, portability, provider purge or backup erasure. Reconcile under
Phase1 and production privacy review. Preserve facts only for justified retention;
financial integrity never grants indefinite storage authority.
