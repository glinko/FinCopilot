# Phase02 test assignment and acceptance matrix

Date: 2026-12-08. Decisions: [ADR-025](../../decisions/ADR-025-phase-02-review-decisions.md).
Status: reviewed planning obligations; no tests or implementation claimed passed.
P2-01 is explicitly assigned after independent Phase1 acceptance; all later steps
remain pending. DOC-01/02/03 results belong to its source-bound report. This
supplements, not replaces, financial/access,
consent/privacy and independent phase gates. A shared case is scoped to the
task's interface; integrated end-to-end repetition belongs to P2-24/51 and independent closure P2-52.

## Catalogue sources and evidence

- F2-001–058: [phase specification](../../phases/PHASE_02_FINANCIAL_ANALYTICS.md),
  including ADR-025 current-authority Household and primary/conditional income rules.
- QMF-01–18: [MX/Finicity plan](QUILTT_MX_FINICITY_SANDBOX_PLAN.md), per upstream;
  [Plaid](P2-25_PLAID_SANDBOX_INTEGRATION.md) separately maps direct/mediated applicability.
- PLD-01–08: original Plaid obligations preserved; PLD-09 pins accepted same-key disposition.
- TADM-TEST-01–10 and SADM-TEST-01–10: existing tenant/system delivery plans.
  Recovery-action cases mean proof that unimplemented controls cannot execute,
  not a requirement to add the deferred action catalogue.
- Additional cases below make the ten choices and actual coverage prerequisite testable.

For each case record command, environment/fixture, intended source, actual expected
and observed result, exit code, test artifact, owner and any capability limitation.
Money expectations are independent exact fixtures, not copies of production results.
Run unit/contract for deterministic logic, real restricted PostgreSQL for RLS,
constraints and races, broker/worker for durable effects, authenticated browser for
UI/identity, and actual owned Sandbox for hosted claims. Define cleanup and recover
only nonce-owned resources. No secrets/private payloads in evidence.

P2-03 pins definitions/golden vectors; P2-13 owns trusted coverage proofs coordinated
with acquisition tasks. Every new consumer carries authorization, invalidation and
privacy from its first implementation, even before final P2-21/22 integration.
Warm500ms/1s targets are provisional until hardware/concurrency and measurement
contracts are pinned; unverified measurements never become passed performance checks.

PLD-03 may be supported, verified_unsupported, or blocked/unverified. Only observed
support or evidenced unsupported configuration completes that investigation. Other
provider limitations require their own case-specific disposition. No waiver of
financial correctness, access, consent or cleanup. P2-52 is independently accepted.

## Additional case catalogue

| Case | Scenario | Observable required result |
|---|---|---|
| DOC-01 | Accepted baseline and approvals | Record accepted P1-26 revision or the actual missing gate; planning audit never fabricates phase acceptance or starts Phase02. |
| DOC-02 | Current decisions and graph | All52 task IDs/specs, ADR-024/025/026, acyclic advisory dependencies, test mappings and closure coverage agree; no stale Safe to Spend deferral. |
| DOC-03 | Future handoff | MAIL-01/HH-01/OPS-UI-01 early Phase03, AI Phase05, production mail Phase07 and advanced restrictions/preferences Phase08 are recorded without a phantom pack or implementation claim. |
| MET-01 | Versioned definitions and exact evidence | Each metric pins basis, sign/status/date/currency, scope, source/decision revision and permitted evidence; independently stored expected fixtures reconcile exactly. |
| HIST-01 | Generation-bound coverage producer | Publish a trusted per-source/account interval/completeness proof tied to successful bounded acquisition and current selected-source generation; client claims, local write time or empty pages cannot fabricate coverage. |
| HIST-02 | Coverage loss and freshness | Partial backfill, source switch, revocation, gaps, stale/unknown/future timestamps invalidate the relevant coverage/comparison; no unsupported definitive trend. Pin versioned metric-specific ages before coding. |
| REL-01 | Deterministic auto-confirmation versus heuristic review | Only explicit verified source linkage with compatible scope/currency/amount/revision can auto-confirm; equal amount/date/merchant remains a candidate; no source-fact mutation and rejected candidates stay rejected until material evidence changes. |
| OCC-01 | Occurrence settlement race | One stable occurrence settles once across duplicate pending/posted callbacks, amount changes, manual correction and concurrent review; never deduct both the occurrence and already reflected cash payment. |
| LIQ-01 | No-future-income primary | Cash500/reserve100, confirmed1000 inflow tomorrow and600 bill in three days: main excludes inflow and yields estimate0/reserve shortfall200; separate conditional yields estimate400/ending900 with dated assumptions. Never replace the main result. |
| LIQ-02 | Strict available-cash requirement | Current1000 with available=null yields estimate=null/not_ready, not1000 or0; reliable available0 is a real known zero. No current-only fallback or double pending adjustment. |
| LIQ-03 | Reserve, horizon and essential-spending inputs | Validate explicit reserve semantics, eligible accounts, user-selected <=30-day horizon and coverage/required-outflow inputs; missing critical inputs withhold the estimate, not historical analytics. |
| API-01 | Typed precision, bounds and revisions | Use existing string-encoded minor units and generated client; large values remain exact; invalid periods/limits/scope and stale write revisions fail; retryable writes are idempotent. |
| HH-BASE-01 | Phase02 Household scope | Only currently authorized records appear; no new family invitation/read/edit grant or implied joint-owner access. Same-tenant and canonical-account deduplication stay enforced; HH-01 remains future. |
| RECIP-01 | Granted-only business totals | Visible projections120+30USD produce150USD; inaccessible entries and hidden personal remainder contribute nothing. Group only by allowed date/merchant/business/currency; drill-down and counts use identical grants. |
| RECIP-02 | Recipient overlap/revoke and field minimization | Duplicate delivery of the same verified contribution stays counted once; unproven overlap withholds affected total. Revocation invalidates totals/evidence/cache immediately; no category/source/balance/original-amount expansion. |
| UI-01 | Responsive accessible real states | Authenticated screens at320/390/768px and desktop/200% zoom provide keyboard/focus/table alternatives; loading/empty/partial/stale/denied/conflict/error do not fabricate zero or restore a previous scope. |
| PRIV-01 | New entity lifecycle | Planning/relationships/recurrence/insights, global preference, recipient-derived reads and admin records follow explicit export/erasure/retention/restore rules; permission loss denies reads before asynchronous cleanup. |
| PERF-01 | Reproducible performance | Pin approved hardware/concurrency/cache conditions; test25k transactions/profile and1m isolated total. Evaluate provisional warm overview p95<500ms and breakdown<1s; missing target evidence stays explicit, not a correctness trade-off. |
| PROV-01 | Per-origin capability and outcome matrix | Keep actual owned Sandbox origin/config/products/rights/budgets and supported operations separate for direct Plaid, Quiltt-Plaid, MX and Finicity; unknown/PROD/paid-unapproved fails closed. |
| PLD-09 | Same-key unsupported disposition | PLD-03 completes only with observed supported use or evidenced verified_unsupported configuration. Missing access/timeouts are blocked/unverified. Direct and mediated functional proof, financial/access/privacy gates and owned cleanup remain mandatory. |
| PREF-01 | Principal-wide preference | One current principal preference applies across their tenant contexts/devices; tenant switching neither resets it nor shares preferences with another principal. No tenant override UI/storage in Phase02. |
| PREF-02 | Defaults and cutover | Pin initial MODERN availability/cutover version; new principals default MODERN, existing principals CLASSIC, saved explicit choice wins; a new tenant membership is not a new principal. |
| PREF-03 | Preference persistence failures and fallback | Concurrent writes use revisions; failed saves preserve stored choice and show error; disabled MODERN gives explicit CLASSIC fallback without overwriting saved choice. Logout/principal change clears client state. |
| MOD-01 | First useful parallel presentation | After first verified CLASSIC Personal slice, MODERN Present/Past uses the same API/domain; no requirement to finish every CLASSIC chart before starting MODERN. |
| MOD-02 | Financial parity | Identical authorized scope/basis/currency/period/revisions give identical amounts, canonical IDs and category/allocation decisions in both presentations; no second financial engine or bank API. |
| MOD-03 | Navigation and drafts | Switching preserves permitted deep links/filters and explicit save/discard/cancel; failed writes or tenant/consent changes cannot revive stale drafts or financial results. |
| MOD-04 | Complete Phase02 presentation scope | At integrated acceptance, supported Personal/Household/Business/Unified and Today/Understand/Review/Future capabilities are available in both modes with truthful unavailable states; no AI/advanced prediction claim. |
| INV-01 | Captured delivery only | Create/resend/cancel/expire/accept is verified through isolated captured delivery; resend invalidates prior capability. No external email service or domain configuration is activated; MAIL-01 is later. |
| MEM-01 | Deactivate/reactivate only | Membership deactivation/reactivation and role changes preserve ownership/history, current financial/worker checks and last-admin protection; permanent removal, identity deletion and automatic financial transfer are refused. |
| OPS-01 | Protected manual enrollment | Only the protected platform-owner procedure assigns/revokes exact environment/capability grants; tenant/portal/ordinary operators cannot self-enroll. No product grant-management UI or accidental private-metrics exposure. |
| OPS-02 | No recovery or enrollment UI claim | Console exposes implemented technical reads/incident writes only; repair and grant-management controls are absent/disabled. Future OPS-UI-01 is not marked delivered by a runbook or mockup. |
| PHASE-01 | Independent final acceptance | All52 tasks have current scope-specific evidence and the phase DoD/traceability/outstanding exceptions and next-phase handoff are independently reviewed at an identified source; no implementer self-acceptance of phase or automatic deployment. |

