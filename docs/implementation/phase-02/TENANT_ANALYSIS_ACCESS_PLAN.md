# Tenant analysis access — Phase2 delivery contract

Date: 2026-12-09. Product authority: [ADR-027](../../decisions/ADR-027-tenant-staff-analysis-access.md). Implementation: pending; existing Owner-restricted source behavior is not changed by this plan. Source draft provenance: [inputs](USER_STORY_SOURCE_INPUTS.json). This replaces the stale draft's proposed Phase1 extension and conflicting ADR-021 number, without reopening Phase1.

## Roles and separate workspaces

| Role | Effective planned read scope | Dashboard / exclusions |
|---|---|---|
| Tenant Administrator | All eligible customer accounts **and all transactions** in its selected tenant, by administrator role; no additional analyst self-grant | Management overview first; access to all tenant role groups and authorized analysis destinations |
| Statistics Analyst | Separately authorized protected aggregates | Statistics workspace; no identified account/transaction drill-down |
| Account Reviewer | Delegated client/account/field/period scope, including permitted balances/source freshness | Account registry/detail; no transaction feed without transaction capability |
| Transaction Analyst | Delegated transaction scope and necessary minimal account context | Transaction search/detail/evidence; no implicit management or financial mutation |
| Platform Operator | Separately authorized platform management, workflow and protected statistics | No global raw customer financial browser; a separately assigned tenant role requires explicit tenant context |

The analysis scope is not economic ownership, account usage designation, financial attribution or banking consent. Staff cannot accept customer agreements, repair customer banks, mutate bank facts, allocate money, export records, invoke external AI or erase data merely because they can read. Raw authorized analysis outputs are confidential identified data, never advertised as anonymous. No cross-tenant combined raw queries.

## Agreement and legacy users

P2-38 defines the versioned tenant-specific agreement, including identified human accounts/transactions review, profile purposes, covered resources/fields/period and whether later sources are covered. P2-41 presents it before activating the applicable analytical service and records the customer's own affirmative action: customer, tenant, document/version/digest, timestamp and effective state. Identity verification, joining, bank OAuth, financial processing consent and marketing remain separate. No fake verification or automatic legacy acceptance. Existing users need actual applicable acceptance or documented valid authority; until then staff reads fail closed while their independently authorized Owner access is preserved.

P2-41/22 explain refusal, changes and withdrawal, separate disconnect/revoke/delete operations, reviewed retention and actual service consequences. An accepted checkbox cannot override source/provider restrictions. No real customer records or live banking are authorized by this document.

## Existing task assignments and bounded completion

| Step | Required deliverable |
|---|---|
| P2-38 | Authority/role/purpose/field matrix, agreement evidence and legacy transition, source-rights intersection, lifecycle/session/step-up/audit contracts; pin actual API/RLS seams before writers |
| P2-31 | Current scoped staff grants/delegation and revocation, admin default all-account/all-transaction read scope, last-admin protection; membership endpoints remain minimized and do not return customer finance |
| P2-15 | Explicit bounded staff account/transaction readers, counts/search/detail and generated contracts with current agreement/role/source checks; preserve Owner and recipient routes unchanged |
| P2-34 | Management overview and left role accordion; administrator's eligible account/transaction browser, Account Reviewer and Transaction Analyst workspaces; aggregate workspace consumes only verified statistics projection |
| P2-41 | Customer agreement display/acceptance/refusal and resume-safe onboarding, including legacy no-backfill behavior |
| P2-50 | Typed role/dashboard/tool catalogue and approved specialist templates, linked to P2-34's actual destinations; template changes never widen permissions |
| P2-21/22 | Versioned invalidation, access transparency, withdrawal/deletion/export/restore and sanitized audit; every first reader/writer already enforces applicable fences |
| P2-24/51 | Integrated positive/negative/race/browser evidence with synthetic customers; distinguish contract/UI/mock proof from hosted provider or production permission |

P2-31/38/15 coordinate their concrete interfaces under advisory dependencies; these assignments do not add graph edges or a new implementation batch. A task cannot close a listed slice using a disabled placeholder alone: missing authority/reader/projection remains a visible follow-up or real blocker, never a claimed end-to-end pass. No change is required to closed tasks or P2-11/P2-14; their domain contracts are reused.

## Required evidence

| Case | Required observable result | Primary / integrated owner |
|---|---|---|
| TAA-01 | Administrator sees two different customers' eligible accounts and transactions in its tenant by role alone, including a covered later-linked account; no self-issued analyst role | P2-31/15; P2-24/51 |
| TAA-02 | Other tenant, inactive membership, missing agreement, expired source/purpose authority and forged scope fail for list/detail/search/count/evidence, with no hidden identifiers | P2-15/31/38; P2-24/51 |
| TAA-03 | Statistics-only sees aggregates; account-only sees no transactions; transaction role obeys client/account/field/period limits; delegation cannot exceed authority | P2-31/15/34; P2-51 |
| TAA-04 | Agreement identifies human readers and accounts/transactions; actual customer evidence saved; admin acceptance, stale version and legacy backfill denied | P2-38/41; P2-51 |
| TAA-05 | Revoke role, membership, agreement or source concurrently with read/job; invalidate pending response, cache, direct link and restore; no revived staff authority | P2-15/21/22/31; P2-24/51 |
| TAA-06 | Owner/source facts and narrow recipient envelope unchanged; no credentials/full numbers/tokens, finance mutations, export/AI capability or platform escalation from read role | P2-15/31/34; P2-24/51 |
| TAA-07 | Minimized attributable read/delegation audit; customer transparency and appropriate staff session checks; confidential detail is not ordinary telemetry | P2-38/15/22; P2-51 |
| TAA-08 | Separate administrator/specialist workspaces share one deterministic engine and exact Money; navigation and CLASSIC/MODERN do not change authority | P2-34/50; P2-24/51 |

The full accepted product criteria and draft detail status are in the [story map](USER_STORY_TASK_MAP.md), [TAD](../../design/TENANT_ADMIN_USER_STORIES.md), [TAN](../../design/TENANT_ANALYST_USER_STORIES.md) and [NAV](../../design/ROLE_BASED_SIDEBAR.md). Detailed TAD/TAN stories remain discussion drafts where no individual acceptance was recorded; the explicit administrator default, specialist direction and sidebar instruction are approved and are not held for redundant product confirmation.
