# P2-43 — Phone registration, verification and recovery with captured delivery

Status: in_progress under [accepted ADR-032](../../decisions/ADR-032-sandbox-phone-verification.md).
See the report for current evidence. Original specification date: 2026-12-08.
Source of status: [manifest](implementation.yaml); no completion is claimed.
Authority: [ADR-026](../../decisions/ADR-026-phase-02-registration-and-tenant-management.md).

## Objective and functional requirements

- Implement phone-only signup/login and normal challenge verification with the selected compatible identity-side verifier and captured SMS. E.164 contact is mutable, never canonical identity; no fabricated email.
- Pin random challenge, TTL/attempt/resend/global failure and abuse budgets, atomic consume/reissue and recovery/step-up contracts before coding. A UI fake or arbitrary verified flag cannot close this task.
- Independent preconfigured recovery/assurance is required before sensitive financial or administrator use; address reassigned/shared numbers, prior authenticator proof, last-method protection and session invalidation. Actual SMS delivery remains Phase03 SMS-L2-01.

## Context and prerequisites

Read [pack](README.md), [phase](../../phases/PHASE_02_FINANCIAL_ANALYTICS.md),
[reconciliation](../../phases/PHASE_02_RECONCILIATION.md),
[root instructions](../../../AGENTS.md), [execution](../EXECUTION_PROTOCOL.md),
[documentation lifecycle](../DOCUMENTATION_LIFECYCLE.md), accepted ADR-014/025/026
and the [registration](TENANT_REGISTRATION_PLAN.md),
[management](TENANT_MANAGEMENT_PLAN.md), [mock](REGISTRATION_MOCK_DELIVERY_PLAN.md)
plans. Preserve current financial/identity/privacy contracts and actual source evidence.

Recommended dependencies: P2-39, P2-41.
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

[Assignment and evidence policy](TEST_ACCEPTANCE_MATRIX.md#p2-43).
The required scope is L0/L1 as specified below. Future L2 portions are tracked,
not silently passed, waived or counted as delivered by a fixture.

| Case | Scenario | Observable required result | Level |
|---|---|---|---|
| R2-PHONE-01 | Complete internal phone slice | Real selected compatible verifier consumes captured random OTP with TTL/rate/replay and independent recovery; fake-only phone UI cannot close this step. | L1 |
| TR-13 | Challenge abuse | Guess/replay/resend/expiry, aggregate failure budgets and SMS-pumping simulations remain bounded under concurrency. | L1 |
| TR-14 | Recovery and contact change | Reassigned number, lost methods, reauthentication/step-up, session invalidation and protected notices preserve identity and tenant restrictions. | L1 internal; L2 later |
| TR-15 | Tenant and financial isolation | Real RLS/API/browser/cache/export/worker negatives across tenants and actors lacking effective agreement/role/source staff-read authority; eligible administrator positives are required by TAA-01; stale tabs cleared. | L1 |
| TR-19 | Migration and compatibility | Clean/nonempty upgrade preserves UUIDs, subjects, memberships and compatible existing username login. | L1 |
| MR-02 | Captured phone path | Capture SMS challenge, validate normally, stable identity and correct tenant; real approved verifier required, not just a phone form. | L1 |
| MR-04 | Invalid challenge | Wrong/expired/reused challenge and changed purpose/browser/tenant denied. | L0/L1 |
| MR-05 | Resend limits | Old challenge invalidated under the approved contract; new issue does not reset cooldown/failure budgets. | L0/L1 |
| MR-07 | Captured recovery | Password reset and contact change use the normal verifier, independent recovery/step-up and actual session rules. | L1 |
| MR-11 | Abuse simulation | Guessing and SMS-pumping attempts remain bounded across new challenges and concurrent requests. | L0/L1 |
| MR-16 | Protected capture lifecycle | Tokens/codes never reach logs/artifacts/screenshots; protected TTL/size and nonce-owned cleanup preserve other runs. | L1 |

## Deliverables and handoff

Source-bound contracts/code/tests and required generated API/client/runbooks,
scope/upgrade/recovery/privacy evidence, actual results and [execution report](reports/P2-43_REPORT.md). A pure UI fake cannot
close a required real internal integration; missing capability stays blocked.

Review_required: false. Normal implementer-verified step closure follows the
[step policy](../STEP_ACCEPTANCE_POLICY.md) only within approved scope and with
current mandatory evidence. Independent phase acceptance is P2-52. No phase,
provider/real delivery or deployment acceptance is implied by this document.

## User-story handoff — 2026-12-09

[Current criterion-level map](USER_STORY_TASK_MAP.md) / [machine-readable assignments](USER_STORY_TASK_MAP.json). Accepted USR/OPD criteria retain their approved text; draft details keep their recorded approval status. The task owns only its listed interface and integration scope; partial coverage must stay visible.

Traceability: USR-02.

Own captured phone signup/verification/recovery/contact-change and applicable USR-02 identity/linking cases, bounded resend/replay/expiry and recovery safety. No claim of actual SMS delivery; SMS-L2-01 remains tracked.

Record applicable `STORY-xx-ACn` IDs and actual source-bound evidence in the task report. This planning amendment does not mark a test passed, change task status/dependencies, reopen closed tasks or change P2-11/P2-14.
