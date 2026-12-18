# P2-51 — Registration and tenant-management integration and readiness

Status: [completed, implementer_verified](reports/P2-51_REPORT.md) on the isolated synthetic stack.
Source of status: [manifest](implementation.yaml). Phase acceptance remains separate.
Authority: [ADR-026](../../decisions/ADR-026-phase-02-registration-and-tenant-management.md).

## Objective and functional requirements

- Run full assigned L0/L1 registration/management/capture catalogue on real owned internal issuer/BFF/DB/browser, current API/client and both branded presentation destinations; preserve financial/identity/privacy regressions and nonce-owned cleanup.
- Publish case-by-case evidence levels for email/phone/Google/Apple/Facebook, capture versus actual delivery and actual hosted readiness. Real TR-04/05/06/07/21 L2 and TR-24 L3 remain explicit future obligations, not passed or implementation exceptions.
- Verify production-mode rejection of mock inbox/test issuers without deploying. Update threat/retention/upgrade/recovery/runbooks, remaining prerequisite decisions and Phase03/07 handoff. No whole-registration-proposal completion from internal mock success.

## Context and prerequisites

Read [pack](README.md), [phase](../../phases/PHASE_02_FINANCIAL_ANALYTICS.md),
[reconciliation](../../phases/PHASE_02_RECONCILIATION.md),
[root instructions](../../../AGENTS.md), [execution](../EXECUTION_PROTOCOL.md),
[documentation lifecycle](../DOCUMENTATION_LIFECYCLE.md), accepted ADR-014/025/026
and the [registration](TENANT_REGISTRATION_PLAN.md),
[management](TENANT_MANAGEMENT_PLAN.md), [mock](REGISTRATION_MOCK_DELIVERY_PLAN.md)
plans. Preserve current financial/identity/privacy contracts and actual source evidence.

Recommended dependencies: P2-22, P2-42, P2-43, P2-45, P2-46, P2-47, P2-48, P2-49, P2-50.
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

