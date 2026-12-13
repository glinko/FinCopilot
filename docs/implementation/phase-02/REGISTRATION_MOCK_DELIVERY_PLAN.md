# PLAN-TENANT-REG-001 / MOCK — Registration without external email/SMS providers

Date: 2026-12-08. Status: reconciled Phase02 L0/L1 scope under
[ADR-026](../../decisions/ADR-026-phase-02-registration-and-tenant-management.md).
Parent: [registration](TENANT_REGISTRATION_PLAN.md). No adapter/inbox is claimed
implemented. The earlier proposed Phase01 extension is not adopted.

## Evidence levels

| Level | Environment | Evidence boundary |
|---|---|---|
| L0 | In-memory delivery/claims fixtures and isolated controllable clock | Contract/state-machine/error/race checks, not hosted integration |
| L1 | Actual owned synthetic issuer/BFF/PostgreSQL/Redis/browser and mock capture | Internal signup/verification/enrollment/recovery integration, not real contact ownership or delivery |
| L2 | Separately approved actual sender/SMS/provider applications and owned recipients | Real provider/delivery behavior with per-method receipts, early Phase03 |
| L3 | Independently reviewed security/operations/privacy and production configuration | Controlled release, Phase07; never inferred from L0/L1 |

Missing external SMTP/SMS accounts do not block approved L0/L1. Lack of a compatible
genuine phone verifier does block phone L1; a phone form with fake verified=true
cannot close P2-43. Social provider stubs do not prove external Google/Apple/Facebook.

## Ports, capture and normal verification

At P2-38 select approved identity-side capture points and typed purpose-limited
delivery requests/results: recipient/template/attempt/tenant/run refs, mode,
idempotency and bounded retry/unknown outcomes. Mock changes transport, not the
verifier, issuer trust, PKCE/nonce/state, TTL, atomic consume, budgets or membership.
Do not create a parallel financial-app password/OTP engine.

For issuer email verification/reset, reuse normal action flow. If the selected
issuer requires a protocol sink/bridge, obtain separately scoped isolated test
resource approval; a local capture-only component is not an external mail service.
No common fixed OTP, user-ID header, public token minting or arbitrary test issuer.
Deterministic challenge values are unit fixtures only; runtime test challenges are
random and protected. Normal production cannot trust test issuer/claims.

The inbox is a protected test harness, not a tenant-admin feature. Bound lookups to
run/actor/tenant/recipient and current harness authority; loopback alone is not
isolation. Short-lived bounded synthetic code/link content stays in approved
protected ephemeral storage, not ordinary app tables, telemetry, screenshots or CI
artifacts. Keep only minimized receipt/status evidence and verify nonce-owned cleanup.

## Manual and automated development flow

1. Start only an approved isolated synthetic profile, with explicit capture mode,
   owned aliases/fixture phones and actual internal services.
2. Submit the normal branded signup, invitation, reset or contact-change flow.
3. Read only this run's protected capture, then enter the code/follow the normal
   explicit confirmation flow. Capture is not itself verification or membership.
4. Check explicit join, minimum role, intended empty owned destination and repeat
   login. Keep captured, synthetic-verified and membership-active statuses distinct.
5. Simulate delay/drop/duplicate/failure, wrong purpose, replay/expiry and concurrent
   attempts without resetting failure budgets or bypassing verifier/session rules.
6. Clean only journaled owned capture/identity fixtures, never shared DBs or other runs.

## Mode and release guards

Mock mode is protected environment configuration with visible synthetic labeling,
not a tenant feature toggle. Selected real adapter with missing credentials is
unavailable; real errors never silently fall back to mock. Production-mode config
must reject mock adapters/inbox/test issuers at validation/startup, not just hide a
button. Negative startup tests are not proof of a deployed production release.

No outbound send/SMTP/API/DNS at the external delivery boundary. Required internal
issuer/DB/Redis traffic remains real and permitted; do not fake these services to
make an overbroad no-network assertion pass. Fake phone/email fixtures are safe
only for capture; a later L2 run rechecks owned-recipient allowlists and cost caps.

## Task mapping and preserved catalogue

