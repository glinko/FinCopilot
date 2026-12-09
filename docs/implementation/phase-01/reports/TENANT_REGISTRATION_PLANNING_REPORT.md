# PLAN-TENANT-REG-001 — planning report

## Status and authority

Date: 2026-12-08. Explicit maintainer assignment: prepare and add a plan for tenant-branded registration, email/phone, Google/Apple/Facebook and safe organization enrollment; clarify the tenant model.

Documentation delivery prepared; implementation baseline **proposed**. This is a planning-only run, not implementation task completion, accepted ADR, independent planning acceptance, phase acceptance or deployment authorization. The existing step acceptance policy and advisory dependencies remain intact.

## Git and environment

- Source baseline: `65af0dd2e7dc05c68a6b5840d89ffd122516c0bf`.
- Branch/worktree: `codex/p1-16-financial-taxonomy`, `C:\Users\admin\FinCopilot`.
- Windows / PowerShell; UTF-8 Markdown edits only. No application runtime was started or changed.
- Prior uncommitted work includes Modern design/spec/roadmap, history-storage planning, MX/Finicity planning and transfer artifacts. Preserved; 30 baseline file hashes captured outside the repository for comparison.
- No new commit, PR, schema revision, provider app, sender, identity credential or runtime receipt.

## Audit and reuse evidence

Inspected root instructions, documentation/planning policies, vision/roadmap, accepted ADR-014 and CR closure, architecture and tenant API, identity runbook and ADR-008, Phase1 README/manifest/P1-20/25, Phase2 design and Design System. ADR-008 retains its actual Proposed status; implementation evidence does not silently accept the ADR.

Current code has generic AuthShell `/login`/`register`, hosted Keycloak registration, confidential OIDC BFF, immutable issuer/subject mapping, tenant selection and isolated scopes. `scripts/configure-oidc.py` explicitly enables development registration and disables password reset; the initial realm JSON is not the final managed configuration. Identity runbook documents absent email delivery/recovery and optional verified email only. Real hosted registration was verified in earlier reports/tests; it intentionally creates zero tenant memberships. Those tests were inspected, not rerun here.

`tenant_routes.py` exposes authenticated eligible-tenant metadata and scoped settings, with no public branding/enrollment writer. AuthShell remains generic FinCopilot. No configured phone/SMS or Google/Apple/Facebook actual-flow evidence was found in the inspected source. The real identity harness pins Keycloak 26.8.2; shared runtime version was not queried. Current published review/synthetic receipt remains separate from these source findings.

Gap: working development authentication is only part of the requested product journey. New public brand projection, customer enrollment policies, delivery/recovery and individually verified social methods are required.

## Delivered plan

[TENANT_REGISTRATION_PLAN](../TENANT_REGISTRATION_PLAN.md) defines A–G work packages, 24 TR cases and five method-specific readiness rows. It gives a concrete user journey and recommended policy defaults, reuses canonical sessions/workspaces, and explicitly separates brand profile, capabilities/dashboard composition and financial authorization.

Proposed sequencing: Phase1 identity extension, coordinate P1-20/21/25/26; approved dashboard presets in Phase2 with CLASSIC/MODERN; production and release controls in Phase7. Basic enrollment does not wait for Phase6/8 or all dashboards. No new task IDs, manifest fields/edges, denominator or completed-state changes. Current P1-17 continuation remains unchanged.

### Documentation impact

Policy: [DOCUMENTATION_LIFECYCLE](../../DOCUMENTATION_LIFECYCLE.md). Trigger: explicit missing registration-plan assignment and clarification of tenant product semantics.

| File | Action |
|---|---|
| [Main plan](../TENANT_REGISTRATION_PLAN.md) | Create complete scope, user journey, contracts, work packages, 24 cases, per-method acceptance and handoff |
| This report | Create baseline, inspection, validation and limitations |
| [ROADMAP](../../../../ROADMAP.md) | Add section 2.3 and stable PLAN-TENANT-REG-001 action; preserve earlier proposals |
| [Phase1 README](../README.md) | Link extension and sequencing without dispatch/state change |
| [P1-20](../P1-20_API_UI.md) | Add proposed authentication/enrollment UI handoff |
| [P1-25](../P1-25_INTEGRATION_REVIEW.md) | Carry separate actual provider/delivery and tenant-isolation evidence |
| [Multi-tenant architecture](../../../architecture/MULTI_TENANT_ARCHITECTURE.md) | Add clearly proposed extension; preserve accepted foundational scope and historical deferrals |
| [Identity runbook](../../../development/IDENTITY.md) | Link plan; keep actual development configuration claims |
| [Phase2 specification](../../../phases/PHASE_02_FINANCIAL_ANALYTICS.md) | Carry dashboard/configuration and permission boundary into future reconciliation |
| [Design System](../../../design/DESIGN_SYSTEM.md) | Carry common auth/onboarding screens and independent configuration layers |

Deferred until scoped implementation: new ADR/contracts, role/schema changes if required, public brand API, OpenAPI/client, email/SMS provider configuration, actual social app registrations, threat model delta, recovery/retention and operational runbooks. These are planned deliverables, not working contracts. Identity/security and pack owner revisit them in A and affected implementation slices. No accepted ADR, execution policy or historical acceptance report was modified.

## Security, privacy and financial review

