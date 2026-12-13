# P2-39 — Mock email and SMS delivery with protected test inbox

Status: completed — maintainer accepted the verified scope and narrow ADR-029 on 2026-12-12.
Planning date: 2026-12-08; verified carrier checkpoint: 2026-12-12.
Source of status: [manifest](implementation.yaml), [report/evidence](reports/P2-39_REPORT.md).
Current carrier source `36c8077` passes its checks; task acceptance is recorded, while phase acceptance and deployment remain separate.
Authority: [ADR-026](../../decisions/ADR-026-phase-02-registration-and-tenant-management.md).

## Objective and functional requirements

- Implement typed identity-boundary mock delivery ports, protected ephemeral run/actor/tenant/recipient-scoped capture and deterministic isolated failure simulation. No external SMTP/SMS account or billable send dependency.
- Mock changes transport only: real identity-side verifier, purpose/TTL/consume/rate/replay and session rules remain. If a local protocol sink is necessary, obtain its scoped infrastructure approval; do not add a second financial-app password engine.
- Random runtime challenges, no universal code or public inbox route; tokens/codes are secret even in tests. Prove no outbound delivery, safe mode selection, bounded capture retention and nonce-owned cleanup.

## Context and prerequisites

Read [pack](README.md), [phase](../../phases/PHASE_02_FINANCIAL_ANALYTICS.md),
[reconciliation](../../phases/PHASE_02_RECONCILIATION.md),
[root instructions](../../../AGENTS.md), [execution](../EXECUTION_PROTOCOL.md),
[documentation lifecycle](../DOCUMENTATION_LIFECYCLE.md), accepted ADR-014/025/026
and the [registration](TENANT_REGISTRATION_PLAN.md),
[management](TENANT_MANAGEMENT_PLAN.md), [mock](REGISTRATION_MOCK_DELIVERY_PLAN.md)
plans. Preserve current financial/identity/privacy contracts and actual source evidence.

Recommended dependencies: P2-38.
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

[Assignment and evidence policy](TEST_ACCEPTANCE_MATRIX.md#p2-39).
The required scope is L0/L1 as specified below. Future L2 portions are tracked,
not silently passed, waived or counted as delivered by a fixture.

| Case | Scenario | Observable required result | Level |
|---|---|---|---|
| MR-03 | Verification prerequisite | Contact input or capture receipt alone does not verify ownership; enrollment denied before appropriate test verification. | L1 |
| MR-04 | Invalid challenge | Wrong/expired/purpose/tenant substitution denied. For owned L1 email-contact verification only, accepted ADR-029 permits explicit confirmation in another browser and idempotent already-verified information without new authority. Other methods/actions retain their browser/one-use bounds. | L0/L1 |
| MR-05 | Resend limits | Cooldown/failure budgets never reset. Other methods/actions invalidate old challenges under their approved contract; owned L1 email-contact verification uses accepted ADR-029 signed-action expiry without promising immediate old-token revocation. | L0/L1 |
| MR-06 | Delivery simulation | Delay/drop/failure/rate-limit/unknown outcomes yield bounded truthful retry without real sends or fail-open. | L0/L1 |
| MR-09 | Inbox isolation | Tenant/actor/run isolation for inbox/capture/API/membership, including direct object guesses. | L1 |
| MR-11 | Abuse simulation | Guessing and SMS-pumping attempts remain bounded across new challenges and concurrent requests. | L0/L1 |
| MR-14 | No outbound delivery | Prove no external send/DNS/SMTP/API or billing dependency at delivery boundaries; internal owned issuer/DB/Redis traffic remains necessary and allowed. | L1 |
| MR-15 | Fail-closed release configuration | Reject mock/live mixing, missing real secrets and test inbox/issuer in production configuration; negative config tests are not a real release. | L0/L1 |
| MR-16 | Protected capture lifecycle | Tokens/codes never reach logs/artifacts/screenshots; protected TTL/size and nonce-owned cleanup preserve other runs. | L1 |
| MR-17 | Shared delivery contract | L0 contract suite is identical for mock and future real adapters; actual transport/delivery semantics require later L2 proof. | L0 only; L2 later |
| MR-18 | Explicit adapter transition | L0 selection never silently falls back; actual approved real-adapter transition later preserves UUID, verification, enrollment and failure semantics. | L0 only; L2 later |
| R2-GUARD-01 | Safe simulated release checks | Production-mode config refuses mock sender/inbox/test issuer; real-provider error cannot enable capture. Check without deploying or trusting test claims in public runtime. | L0/L1 |

## Deliverables and handoff

Source-bound contracts/code/tests and required generated API/client/runbooks,
scope/upgrade/recovery/privacy evidence, actual results and `reports/P2-39_REPORT.md`
in [the current report](reports/P2-39_REPORT.md). A pure UI fake cannot
close a required real internal integration; missing capability stays blocked.

Review_required: false. Normal implementer-verified step closure follows the
[step policy](../STEP_ACCEPTANCE_POLICY.md) only within approved scope and with
current mandatory evidence. Independent phase acceptance is P2-52. No phase,
provider/real delivery or deployment acceptance is implied by this document.

## User-story handoff — 2026-12-09

[Current criterion-level map](USER_STORY_TASK_MAP.md) / [machine-readable assignments](USER_STORY_TASK_MAP.json). Accepted USR/OPD criteria retain their approved text; draft details keep their recorded approval status. The task owns only its listed interface and integration scope; partial coverage must stay visible.

Traceability: USR-02, OPD-10 (draft).

Mock/captured delivery supports USR-02 and independent L0/L1 registration testing before SMTP/SMS. Protect test inbox and real verifier boundaries; mark mock state visibly. Capture is not real message delivery or provider application proof.

Record applicable `STORY-xx-ACn` IDs and actual source-bound evidence in the task report. This planning amendment does not mark a test passed, change task status/dependencies, reopen closed tasks or change P2-11/P2-14.
