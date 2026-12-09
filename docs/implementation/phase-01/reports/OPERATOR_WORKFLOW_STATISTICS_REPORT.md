# Operator workflow and tenant statistics — planning report

## Authority and outcome

Date: 2026-12-09. Maintainer supported the original dashboard direction and explicitly requested pinned tenants, saved filters, issue assignees, in-progress/snooze and per-tenant statistics, including customer counts and personal/business account shares. Additional metrics were requested as proposals.

Product feedback is recorded; independent planning/implementation/phase acceptance is not inferred. Documentation delivery prepared; new collection/access contracts remain proposed. No code, customer data processing or automatic implementation task dispatch.

## Baseline and inspection

- Source `65af0dd2e7dc05c68a6b5840d89ffd122516c0bf`, branch `codex/p1-16-financial-taxonomy`, worktree `C:\Users\admin\FinCopilot`.
- Windows/PowerShell. Prior Modern/history/provider/admin/registration stories/report work preserved; 42 prior artifact/source hashes captured outside repository before editing.
- Inspected dashboard stories/admin plan, actual `account_setup.py` designation, current tenant contracts and classification/consent/retention/access requirements, Phase2 and Phase1 testing/planning handoff.
- Actual designation values are personal/household/business/mixed/unknown. They are independent of bank account type and legal ownership. No new aggregate reader/collector was found or implemented; existing source-owner/consent enforcement is not expanded by admin role.
- Prior P1-16 checkpoint and P1-17 continuation remain unchanged. No numerical mandatory denominator asserted.

## User-story additions

[Stories](../../../design/PLATFORM_OPERATOR_DASHBOARD_USER_STORIES.md) version 0.2 retains OPD-01–16 and adds:

- OPD-17/18 personal pins/order and named saved filter conditions, rechecked against current authority.
- OPD-19 eligible issue assignment without permission delegation or unsolicited notifications.
- OPD-20 in-progress workflow independent of actual finding resolution.
- OPD-21 personal snooze/due time; unresolved/critical findings remain visible, expiry/cancel/escalation/revocation protected.
- OPD-22/23 customer population and explicit account designation shares.
- OPD-24/25 proposed product/operational aggregates and privacy/quality states.

Twenty-five stories each have four acceptance criteria; new workflow/metric slice references and maintainer decisions replace the earlier optional-only entries. Original preparation report remains unchanged as historical evidence for its 16-story revision.

## Statistics design and privacy findings

[TENANT_STATISTICS_PLAN](../TENANT_STATISTICS_PLAN.md) is a child of existing PLAN-TENANT-ADMIN-001, not a new executable task. Ten TSM definitions cover customers/growth, activity, onboarding, connected-customer share, account usage designation, connectivity/freshness, optional feature adoption and management readiness. Twelve TST cases cover definitions, dedup, authority, small cohorts/differences, retention, suppression and real isolation.

The proposal distinguishes restricted registry counts, behavioral events and financial-derived aggregates. No assertion that removing names or hashing IDs creates anonymity. A candidate ten-contributor threshold is for synthetic threat-model evaluation, not a legal rule or anonymity proof. Exact operational totals can be additional side information; complementary cells/time comparisons need review. UI/API cannot return hidden exact numbers underneath suppressed charts.

Metric purposes, provider/tenant contract rights, notices/consent where required, retention and disclosure rules must be resolved before actual customer collection. Existing financial_data consent does not silently grant product analytics. Raw/pseudonymous source processing remains restricted to an explicitly authorized collector; no customer financial admin browse, external analytics/AI submission, universal DB grant, cross-tenant identity matching or public benchmarks.

NIST SP 800-188 guidance and FTC's historical 2012 report were consulted on 2026-12-09 and linked in the plan. They are not interpreted as universal current legal authorization, provider permissions or a certification. This work is synthetic planning only.

## Documentation impact

Policy: [DOCUMENTATION_LIFECYCLE](../../DOCUMENTATION_LIFECYCLE.md). Trigger: explicit product additions and new aggregate-processing proposal.

