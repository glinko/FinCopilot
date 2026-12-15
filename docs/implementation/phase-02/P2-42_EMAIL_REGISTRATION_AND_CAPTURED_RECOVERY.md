# P2-42 — Email registration, verification and recovery with captured delivery

Status: **in_progress — full credential/recovery evidence incomplete**.
Original specification date: 2026-12-08.
Current status and source-bound outcomes are recorded in the [manifest](implementation.yaml)
and [execution report](reports/P2-42_REPORT.md); no completion is claimed.
Authority: [ADR-026](../../decisions/ADR-026-phase-02-registration-and-tenant-management.md).
The maintainer approved [ADR-031 option A](../../decisions/ADR-031-sandbox-credential-revocation.md)
only for the owned isolated synthetic stand. That approval does not establish
native reset/contact-change or all-old-session revocation proof.

## Objective and functional requirements

- Complete email+password signup/login, actual identity-side email verification, reset/change and repeat-login through real owned issuer/BFF/DB/browser using captured messages. Label contacts verified only in the synthetic test environment.
- Keep passwords/hashing at the identity boundary; preserve legacy UUID and compatible username login. No Gmail dot/plus/domain heuristic identity merge or enumeration; one-use purpose-bound actions and explicit confirmation protect mutations.
- Capture-only notices, throttling/outage/unknown outcomes, session invalidation, independent recovery rules and authorized branded destination. MAIL-01 later supplies actual rootnode.cv delivery; this task claims no external email delivery.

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

Current execution reuses only the separately approved isolated synthetic stand.
ADR-031 option A permits its bounded version-pinned issuer extension and uncached
online authorization checks there; it authorizes no permanent installation,
shared/review issuer adoption or production policy. No public resource/SMTP/DNS
exposure, paid service, actual external send or real-customer data is authorized.
Preserve ADR-025 global preference, capture-only delivery and manual operations
enrollment; later actual delivery/provider/release claims need L2/L3 evidence.

## Test scenarios and acceptance criteria

[Assignment and evidence policy](TEST_ACCEPTANCE_MATRIX.md#p2-42).
The required scope is L0/L1 as specified below. Future L2 portions are tracked,
not silently passed, waived or counted as delivered by a fixture.

| Case | Scenario | Observable required result | Level |
|---|---|---|---|
| R2-EMAIL-01 | Complete internal email slice | Real owned issuer/BFF/DB/browser with captured delivery verifies email signup/login/reset/change and explicit enrollment; no external sender claim. | L1 |
| TR-03 | Email registration to authorized destination | Signup, genuine identity-side verification, explicit join, owned empty workspace, branded destination and repeat login. Phase02 captured delivery is labeled L1; real delivery is separate. | L1 internal; L2 later |
| TR-13 | Challenge abuse | Guess/replay/resend/expiry, aggregate failure budgets and SMS-pumping simulations remain bounded under concurrency. | L1 |
| TR-14 | Recovery and contact change | Reassigned number, lost methods, reauthentication/step-up, session invalidation and protected notices preserve identity and tenant restrictions. | L1 internal; L2 later |
| TR-17 | Outage and partial failure | Delivery/issuer outage, denied consent, closed enrollment and partial provisioning show truthful retry without fail-open, mock or demo fallback. | L1 internal; L2 later |
| TR-18 | Accessible branded UX | Mobile/keyboard/screen reader and two-brand contrast; errors and destination respect global CLASSIC/MODERN user choice. | L1 |
| TR-19 | Migration and compatibility | Clean/nonempty upgrade preserves UUIDs, subjects, memberships and compatible existing username login. | L1 |
| TR-20 | Secrets and contact minimization | No OTP, token, invitation URL or contact PII in unapproved logs/analytics/screenshots; no financial payload to delivery vendors. | L1 internal; L2 later |
| MR-01 | Captured email path | Capture verification link, complete normal verification, explicit join and owned empty destination. | L1 |
| MR-07 | Captured recovery | Password reset and contact change use the normal verifier, independent recovery/step-up and actual session rules. | L1 |
| MR-10 | Exactly-once local effects | Duplicate/concurrent callbacks/verification/join/retry/crash cannot duplicate identity, membership or workspace. | L1 |

## Deliverables and handoff

Source-bound contracts/code/tests and required generated API/client/runbooks,
scope/upgrade/recovery/privacy evidence and actual outcomes are tracked in
[reports/P2-42_REPORT.md](reports/P2-42_REPORT.md). Its partial milestones and
failed native attempts do not close the full recovery/revocation task. A pure UI fake cannot
close a required real internal integration; missing capability stays blocked.

Review_required: false. Normal implementer-verified step closure follows the
[step policy](../STEP_ACCEPTANCE_POLICY.md) only within approved scope and with
current mandatory evidence. Independent phase acceptance is P2-52. No phase,
provider/real delivery or deployment acceptance is implied by this document.

## User-story handoff — 2026-12-09

[Current criterion-level map](USER_STORY_TASK_MAP.md) / [machine-readable assignments](USER_STORY_TASK_MAP.json). Accepted USR/OPD criteria retain their approved text; draft details keep their recorded approval status. The task owns only its listed interface and integration scope; partial coverage must stay visible.

Traceability: USR-02, OPD-06 (draft).

Own captured email signup/verification/recovery/contact-change and applicable USR-02 identity/linking cases; preserve immutable identity, last working method, current tenant restrictions and explicitly labeled L1 evidence. MAIL-01 real delivery remains separately tracked.

Record applicable `STORY-xx-ACn` IDs and actual source-bound evidence in the task report. This planning amendment does not mark a test passed, change task status/dependencies, reopen closed tasks or change P2-11/P2-14.

## Historical P2-39 fixture handoff — 2026-12-12

The following preserves the earlier fixture observation. Current P2-42 execution
and remaining proof gaps are tracked separately in the report above.

Owned R6 at `0b51b1320f0ee4a5e1235af8b18687a5165c86e0` observes one username and
email field, no password/confirmation fields in the configured genuine registration
form. Earlier actual issuer email verification succeeds; fresh password/BFF login
is not established by capture. Reconcile this fixture-specific configuration and
select/prove the genuine email/password flow before P2-42 implementation claims.
Legacy username compatibility is not proof of passworded new registration.
This does not weaken P2-42 criteria, implement it or reopen accepted predecessors.
