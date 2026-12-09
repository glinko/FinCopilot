# ADR-027 — Tenant staff analysis access

Date: 2026-12-09 (America/New_York).
Status: **Maintainer-approved product amendment; technical implementation pending.**
Authority: the maintainer explicitly confirmed “Все счета и транзакции — по роли администратора” and requested reconciliation into the current Phase2 pack. This approves the product boundary below, not a completed migration, tested RLS design, legal opinion, live-data activation or phase acceptance.

## Context and decision

The earlier tenant-administration scope excluded customer finances altogether. That exclusion remains historical evidence of the original Owner-restricted runtime; it is superseded for future Phase2 tenant-staff analysis by this decision. Existing accepted task reports and ADR-014/021/022/023/025/026 are not rewritten. In particular ADR-021 is the accepted **limited business projection** decision; the stale planning draft named ADR-021-tenant-analysis-access was never that accepted decision.

An active Tenant Administrator has read access by that role to **all eligible customer accounts and all their transactions within its selected tenant**. A second self-assigned analyst role, per-customer manual staff grant or Owner impersonation is not required to activate the administrator's role scope. Every customer/resource still requires effective customer analysis authorization and source/provider/purpose rights. “All” means all eligible tenant resources, including later connected sources only where the current agreement and source rights actually cover them. Being another tenant's administrator grants nothing here.

The administrator can delegate narrower profiles: Statistics Analyst (approved aggregates only), Account Reviewer (authorized account details, balances and freshness, without transaction access), and Transaction Analyst (authorized transactions and necessary minimum account context). Delegations bind tenant, client/account scope, fields, purpose and period; grantors cannot exceed their delegation authority. Multiple profiles may coexist. Ordinary customer enrollment creates none of these staff powers.

The administrator has its management dashboards first in the left sidebar and can expand all tenant role groups. Specialists receive their own authorized dashboards/tools. Expansion and navigation neither assign roles nor impersonate customers. Platform Operator remains a separately granted platform context: management and protected aggregates do not confer global raw financial access.

## Agreement and authorization boundary

Registration must disclose **identified human review of accounts and transactions** by tenant administrators and authorized specialists. Calling this only anonymous statistics is insufficient. Record the customer's own action against tenant, document ID/version/content digest and timestamp. No administrator acceptance on a customer's behalf, automatic acceptance migration for existing customers, or inference from banking OAuth, login, marketing consent or membership is allowed. Explain refusal, withdrawal and applicable retention consequences. Legal text and provider rights require their applicable release review; the product decision is not a universal data-use license.

The staff read predicate is verified identity + active staff membership + selected active tenant + effective role scope + permitted resource/field/period/purpose + effective customer analysis authorization + valid source/provider rights + current authorization generations. The administrator's role supplies the broad tenant staff scope; the other checks still apply.

Implement an explicit server-side staff read path with actual database isolation, separate from the customer's Owner path and the narrow ADR-021/022 recipient projection. Never widen the eight-field recipient envelope, transfer ownership or use BYPASSRLS. Enforce lists, details, search, counts, aggregates, pagination, jobs, caches and direct URLs. Permission loss invalidates stale responses and queued processing. No credentials, provider/session tokens, full bank/card numbers or unnecessary identity fields in staff results. Staff reads do not grant bank connection management, classification/allocation writes, exports, external AI processing, money movement or financial erasure.

## Delivery and compatibility

The [Phase2 task map](../implementation/phase-02/USER_STORY_TASK_MAP.md) assigns the extension to existing pending steps: P2-38 contracts/agreement; P2-31 delegation; P2-15 authorized read interfaces; P2-34 administrator and specialist workspaces; P2-50 approved role/dashboard catalogue; P2-21/22 invalidation/privacy; P2-24/51 integrated proof. First reads must have their authorization fences already in place; later integration is not permission to defer them.

Dependency lists remain advisory. Verify the actual contract before each affected slice; record a real missing interface as a blocker rather than changing closed producers or introducing a circular hard dependency. This amendment does not modify the 52-task manifest, closed steps, P2-11 or P2-14. The existing runtime remains Owner-restricted until the extension is implemented and verified. A consumer can reuse completed financial functions under the new read authorization without changing their accepted semantics or claiming they already support staff access.

ADR-025's one principal-wide CLASSIC/MODERN preference remains authoritative. Role, tenant brand, workspace and presentation mode are separate dimensions. No per-tenant presentation preference or PROFESSIONAL implementation is introduced.

## Alternatives and validation

Retaining the absolute metadata-only administrator restriction contradicts the explicit product decision. Giving every platform operator global customer reads, making agreement acceptance substitute for all source rights, or impersonating an Owner would violate the approved boundary. A separate mandatory transaction role for the administrator contradicts the confirmed default.

Positive tests must demonstrate an administrator reading two different customers' eligible accounts and transactions without extra analyst grants. Negative and race tests must cover another tenant, a missing/withdrawn agreement, expired source rights, revoked membership/role, aggregate-only access, account-only access, restricted analyst fields/periods and stale caches/exports/jobs. Run actual restricted PostgreSQL/RLS, API and browser checks against synthetic fixtures; planning documents are not passing evidence. Audit accesses and delegations with minimized actor/tenant/purpose/version/outcome references, without transaction bodies or financial values in ordinary logs.

Material changes to these product boundaries, actual data rights, lifecycle or technical authority require a traceable decision. Routine implementation choices inside this approved boundary do not require repeating product approval.