| Artifact | Change |
|---|---|
| [Dashboard stories](../../../design/PLATFORM_OPERATOR_DASHBOARD_USER_STORIES.md) | Version 0.2, 25 stories, workflow/statistics and updated decisions |
| [Admin plan](../TENANT_ADMIN_PLAN.md) | Version 0.3, preference/workflow contracts and separate statistics scope |
| [Statistics plan](../TENANT_STATISTICS_PLAN.md) | New metric definitions, access/privacy/lifecycle, S0–S3 and TST cases |
| [ROADMAP](../../../../ROADMAP.md) | Add maintainer additions and stats sequencing to existing admin proposal |
| [Design System](../../../design/DESIGN_SYSTEM.md) | Current story count, workflow controls and truthful metric privacy states |
| [Data classification](../../../security/DATA_CLASSIFICATION.md) | Proposed inventory note; linkable collector state versus minimized projection |
| [Consent model](../../../security/CONSENT_MODEL.md) | Proposed purpose review; existing allowed purposes/rights unchanged |
| [Data retention](../../../security/DATA_RETENTION.md) | Proposed contribution/snapshot/preferences lifecycle, no invented retention period |
| [P1-25](../P1-25_INTEGRATION_REVIEW.md) | Workflow races/isolation plus TST evidence handoff |
| [Phase2 specification](../../../phases/PHASE_02_FINANCIAL_ANALYTICS.md) | Proposed guarded aggregate analysis, distinct from customer financial dashboards |
| This report | Record requested changes, source facts, privacy research and documentation evidence |

Deferred until affected implementation: actual purpose/role/schema/API/collector contracts, control-plane event models, privacy policy/legal/provider decisions and production retention/release. Identity/security/product/provider/domain/QA owners revisit these at admin A/B and stats S0. Existing accepted ADR/security enforcement and historical reports are preserved; dated proposed notes do not activate new access.

## Contracts, tests and rollback

No code, migration, secret, service, provider request, message or production setting changed. Future storage uses next available additive migration and scoped non-bypass writers/projections; preferences/private results cannot survive access loss in cache. Source finding/workflow/snooze remain separate and versioned. Stats never use bank refresh merely to serve dashboard.

Application/database/browser/provider tests were **not run**. Synthetic privacy attack scenarios are requirements, not passing evidence. Documentation rollback is revision/removal of these additions while preserving earlier work; no financial data rollback required.

| Check | Exact command | Result |
|---|---|---|
| Documentation and preservation | `python "$env:TEMP\fincopilot-operator-stats-docs-check.py"` | Exit 0: 11 UTF-8 documents, 190 relative links/anchors, 25 OPD stories/100 criteria, 10 metrics/12 TST cases/S0–S3; manifest/source unchanged, 33 prior artifacts unchanged, stats cross-links |
| Whitespace | `git diff --check -- ROADMAP.md docs/design/DESIGN_SYSTEM.md docs/implementation/phase-01 docs/security/DATA_CLASSIFICATION.md docs/security/CONSENT_MODEL.md docs/security/DATA_RETENTION.md docs/phases/PHASE_02_FINANCIAL_ANALYTICS.md` | Exit 0, no findings |
| Manifest | `Get-FileHash docs/implementation/phase-01/implementation.yaml -Algorithm SHA256` | Baseline `95ac782a7d6cf7c97d9a2df4c7855615034a5f1f56b7a1b4152f18633863075c`; checker asserts equality |

Checker is outside repository: UTF-8, relative links/anchors, 25 unique OPD IDs/100 criteria, TSM-01–10/TST-01–12, plan links, unchanged manifest/source and unrelated baseline hashes.

## Rolling-wave and handoff

Policy: [PHASE_PLANNING_PROTOCOL](../../PHASE_PLANNING_PROTOCOL.md). Active Phase1 retains 16 verified closed steps and unchanged current task selection; no new denominator, accepted/projected percentage or milestone is inferred. Pins/filters/attention workflow and approved registry projections align with Phase1 admin slices. N+1 Phase2 may implement guarded account/activity aggregates after S0 decisions; independent admin work and synthetic metric design need not wait. N+2 Phase3 financial/tax semantics and customer grants stay unchanged. Production/customer records and provider/legal release gates remain separate.

Next bounded assignments: admin contract refinement for workflow; separate S0 metric rights/definitions/privacy review. No automatic batch or phantom P1 task is created. Maintainer can refine proposed metrics without accepting an expanded financial-access policy; unresolved details block only affected actual collection.

## Outcome

Requested workflow additions and per-tenant statistics proposal documented; documentation checks passed. Source-bound acceptance and previous plans preserved. Actual aggregate collection/anonymization, privacy compliance, feature implementation and deployment are not claimed.
