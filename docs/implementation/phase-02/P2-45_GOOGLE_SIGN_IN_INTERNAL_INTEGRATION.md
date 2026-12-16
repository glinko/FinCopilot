# P2-45 — Google sign-in contract and isolated broker integration

Status: completed (implementer_verified, internal L0/L1). See [internal test evidence](reports/P2-45_REPORT.md). Original plan dated 2026-12-08.
[Integration preparation and test cases](SOCIAL_INTEGRATION_PREPARATION.md) are available.
See the [manifest](implementation.yaml). Hosted verification remains separate.
Authority: [ADR-026](../../decisions/ADR-026-phase-02-registration-and-tenant-management.md).

## Objective and functional requirements

- Deliver Google-specific claim/subject/nonce/callback/denial contracts and an isolated broker-fixture path through real internal BFF/session/enrollment. Require verified supported broker interfaces and minimum login scopes.
- Email/hosted-domain claims never authorize auto-link or tenant membership; missing email and cancellation are supported. Hide/disable actual Google button unless real approved configuration/readiness exists.
- Record L0/L1 internal evidence only; real Google hosted application/owned test credentials and TR-05 proof belong to Phase03 SOCIAL-GOOGLE-L2. No incoming real provider call or app setup is authorized by planning.

## Context and prerequisites

Read [pack](README.md), [phase](../../phases/PHASE_02_FINANCIAL_ANALYTICS.md),
[reconciliation](../../phases/PHASE_02_RECONCILIATION.md),
[root instructions](../../../AGENTS.md), [execution](../EXECUTION_PROTOCOL.md),
[documentation lifecycle](../DOCUMENTATION_LIFECYCLE.md), accepted ADR-014/025/026
and the [registration](TENANT_REGISTRATION_PLAN.md),
[management](TENANT_MANAGEMENT_PLAN.md), [mock](REGISTRATION_MOCK_DELIVERY_PLAN.md)
plans. Preserve current financial/identity/privacy contracts and actual source evidence.

Recommended dependencies: P2-39, P2-44.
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

[Assignment and evidence policy](TEST_ACCEPTANCE_MATRIX.md#p2-45).
The required scope is L0/L1 as specified below. Future L2 portions are tracked,
not silently passed, waived or counted as delivered by a fixture.

| Case | Scenario | Observable required result | Level |
|---|---|---|---|
| R2-GOOGLE-01 | Google-specific internal broker slice | Owned isolated test broker fixtures exercise Google subject/claim/nonce/cancel semantics and normal BFF/enrollment; actual Google app is separately unverified. | L0/L1 |
| TR-12 | Link/unlink protection | Same email with different subject never auto-links; current identity plus new authenticator proof, uniqueness/conflict and last-working-method protection. | L1 internal; L2 later |
| TR-15 | Tenant and financial isolation | Real RLS/API/browser/cache/export/worker negatives across tenants and actors lacking effective agreement/role/source staff-read authority; eligible administrator positives are required by TAA-01; stale tabs cleared. | L1 |
| TR-20 | Secrets and contact minimization | No OTP, token, invitation URL or contact PII in unapproved logs/analytics/screenshots; no financial payload to delivery vendors. | L1 internal; L2 later |
| TR-22 | Server-enforced configuration | Tenant method and dashboard/capability restrictions enforced by consumers/API; hiding a button is insufficient. | L1 |
| MR-13 | Social stubs | Cancel/missing email/same-email-different-subject/forbidden auto-link through isolated test broker; no claim of hosted provider readiness. | L0/L1 |
| MR-15 | Fail-closed release configuration | Reject mock/live mixing, missing real secrets and test inbox/issuer in production configuration; negative config tests are not a real release. | L0/L1 |
| R2-LEVEL-01 | Evidence level integrity | Phase02 closes required L0/L1 slice only. TR-04/05/06/07/21 actual L2 and TR-24 L3 remain named future obligations, not passed, waived or whole-proposal completion. | L1 |

## Deliverables and handoff

Source-bound contracts/code/tests and required generated API/client/runbooks,
scope/upgrade/recovery/privacy evidence, actual results and `reports/P2-45_REPORT.md`
when execution begins. Internal checks are recorded separately from hosted evidence. A pure UI fake cannot
close a required real internal integration; missing capability stays blocked.

Review_required: false. Normal implementer-verified step closure follows the
[step policy](../STEP_ACCEPTANCE_POLICY.md) only within approved scope and with
current mandatory evidence. Independent phase acceptance is P2-52. No phase,
provider/real delivery or deployment acceptance is implied by this document.

## User-story handoff — 2026-12-09

[Current criterion-level map](USER_STORY_TASK_MAP.md) / [machine-readable assignments](USER_STORY_TASK_MAP.json). Accepted USR/OPD criteria retain their approved text; draft details keep their recorded approval status. The task owns only its listed interface and integration scope; partial coverage must stay visible.

Traceability: USR-02.

Own Google-specific USR-02 L0/L1 broker, cancel/missing-claims/repeat-login/linking/recovery cases. Keep SOCIAL-GOOGLE-L2 hosted application verification visibly open until actual evidence.

Record applicable `STORY-xx-ACn` IDs and actual source-bound evidence in the task report. This planning amendment does not mark a test passed, change task status/dependencies, reopen closed tasks or change P2-11/P2-14.