## Registration and management catalogue

The English TR-01–24, TA-01–20, MR-01–18 definitions retain source provenance in
the three reconciled plans. Required Phase02 scope is L0/L1; mixed-level cases
record separate L0/L1 results now and actual L2 evidence later. Do not mark a
whole source case passed based on only its earlier evidence level.

| Case | Scenario | Required result | Source level |
|---|---|---|---|
| TR-01 | Published branding for two tenants | Correct public logo/tokens/legal/method descriptors before login; unknown, closed and suspended tenant handled without private metadata. | L1 |
| TR-02 | Public projection and hostile input | No private settings/members/users; reject unsafe assets, injection, Host/issuer/redirect substitution. | L1 |
| TR-03 | Email registration to authorized destination | Signup, genuine identity-side verification, explicit join, owned empty workspace, branded destination and repeat login. Phase02 captured delivery is labeled L1; real delivery is separate. | L1/L2 |
| TR-04 | Real phone delivery and identity | Actual approved SMS delivery, E.164 handling, phone-only identity and stable local UUID; capture alone never passes this L2 case. | L2 |
| TR-05 | Actual Google sign-in | Owned approved Google hosted application flow through trusted broker, explicit join and authorized destination; internal stub is not this evidence. | L2 |
| TR-06 | Actual Apple sign-in | Hosted flow, private relay, missing repeat claims, redirect/cookie behavior and signing-key lifecycle on a verified supported broker. | L2 |
| TR-07 | Actual Facebook sign-in | Hosted flow with approved app/protocol; cancel, missing email and revocation distinguished from fixture-only coverage. | L2 |
| TR-08 | Enrollment policies | Closed/invite/approval/open policies, explicit consent and approve/reject/revoke; customer membership never grants staff/admin authority. | L1 |
| TR-09 | Invitation negative paths | Wrong actor/tenant/contact/role, expiry/replay/revocation denied; scanner prefetch GET does not accept an invitation. | L1 |
| TR-10 | Concurrent provisioning | Enroll/callback/retry/crash yields one membership and intended workspace, recoverable receipts, no extra financial grants. | L1 |
| TR-11 | Policy and lifecycle race | Changed policy/tenant/actor between begin, callback and join prevents stale authorization. | L1 |
| TR-12 | Link/unlink protection | Same email with different subject never auto-links; current identity plus new authenticator proof, uniqueness/conflict and last-working-method protection. | L1/L2 |
| TR-13 | Challenge abuse | Guess/replay/resend/expiry, aggregate failure budgets and SMS-pumping simulations remain bounded under concurrency. | L1 |
| TR-14 | Recovery and contact change | Reassigned number, lost methods, reauthentication/step-up, session invalidation and protected notices preserve identity and tenant restrictions. | L1/L2 |
| TR-15 | Tenant and financial isolation | Real RLS/API/browser/cache/export/worker negatives across tenants and actors lacking effective agreement/role/source staff-read authority; eligible administrator positives are required by TAA-01; stale tabs cleared. | L1 |
| TR-16 | Separate lifecycle operations | Membership suspension, scoped erasure and global identity deletion cannot touch foreign tenant/bank data; queued work cannot revive access. | L1 |
| TR-17 | Outage and partial failure | Delivery/issuer outage, denied consent, closed enrollment and partial provisioning show truthful retry without fail-open, mock or demo fallback. | L1/L2 |
| TR-18 | Accessible branded UX | Mobile/keyboard/screen reader and two-brand contrast; errors and destination respect global CLASSIC/MODERN user choice. | L1 |
| TR-19 | Migration and compatibility | Clean/nonempty upgrade preserves UUIDs, subjects, memberships and compatible existing username login. | L1 |
| TR-20 | Secrets and contact minimization | No OTP, token, invitation URL or contact PII in unapproved logs/analytics/screenshots; no financial payload to delivery vendors. | L1/L2 |
| TR-21 | Actual delivery operations | Approved sender/relay behavior, quotas/bounce/cost caps, key rotation and per-method recovery runbooks; mock receipts cannot pass actual delivery. | L2 |
| TR-22 | Server-enforced configuration | Tenant method and dashboard/capability restrictions enforced by consumers/API; hiding a button is insufficient. | L1 |
| TR-23 | Identity is not bank authorization | Membership/contact verification gives no bank consent, KYC, financial MFA or admin bypass; exact Money and source rights preserved. | L1 |
| TR-24 | Controlled release | Separate activation/security/operational evidence; disable enrollment/method safely without deleting users; production release is not inferred from L0/L1. | L3 |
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

