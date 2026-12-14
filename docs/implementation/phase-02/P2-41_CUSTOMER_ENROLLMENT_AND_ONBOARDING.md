# P2-41 — Verified customer enrollment, approval and first-run onboarding

Status: **completed — implementer_verified**, within the approved internal L0/L1 scope.
Original specification date: 2026-12-08.
Source of current status: [manifest](implementation.yaml) and the source-bound
[completion report](reports/P2-41_REPORT.md). Independent phase acceptance,
external delivery and P2-42 credential recovery remain separate.
Authority: [ADR-026](../../decisions/ADR-026-phase-02-registration-and-tenant-management.md).

## Objective and functional requirements

- Implement explicit closed/invite-only/approval/open-customer enrollment over published policy and verified identity, with customer-only membership. Preserve registration-without-explicit-join zero-membership behavior.
- Use scoped single-use purpose/contact/tenant-bound invitations and least-privilege atomic membership/provisioning writers. New-tenant first-admin bootstrap remains a distinct protected management operation, not public signup.
- Idempotent request/approval/join/workspace/outbox receipts, consent/version capture, policy races and current suspensions prevent extra grants or resurrection. Provision only the intended owned empty context; bank consent stays separate.

## Context and prerequisites

Read [pack](README.md), [phase](../../phases/PHASE_02_FINANCIAL_ANALYTICS.md),
[reconciliation](../../phases/PHASE_02_RECONCILIATION.md),
[root instructions](../../../AGENTS.md), [execution](../EXECUTION_PROTOCOL.md),
[documentation lifecycle](../DOCUMENTATION_LIFECYCLE.md), accepted ADR-014/025/026
and the [registration](TENANT_REGISTRATION_PLAN.md),
[management](TENANT_MANAGEMENT_PLAN.md), [mock](REGISTRATION_MOCK_DELIVERY_PLAN.md)
plans. Preserve current financial/identity/privacy contracts and actual source evidence.

Recommended dependencies: P2-38, P2-39, P2-40.
Start dependencies: none. Dependencies recommend actual interface sequencing;
they do not approve preliminary code, a task batch, infrastructure or a phase.
Accepted P1-26/current reconciliation and explicit Phase02 execution remain required.

## Pre-implementation audit and execution

1. Pin actual source/schema/issuer/config and dependency reports; record baseline
   commands, failures and reuse/adapt/missing/conflict. Do not assume an installed
   broker/verifier or copy stale Phase01 planning placement.
2. Settle actual compatibility/authority/field/retention/version contracts before
   affected writes; escalate material departures from the accepted scope.
3. Implement the smallest coherent slice in existing modules, generated-client
   conventions and approved identity/tenant boundary. No unrelated refactor or
   second financial/identity engine. Use additive reviewed migrations only.
4. Run assigned tests at the intended source with real restricted DB and actual
   internal identity/browser where required. Capture-only/offline is labeled;
   hosted provider proof needs its separate approved environment and credentials.
5. Record observable results, limits, exact commands/exit codes and cleanup;
   update API/client/security/privacy/runbooks/report/manifest. Stop after this task.

## Technical and security invariants

Financial source/consent and exact Money are independent of membership, brand,
management and presentation. No admin financial bypass, arbitrary issuer/command,
identity merge by contact, private payload/OTP logs or hidden inbox. Bank facts,
ownership and legacy identifiers remain authoritative. Recheck current role,
source/grant/policy/session versions at read/write/commit and invalidate late
responses, queued work and caches after revocation. Real RLS/constraints and
concurrency tests cannot be replaced by mocks. Unknown/unavailable is never zero
or a fabricated successful action. Test only synthetic records and owned resources.

No runtime/shared issuer change, resource/SMTP/DNS exposure, paid service,
actual external send or real-customer data is authorized by this planning scope.
Preserve ADR-025 global preference, capture-only delivery and manual operations
enrollment; later actual delivery/provider/release claims need L2/L3 evidence.

## Test scenarios and acceptance criteria

