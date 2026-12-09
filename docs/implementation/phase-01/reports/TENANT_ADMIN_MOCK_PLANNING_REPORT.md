# Tenant administration and mock registration — planning report

## Status and authority

Date: 2026-12-08. Explicit maintainer assignment has two outcomes: inspect/propose an admin console for tenants, brand, capabilities and dashboards; add registration development with mock email/SMS before external providers exist.

Documentation delivery prepared. PLAN-TENANT-ADMIN-001 and the PLAN-TENANT-REG-001 mock extension remain **proposed implementation baselines**. No independent planning/phase acceptance, implementation completion or deployment is asserted. This is one bounded documentation assignment, not execution of multiple implementation tasks.

## Git and environment

- Source: `65af0dd2e7dc05c68a6b5840d89ffd122516c0bf`.
- Branch/worktree: `codex/p1-16-financial-taxonomy`, `C:\Users\admin\FinCopilot`.
- Windows / PowerShell; Markdown-only changes. No runtime/service/provider call or message delivery.
- Prior dirty artifacts include Modern design/Phase2, history storage, MX/Finicity and tenant registration planning, plus transfer metadata. Captured 36 prior artifact/source hashes outside the repository; unaffected artifacts preserved.
- No commit/PR, migration, external credentials, tenant settings, identity realm or manifest task-state change.

## Check 1 — tenant administration

Inspected `tenant_routes.py`, `tenancy.py`, frontend tenant provider/settings/routes and relevant architecture/API/access contracts. Existing tenant API exposes only authenticated GET eligible organizations and GET selected settings. Brand DTO permits built-in `orbit`, display name and three colors; feature metadata permits only `workspace_management`. Existing `tenant_user`/`tenant_admin` is not a management-writer implementation. No full admin console, lifecycle/brand publisher, entitlement editor or dashboard management API was found in inspected source.

Architecture/ADR-014 explicitly defer full partner management while accepting tenant isolation. The plan preserves that historical baseline and proposes a separate scoped operational control plane. It does not reinterpret accepted roles as global financial authority or self-approve a commercial platform extension.

Delivered [TENANT_ADMIN_PLAN](../TENANT_ADMIN_PLAN.md): A–F packages, platform versus own-tenant capability matrix, console UX, bootstrap/first-admin invitations, lifecycle, brand draft/preview/validate/publish/history, effective capabilities and versioned dashboard templates. Twenty TA cases cover authorization/RLS, concurrency, audit, assets, stale settings, migrations and financial negatives.

Recommended sequencing: Phase1 operational/admin/brand/enrollment foundation beside P1-20/21/25/26; Phase2 dashboard configuration beside CLASSIC/MODERN; Phase7 production/release evidence. Complete billing/partner portal/custom domains/enterprise SSO remain separate, not prerequisites for every registration slice.

## Check 2 — registration without email/SMS providers

Previous registration plan described real provider readiness and isolated fixtures but lacked an explicit complete mock-first development workflow. Current source/runbook has development hosted registration without email delivery/recovery; no implemented SMS capture or protected registration test inbox was found. No claim is made that existing financial Mock Provider supplies identity/email/SMS mocks.

Delivered [REGISTRATION_MOCK_DELIVERY_PLAN](../REGISTRATION_MOCK_DELIVERY_PLAN.md) under the existing PLAN-TENANT-REG-001, and updated parent plan to version 0.2. L0 unit/contract and L1 real owned Keycloak/BFF/DB/browser + synthetic capture precede L2 actual provider delivery and L3 release. Eighteen MR cases cover ordinary signup/verify/login/reset/invite/enroll, failures/replay/races/isolation/no outbound delivery and transition to actual adapters.

Mock is a delivery boundary, not an auth bypass. No generic fixed OTP, unchecked verified claims, automatic membership or real-error-to-mock fallback. A scoped test inbox is a development harness, not a tenant-admin feature or public code-lookup API. If pinned Keycloak needs an SMTP protocol, a local capture-only bridge is an explicitly reviewed test-component option, not a prerequisite to select an external mail provider or permission to provision it now.

Original TR-01–24 and five-method actual provider readiness criteria remain intact. Missing external sender/SMS/app credentials block only affected actual L2 checks; independent mock/internal development can proceed in its assigned scope. Prior planning reports remain unchanged historical evidence.

## Documentation impact

Policy: [DOCUMENTATION_LIFECYCLE](../../DOCUMENTATION_LIFECYCLE.md). Trigger: explicit admin-panel and mock-stage planning requests. Required docs prepared; final checks below.

| Artifact | Action / rationale |
|---|---|
| [Admin plan](../TENANT_ADMIN_PLAN.md) | Create concrete missing control-plane scope and TA matrix |
| [Mock delivery plan](../REGISTRATION_MOCK_DELIVERY_PLAN.md) | Create no-provider development workflow, adapter/inbox guards and MR matrix |
| This report | Create separate audit findings, scope/evidence and preservation checks |
| [Registration plan](../TENANT_REGISTRATION_PLAN.md) | Add mock-first staging, admin handoff and L0/L1 versus actual delivery distinction |
| [ROADMAP](../../../../ROADMAP.md) | Add sections 2.4/2.5, admin proposal row; extend registration row without a duplicate task |
| [Phase1 README](../README.md) | Durable continuation/planning handoff, no task-state rewrite |
| [P1-20](../P1-20_API_UI.md) | Carry management and mock development UX boundaries |
| [P1-25](../P1-25_INTEGRATION_REVIEW.md) | Carry TA/MR and evidence levels without waiving TR/F1 obligations |
| [Architecture](../../../architecture/MULTI_TENANT_ARCHITECTURE.md) | Add explicitly proposed administration/mock section, preserve accepted ADR scope |
| [Identity runbook](../../../development/IDENTITY.md) | Link future mock workflow while retaining actual current configuration |
| [Phase2 specification](../../../phases/PHASE_02_FINANCIAL_ANALYTICS.md) | Add dashboard-catalog/admin handoff for reconciliation |
| [Design System](../../../design/DESIGN_SYSTEM.md) | Add administration state/preview and mock UX handoff |