## Later evidence ledger

These are staged obligations, not passing tests, exceptions or Phase02 task closure requirements.

| Source case | Later owner/stage | Required evidence |
|---|---|---|
| TR-03/14/17/20/21 L2 portions | Phase03 MAIL-01 | Actual approved rootnode.cv email sender/recipient/delivery/recovery/operations proof |
| TR-04/14/17/20/21 L2 portions | Phase03 SMS-L2-01 | Actual approved SMS delivery, owned recipients, cost/abuse/recovery proof |
| TR-05 | Phase03 SOCIAL-GOOGLE-L2 | Actual hosted approved Google app through the canonical trusted broker |
| TR-06 | Phase03 SOCIAL-APPLE-L2 | Actual compatible Apple app/domain/key/callback/relay hosted proof |
| TR-07 | Phase03 SOCIAL-FACEBOOK-L2 | Actual approved Facebook app/protocol/permission/revocation hosted proof |
| TR-12 L2 portions | Corresponding Phase03 social L2 owner | Actual provider link/unlink/recovery, not matching-email merge |
| MR-17/18 L2 portions | Corresponding MAIL/SMS L2 owner | Actual transport/adapter switch behavior under the same contract |
| TR-24 | Phase07 release and MAIL-02 | Independent controlled-release/security/privacy readiness and production-domain transition |

## Assignment summary