[Assignment and evidence policy](TEST_ACCEPTANCE_MATRIX.md#p2-41).
The required scope is L0/L1 as specified below. Future L2 portions are tracked,
not silently passed, waived or counted as delivered by a fixture.

| Case | Scenario | Observable required result | Level |
|---|---|---|---|
| TR-08 | Enrollment policies | Closed/invite/approval/open policies, explicit consent and approve/reject/revoke; customer membership never grants staff/admin authority. | L1 |
| TR-09 | Invitation negative paths | Wrong actor/tenant/contact/role, expiry/replay/revocation denied; scanner prefetch GET does not accept an invitation. | L1 |
| TR-10 | Concurrent provisioning | Enroll/callback/retry/crash yields one membership and intended workspace, recoverable receipts, no extra financial grants. | L1 |
| TR-11 | Policy and lifecycle race | Changed policy/tenant/actor between begin, callback and join prevents stale authorization. | L1 |
| TR-15 | Tenant and financial isolation | Real RLS/API/browser/cache/export/worker negatives across tenants and actors lacking effective agreement/role/source staff-read authority; eligible administrator positives are required by TAA-01; stale tabs cleared. | L1 |
| TR-16 | Separate lifecycle operations | Membership suspension, scoped erasure and global identity deletion cannot touch foreign tenant/bank data; queued work cannot revive access. | L1 |
| TR-17 | Outage and partial failure | Delivery/issuer outage, denied consent, closed enrollment and partial provisioning show truthful retry without fail-open, mock or demo fallback. | L1 internal; L2 later |
| TR-23 | Identity is not bank authorization | Membership/contact verification gives no bank consent, KYC, financial MFA or admin bypass; exact Money and source rights preserved. | L1 |
| MR-03 | Verification prerequisite | Contact input or capture receipt alone does not verify ownership; enrollment denied before appropriate test verification. | L1 |
| MR-08 | Enrollment states | Invite/approval/closed/open and recipient negatives; GET prefetch cannot accept. | L1 |
| MR-10 | Exactly-once local effects | Duplicate/concurrent callbacks/verification/join/retry/crash cannot duplicate identity, membership or workspace. | L1 |
| MR-12 | Financial regressions | Synthetic exact Money, source consent and RLS remain after enrollment; no-authority/cross-tenant administrator reads are denied, while eligible ADR-027 own-tenant account/transaction reads pass TAA-01. | L1 |

## Deliverables and handoff

Source-bound contracts/code/tests and required generated API/client/runbooks,
scope/upgrade/recovery/privacy evidence, actual results and `reports/P2-41_REPORT.md`
are recorded in the [execution report](reports/P2-41_REPORT.md). A pure UI fake cannot
close a required real internal integration; missing capability stays blocked.

Review_required: false. Normal implementer-verified step closure follows the
[step policy](../STEP_ACCEPTANCE_POLICY.md) only within approved scope and with
current mandatory evidence. Independent phase acceptance is P2-52. No phase,
provider/real delivery or deployment acceptance is implied by this document.

## User-story handoff — 2026-12-09

[Current criterion-level map](USER_STORY_TASK_MAP.md) / [machine-readable assignments](USER_STORY_TASK_MAP.json). Accepted USR/OPD criteria retain their approved text; draft details keep their recorded approval status. The task owns only its listed interface and integration scope; partial coverage must stay visible.

Traceability: USR-03, USR-04, USR-19, TAD-08 (draft), TAD-09 (draft), TAD-16 (draft).

Deliver USR-03 and USR-19 agreement disclosure with identified administrator/specialist account+transaction review, customer-owned affirmative version/digest evidence, separate bank/marketing/analysis authority and refusal/change consequences. Enroll/onboard idempotently into only owned/authorized workspaces; resume later without duplicates. Legacy acceptance is never fabricated; enrollment is not staff role assignment.

Record applicable `STORY-xx-ACn` IDs and actual source-bound evidence in the task report. This planning amendment does not mark a test passed, change task status/dependencies, reopen closed tasks or change P2-11/P2-14.