| Source stage | Current assignment |
|---|---|
| M0 | P2-38 capture/trust/verifier contracts |
| M1 | P2-39 ports, protected inbox, failures and cleanup |
| M2 | P2-41–43 and P2-51 real internal email/phone/enrollment browser evidence |
| M3 | Early Phase03 MAIL-01 and SMS-L2-01 actual delivery; no Phase02 pass claim |
| M4 | P2-44–47 internal broker paths; Phase03 SOCIAL-*-L2 actual hosted flows, Phase07 release |

MR-01–18 are preserved below. MR-17/18 have mandatory L0 contract/selection checks
now and separate L2 real-adapter obligations later; do not mark their entire future
scope passed. [Assignment matrix](TEST_ACCEPTANCE_MATRIX.md) records both levels.

| Case | Scenario | Required evidence | Level |
|---|---|---|---|
| MR-01 | Captured email path | Capture verification link, complete normal verification, explicit join and owned empty destination. | L1 |
| MR-02 | Captured phone path | Capture SMS challenge, validate normally, stable identity and correct tenant; real approved verifier required, not just a phone form. | L1 |
| MR-03 | Verification prerequisite | Contact input or capture receipt alone does not verify ownership; enrollment denied before appropriate test verification. | L1 |
| MR-04 | Invalid challenge | Wrong/expired/purpose/tenant substitution denied. For owned L1 email-contact verification only, accepted ADR-029 permits explicit confirmation in another browser and idempotent already-verified information without new authority. Other methods/actions retain their browser/one-use bounds. | L0/L1 |
| MR-05 | Resend limits | Cooldown/failure budgets never reset. Other methods/actions invalidate old challenges under their approved contract; owned L1 email-contact verification uses accepted ADR-029 signed-action expiry without promising immediate old-token revocation. | L0/L1 |
| MR-06 | Delivery simulation | Delay/drop/failure/rate-limit/unknown outcomes yield bounded truthful retry without real sends or fail-open. | L0/L1 |
| MR-07 | Captured recovery | Password reset and contact change use the normal verifier, independent recovery/step-up and actual session rules. | L1 |
| MR-08 | Enrollment states | Invite/approval/closed/open and recipient negatives; GET prefetch cannot accept. | L1 |
| MR-09 | Inbox isolation | Tenant/actor/run isolation for inbox/capture/API/membership, including direct object guesses. | L1 |
| MR-10 | Exactly-once local effects | Duplicate/concurrent callbacks/verification/join/retry/crash cannot duplicate identity, membership or workspace. | L1 |
| MR-11 | Abuse simulation | Guessing and SMS-pumping attempts remain bounded across new challenges and concurrent requests. | L0/L1 |
| MR-12 | Financial regressions | Synthetic exact Money, source consent and RLS remain after enrollment; no-authority/cross-tenant administrator reads are denied, while eligible ADR-027 own-tenant account/transaction reads pass TAA-01. | L1 |
| MR-13 | Social stubs | Cancel/missing email/same-email-different-subject/forbidden auto-link through isolated test broker; no claim of hosted provider readiness. | L0/L1 |
| MR-14 | No outbound delivery | Prove no external send/DNS/SMTP/API or billing dependency at delivery boundaries; internal owned issuer/DB/Redis traffic remains necessary and allowed. | L1 |
| MR-15 | Fail-closed release configuration | Reject mock/live mixing, missing real secrets and test inbox/issuer in production configuration; negative config tests are not a real release. | L0/L1 |
| MR-16 | Protected capture lifecycle | Tokens/codes never reach logs/artifacts/screenshots; protected TTL/size and nonce-owned cleanup preserve other runs. | L1 |
| MR-17 | Shared delivery contract | L0 contract suite is identical for mock and future real adapters; actual transport/delivery semantics require later L2 proof. | L0/L2 |
| MR-18 | Explicit adapter transition | L0 selection never silently falls back; actual approved real-adapter transition later preserves UUID, verification, enrollment and failure semantics. | L0/L2 |

No actual messages, paid accounts, new VM/ingress/SMTP infrastructure or shared
issuer changes are authorized by this plan. Actual implementation records source,
schema/fixtures, exact commands/results, mode labels, redaction and cleanup, with
normal phase and separate infrastructure/release approval gates.
