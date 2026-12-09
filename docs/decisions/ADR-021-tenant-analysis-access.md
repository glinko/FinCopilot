# ADR-021 — Purpose-scoped tenant staff analysis access

Status: **Proposed technical decision**. Date: 2026-12-09.
Product direction: explicit maintainer instruction to give tenant administrators
read access to all eligible customers' accounts and all transactions, delegate specialized analytical
roles, capture an analysis agreement at registration and provide separate analyst dashboards.
Implementation/source: unchanged; no independent technical acceptance or deployment.

## Context

[ADR-014](ADR-014-tenancy.md) accepted the original isolation/Owner-access foundation;
current source/RLS does not supply cross-customer analyst reads. New product direction
extends within-tenant authorized readers while preserving ownership, tenant isolation,
read-only banking, independent purpose/consent and no platform-operator financial bypass.
The accepted ADR is preserved; this proposal does not retroactively change its evidence.

## Alternatives

1. Keep owner-only sources and aggregate-only administration: preserves existing scope
   but cannot meet the updated account/transaction-analysis requirements.
2. Give tenant_admin global SELECT/Owner impersonation or trust agreement checkbox alone:
   rejected; breaks least privilege, source/purpose controls and isolated tenant reads.
3. Add tenant-scoped analysis permissions intersected with customer analysis authorization,
   source/data rights and field/period constraints: proposed choice.

## Proposed decision

Retain customer Owner path. Add separate current staff membership/role grants and
customer analysis-authorization records, pinned to selected tenant, document/policy
version, purpose and resource/field/period scope. Server/RLS use explicit positive
predicates; no superuser/BYPASSRLS, financial fact mutations or cross-tenant matching.
Bank authentication tokens are never delegated to staff browsers.

Tenant-admin's all-eligible-account and transaction view is the confirmed product target. Aggregate,
account-review and transaction-analysis capabilities are distinct and delegable only
within approved tenant authority. Maintainer explicitly answered the follow-up:
«Все счета и транзакции — по роли администратора». Tenant-admin therefore includes
both account and transaction read for the authorized tenant scope by default;
no repeat product confirmation or separate transaction-role grant is needed.
Platform-operator OPD requirements and their frozen acceptance sections stay unchanged.

Versioned registration agreement/disclosure must name identified staff account/
transaction access and purposes, not imply that everything is anonymous. Valid legal/
provider terms and source rights are independent; legacy grants are not backfilled.
All APIs/jobs/caches/audit/export paths recheck current authority and revocation.

Separate tenant-administration/statistics/account-review/transaction-analysis views
share canonical money calculations, source provenance and authorized APIs. Raw detail
read uses a distinct authorized view, not a bypass of the protected aggregate release.

## Consequences and supersession boundary

If accepted and implemented at a reviewed revision, this ADR supersedes only the
earlier assumption that no tenant staff can receive within-tenant identified financial
read. It does not supersede ADR-014 tenant boundaries, read-only banking invariants,
source facts, no-administrative-bypass enforcement, platform-operator restrictions,
phase acceptance, production/customer-data or deployment gates.

Until that point current Owner-based runtime remains unchanged. [Implementation plan](../implementation/phase-01/TENANT_ANALYSIS_ACCESS_PLAN.md)
records the confirmed product direction, open mapping details, A–E slices and TAA tests.
Future implementation needs additive nonempty migration, explicit capabilities,
agreement/role lifecycle, real RLS/browser/concurrency/audit evidence and rollback/
forward-fix. Criticality alone adds no redundant independent step gate under the
current step policy; phases still require independent acceptance.

## Reconsideration

Revisit on product clarification of default transaction access, legal/provider rights,
fine-grained client/source sharing, revocation/retention and disclosures, or a material
change to tenant/source architecture. No customer-data use or external AI is enabled
by product approval or this Proposed document.