Preserve stable identity, explicit membership, current financial grants and consent. Public branding does not expose private settings; tenant slug/Host/email/social claims cannot grant access. Reuse PKCE/state/nonce, issuer validation, server-bound attempts, Origin/CSRF, generation checks, RLS and idempotent enrollment. Open enrollment is explicit per-tenant customer policy; default invite-only, no staff/admin elevation.

Phone and email are mutable contacts; social email does not auto-link existing identities. SMS requires abuse budgets, single-use verifier, recovery and step-up policy; phone-only accounts must not invent email. Credentials, OTP and social tokens stay outside financial storage/browser logs. Tenant removal and global identity deletion are distinct; no cross-tenant bank/history migration or administrative financial bypass. Shared dashboard engine preserves exact financial semantics.

No messages sent, customer accounts/records accessed, real financial data processed, DNS/realm/config changed, paid service selected or production claims made. Planning uses official provider guidance as contract research, not as proof of owned integration or NIST compliance.

## Contracts, migration and rollback

No code/API/schema/manifest edits. Future changes need a reconciled role/identity/public metadata contract; Apple/SMS support must be established for the pinned runtime. Use next free additive migration, test nonempty upgrades and preserve UUIDs. No membership backfill from email/domain. Default-off activation and forward-fix/approved restore protect prior records; no unsafe downgrade is promised.

Documentation rollback can revise/remove the proposed additions while preserving historical/prior work; no data rollback is needed.

## Validation evidence

Only documentation checks apply to this delivery. Application, PostgreSQL/Redis, browser, email/SMS delivery and real Google/Apple/Facebook tests were **not run**. Actual future method validation is enumerated in TR-01–24; fake providers do not satisfy the real flow criteria.

The temporary checker, outside the repository, verifies UTF-8, relative links/anchors, A–G sections, 24 unique TR rows, five method rows, prior proposal links, unchanged manifest/source and untouched prior artifacts against the captured hashes.

| Check | Exact command | Result |
|---|---|---|
| Documentation and preservation | `python "$env:TEMP\fincopilot-tenant-registration-docs-check.py"` | Exit 0: 10 UTF-8 documents, 176 relative links/anchors, 24 unique TR cases, A–G, five methods, unchanged manifest/source; 24 prior artifacts unchanged and earlier roadmap proposals retained |
| Whitespace | `git diff --check -- ROADMAP.md docs/implementation/phase-01 docs/architecture/MULTI_TENANT_ARCHITECTURE.md docs/development/IDENTITY.md docs/phases/PHASE_02_FINANCIAL_ANALYTICS.md docs/design/DESIGN_SYSTEM.md` | Exit 0, no findings |
| Manifest hash | `Get-FileHash docs/implementation/phase-01/implementation.yaml -Algorithm SHA256` | Baseline SHA256 `95ac782a7d6cf7c97d9a2df4c7855615034a5f1f56b7a1b4152f18633863075c`; equality checked by script |

## Decisions, limitations and handoff

| Item | Owner / next action |
|---|---|
| Customer role mapping / open enrollment / material consent and public metadata contracts | Identity/tenant/security + maintainer; resolve concrete A decisions before affected coding |
| Supported Apple broker and phone flow in pinned Keycloak | Identity owner; test maintained supported integration, licence and security model; do not assume built-in support |
| Email/SMS sender, approved recipients, country scope, cost and abuse caps | Operations/commercial owner; scoped provider/config action before real delivery |
| OAuth app ownership, redirects, consent identity and provider review | Platform operator/provider owner; per-method feasibility and actual authorized test |
| Recovery and sensitive-action assurance | Security owner; no account takeover from changed/recycled phone or email-match link |
| Brand assets and dashboard entitlement model | UX/product + tenant owner; approved assets/templates, server-side effective capability checks |
| Custom domains/enterprise SSO/full partner portal | Outside this baseline; revisit separate scope after initial platform-origin flow |

Unknown external access is a future affected-run prerequisite; it does not block this planning delivery or independent current development. No blanket phase blocker or automatic reopening was added.

## Rolling-wave planning assessment

Policy: [PHASE_PLANNING_PROTOCOL](../../PHASE_PLANNING_PROTOCOL.md). Active Phase1 source and latest roadmap/README/manifest inspected; 16 verified closed steps through P1-16, with no approved mandatory denominator asserted. This planning run adds no completion count or projected phase percentage; 50%/75% crossing is not claimed.

N+1 Phase2 already has a provisional analytics/design specification and Modern planning. Added only the relevant tenant dashboard/configuration handoff; reconciliation/pack approval remains separate. N+2 Phase3 expense intelligence requirements are unchanged: enrollment and tenant administration do not confer evidence/financial access. Downstream Phase5 AI and Phase6 monetization cannot be enabled by tenant flags. Phase7 receives delivery/security/privacy/release checks. Existing future phase proposals remain intact.

Proposal PLAN-TENANT-REG-001 is high priority before open customer onboarding/branded beta, not a universal prerequisite for financial-data implementation. Identity/pack owner should turn stage A into one bounded assignment after independent review of this concrete planning baseline. It must not dispatch the whole A–G sequence or invent P1-27 from this document.

## Review outcome

Requested planning artifacts and roadmap integration prepared. Documentation validation passed. Implementation baseline remains proposed; full registration readiness, independent planning/phase acceptance and deployment are not claimed. Official sources were refreshed 2026-12-08 and linked next to their scoped claims in the plan; pinned-version compatibility and actual owned flows remain to be verified.
