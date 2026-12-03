# ADR-014 — Explicit tenant security boundary

Status: **Accepted architecture scope**,2026-12-02, by the maintainer's approval of
CR-0001 reconciliation0.1. Implementation acceptance remains task/revision specific.
Evidence: [approval record](../implementation/phase-00/CR-0001_APPROVAL.md).
ADR-013 remains reserved for provider selection. The temporary
[CR proposal](ADR-PROPOSAL-CR0001.md) is preserved as input, not a competing decision.

Use one maintained modular monolith/shared PostgreSQL database with explicit tenant
roots, active memberships, safe versioned settings, verified transaction-local
tenant+actor context, same-tenant compound references and RLS plus service checks.
Keep global immutable issuer+subject identity. Tenant is not a financial workspace,
money owner or permission grant. No tenant/platform administrator financial bypass,
cross-tenant Unified, allocation, grant, source link or automatic customer matching.
The first-party tenant is an ordinary explicit row, never a request fallback.

The [canonical architecture](../architecture/MULTI_TENANT_ARCHITECTURE.md),
[reconciliation](../implementation/phase-00/reports/CR-0001_RECONCILIATION.md) and
approved task amendments define scope and migration strategy. Preserve exact Money,
immutable source facts, provenance/nulls, row locking, revisions, atomic allocations,
non-bypass app role, migration separation and hardened fixed writers. Append new
migrations; never edit applied history, infer tenant from email/name or reset data.

Amend only tenant-related scope of ADR-004/005/007/008/010. Their historical Proposed
decision status and implementation evidence remain explicit; this decision does not
retroactively approve every old ADR. Prefer shared resources now; per-tenant storage
or dedicated deployment remains a future reviewed option, not an isolation shortcut.

P0-03 supplies additive primitives/metadata; P0-04/05/06 integrate UI/session/workspace
contracts; P0-07 integrates finance. Independently review each slice. Do not expose
the partial stack on the live VM. Shared migration requires approved recoverable
synthetic snapshot/restore and final cutover gates. Work remains synthetic-only.

Defer partner management, billing, custom domains, SSO, SDKs, portability, live banking,
AI processing, lending and payments. Feature flags cannot activate unavailable
functionality or create permission/consent. Global identity/JWKS/revocation may
remain platform-scoped; private derived caches, locks and future jobs require tenant
and authorization scope. See roadmap impacts; no future phase is authorized here.