[Assignment and evidence policy](TEST_ACCEPTANCE_MATRIX.md#p2-51).
The required scope is L0/L1 as specified below. Future L2 portions are tracked,
not silently passed, waived or counted as delivered by a fixture.

| Case | Scenario | Observable required result | Level |
|---|---|---|---|
| TR-01 | Published branding for two tenants | Correct public logo/tokens/legal/method descriptors before login; unknown, closed and suspended tenant handled without private metadata. | L1 |
| TR-02 | Public projection and hostile input | No private settings/members/users; reject unsafe assets, injection, Host/issuer/redirect substitution. | L1 |
| TR-03 | Email registration to authorized destination | Signup, genuine identity-side verification, explicit join, owned empty workspace, branded destination and repeat login. Phase02 captured delivery is labeled L1; real delivery is separate. | L1 internal; L2 later |
| TR-08 | Enrollment policies | Closed/invite/approval/open policies, explicit consent and approve/reject/revoke; customer membership never grants staff/admin authority. | L1 |
| TR-09 | Invitation negative paths | Wrong actor/tenant/contact/role, expiry/replay/revocation denied; scanner prefetch GET does not accept an invitation. | L1 |
| TR-10 | Concurrent provisioning | Enroll/callback/retry/crash yields one membership and intended workspace, recoverable receipts, no extra financial grants. | L1 |
| TR-11 | Policy and lifecycle race | Changed policy/tenant/actor between begin, callback and join prevents stale authorization. | L1 |
| TR-12 | Link/unlink protection | Same email with different subject never auto-links; current identity plus new authenticator proof, uniqueness/conflict and last-working-method protection. | L1 internal; L2 later |
| TR-13 | Challenge abuse | Guess/replay/resend/expiry, aggregate failure budgets and SMS-pumping simulations remain bounded under concurrency. | L1 |
| TR-14 | Recovery and contact change | Reassigned number, lost methods, reauthentication/step-up, session invalidation and protected notices preserve identity and tenant restrictions. | L1 internal; L2 later |
| TR-15 | Tenant and financial isolation | Real RLS/API/browser/cache/export/worker negatives across tenants and actors lacking effective agreement/role/source staff-read authority; eligible administrator positives are required by TAA-01; stale tabs cleared. | L1 |
| TR-16 | Separate lifecycle operations | Membership suspension, scoped erasure and global identity deletion cannot touch foreign tenant/bank data; queued work cannot revive access. | L1 |
| TR-17 | Outage and partial failure | Delivery/issuer outage, denied consent, closed enrollment and partial provisioning show truthful retry without fail-open, mock or demo fallback. | L1 internal; L2 later |
| TR-18 | Accessible branded UX | Mobile/keyboard/screen reader and two-brand contrast; errors and destination respect global CLASSIC/MODERN user choice. | L1 |
| TR-19 | Migration and compatibility | Clean/nonempty upgrade preserves UUIDs, subjects, memberships and compatible existing username login. | L1 |
| TR-20 | Secrets and contact minimization | No OTP, token, invitation URL or contact PII in unapproved logs/analytics/screenshots; no financial payload to delivery vendors. | L1 internal; L2 later |
| TR-22 | Server-enforced configuration | Tenant method and dashboard/capability restrictions enforced by consumers/API; hiding a button is insufficient. | L1 |
| TR-23 | Identity is not bank authorization | Membership/contact verification gives no bank consent, KYC, financial MFA or admin bypass; exact Money and source rights preserved. | L1 |
| TA-01 | Management authority | Only an explicitly scoped management actor enters management functions; ordinary signup or forged role denied. | L1 |
| TA-02 | Minimum platform registry | Tenant list/detail excludes customer finances, financial counts, contacts and private global identity records. | L1 |
| TA-03 | Management tenant isolation | Own-tenant admin cannot read/write/preview another tenant or nested assets/catalog through guessed/mixed IDs. | L1 |
| TA-04 | Financial separation | Management authority never bypasses financial API/workspace/export/worker checks or actual non-bypass RLS. | L1 |
| TA-05 | Tenant bootstrap | Tenant draft/create and first-admin invitation are idempotent, with no default password, operator auto-membership or implicit financial workspace. | L1 |
| TA-06 | Delegation and revocation | Only permitted tenant roles are delegated; last-admin protection/recovery and lost authority prevent queued privilege gain. Platform operations enrollment remains protected manual in Phase02. | L1 |
| TA-07 | Versioned publication | Draft/save/validate/publish/restore and concurrent retries/timeouts preserve valid revisions, atomicity and receipts. | L1 |
| TA-08 | Asset safety | Unsafe logo/HTML/JS/CSS/URL, SSRF and oversized assets rejected; approved immutable assets preserve referenced versions. | L1 |
| TA-09 | Public versus preview | Publish updates the public allowlist; private drafts/settings/secrets remain private and preview uses scoped synthetic data. | L1 |
| TA-10 | Capability limits | Known catalog, defaults and platform entitlement ceilings enforced server-side; unknown keys and unreleased capabilities denied. | L1 |
| TA-11 | No activation checkbox | Provider/live/AI/paid/issuer/mock mode cannot be enabled by tenant checkbox or forged management payload. | L1 |
| TA-12 | Dashboard catalog | Preset/widget/parameter schema follows approved catalog; no arbitrary code/SQL or separate monetary calculations. | L1 |
| TA-13 | Presentation compatibility | Preview/actual destination preserve Money, current permissions and global principal preference; tenant presets do not set tenant-specific CLASSIC/MODERN preference. | L1 |
| TA-14 | Registration policy publication | Published open/invite/approval and allowed-method changes affect new/stale signup attempts without admin elevation. | L1 |
| TA-15 | Tenant lifecycle | Suspend/archive/reactivate preserve facts, grants and consent semantics; no remote destructive side effect or bypass of privacy controls. | L1 |
| TA-16 | Browser write security | Origin/CSRF/session generation/replay, role expiry and stale tabs protect mutations. | L1 |
| TA-17 | Attributable audit | Actor/action/revision/reason are accurate, atomic/recoverable, minimized and scoped. | L1 |
| TA-18 | Invalidation and restore | Caches, events, workers and restore cannot reinstate revoked capabilities or old authority. | L1 |
| TA-19 | Upgrade regressions | Clean/nonempty migration preserves tenant IDs/settings/read API and existing registration paths. | L1 |
| TA-20 | Management UI evidence | Keyboard/mobile/screen reader/contrast/error/conflict and source-bound runtime receipts; no local mock array presented as actual management. | L1 |
| MR-01 | Captured email path | Capture verification link, complete normal verification, explicit join and owned empty destination. | L1 |
| MR-02 | Captured phone path | Capture SMS challenge, validate normally, stable identity and correct tenant; real approved verifier required, not just a phone form. | L1 |
| MR-03 | Verification prerequisite | Contact input or capture receipt alone does not verify ownership; enrollment denied before appropriate test verification. | L1 |
| MR-04 | Invalid challenge | Wrong/expired/reused challenge and changed purpose/browser/tenant denied. | L0/L1 |
| MR-05 | Resend limits | Old challenge invalidated under the approved contract; new issue does not reset cooldown/failure budgets. | L0/L1 |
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
| MR-17 | Shared delivery contract | L0 contract suite is identical for mock and future real adapters; actual transport/delivery semantics require later L2 proof. | L0 only; L2 later |
| MR-18 | Explicit adapter transition | L0 selection never silently falls back; actual approved real-adapter transition later preserves UUID, verification, enrollment and failure semantics. | L0 only; L2 later |
| R2-AUTH-01 | Reconciled authority and identity contracts | Pin actual issuer/broker/verifier compatibility, enrollment purpose/role, management capabilities and lifecycle/retention decisions; no arbitrary issuer or new global role claim. | L0/L1 |
| R2-EMAIL-01 | Complete internal email slice | Real owned issuer/BFF/DB/browser with captured delivery verifies email signup/login/reset/change and explicit enrollment; no external sender claim. | L1 |
| R2-PHONE-01 | Complete internal phone slice | Real selected compatible verifier consumes captured random OTP with TTL/rate/replay and independent recovery; fake-only phone UI cannot close this step. | L1 |
| R2-GOOGLE-01 | Google-specific internal broker slice | Owned isolated test broker fixtures exercise Google subject/claim/nonce/cancel semantics and normal BFF/enrollment; actual Google app is separately unverified. | L0/L1 |
| R2-APPLE-01 | Apple-specific internal broker slice | Verify compatible adapter contract and isolated repeat/missing/relay/callback/key-lifecycle fixtures; no fictitious email or real Apple readiness. | L0/L1 |
| R2-FACEBOOK-01 | Facebook-specific internal broker slice | App-scoped subject, missing email/permissions, cancel/revoke and protocol-specific fixtures through trusted boundary; no fabricated OIDC contract or actual Facebook readiness. | L0/L1 |
| R2-MGMT-01 | Separate platform tenant management | Protected manually granted management capability creates/suspends/archives/bootstraps tenant; tenant admin stays own-tenant; operations reader cannot gain this writer or enrollment UI. | L1 |
| R2-PRESET-01 | Global preference precedence | Tenant catalog chooses layout/widgets only; explicit global user choice and existing/new defaults persist across tenant changes, publish and fallback without tenant override storage. | L1 |
| R2-LEVEL-01 | Evidence level integrity | Phase02 closes required L0/L1 slice only. TR-04/05/06/07/21 actual L2 and TR-24 L3 remain named future obligations, not passed, waived or whole-proposal completion. | L1 |
| R2-GUARD-01 | Safe simulated release checks | Production-mode config refuses mock sender/inbox/test issuer; real-provider error cannot enable capture. Check without deploying or trusting test claims in public runtime. | L0/L1 |

## Deliverables and handoff

Source-bound contracts/code/tests and required generated API/client/runbooks,
scope/upgrade/recovery/privacy evidence, actual results and `reports/P2-51_REPORT.md`
when execution begins. See the linked report for current evidence. A pure UI fake cannot
close a required real internal integration; missing capability stays blocked.

Review_required: false. Normal implementer-verified step closure follows the
[step policy](../STEP_ACCEPTANCE_POLICY.md) only within approved scope and with
current mandatory evidence. Independent phase acceptance is P2-52. No phase,
provider/real delivery or deployment acceptance is implied by this document.

## User-story handoff — 2026-12-09

[Current criterion-level map](USER_STORY_TASK_MAP.md) / [machine-readable assignments](USER_STORY_TASK_MAP.json). Accepted USR/OPD criteria retain their approved text; draft details keep their recorded approval status. The task owns only its listed interface and integration scope; partial coverage must stay visible.

Traceability: USR-01, USR-02, USR-03, USR-04, USR-06, USR-17, USR-18, USR-19, USR-20, OPD-01 (draft), OPD-02 (draft), OPD-03 (draft), OPD-04 (draft), OPD-05 (draft), OPD-06 (draft), OPD-07 (draft), OPD-08 (draft), OPD-09 (draft), OPD-10 (draft), OPD-11 (draft), OPD-12 (draft), OPD-13 (draft), OPD-14 (draft), OPD-15 (draft), OPD-16 (draft), OPD-17, OPD-18, OPD-19, OPD-20, OPD-21, OPD-22, OPD-23, OPD-24, OPD-25, TAD-01 (draft), TAD-02 (draft), TAD-03 (draft), TAD-04 (draft), TAD-05 (draft), TAD-06 (draft), TAD-07 (draft), TAD-08 (draft), TAD-09 (draft), TAD-10 (draft), TAD-11 (draft), TAD-12 (draft), TAD-13 (draft), TAD-14 (draft), TAD-15 (draft), TAD-16 (draft), TAD-17 (draft), TAN-01 (draft), TAN-02 (draft), TAN-03 (draft), TAN-04 (draft), TAN-05 (draft), TAN-06 (draft), TAN-07 (draft), TAN-08 (draft), NAV-01, NAV-02, NAV-03, NAV-04, NAV-05, NAV-06, NAV-07, NAV-08.

Maintain a criterion-level ledger for accepted USR-01–20 and OPD-17–25, distinguishing implemented slice, interface tests, integrated proof and future provider L2/L3. Verify TAA-01–08, STAT-01–04, OPW-01–03 and NAV-01–08 with actual owned internal issuer/DB/API/browser and synthetic customers. Positive admin all-client accounts+transactions by role is mandatory; so are agreement/source/role/tenant negatives, narrower profiles and revoke/restore races. Do not close the whole social/delivery feature from mocks or promote detailed TAD/TAN drafts to accepted criteria.

Record applicable `STORY-xx-ACn` IDs and actual source-bound evidence in the task report. This planning amendment does not mark a test passed, change task status/dependencies, reopen closed tasks or change P2-11/P2-14.
