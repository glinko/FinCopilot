# P2-38 — Identity, enrollment and platform management contracts

Status: proposed Phase02 step; execution pending. Date: 2026-12-08.
Source of status: [manifest](implementation.yaml); no completion is claimed.
Authority: [ADR-026](../../decisions/ADR-026-phase-02-registration-and-tenant-management.md).

## Objective and functional requirements

- Reconcile actual identity/tenant/session models, selected issuer/broker and email/phone verification capture points. Preserve canonical issuer+subject and legacy identity compatibility; verify phone/Apple compatibility rather than assuming built-in support.
- Define published-brand/public-auth intent, customer enrollment roles/policies, protected management authority, bootstrap/lifecycle effects, delivery-purpose boundaries, data retention and case-level L0/L1 versus future L2/L3 readiness. Material authority/identity departures must be resolved before writers, not silently chosen by fixtures.
- Separate platform tenant management, own-tenant administration, technical operations and financial grants; keep protected manual operations enrollment and global user presentation preference.

## Context and prerequisites

Read [pack](README.md), [phase](../../phases/PHASE_02_FINANCIAL_ANALYTICS.md),
[reconciliation](../../phases/PHASE_02_RECONCILIATION.md),
[root instructions](../../../AGENTS.md), [execution](../EXECUTION_PROTOCOL.md),
[documentation lifecycle](../DOCUMENTATION_LIFECYCLE.md), accepted ADR-014/025/026
and the [registration](TENANT_REGISTRATION_PLAN.md),
[management](TENANT_MANAGEMENT_PLAN.md), [mock](REGISTRATION_MOCK_DELIVERY_PLAN.md)
plans. Preserve current financial/identity/privacy contracts and actual source evidence.

Recommended dependencies: P2-01, P2-02.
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

[Assignment and evidence policy](TEST_ACCEPTANCE_MATRIX.md#p2-38).
The required scope is L0/L1 as specified below. Future L2 portions are tracked,
not silently passed, waived or counted as delivered by a fixture.

| Case | Scenario | Observable required result | Level |
|---|---|---|---|
| R2-AUTH-01 | Reconciled authority and identity contracts | Pin actual issuer/broker/verifier compatibility, enrollment purpose/role, management capabilities and lifecycle/retention decisions; no arbitrary issuer or new global role claim. | L0/L1 |
| TR-19 | Migration and compatibility | Clean/nonempty upgrade preserves UUIDs, subjects, memberships and compatible existing username login. | L1 |
| TR-23 | Identity is not bank authorization | Membership/contact verification gives no bank consent, KYC, financial MFA or admin bypass; exact Money and source rights preserved. | L1 |
| TA-01 | Management authority | Only an explicitly scoped management actor enters management functions; ordinary signup or forged role denied. | L1 |
| TA-04 | Financial separation | Management authority never bypasses financial API/workspace/export/worker checks or actual non-bypass RLS. | L1 |
| R2-LEVEL-01 | Evidence level integrity | Phase02 closes required L0/L1 slice only. TR-04/05/06/07/21 actual L2 and TR-24 L3 remain named future obligations, not passed, waived or whole-proposal completion. | L1 |

## Deliverables and handoff

Source-bound contracts/code/tests and required generated API/client/runbooks,
scope/upgrade/recovery/privacy evidence, actual results and `reports/P2-38_REPORT.md`
when execution begins. No execution report exists yet. A pure UI fake cannot
close a required real internal integration; missing capability stays blocked.

Review_required: false. Normal implementer-verified step closure follows the
[step policy](../STEP_ACCEPTANCE_POLICY.md) only within approved scope and with
current mandatory evidence. Independent phase acceptance is P2-52. No phase,
provider/real delivery or deployment acceptance is implied by this document.

## User-story handoff — 2026-12-09

[Current criterion-level map](USER_STORY_TASK_MAP.md) / [machine-readable assignments](USER_STORY_TASK_MAP.json). Accepted USR/OPD criteria retain their approved text; draft details keep their recorded approval status. The task owns only its listed interface and integration scope; partial coverage must stay visible.

Traceability: USR-03, USR-19, TAD-14 (draft), TAD-15 (draft), TAD-16 (draft), TAN-06 (draft).

Pin ADR-027 role/resource/field/period/purpose matrix, administrator default account+transaction access, separate platform versus tenant authority and additive staff read/RLS seam. Define versioned customer human-analysis agreement evidence, refusal/withdrawal/legacy transition (no backfilled acceptance), session assurance, minimized staff read audit and source-provider rights. No concrete legal or provider permission is inferred from a checkbox. Coordinate P2-31/15 by actual interfaces without changing manifest edges.

Record applicable `STORY-xx-ACn` IDs and actual source-bound evidence in the task report. This planning amendment does not mark a test passed, change task status/dependencies, reopen closed tasks or change P2-11/P2-14.