Deferred until bounded implementation: capability/role/publication contracts, migration/API/client, identity capture integration, audit/threat/retention changes, exact mock run instructions, operator bootstrap, test infrastructure and release guards. Owners are identity/security/backend/UX/QA/operations in the plan packages. Documenting these now as existing behavior would be inaccurate. No accepted ADR, security policy or historical evidence was rewritten.

## Contracts, migration and rollback

No application or infrastructure mutation. Implementation must reconcile with existing role/tenant/settings versions, RLS and generation protocols. Additive migration uses actual free head; clean and nonempty synthetic upgrades must preserve tenant/identity UUIDs and existing settings. Admin metadata paths cannot reuse financial superuser/impersonation. Mock integration cannot create a second financial-app password store.

Default-off rollout and versioned settings permit safe disable/forward fix; restoring settings rechecks current entitlement/security restrictions. Documentation rollback is revision/removal of these proposed additions while preserving earlier work. No data rollback is needed for this delivery.

## Security, privacy and financial review

Management authority, tenant membership and financial access remain independent. Public assets/settings and private drafts are separate; no new administrative financial browse/export capability, raw credentials or global customer directory. Scoped projections/writers, Origin/CSRF, session generations, audit and least privilege are required for future writes.

Mocks accept only isolated synthetic identities/recipients, no external sends or financial payload. Inbox contents remain secret/ephemeral, scoped to run/actor/tenant and outside logs/artifacts/public routes. Production/release config rejects mock adapter, test issuer and inbox; selecting a real provider without credentials fails visibly rather than falling back. Actual delivery, contact ownership, security assurance and social readiness are not inferred from capture.

## Validation evidence

Application, database, broker, browser, external email/SMS and social-provider tests were **not run** for this documentation change. TA/MR are future test requirements, not passing test results.

Temporary documentation checker validates UTF-8, links/anchors, 20 TA and 18 MR IDs, unchanged 24 TR cases, A–F and M0–M4 packages, roadmap cross-links, manifest/source hashes and preservation of unrelated prior artifacts. Script lives outside the repository.

| Check | Exact command | Result |
|---|---|---|
| Documentation / preservation | `python "$env:TEMP\fincopilot-tenant-admin-mock-docs-check.py"` | Exit 0: 12 UTF-8 documents, 220 relative links/anchors; TA20/MR18/TR24, A–F/M0–M4, five methods/L0–L3; manifest/source unchanged, 27 prior artifacts unchanged, roadmap proposals linked |
| Whitespace | `git diff --check -- ROADMAP.md docs/implementation/phase-01 docs/architecture/MULTI_TENANT_ARCHITECTURE.md docs/development/IDENTITY.md docs/phases/PHASE_02_FINANCIAL_ANALYTICS.md docs/design/DESIGN_SYSTEM.md` | Exit 0, no findings |
| Manifest | `Get-FileHash docs/implementation/phase-01/implementation.yaml -Algorithm SHA256` | Baseline `95ac782a7d6cf7c97d9a2df4c7855615034a5f1f56b7a1b4152f18633863075c`; equality verified by checker |

## Rolling-wave assessment and decisions

Policy: [PHASE_PLANNING_PROTOCOL](../../PHASE_PLANNING_PROTOCOL.md). Active Phase1 source/README/manifest inspected, 16 verified closed steps through P1-16; no approved denominator or new accepted/projected percentage asserted. P1-17 remains the next continuation under existing authority. No 50%/75% milestone crossing, task batch, new IDs or hard dependency is created.

N+1 Phase2 provisional design already includes shared/Modern UI and tenant dashboard proposal; added only relevant management-catalog handoff. N+2 Phase3 expense evidence/tax semantics remain unchanged. Downstream AI, billing and production cannot be enabled by a dashboard/feature checkbox. Existing Phase2/3 and future proposals remain; next-phase authorization is not inferred.

| Decision / next work | Owner / revisit |
|---|---|
| Management capabilities, bootstrap, tenant suspension effects and sensitive publish/step-up | Identity/security + product/maintainer, stage A before affected writer |
| Supported identity-side email/SMS capture points, synthetic issuer/trust and protected inbox access | Identity/QA/security, mock M0 before integration |
| Local protocol sink requires resources not already owned | Operations, infrastructure assessment before provisioning; no service created by this plan |
| Dashboard catalog/version compatibility and actor-aware previews | UX/domain/analytics, Phase2 reconciliation and admin E |
| Real delivery/social provider and release evidence | Provider/operations/security, M3/M4 and controlled-release scope |

Recommended next assignment can be either admin A or mock M0 after current review/selection; one bounded task at a time. Missing external credentials are not a blocker for the planned offline/mock work. Concrete unresolved authority/capture decisions block only affected implementation.

## Outcome

Requested plans and roadmap handoffs prepared; documentation checks passed. Implementation baselines stay proposed, with independent planning/phase acceptance and deployment distinct. No admin console or mock adapter is claimed implemented or tested by this report.