| Task | Required cases in assigned L0/L1/current scope |
|---|---|
| [P2-01](#p2-01) | DOC-01, DOC-02, DOC-03 |
| [P2-02](#p2-02) | F2-001, F2-002, F2-003, F2-004, F2-005, F2-047, F2-048, HH-BASE-01, RECIP-01, RECIP-02 |
| [P2-03](#p2-03) | F2-006, F2-023, F2-026, F2-052, MET-01 |
| [P2-04](#p2-04) | F2-016, F2-017, F2-019, F2-020, REL-01 |
| [P2-05](#p2-05) | F2-007, F2-008, F2-009, F2-010, F2-011, F2-012, REL-01 |
| [P2-06](#p2-06) | F2-013, F2-014, F2-015, F2-016, F2-022 |
| [P2-07](#p2-07) | F2-006, F2-014, F2-015, F2-020, F2-021, F2-022, F2-023, RECIP-01, RECIP-02 |
| [P2-08](#p2-08) | F2-006, F2-007, F2-008, F2-009, F2-013, F2-024, F2-025, F2-058 |
| [P2-09](#p2-09) | F2-026, F2-027, F2-028, F2-029, HIST-01, HIST-02 |
| [P2-10](#p2-10) | F2-030, F2-031, F2-032, F2-033, F2-034 |
| [P2-11](#p2-11) | F2-035, F2-040, F2-041, OCC-01, LIQ-03 |
| [P2-12](#p2-12) | F2-036, F2-037, F2-038, F2-039, F2-040, F2-041, F2-042, F2-056, LIQ-01, LIQ-02, LIQ-03 |
| [P2-13](#p2-13) | F2-024, F2-029, F2-034, F2-041, HIST-01, HIST-02, LIQ-02 |
| [P2-14](#p2-14) | F2-043, F2-044, F2-057 |
| [P2-15](#p2-15) | F2-001, F2-002, F2-023, F2-026, F2-047, F2-048, F2-050, F2-052, API-01, RECIP-01, RECIP-02 |
| [P2-16](#p2-16) | F2-001, F2-003, F2-005, F2-024, F2-025, F2-050, HH-BASE-01, LIQ-01, LIQ-02, UI-01, MOD-04 |
| [P2-17](#p2-17) | F2-002, F2-004, F2-005, F2-006, F2-020, F2-058, RECIP-01, RECIP-02, UI-01, MOD-04 |
| [P2-18](#p2-18) | F2-027, F2-028, F2-029, F2-051, F2-055, RECIP-01, RECIP-02, UI-01, MOD-04 |
| [P2-19](#p2-19) | F2-011, F2-016, F2-019, F2-020, F2-021, F2-030, F2-035, F2-055, REL-01, OCC-01, UI-01, MOD-04 |
| [P2-20](#p2-20) | F2-036, F2-037, F2-038, F2-041, F2-056, LIQ-01, LIQ-02, LIQ-03, UI-01, MOD-04 |
| [P2-21](#p2-21) | F2-018, F2-019, F2-021, F2-035, F2-044, F2-045, F2-046, F2-053, HIST-02, RECIP-02, OCC-01, TA-18 |
| [P2-22](#p2-22) | F2-004, F2-046, F2-047, F2-048, F2-049, F2-054, PRIV-01, RECIP-02, PREF-01, TR-16, TR-20, MR-16 |
| [P2-23](#p2-23) | F2-045, F2-052, F2-053, F2-054, PERF-01, UI-01, MOD-02, PROV-01, R2-LEVEL-01, R2-GUARD-01 |
| [P2-24](#p2-24) | F2-001, F2-002, F2-003, F2-004, F2-005, F2-006, F2-007, F2-008, F2-009, F2-010, F2-011, F2-012, F2-013, F2-014, F2-015, F2-016, F2-017, F2-018, F2-019, F2-020, F2-021, F2-022, F2-023, F2-024, F2-025, F2-026, F2-027, F2-028, F2-029, F2-030, F2-031, F2-032, F2-033, F2-034, F2-035, F2-036, F2-037, F2-038, F2-039, F2-040, F2-041, F2-042, F2-043, F2-044, F2-045, F2-046, F2-047, F2-048, F2-049, F2-050, F2-051, F2-052, F2-053, F2-054, F2-055, F2-056, F2-057, F2-058, HH-BASE-01, RECIP-01, RECIP-02, LIQ-01, LIQ-02, PREF-01, PREF-02, PREF-03, MOD-01, MOD-02, MOD-03, MOD-04, INV-01, MEM-01, OPS-01, OPS-02, PROV-01, PLD-09, UI-01, PRIV-01, TADM-TEST-01, TADM-TEST-02, TADM-TEST-03, TADM-TEST-04, TADM-TEST-05, TADM-TEST-06, TADM-TEST-07, TADM-TEST-08, TADM-TEST-09, TADM-TEST-10, SADM-TEST-01, SADM-TEST-02, SADM-TEST-03, SADM-TEST-04, SADM-TEST-05, SADM-TEST-06, SADM-TEST-07, SADM-TEST-08, SADM-TEST-09, SADM-TEST-10, QMF-01, QMF-02, QMF-03, QMF-04, QMF-05, QMF-06, QMF-07, QMF-08, QMF-09, QMF-10, QMF-11, QMF-12, QMF-13, QMF-14, QMF-15, QMF-16, QMF-17, QMF-18, PLD-01, PLD-02, PLD-03, PLD-04, PLD-05, PLD-06, PLD-07, PLD-08, TR-01, TR-02, TR-03, TR-08, TR-09, TR-10, TR-11, TR-12, TR-13, TR-14, TR-15, TR-16, TR-17, TR-18, TR-19, TR-20, TR-22, TR-23, TA-01, TA-02, TA-03, TA-04, TA-05, TA-06, TA-07, TA-08, TA-09, TA-10, TA-11, TA-12, TA-13, TA-14, TA-15, TA-16, TA-17, TA-18, TA-19, TA-20, MR-01, MR-02, MR-03, MR-04, MR-05, MR-06, MR-07, MR-08, MR-09, MR-10, MR-11, MR-12, MR-13, MR-14, MR-15, MR-16, MR-17, MR-18, R2-AUTH-01, R2-EMAIL-01, R2-PHONE-01, R2-GOOGLE-01, R2-APPLE-01, R2-FACEBOOK-01, R2-MGMT-01, R2-PRESET-01, R2-LEVEL-01, R2-GUARD-01 |
| [P2-25](#p2-25) | PLD-01, PLD-02, PLD-03, PLD-04, PLD-05, PLD-06, PLD-07, PLD-08, QMF-01, QMF-02, QMF-03, QMF-04, QMF-05, QMF-06, QMF-07, QMF-08, QMF-09, QMF-10, QMF-11, QMF-12, QMF-13, QMF-14, QMF-15, QMF-16, QMF-17, QMF-18, PLD-09, PROV-01, HIST-01, HIST-02, PRIV-01 |
| [P2-26](#p2-26) | PREF-01, PREF-02, PREF-03, PRIV-01, MOD-02, MOD-03 |
| [P2-27](#p2-27) | MOD-01, MOD-02, MOD-03, MOD-04, UI-01, PREF-01, PREF-02, PREF-03 |
| [P2-28](#p2-28) | PROV-01, QMF-01, QMF-04, QMF-05, QMF-08, QMF-15 |
| [P2-29](#p2-29) | QMF-03, QMF-04, QMF-05, QMF-06, QMF-07, QMF-08, QMF-09, QMF-10, QMF-11, QMF-12, QMF-14, QMF-15, QMF-16, QMF-18, HIST-01, HIST-02, PRIV-01 |
| [P2-30](#p2-30) | QMF-01, QMF-02, QMF-03, QMF-04, QMF-05, QMF-06, QMF-07, QMF-08, QMF-09, QMF-10, QMF-11, QMF-12, QMF-13, QMF-14, QMF-15, QMF-16, QMF-17, QMF-18, PROV-01 |
| [P2-31](#p2-31) | TADM-TEST-01, TADM-TEST-02, TADM-TEST-03, TADM-TEST-05, TADM-TEST-07, TADM-TEST-08, MEM-01 |
| [P2-32](#p2-32) | TADM-TEST-04, TADM-TEST-05, TADM-TEST-07, TADM-TEST-08, INV-01 |
| [P2-33](#p2-33) | TADM-TEST-06, TADM-TEST-07, TADM-TEST-08, PRIV-01 |
| [P2-34](#p2-34) | TADM-TEST-01, TADM-TEST-02, TADM-TEST-03, TADM-TEST-04, TADM-TEST-05, TADM-TEST-06, TADM-TEST-07, TADM-TEST-08, TADM-TEST-09, TADM-TEST-10, INV-01, MEM-01, UI-01 |
| [P2-35](#p2-35) | SADM-TEST-01, SADM-TEST-02, SADM-TEST-03, SADM-TEST-05, SADM-TEST-08, OPS-01 |
| [P2-36](#p2-36) | SADM-TEST-03, SADM-TEST-04, SADM-TEST-05, SADM-TEST-08, SADM-TEST-10, PRIV-01 |
| [P2-37](#p2-37) | SADM-TEST-01, SADM-TEST-02, SADM-TEST-03, SADM-TEST-04, SADM-TEST-05, SADM-TEST-06, SADM-TEST-07, SADM-TEST-08, SADM-TEST-09, SADM-TEST-10, OPS-01, OPS-02, UI-01 |
| [P2-38](#p2-38) | R2-AUTH-01, TR-19, TR-23, TA-01, TA-04, R2-LEVEL-01 |
| [P2-39](#p2-39) | MR-03, MR-04, MR-05, MR-06, MR-09, MR-11, MR-14, MR-15, MR-16, MR-17, MR-18, R2-GUARD-01 |
| [P2-40](#p2-40) | TR-01, TR-02, TR-11, TR-18, TR-20, TA-08, TA-09, TA-16 |
| [P2-41](#p2-41) | TR-08, TR-09, TR-10, TR-11, TR-15, TR-16, TR-17, TR-23, MR-03, MR-08, MR-10, MR-12 |
| [P2-42](#p2-42) | R2-EMAIL-01, TR-03, TR-13, TR-14, TR-17, TR-18, TR-19, TR-20, MR-01, MR-07, MR-10 |
| [P2-43](#p2-43) | R2-PHONE-01, TR-13, TR-14, TR-15, TR-19, MR-02, MR-04, MR-05, MR-07, MR-11, MR-16 |
| [P2-44](#p2-44) | TR-12, TR-14, TR-15, TR-19, TR-20, MR-13, R2-AUTH-01 |
| [P2-45](#p2-45) | R2-GOOGLE-01, TR-12, TR-15, TR-20, TR-22, MR-13, MR-15, R2-LEVEL-01 |
| [P2-46](#p2-46) | R2-APPLE-01, TR-12, TR-15, TR-19, TR-20, MR-13, MR-15, R2-LEVEL-01 |
| [P2-47](#p2-47) | R2-FACEBOOK-01, TR-12, TR-15, TR-20, TR-22, MR-13, MR-15, R2-LEVEL-01 |
| [P2-48](#p2-48) | R2-MGMT-01, TA-01, TA-02, TA-03, TA-04, TA-05, TA-06, TA-15, TA-16, TA-17, TA-18, TA-19, TA-20 |
| [P2-49](#p2-49) | TA-03, TA-07, TA-08, TA-09, TA-10, TA-11, TA-14, TA-16, TA-17, TA-18, TA-19, TA-20, TR-22, R2-PRESET-01 |
| [P2-50](#p2-50) | TA-10, TA-11, TA-12, TA-13, TA-18, TA-20, TR-18, TR-22, R2-PRESET-01 |
| [P2-51](#p2-51) | TR-01, TR-02, TR-03, TR-08, TR-09, TR-10, TR-11, TR-12, TR-13, TR-14, TR-15, TR-16, TR-17, TR-18, TR-19, TR-20, TR-22, TR-23, TA-01, TA-02, TA-03, TA-04, TA-05, TA-06, TA-07, TA-08, TA-09, TA-10, TA-11, TA-12, TA-13, TA-14, TA-15, TA-16, TA-17, TA-18, TA-19, TA-20, MR-01, MR-02, MR-03, MR-04, MR-05, MR-06, MR-07, MR-08, MR-09, MR-10, MR-11, MR-12, MR-13, MR-14, MR-15, MR-16, MR-17, MR-18, R2-AUTH-01, R2-EMAIL-01, R2-PHONE-01, R2-GOOGLE-01, R2-APPLE-01, R2-FACEBOOK-01, R2-MGMT-01, R2-PRESET-01, R2-LEVEL-01, R2-GUARD-01 |
| [P2-52](#p2-52) | DOC-01, DOC-02, DOC-03, PHASE-01, PROV-01, PLD-09, MOD-04, PRIV-01, R2-LEVEL-01, R2-GUARD-01 |

## P2-01

[Repository reconciliation and roadmap decision](P2-01_REPOSITORY_RECONCILIATION_AND_ROADMAP_DECISION.md). Required case IDs: DOC-01, DOC-02, DOC-03.

## P2-02

[Authorized analytics scope and evidence contracts](P2-02_AUTHORIZED_ANALYTICS_SCOPE_AND_EVIDENCE_CONTRACTS.md). Required case IDs: F2-001, F2-002, F2-003, F2-004, F2-005, F2-047, F2-048, HH-BASE-01, RECIP-01, RECIP-02.

## P2-03

[Financial metric catalog and golden fixtures](P2-03_FINANCIAL_METRIC_CATALOG_AND_GOLDEN_FIXTURES.md). Required case IDs: F2-006, F2-023, F2-026, F2-052, MET-01.

## P2-04

[Economic relationship model and review states](P2-04_ECONOMIC_RELATIONSHIP_MODEL_AND_REVIEW_STATES.md). Required case IDs: F2-016, F2-017, F2-019, F2-020, REL-01.

## P2-05

[Transfer and credit card settlement matching](P2-05_TRANSFER_AND_CREDIT_CARD_SETTLEMENT_MATCHING.md). Required case IDs: F2-007, F2-008, F2-009, F2-010, F2-011, F2-012, REL-01.

## P2-06

[Refund, financing and unresolved contribution policies](P2-06_REFUND_FINANCING_AND_UNRESOLVED_CONTRIBUTION_POLICIES.md). Required case IDs: F2-013, F2-014, F2-015, F2-016, F2-022.

## P2-07

[Spending and category analytics](P2-07_SPENDING_AND_CATEGORY_ANALYTICS.md). Required case IDs: F2-006, F2-014, F2-015, F2-020, F2-021, F2-022, F2-023, RECIP-01, RECIP-02.

## P2-08

[Income, balances and cash-flow analytics](P2-08_INCOME_BALANCES_AND_CASH_FLOW_ANALYTICS.md). Required case IDs: F2-006, F2-007, F2-008, F2-009, F2-013, F2-024, F2-025, F2-058.

## P2-09

[Comparable period and merchant trend analytics](P2-09_COMPARABLE_PERIOD_AND_MERCHANT_TREND_ANALYTICS.md). Required case IDs: F2-026, F2-027, F2-028, F2-029, HIST-01, HIST-02.

## P2-10

[Recurring series detection and evidence](P2-10_RECURRING_SERIES_DETECTION_AND_EVIDENCE.md). Required case IDs: F2-030, F2-031, F2-032, F2-033, F2-034.

## P2-11

[Planning inputs and commitments calendar](P2-11_PLANNING_INPUTS_AND_COMMITMENTS_CALENDAR.md). Required case IDs: F2-035, F2-040, F2-041, OCC-01, LIQ-03.

## P2-12

[Baseline liquidity and Safe to Spend](P2-12_BASELINE_LIQUIDITY_AND_SAFE_TO_SPEND.md). Required case IDs: F2-036, F2-037, F2-038, F2-039, F2-040, F2-041, F2-042, F2-056, LIQ-01, LIQ-02, LIQ-03.

## P2-13

[Analytics readiness and data-quality extensions](P2-13_ANALYTICS_READINESS_AND_DATA_QUALITY_EXTENSIONS.md). Required case IDs: F2-024, F2-029, F2-034, F2-041, HIST-01, HIST-02, LIQ-02.

## P2-14

[Deterministic insight rules and lifecycle](P2-14_DETERMINISTIC_INSIGHT_RULES_AND_LIFECYCLE.md). Required case IDs: F2-043, F2-044, F2-057.

## P2-15

[Analytics API and typed frontend contracts](P2-15_ANALYTICS_API_AND_TYPED_FRONTEND_CONTRACTS.md). Required case IDs: F2-001, F2-002, F2-023, F2-026, F2-047, F2-048, F2-050, F2-052, API-01, RECIP-01, RECIP-02.

## P2-16

[Personal and household Today dashboards](P2-16_PERSONAL_AND_HOUSEHOLD_TODAY_DASHBOARDS.md). Required case IDs: F2-001, F2-003, F2-005, F2-024, F2-025, F2-050, HH-BASE-01, LIQ-01, LIQ-02, UI-01, MOD-04.

## P2-17

[Business and unified dashboards](P2-17_BUSINESS_AND_UNIFIED_DASHBOARDS.md). Required case IDs: F2-002, F2-004, F2-005, F2-006, F2-020, F2-058, RECIP-01, RECIP-02, UI-01, MOD-04.

## P2-18

[Understand charts and evidence drill-down](P2-18_UNDERSTAND_CHARTS_AND_EVIDENCE_DRILL_DOWN.md). Required case IDs: F2-027, F2-028, F2-029, F2-051, F2-055, RECIP-01, RECIP-02, UI-01, MOD-04.

## P2-19

[Review inbox and recurring/commitment UI](P2-19_REVIEW_INBOX_AND_RECURRING_COMMITMENT_UI.md). Required case IDs: F2-011, F2-016, F2-019, F2-020, F2-021, F2-030, F2-035, F2-055, REL-01, OCC-01, UI-01, MOD-04.

## P2-20

[Future preview and planning explanations](P2-20_FUTURE_PREVIEW_AND_PLANNING_EXPLANATIONS.md). Required case IDs: F2-036, F2-037, F2-038, F2-041, F2-056, LIQ-01, LIQ-02, LIQ-03, UI-01, MOD-04.

## P2-21

[Event consumers, invalidation and rebuild](P2-21_EVENT_CONSUMERS_INVALIDATION_AND_REBUILD.md). Required case IDs: F2-018, F2-019, F2-021, F2-035, F2-044, F2-045, F2-046, F2-053, HIST-02, RECIP-02, OCC-01, TA-18.

## P2-22

[Privacy lifecycle and derived-data security](P2-22_PRIVACY_LIFECYCLE_AND_DERIVED_DATA_SECURITY.md). Required case IDs: F2-004, F2-046, F2-047, F2-048, F2-049, F2-054, PRIV-01, RECIP-02, PREF-01, TR-16, TR-20, MR-16.

## P2-23

[Observability, performance and regression testing](P2-23_OBSERVABILITY_PERFORMANCE_AND_REGRESSION_TESTING.md). Required case IDs: F2-045, F2-052, F2-053, F2-054, PERF-01, UI-01, MOD-02, PROV-01, R2-LEVEL-01, R2-GUARD-01.

## P2-24

[End-to-end synthetic demo and integration tests](P2-24_END_TO_END_SYNTHETIC_DEMO_AND_INTEGRATION_TESTS.md). Required case IDs: F2-001, F2-002, F2-003, F2-004, F2-005, F2-006, F2-007, F2-008, F2-009, F2-010, F2-011, F2-012, F2-013, F2-014, F2-015, F2-016, F2-017, F2-018, F2-019, F2-020, F2-021, F2-022, F2-023, F2-024, F2-025, F2-026, F2-027, F2-028, F2-029, F2-030, F2-031, F2-032, F2-033, F2-034, F2-035, F2-036, F2-037, F2-038, F2-039, F2-040, F2-041, F2-042, F2-043, F2-044, F2-045, F2-046, F2-047, F2-048, F2-049, F2-050, F2-051, F2-052, F2-053, F2-054, F2-055, F2-056, F2-057, F2-058, HH-BASE-01, RECIP-01, RECIP-02, LIQ-01, LIQ-02, PREF-01, PREF-02, PREF-03, MOD-01, MOD-02, MOD-03, MOD-04, INV-01, MEM-01, OPS-01, OPS-02, PROV-01, PLD-09, UI-01, PRIV-01, TADM-TEST-01, TADM-TEST-02, TADM-TEST-03, TADM-TEST-04, TADM-TEST-05, TADM-TEST-06, TADM-TEST-07, TADM-TEST-08, TADM-TEST-09, TADM-TEST-10, SADM-TEST-01, SADM-TEST-02, SADM-TEST-03, SADM-TEST-04, SADM-TEST-05, SADM-TEST-06, SADM-TEST-07, SADM-TEST-08, SADM-TEST-09, SADM-TEST-10, QMF-01, QMF-02, QMF-03, QMF-04, QMF-05, QMF-06, QMF-07, QMF-08, QMF-09, QMF-10, QMF-11, QMF-12, QMF-13, QMF-14, QMF-15, QMF-16, QMF-17, QMF-18, PLD-01, PLD-02, PLD-03, PLD-04, PLD-05, PLD-06, PLD-07, PLD-08, TR-01, TR-02, TR-03, TR-08, TR-09, TR-10, TR-11, TR-12, TR-13, TR-14, TR-15, TR-16, TR-17, TR-18, TR-19, TR-20, TR-22, TR-23, TA-01, TA-02, TA-03, TA-04, TA-05, TA-06, TA-07, TA-08, TA-09, TA-10, TA-11, TA-12, TA-13, TA-14, TA-15, TA-16, TA-17, TA-18, TA-19, TA-20, MR-01, MR-02, MR-03, MR-04, MR-05, MR-06, MR-07, MR-08, MR-09, MR-10, MR-11, MR-12, MR-13, MR-14, MR-15, MR-16, MR-17, MR-18, R2-AUTH-01, R2-EMAIL-01, R2-PHONE-01, R2-GOOGLE-01, R2-APPLE-01, R2-FACEBOOK-01, R2-MGMT-01, R2-PRESET-01, R2-LEVEL-01, R2-GUARD-01.

## P2-25

2026-12-20 scope decision. [Managed read and replay accepted](reports/P2-25_REPORT.md). Direct and supplied-key cases move to [PLD-DIRECT-01](PLD-DIRECT-01.md). Preserve original IDs and outstanding evidence at phase review.

[Plaid Sandbox integration](P2-25_PLAID_SANDBOX_INTEGRATION.md). Required case IDs: PLD-01, PLD-02, PLD-03, PLD-04, PLD-05, PLD-06, PLD-07, PLD-08, QMF-01, QMF-02, QMF-03, QMF-04, QMF-05, QMF-06, QMF-07, QMF-08, QMF-09, QMF-10, QMF-11, QMF-12, QMF-13, QMF-14, QMF-15, QMF-16, QMF-17, QMF-18, PLD-09, PROV-01, HIST-01, HIST-02, PRIV-01.

## P2-26

[Shared presentation contracts and mode preference](P2-26_SHARED_PRESENTATION_CONTRACTS_AND_MODE_PREFERENCE.md). Required case IDs: PREF-01, PREF-02, PREF-03, PRIV-01, MOD-02, MOD-03.

## P2-27

[MODERN Present and Past desktop and mobile](P2-27_MODERN_PRESENT_AND_PAST_DESKTOP_AND_MOBILE.md). Required case IDs: MOD-01, MOD-02, MOD-03, MOD-04, UI-01, PREF-01, PREF-02, PREF-03.

## P2-28

[Quiltt MX and Finicity Sandbox capability contracts](P2-28_QUILTT_MX_AND_FINICITY_SANDBOX_CAPABILITY_CONTRACTS.md). Required case IDs: PROV-01, QMF-01, QMF-04, QMF-05, QMF-08, QMF-15.

## P2-29

[Quiltt MX and Finicity connect and canonical ingestion](P2-29_QUILTT_MX_AND_FINICITY_CONNECT_AND_CANONICAL_INGESTION.md). Required case IDs: QMF-03, QMF-04, QMF-05, QMF-06, QMF-07, QMF-08, QMF-09, QMF-10, QMF-11, QMF-12, QMF-14, QMF-15, QMF-16, QMF-18, HIST-01, HIST-02, PRIV-01.

## P2-30

[MX and Finicity hosted Sandbox evidence and handoff](P2-30_MX_AND_FINICITY_HOSTED_SANDBOX_EVIDENCE_AND_HANDOFF.md). Required case IDs: QMF-01, QMF-02, QMF-03, QMF-04, QMF-05, QMF-06, QMF-07, QMF-08, QMF-09, QMF-10, QMF-11, QMF-12, QMF-13, QMF-14, QMF-15, QMF-16, QMF-17, QMF-18, PROV-01.

## P2-31

[Tenant participants and tenant-role management](P2-31_TENANT_PARTICIPANTS_AND_TENANT_ROLE_MANAGEMENT.md). Required case IDs: TADM-TEST-01, TADM-TEST-02, TADM-TEST-03, TADM-TEST-05, TADM-TEST-07, TADM-TEST-08, MEM-01.

## P2-32

[Tenant invitation lifecycle](P2-32_TENANT_INVITATION_LIFECYCLE.md). Required case IDs: TADM-TEST-04, TADM-TEST-05, TADM-TEST-07, TADM-TEST-08, INV-01.

## P2-33

[Organization settings and administrative history](P2-33_ORGANIZATION_SETTINGS_AND_ADMINISTRATIVE_HISTORY.md). Required case IDs: TADM-TEST-06, TADM-TEST-07, TADM-TEST-08, PRIV-01.

## P2-34

[Tenant administration dashboard](P2-34_TENANT_ADMINISTRATION_DASHBOARD.md). Required case IDs: TADM-TEST-01, TADM-TEST-02, TADM-TEST-03, TADM-TEST-04, TADM-TEST-05, TADM-TEST-06, TADM-TEST-07, TADM-TEST-08, TADM-TEST-09, TADM-TEST-10, INV-01, MEM-01, UI-01.

## P2-35

[System operations grants and technical projections](P2-35_SYSTEM_OPERATIONS_GRANTS_AND_TECHNICAL_PROJECTIONS.md). Required case IDs: SADM-TEST-01, SADM-TEST-02, SADM-TEST-03, SADM-TEST-05, SADM-TEST-08, OPS-01.

## P2-36

[Sanitized incident workflow and operations audit](P2-36_SANITIZED_INCIDENT_WORKFLOW_AND_OPERATIONS_AUDIT.md). Required case IDs: SADM-TEST-03, SADM-TEST-04, SADM-TEST-05, SADM-TEST-08, SADM-TEST-10, PRIV-01.

## P2-37

[System administration console](P2-37_SYSTEM_ADMINISTRATION_CONSOLE.md). Required case IDs: SADM-TEST-01, SADM-TEST-02, SADM-TEST-03, SADM-TEST-04, SADM-TEST-05, SADM-TEST-06, SADM-TEST-07, SADM-TEST-08, SADM-TEST-09, SADM-TEST-10, OPS-01, OPS-02, UI-01.

## P2-38

[Identity, enrollment and platform management contracts](P2-38_IDENTITY_ENROLLMENT_AND_MANAGEMENT_CONTRACTS.md). Required case IDs: R2-AUTH-01, TR-19, TR-23, TA-01, TA-04, R2-LEVEL-01.

## P2-39

[Mock email and SMS delivery with protected test inbox](P2-39_MOCK_DELIVERY_AND_PROTECTED_TEST_INBOX.md). Required case IDs: MR-03, MR-04, MR-05, MR-06, MR-09, MR-11, MR-14, MR-15, MR-16, MR-17, MR-18, R2-GUARD-01.

## P2-40

[Published tenant brand entry and bound authentication context](P2-40_PUBLIC_TENANT_BRAND_AND_AUTH_CONTEXT.md). Required case IDs: TR-01, TR-02, TR-11, TR-18, TR-20, TA-08, TA-09, TA-16.

## P2-41

[Verified customer enrollment, approval and first-run onboarding](P2-41_CUSTOMER_ENROLLMENT_AND_ONBOARDING.md). Required case IDs: TR-08, TR-09, TR-10, TR-11, TR-15, TR-16, TR-17, TR-23, MR-03, MR-08, MR-10, MR-12.

## P2-42

[Email registration, verification and recovery with captured delivery](P2-42_EMAIL_REGISTRATION_AND_CAPTURED_RECOVERY.md). Required case IDs: R2-EMAIL-01, TR-03, TR-13, TR-14, TR-17, TR-18, TR-19, TR-20, MR-01, MR-07, MR-10.

## P2-43

[Phone registration, verification and recovery with captured delivery](P2-43_PHONE_REGISTRATION_AND_CAPTURED_RECOVERY.md). Required case IDs: R2-PHONE-01, TR-13, TR-14, TR-15, TR-19, MR-02, MR-04, MR-05, MR-07, MR-11, MR-16.

## P2-44

[Social identity broker, linking and recovery contracts](P2-44_SOCIAL_BROKER_LINKING_AND_RECOVERY.md). Required case IDs: TR-12, TR-14, TR-15, TR-19, TR-20, MR-13, R2-AUTH-01.

## P2-45

[Google sign-in contract and isolated broker integration](P2-45_GOOGLE_SIGN_IN_INTERNAL_INTEGRATION.md). Required case IDs: R2-GOOGLE-01, TR-12, TR-15, TR-20, TR-22, MR-13, MR-15, R2-LEVEL-01.

## P2-46

[Apple sign-in contract and isolated broker integration](P2-46_APPLE_SIGN_IN_INTERNAL_INTEGRATION.md). Required case IDs: R2-APPLE-01, TR-12, TR-15, TR-19, TR-20, MR-13, MR-15, R2-LEVEL-01.

## P2-47

[Facebook sign-in contract and isolated broker integration](P2-47_FACEBOOK_SIGN_IN_INTERNAL_INTEGRATION.md). Required case IDs: R2-FACEBOOK-01, TR-12, TR-15, TR-20, TR-22, MR-13, MR-15, R2-LEVEL-01.

## P2-48

[Platform tenant lifecycle and first-administrator bootstrap](P2-48_PLATFORM_TENANT_LIFECYCLE_AND_BOOTSTRAP.md). Required case IDs: R2-MGMT-01, TA-01, TA-02, TA-03, TA-04, TA-05, TA-06, TA-15, TA-16, TA-17, TA-18, TA-19, TA-20.

## P2-49

[Versioned brand publication and tenant capability policies](P2-49_BRAND_PUBLICATION_AND_CAPABILITY_POLICIES.md). Required case IDs: TA-03, TA-07, TA-08, TA-09, TA-10, TA-11, TA-14, TA-16, TA-17, TA-18, TA-19, TA-20, TR-22, R2-PRESET-01.

## P2-50

[Approved dashboard widget catalog and tenant presets](P2-50_DASHBOARD_CATALOG_AND_TENANT_PRESETS.md). Required case IDs: TA-10, TA-11, TA-12, TA-13, TA-18, TA-20, TR-18, TR-22, R2-PRESET-01.

## P2-51

[Registration and tenant-management integration and readiness](P2-51_REGISTRATION_MANAGEMENT_INTEGRATION_AND_READINESS.md). Required case IDs: TR-01, TR-02, TR-03, TR-08, TR-09, TR-10, TR-11, TR-12, TR-13, TR-14, TR-15, TR-16, TR-17, TR-18, TR-19, TR-20, TR-22, TR-23, TA-01, TA-02, TA-03, TA-04, TA-05, TA-06, TA-07, TA-08, TA-09, TA-10, TA-11, TA-12, TA-13, TA-14, TA-15, TA-16, TA-17, TA-18, TA-19, TA-20, MR-01, MR-02, MR-03, MR-04, MR-05, MR-06, MR-07, MR-08, MR-09, MR-10, MR-11, MR-12, MR-13, MR-14, MR-15, MR-16, MR-17, MR-18, R2-AUTH-01, R2-EMAIL-01, R2-PHONE-01, R2-GOOGLE-01, R2-APPLE-01, R2-FACEBOOK-01, R2-MGMT-01, R2-PRESET-01, R2-LEVEL-01, R2-GUARD-01.
Required real internal L1, not real external delivery or hosted social-provider readiness; follow the later evidence ledger.

## P2-52

[Completion review and Phase 3–4 handoff](P2-52_COMPLETION_REVIEW_AND_PHASE_3_4_HANDOFF.md). Required case IDs: DOC-01, DOC-02, DOC-03, PHASE-01, PROV-01, PLD-09, MOD-04, PRIV-01, R2-LEVEL-01, R2-GUARD-01.
Independently verify all52 task receipts, full P2-24 integration and staged L2/L3 handoff. No automatic next-phase or deployment approval.

## Story/access reconciliation assignments — 2026-12-09

[Criterion-level map](USER_STORY_TASK_MAP.md) and [machine-readable assignments](USER_STORY_TASK_MAP.json)
are additional forward obligations for pending consumers, not reopened evidence
for completed P2-01–10/P2-13 or active P2-11/P2-14. Original catalogue/closure
records above are historical; current status is the manifest/report. Accepted
USR-01–20 and OPD-17–25 criteria are unchanged. Draft detailed TAD/TAN criteria
are distinguished from approved administrator/default-role/sidebar decisions.

TADM-TEST-02, TR-15 and MR-12 deny actors missing effective staff authorization,
customer agreement or source/purpose rights; they no longer mean a blanket denial
for an eligible administrator. TAA-01 is the required positive counterpart.
TA-02 remains the minimum platform registry contract; protected statistics use a
separate purpose-authorized projection. SADM technical-operations exclusions stay
in force; they do not make a platform operator a customer-data reader.

| Cases | Required catalogue / outcome | Delivery owners | Integrated evidence |
|---|---|---|---|
| TAA-01–08 | [Staff read/roles/agreement/lifecycle](TENANT_ANALYSIS_ACCESS_PLAN.md#required-evidence); administrator default all eligible accounts AND transactions, narrower profiles, no bypass | P2-38/31/15/34/41/50/21/22 at each affected interface | P2-24/51; independent closure P2-52 |
| STAT-01–04 | [Protected statistics](TENANT_STATISTICS_PLAN.md#additional-evidence-cases); explicit denominators/cohorts, suppression/differencing, separate authority and isolated collector lifecycle | P2-35 projection, P2-48 platform UI, P2-34/50 tenant destinations, P2-21/22 lifecycle | P2-24/51 |
| OPW-01 | OPD-17/18 personal pins and saved conditions persist, reorder/open, revalidate current access/status and filter schema; no copied result rows or silent broadening | P2-48 | P2-51 |
| OPW-02 | OPD-19/20 eligible assignee/self-assign, attribution/revisions/reassignment and In progress versus verified resolution/reopen; no new grants or automatic external message | P2-36 backend, P2-48 platform UI | P2-51 |
| OPW-03 | OPD-21 personal due/change/cancel, explicit timezone, controlled clock, unresolved/critical shared visibility; resolution/escalation/access-loss races reveal no stale data | P2-36 backend, P2-48 platform UI | P2-51 |
| NAV-01–08 | [Role sidebar scenarios](../../design/ROLE_BASED_SIDEBAR.md#5-проверочные-сценарии): admin first, independent expansion, authorized destinations, narrow profiles, platform separation, invalidation and accessible mobile/keyboard | P2-34 shell/destinations, P2-50 typed catalogue | P2-51 plus financial consumer proof P2-24 |
| USR-01–20 AC1–AC3 | All 60 accepted criteria, exact per-story delivery assignments in the map; existing Phase1/closed/active domain evidence is reuse-only | Each mapped pending consumer | P2-24 financial; P2-51 identity/management/privacy |
| OPD-17–25 AC1–AC4 | All 36 accepted criteria, including UI, workflow, privacy and actual protected statistics; all partials visible | P2-48/36/35/21/22 as mapped | P2-51, applicable financial/privacy P2-24 |

Required task reports carry criterion IDs, source revision, exact command,
environment, expected/observed results and limitations. No new case is passed by
this document. Shared owners verify actual interfaces from first exposure;
security fences do not wait for final integration. P2-51 explicitly retains the
approved real-delivery/social L2 and release L3 handoffs; mocks never close a whole
provider feature. No manifest graph/status transition or phase acceptance here.
