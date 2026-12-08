# ADR-026 — Phase02 registration and tenant management planning

Status: **Accepted maintainer phase-placement and planning-scope decision.**
Date: 2026-12-08. Baseline: `9cdc6de7a982690a9ff02f2473a64cb66896743c`.
Authority: maintainer explicitly agreed not to expand Phase01, requested separate
Phase02 registration/tenant-management steps, updated numbering/dependencies/tests,
English documentation, main integration and public roadmap publication.

## Decision and numbering

Preserve Phase01 task/acceptance/closure scope and every P2-01–37 identifier.
Add P2-38–51 as14 separately verifiable registration and management tasks.
Move the former P2-38 completion review to P2-52, last in the52-task manifest.
P2-25 remains Plaid. Historical reports retain their original source-bound counts.
This updates the task-number/count references of ADR-025, not its ten product
decisions or any accepted Phase01 implementation evidence.

The older local PLAN-TENANT-REG-001, PLAN-TENANT-ADMIN-001 and mock-delivery drafts
proposed a Phase01 extension. Reconcile their requirements into English Phase02
plans; their old placement and stale P1-17 continuation text are superseded.
Original source files remain untouched; source hashes identify the reviewed inputs.

## Phase02 scope and evidence

Deliver the L0 contract and L1 real internal synthetic integration scope: actual
owned issuer/BFF/database/browser, mock delivery, branded published entry, verified
explicit enrollment, email/phone verification/recovery, provider-specific isolated
social broker paths, platform tenant lifecycle/bootstrap, versioned brand/capability
publication and approved dashboard presets. A fake phone form cannot substitute
for an approved compatible verifier; unsupported compatibility blocks that slice.

L0/L1 does not establish actual external delivery or hosted social readiness.
Phase03 early MAIL-01/SMS-L2-01/SOCIAL-*-L2 stages provide actual approved sender,
recipient and provider-application proof. Phase07 supplies production-domain and
release evidence. Full real support for all five requested methods remains an
explicit parent-proposal outcome, not a claim made by closing the internal steps.
No ordinary user UI may present an unconfigured provider as working.

## Authority and compatibility boundaries

- Public branding is a separate published allowlist, never the authenticated
  settings endpoint made public. Bind tenant/policy/browser intent to trusted
  issuer/state/nonce/PKCE and recheck before enrollment.
- Public enrollment grants only explicitly permitted customer membership after
  verification/current policy. Default signup without explicit join retains zero
  memberships. Existing contacts/subjects are not merged by email, phone or domain.
- Platform tenant management uses separately and manually granted management
  authority. Technical operations readers, tenant admins and portal admins do not
  inherit cross-tenant management writers. First tenant-admin bootstrap is distinct
  from public enrollment or impersonating an existing tenant administrator.
- This adds no product operations-enrollment UI; OPS-UI-01 stays early Phase03.
  Tenant-member deactivation/reactivation and current role protections remain;
  tenant suspension/archive never means financial deletion or ownership transfer.
- Tenant presets choose allowed layout/widgets, not a per-tenant user mode override.
  ADR-025 global principal preference and new/existing defaults remain. Features
  require released implementation, tenant configuration and current actor/consent;
  no provider, AI, paid, issuer or delivery-mode activation via checkbox.
- Mock replaces delivery only. Genuine verifier/identity/security checks remain;
  protected capture never becomes a public inbox or universal OTP bypass. Actual
  provider error must not silently switch to mock. Preserve independent recovery,
  bank consent, exact Money, source rights, privacy/restore and non-bypass RLS.

The task pack remains draft, all52 tasks pending, mandatory denominator/percentage
unapproved. This instruction authorizes documentation/main/compatible metadata,
not Phase02 execution, independent acceptance, migrations, shared issuer changes,
SMTP/SMS/DNS/infrastructure actions, paid usage, real customer data or deployment.
Material compatibility/authority decisions still require their actual task-level
resolution before coding; do not invent installed capabilities or provider evidence.

## Implementation and verification references

[Registration plan](../implementation/phase-02/TENANT_REGISTRATION_PLAN.md),
[mock plan](../implementation/phase-02/REGISTRATION_MOCK_DELIVERY_PLAN.md),
[tenant management plan](../implementation/phase-02/TENANT_MANAGEMENT_PLAN.md),
[test matrix](../implementation/phase-02/TEST_ACCEPTANCE_MATRIX.md),
[manifest](../implementation/phase-02/implementation.yaml) and
[planning report](../implementation/phase-02/reports/REGISTRATION_MANAGEMENT_INTEGRATION.md).
Final reconciliation after accepted P1-26 and required independent pack/phase
review/execution authority remain. No accepted ADR is silently rewritten.
