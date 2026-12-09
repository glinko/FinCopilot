# Tenant administrator and specialist analysis access — report

## Maintainer direction and clarification

Date: 2026-12-09. User supported the tenant-admin stories with an important change:
the tenant administrator can view all customers' accounts, assign specialist roles
for statistics/account/transaction analysis, customers sign an analysis agreement
at registration, and specialists have their own dashboards.

A single scope question was asked: whether administrator default access includes
transactions. User explicitly replied **«Все счета и транзакции — по роли администратора»**.
The default is now decided, not pending and not sent for repeat confirmation.

Product direction is confirmed; exact revised TAD/TAN criteria and new technical
role/agreement/RLS contracts are not misreported as independently accepted or implemented.
Current actual runtime remains Owner-restricted. No customer access/consent, paid
service, deployment, source implementation or task completion occurs in this run.

## Baseline and reconciliation

- Source `65af0dd2e7dc05c68a6b5840d89ffd122516c0bf`, branch `codex/p1-16-financial-taxonomy`.
- Worktree `C:\Users\admin\FinCopilot`, Windows/PowerShell. Captured 50 prior artifact/source hashes outside repository; ADR-021 target was verified free before creation.
- Read root AGENTS, ADR-014, ADR template, current access/consent/tenant contracts, TAD/admin/registration/statistics plans, lifecycle/planning policies and relevant phase handoffs.
- Existing code has `tenant_user`/`tenant_admin`, Owner/source consent and no staff-wide financial read. Root no-bypass, independent tenant/source/consent and exact financial invariants remain intact.
- New product direction extends **authorized readers within the same tenant**; it does not grant BYPASSRLS/global source SELECT or transfer source ownership. Source Owner path and existing absent-grant/foreign-scope/revoked negatives stay valid.
- Existing ADR-014 and accepted reports are preserved. New ADR-021 is **Proposed technical decision**, not a silent edit of accepted architecture or independent technical acceptance.

## Delivered scope

[TENANT_ANALYSIS_ACCESS_PLAN](../TENANT_ANALYSIS_ACCESS_PLAN.md) records the decision,
role matrix, versioned registration agreement, scoped staff grants/source conditions,
separate dashboards, A–E bounded work packages and 16 TAA cases.

Tenant Administrator includes all authorized own-tenant accounts+transactions by
default. Narrow profiles: Statistics Analyst (aggregates), Account Reviewer (identified
accounts), Transaction Analyst (authorized transactions). Platform operator remains
management-only unless separately and explicitly granted a valid tenant role/context.
No bank token sharing, customer impersonation, source edits, money movement or implicit
export/AI capability. Role/persona, brand, Classic/Modern and financial scope stay separate.

[TAD stories](../../../design/TENANT_ADMIN_USER_STORIES.md) version 0.2 updates the prior
blanket no-financial-view assumptions and adds TAD-14–16 for full admin account/transaction
read, specialist delegation and agreement coverage (16 stories, 48 draft criteria).
[TAN draft](../../../design/TENANT_ANALYST_USER_STORIES.md) adds eight specialist stories
with 24 criteria. Core product roles/default access are already confirmed; detailed
drafts do not create a redundant approval request for that direction.

Agreement scope explicitly names identified human account/transaction access, tenant,
actor, document/version, purpose and resource coverage; no legacy acceptance backfill
or accepting for customers. Agreement/source/role/withdrawal/lifecycle remain independent.
Validity of actual legal/provider terms and permissible processing must be reviewed for
customer deployment; no universal legal approval is inferred from the signed form.

## Documentation impact

Policy: DOCUMENTATION_LIFECYCLE / PHASE_PLANNING_PROTOCOL. Material user instruction
triggers targeted downstream reconciliation; product target versus current implementation
is visibly separated, rather than rewriting old tests as if they proved staff access.

