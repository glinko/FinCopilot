# ADR proposal — Shared product core with explicit tenant security boundaries

**Status:** Proposed; do not mark accepted without maintainer approval.  
**ID:** Temporary CR-0001; choose next unused ADR number after inspecting actual repo.  
**Related:** Phase 0, P0-05/06/07, MULTI_TENANT_ARCHITECTURE.md.

## Context

The current design describes users and financial workspaces, not a fully independent B2B2C organization boundary. The project is reportedly at P0-07. Retrofitting isolation after financial and provider records exist would increase migration and leakage risks. Preserve already accepted working components where compatible.

## Options

1. **Single tenant now; retrofit later.** Lowest immediate effort; future scope, migration and identity ambiguity. Not preferred if white label is a product objective.
2. **Shared application and database with explicit tenant boundary.** Central policy and PostgreSQL row-level security, tenant-consistent foreign keys, application-level grants, scoped non-DB resources. Proposed baseline for synthetic development. Requires rigorous testing and operational controls.
3. **Database/schema per tenant or dedicated deployments.** Stronger operational separation depending on configuration; higher provisioning, migration and monitoring costs. Reserve as a future enterprise option; not a substitute for user/workspace authorization.
4. **Separate product forks.** Maximum customization at the cost of divergent fixes and audit surfaces. Avoid absent a separately approved business case.

## Proposed decision

Choose option 2 for Phase 0, subject to audit. One logical first-party tenant plus independent synthetic tenants; global identity may authenticate, but authorization is tenant scoped. Tenant membership, workspace membership, financial attribution, feature entitlement, and purpose-specific access grants are independent. A shared platform never grants implicit cross-tenant access. Prefer existing UUIDs and domain conventions. Use non-bypass database roles and tenant-consistent constraints. Preserve the ability to route a tenant to isolated storage later without implementing a routing platform now.

## Consequences

Identity, workspace and financial data contracts must carry verified tenant context. Existing migrations, API clients, caches, jobs, exports and tests may need targeted changes. Introduce backward-compatible migration only where safe; reject ambiguous ownership. Tenant admins and platform operations do not gain financial access by default. Defer production partner administration, custom domains, SSO federation, billing, partner APIs and lending. Provider configuration is a namespace/contract seam only in Phase 0.

## Evidence and acceptance

Review actual identity/workspace design, data migration plan, cross-tenant positive and negative tests using runtime DB role, cost/complexity and provider feasibility questions. Reconcile existing ADRs rather than duplicating them. Approval must identify reviewed revision, decision, scope, exceptions and owner. Record rejection/alternatives if chosen; update dependent specifications and roadmap. Reassess at first partner pilot or materially changed data isolation requirements.

## CR-0001 approved amendment — 2026-12-02

The [maintainer-approved reconciliation0.1](../implementation/phase-00/CR-0001_APPROVAL.md) adopts foundational scope and integrates it into authoritative vision/Phase0–3/task specs and ADR-014. Original proposal text is retained as history. Commercial rights/features remain unapproved unless separately recorded; implementation/CR closure remain independently gated.