| Document | Action |
|---|---|
| [Access plan](../TENANT_ANALYSIS_ACCESS_PLAN.md) | Create product decision, roles/agreements/grants, dashboards, A–E/TAA scope |
| [ADR-021](../../../decisions/ADR-021-tenant-analysis-access.md) | Create proposed technical extension, preserve ADR-014 |
| [Tenant-admin stories](../../../design/TENANT_ADMIN_USER_STORIES.md) | Update direction, amend old restrictions, 16 stories/48 criteria |
| [Analyst stories](../../../design/TENANT_ANALYST_USER_STORIES.md) | Create separate role-specific discussion draft, eight stories/24 criteria |
| [PROJECT_VISION](../../../../PROJECT_VISION.md) | Record later maintainer product amendment without erasing historical CR scope |
| [Architecture](../../../architecture/MULTI_TENANT_ARCHITECTURE.md) | Dated updated target; current Owner-based source remains explicit |
| [Admin plan](../TENANT_ADMIN_PLAN.md) | Version 0.5, current role matrix and analyst direction |
| [Registration plan](../TENANT_REGISTRATION_PLAN.md) | Versioned identified-data analysis agreement and legacy/source conditions |
| [Statistics plan](../TENANT_STATISTICS_PLAN.md) | Distinct aggregate versus identified analyst authority; OPD unchanged |
| [Access controls](../../../security/ACCESS_CONTROL.md) | Future positive staff predicates, no-bypass/current-runtime distinction |
| [Consent model](../../../security/CONSENT_MODEL.md) | Analysis agreement is separate; existing allowed purposes unchanged |
| [Classification](../../../security/DATA_CLASSIFICATION.md) | Identified financial reads, staff grants/agreement/read-audit sensitivity |
| [Retention](../../../security/DATA_RETENTION.md) | Grant/agreement/audit/results lifecycle and restored revocation |
| [Design System](../../../design/DESIGN_SYSTEM.md) | Separate analyst personas/dashboards and common financial engine |
| [Phase1 README](../README.md) | Updated direction/default scope, unchanged continuation/states |
| [P1-20](../P1-20_API_UI.md) | Dedicated role-aware UI and authorized API handoff |
| [P1-25](../P1-25_INTEGRATION_REVIEW.md) | Positive/negative TAA matrix, source-owner regressions and accepted OPD integrity |
| [Phase1 specification](../../../phases/PHASE_01_FINANCIAL_DATA_FOUNDATION.md) | Additive role/agreement/RLS reconciliation input |
| [Phase2 specification](../../../phases/PHASE_02_FINANCIAL_ANALYTICS.md) | Separate specialist analytical workspaces with common calculations |
| [ROADMAP](../../../../ROADMAP.md) | New amendment section 2.6/current action row, no code completion claim |
| This report | Record instruction/answer, scope, checks and honest limitations |

Deferred actual contracts: field/period granularity, exact schema and authorization
records, customer disclosures/e-sign/legal/provider terms, lifecycle/step-up/audit policy,
generated APIs and operational rollout. These require concrete reconciliation in A/B,
not another user confirmation of all-account/all-transaction admin intent. No new
manifest ID/schema/denominator or automatic task batch; no obsolete closed tasks reopened.

## Security and evidence

Only documentation changed. No customer records accessed, fixtures executed, messages
sent, role/consent granted, bank call made, infrastructure/shared realm changed or
application tests run. FTC Start with Security / Protecting Personal Information were
consulted 2026-12-09 for need-to-know design; they do not prove specific contractual/legal
authority or compliance. Links and limits are recorded in the access plan.

Additive migrations/readers must preserve canonical UUIDs, ownership/facts/Money,
scope/consent generations and current Owner regressions. Agreement/role/source loss
must fence APIs/jobs/cache/pages and restore. Audit is protected and redacted. New
staff read is a positive approved permission path, not suppression of existing denied tests.

| Check | Exact command | Result |
|---|---|---|
| Documentation / preservation | `python "$env:TEMP\fincopilot-tenant-analysis-docs-check.py"` | Exit 0: 21 UTF-8 documents, 348 relative links/anchors, 16 TAD/48 criteria, eight TAN/24 criteria, TAA16/A–E; admin transaction default confirmed, ADR-021 Proposed, nine OPD digests preserved; source/manifest/AGENTS/ADR-014 and 35 prior artifacts unchanged |
| Whitespace | `git diff --check -- PROJECT_VISION.md ROADMAP.md docs/architecture/MULTI_TENANT_ARCHITECTURE.md docs/design/DESIGN_SYSTEM.md docs/implementation/phase-01 docs/security docs/phases/PHASE_01_FINANCIAL_DATA_FOUNDATION.md docs/phases/PHASE_02_FINANCIAL_ANALYTICS.md` | Exit 0, no findings |
| Manifest | `Get-FileHash docs/implementation/phase-01/implementation.yaml -Algorithm SHA256` | Baseline `95ac782a7d6cf7c97d9a2df4c7855615034a5f1f56b7a1b4152f18633863075c`; checker asserts unchanged |

Checker verifies UTF-8/relative links, 16 TAD/48 criteria, eight TAN/24 criteria,
TAA-01–16/A–E, resolved default transactions decision, unchanged source/manifest,
AGENTS/ADR-014, frozen accepted OPD-17–25 sections/digests and unrelated baseline hashes.
No documentation checker is claimed as RLS/privacy/provider evidence.

## Rolling-wave assessment and handoff

Active Phase1 keeps 16 verified closed steps through P1-16 and current P1-17 selection;
mandatory denominator/progress percentage and milestone crossing not inferred. Phase1
agreement/grant/read contracts, N+1 Phase2 specialist dashboards and N+2 Phase3 evidence
consumers are affected: all must preserve purpose/tenant boundaries, and analyst read
does not grant tax/decision writes. AI external processing remains a separate Phase5
scope; actual customer/provider/legal and independent phase/release gates remain.

Next safe work: one bounded A reconciliation with accepted product matrix, synthetic
positive/negative fixtures and concrete unresolved contract decisions. No blocking user
question remains about administrator default transaction access. Documentation checks
passed; application/technical ADR implementation is not claimed completed.
