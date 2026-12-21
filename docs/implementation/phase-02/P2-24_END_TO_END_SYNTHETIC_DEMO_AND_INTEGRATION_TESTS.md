# P2-24 — End-to-end synthetic demo and integration tests

Status: [completed for the synthetic scope](reports/P2-24_REPORT.md). See the [coverage index](reports/P2-24_COVERAGE.md). Phase: 2. Criticality: high.
Source of status: [manifest](implementation.yaml); this static specification is not completion evidence.

## Objective and functional requirements

- Validate all six Phase 0 personas, including multiple businesses, household access, mixed accounts, financial stress and irregular income. Run full regression and accessibility checks.
- Acceptance: mandatory tests pass in the approved environment; unresolved external dependencies and synthetic-only limitations are explicit.

- Run the full mapped catalogue across both presentations and all supported contexts, current-authority Household only, granted-recipient totals, capture-only invitations, deactivation-only membership and manual operations enrollment. Each hosted route needs separate proof. Under the maintainer decision of 2026-12-20, unverified external capabilities remain in P2-30 and do not count as successful synthetic checks. Direct Plaid and load measurements remain deferred.

- Repeat the complete Phase02 registration/management/capture catalogue at its assigned L0/L1 scope; actual external TR-04/05/06/07/21 and release TR-24 remain separately tracked later evidence.

## Context and prerequisites

Read [pack scope/gates](README.md), [provisional reconciliation](../../phases/PHASE_02_RECONCILIATION.md),
[phase specification](../../phases/PHASE_02_FINANCIAL_ANALYTICS.md),
[root instructions](../../../AGENTS.md), [execution protocol](../EXECUTION_PROTOCOL.md),
[documentation lifecycle](../DOCUMENTATION_LIFECYCLE.md) and accepted relevant ADRs.
Use the [accepted overview](../../design/mockups/README.md),
[MODERN plan](../../design/modern/IMPLEMENTATION_PLAN.md) and
[provider plan](QUILTT_MX_FINICITY_SANDBOX_PLAN.md) where relevant; illustrations/source stories do not grant scope.

Recommended dependencies: P2-16, P2-17, P2-18, P2-19, P2-20, P2-21, P2-22, P2-23.
Start dependencies: none. Apply the advisory-dependency policy to actual interfaces;
this draft does not authorize preliminary execution or bypass phase acceptance.
Phase 1 acceptance, current reconciliation, reviewed Phase 2 pack and explicit
execution authorization remain separate. Complete one assigned task per run.

## Pre-implementation audit and implementation steps

1. Pin source/worktree and dependency reports; preserve unrelated changes. Inspect
   actual APIs, permissions, migrations, worker/event and UI seams before editing.
2. Record reuse/adapt/missing/conflict, exact baseline checks, affected decisions,
   migration/data preservation and rollback/forward-fix in the task report.
3. Implement the smallest coherent authorized slice using existing modules; resolve
   real scope/security/financial questions before affected code. Do not copy mock logic.
4. Run relevant real checks and financial/security/negative/concurrency regressions;
   record commands, environment, exit codes and missing evidence truthfully.
5. Update documentation and report/manifest together; stop at verified closure,
   a real blocker/decision or the mandatory phase-acceptance gate.

## Technical, financial and security invariants

Reuse one canonical financial store/engine and generated clients. Exact Money,
currency, revisions and source facts remain authoritative. Context, attribution,
management metadata, operations roles and presentation mode do not grant financial access.
The explicit ADR-027 tenant-staff read capability is separately authorized by current
role, customer agreement and source/purpose rights; it is not an Owner/RLS bypass. Preserve
current source/consent and actual-recipient ADR-021/022/023 boundaries, protected
manual decisions, atomic allocation conservation, idempotency and revocation races.
Unknown/stale/partial is not zero or complete. No cross-tenant totals, automatic
FX, private payload logs, credentials, money movement, live customer data or
unapproved provider/worker/paid/external-service activation. Preserve applied
migrations; test actual constraints on isolated real PostgreSQL where relevant.

## Test scenarios and acceptance criteria

[Authoritative assignment and evidence policy](TEST_ACCEPTANCE_MATRIX.md#p2-24). All listed IDs are mandatory within their defined scope; this is a test plan, not passing evidence.

| Case | Scenario | Required result / evidence |
|---|---|---|
| F2-001 | Personal mode | Only authorized personal records and metrics |
| F2-002 | Business A vs Business B | Independent balances, spending and grants |
| F2-003 | Repeated references to one verified authorized canonical account | Count once in an authorized aggregate; no new family-sharing writer or synthetic grant treated as implemented sharing. |
| F2-004 | Shared allocation from private account | Only approved details disclosed |
| F2-005 | Unified view | Separate ownership and no combined spendable cash |
| F2-006 | Golden financial fixture | All expected totals reconcile exactly |
| F2-007 | Credit card purchase and repayment | Single economic expense, cash settlement visible |
| F2-008 | Confirmed internal transfer | No extra economic income or spending |
| F2-009 | Cross-entity transfer | Entity-level cash effect retained |
| F2-010 | Equal amounts at same merchant | Genuine purchases preserved |
| F2-011 | Ambiguous transfer candidates | No unsupported auto-confirmation |
| F2-012 | Missing counterpart | No invented record or private data leak |
| F2-013 | Loan proceeds and principal | Separate financing flows |
| F2-014 | Refund in later month | Refund recognized in its own period |
| F2-015 | Refund exceeds current gross category spending | Negative net amount shown correctly |
| F2-016 | Partial refund and multiple refunds | No overmatched amount |
| F2-017 | Pending replaced by posted | No double counting |
| F2-018 | Removed transaction | Affected metrics and links updated |
| F2-019 | Confirmed relationship source revision changes | Revalidate and invalidate as necessary |
| F2-020 | Split mixed transaction | Allocations sum exactly; no duplicate economic activity |
| F2-021 | User-confirmed category survives enrichment | No silent overwrite |
| F2-022 | Unknown economic type | Visible unresolved contribution |
| F2-023 | Multiple currencies | Separate groups or unsupported total |
| F2-024 | Missing available balance | Unknown, not zero or assumed spendable |
| F2-025 | Credit limit | Never included in cash reserve |
| F2-026 | Date-only transaction across time zones | Reporting date preserved |
| F2-027 | Month-to-date comparison | Equivalent elapsed periods |
| F2-028 | Previous period zero | Relative change undefined, absolute shown |
| F2-029 | New account or partial history | Trend not falsely presented as comparable |
| F2-030 | Monthly recurring subscription | Candidate with evidence and cadence |
| F2-031 | Biweekly vs semimonthly income | Correct distinction or ambiguity |
| F2-032 | Variable utility bills | Range and uncertainty shown |
| F2-033 | Same merchant, two subscriptions | No automatic unsupported merging |
| F2-034 | Missed recurring payment with stale connection | No claim of cancellation |
| F2-035 | Confirmed bill settles | No double counting in future commitments |
| F2-036 | Planning example A | $742 estimate; $67.45 daily average |
| F2-037 | Early shortfall then paycheck | $0 estimate, $200 reserve shortfall |
| F2-038 | Business cash with low personal balance | Personal estimate excludes business cash |
| F2-039 | Pending hold already reflected | No duplicate adjustment |
| F2-040 | Overlapping reserve | No duplicate reserve subtraction |
| F2-041 | Unknown critical planning input | Estimate withheld, value null |
| F2-042 | Same-day uncertain income and bill | Conservative order used |
| F2-043 | Price increase insight | Exact change and authorized evidence |
| F2-044 | Insight evidence deleted or corrected | Insight invalidated or updated |
| F2-045 | Duplicate/out-of-order event | Same final metrics as full recomputation |
| F2-046 | Permission revocation during rebuild | Results inaccessible; no prohibited persistence |
| F2-047 | Cache collision across workspaces | No leakage |
| F2-048 | Evidence request after grant revocation | Denied even with previously issued reference |
| F2-049 | Data deletion and restore workflow | Derived data does not reappear unlawfully |
| F2-050 | Failed financial API response | Error/partial state, not fake $0 |
| F2-051 | Chart and table drill-down | Same metric revision and contributions |
| F2-052 | Large exact monetary values | No float or frontend precision loss |
| F2-053 | Duplicate job delivery and worker restart | Rebuild safely converges |
| F2-054 | Sensitive values in logs/traces | Absent from unapproved telemetry |
| F2-055 | Keyboard/screen-reader chart and review | Equivalent accessible workflow |
| F2-056 | Primary estimate versus optional confirmed-income calculation | Primary excludes every future inflow; conditional result is separate, dated and assumption-labeled, with no earlier shortfall covered by later income. |
| F2-057 | Insight dismissal and repeated events | No duplicate resurfacing without changed evidence |
| F2-058 | Unsupported business profit claim | Cash reports not labeled profit or taxable income |
| HH-BASE-01 | Phase02 Household scope | Only currently authorized records appear; no new family invitation/read/edit grant or implied joint-owner access. Same-tenant and canonical-account deduplication stay enforced; HH-01 remains future. |
| RECIP-01 | Granted-only business totals | Visible projections120+30USD produce150USD; inaccessible entries and hidden personal remainder contribute nothing. Group only by allowed date/merchant/business/currency; drill-down and counts use identical grants. |
| RECIP-02 | Recipient overlap/revoke and field minimization | Duplicate delivery of the same verified contribution stays counted once; unproven overlap withholds affected total. Revocation invalidates totals/evidence/cache immediately; no category/source/balance/original-amount expansion. |
| LIQ-01 | No-future-income primary | Cash500/reserve100, confirmed1000 inflow tomorrow and600 bill in three days: main excludes inflow and yields estimate0/reserve shortfall200; separate conditional yields estimate400/ending900 with dated assumptions. Never replace the main result. |
| LIQ-02 | Strict available-cash requirement | Current1000 with available=null yields estimate=null/not_ready, not1000 or0; reliable available0 is a real known zero. No current-only fallback or double pending adjustment. |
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
| PROV-01 | Per-origin capability and outcome matrix | Keep actual owned Sandbox origin/config/products/rights/budgets and supported operations separate for direct Plaid, Quiltt-Plaid, MX and Finicity; unknown/PROD/paid-unapproved fails closed. |
| PLD-09 | Same-key unsupported disposition | PLD-03 completes only with observed supported use or evidenced verified_unsupported configuration. Missing access/timeouts are blocked/unverified. Direct and mediated functional proof, financial/access/privacy gates and owned cleanup remain mandatory. |
| UI-01 | Responsive accessible real states | Authenticated screens at320/390/768px and desktop/200% zoom provide keyboard/focus/table alternatives; loading/empty/partial/stale/denied/conflict/error do not fabricate zero or restore a previous scope. |
| PRIV-01 | New entity lifecycle | Planning/relationships/recurrence/insights, global preference, recipient-derived reads and admin records follow explicit export/erasure/retention/restore rules; permission loss denies reads before asynchronous cleanup. |
| TADM-TEST-01 | TADM-TEST-01 source requirement | Same-tenant active admin can use exactly its administration capabilities; tenant_user, revoked admin, anonymous and cross-tenant actor are denied for lists, objects, counts and writes |
| TADM-TEST-02 | TADM-TEST-02 source requirement | Actor without effective ADR-027 staff-read authority (role + customer agreement + source/purpose rights) cannot read customer finances or indirect counts; membership/settings never expose private source/consent inventories or exports. An eligible tenant administrator has account AND transaction scope by role, without an extra analyst grant |
| TADM-TEST-03 | TADM-TEST-03 source requirement | Self-demotion, deactivation and concurrent removal/demotion cannot leave a tenant without an active administrator; rejected changes preserve state |
| TADM-TEST-04 | TADM-TEST-04 source requirement | Invitation substitution, replay, wrong recipient/tenant, expiry, canceled/replaced token, lost issuer authority and concurrent acceptance fail safely; no identity or membership enumeration |
| TADM-TEST-05 | TADM-TEST-05 source requirement | Membership/role loss serializes with in-flight requests; current session/worker/source authorization and late-response/cache invalidation hold; no automatic finance transfer/deletion |
| TADM-TEST-06 | TADM-TEST-06 source requirement | Settings reject unknown/unsafe content and credential/feature escalation; concurrent revision conflicts preserve valid state |
| TADM-TEST-07 | TADM-TEST-07 source requirement | RLS and direct-writer privilege negatives run on real PostgreSQL; administration audit has actual attribution and tenant scope without tokens, financial data or broad user-security/operator events |
| TADM-TEST-08 | TADM-TEST-08 source requirement | Clean installation, supported nonempty upgrade and recovery preserve financial facts, exact currencies, IDs, consent and ownership; rollback/forward-fix is documented and verified |
| TADM-TEST-09 | TADM-TEST-09 source requirement | English desktop/mobile UI covers loading, empty, stale, denied, errors, conflicts, keyboard/focus and tenant/role/session change with no stale-data restoration |
| TADM-TEST-10 | TADM-TEST-10 source requirement | Existing financial browser, narrow recipient projection, tenant switching, financial/security and privacy regressions pass for the intended revision |
| SADM-TEST-01 | SADM-TEST-01 source requirement | Exact current operations/environment grants permit only their capability; tenant_admin, portal admin, ordinary user, revoked operator, wrong environment and forged scope are denied |
| SADM-TEST-02 | SADM-TEST-02 source requirement | System administrator without independent financial grants cannot read accounts, transactions, balances, source/consent inventories, exports or hidden financial counts through direct or indirect paths |
| SADM-TEST-03 | SADM-TEST-03 source requirement | Hostile tokens, emails, tenant/source IDs, SQL, bank payloads and exception text cannot enter technical events, dimensions, incident notes/exports or error responses; registry remains a separate allowlisted projection |
| SADM-TEST-04 | SADM-TEST-04 source requirement | Incident writes preserve actual attribution, allowed transitions and revision ordering; responder assignment cannot grant authority; resolve/reopen never fabricates health or sends messages |
| SADM-TEST-05 | SADM-TEST-05 source requirement | Privilege/environment revocation versus in-flight read/write/action and late responses has defined fail-closed outcomes; returned roles cannot revive old capabilities |
| SADM-TEST-06 | SADM-TEST-06 source requirement | Conditional action authorization, allowlisted targets, replay/idempotency, retry caps, current worker/source/consent and both revoke/effect orderings hold; timeout/unknown outcome cannot duplicate an external effect |
| SADM-TEST-07 | SADM-TEST-07 source requirement | Pausing/retrying/configuration cannot starve revocation/privacy/cleanup, bypass approved capacity/budget caps, enable paid refresh, release unavailable features or change financial semantics |
| SADM-TEST-08 | SADM-TEST-08 source requirement | No arbitrary command/SQL/URL/file access, direct payload/writer access, public scrape exposure, backup export, impersonation or tenant/operations self-grant is introduced |
| SADM-TEST-09 | SADM-TEST-09 source requirement | English desktop/mobile UI handles loading, partial, stale/unknown, empty, denied, conflict and uncertain outcomes; keyboard/focus and scope invalidation work; unavailable counts are not zero |
| SADM-TEST-10 | SADM-TEST-10 source requirement | Real PostgreSQL privilege/RLS negatives, clean/nonempty upgrade and protected recovery, identity/browser integration and existing tenant/financial/privacy regressions pass at the intended revision |
| QMF-01 | QMF-01 source requirement | Actual key/Environment/Connector is owned SANDBOX; PROD/unknown/wrong origin refused |
| QMF-02 | QMF-02 source requirement | Real hosted SDK exit plus backend-verified expected origin/Profile/inventory, MX and Finicity separately |
| QMF-03 | QMF-03 source requirement | Discovery/selection -> source binding -> initial import -> canonical authorized API |
| QMF-04 | QMF-04 source requirement | Exact amount/currency/date/provenance and current/available/credit/null balance semantics |
| QMF-05 | QMF-05 source requirement | Pagination/backfill/resume with honest fixture volume/date coverage; no invented24-month result |
| QMF-06 | QMF-06 source requirement | Callback/job/page/webhook replay, crash and uncertain mutation do not duplicate effects |
| QMF-07 | QMF-07 source requirement | Available pending/posted/correction/removal cases preserve identity and decisions; distinguish fixture-only coverage |
| QMF-08 | QMF-08 source requirement | Actor/tenant/Profile/subset/source/admin/stale callback and consent-loss negatives, including real non-bypass RLS |
| QMF-09 | QMF-09 source requirement | Supported expiry/cancel/repair/disconnect/revoke, preserved history and no silent origin substitution |
| QMF-10 | QMF-10 source requirement | Provider/enrichment outage preserves permitted local history with qualified freshness |
| QMF-11 | QMF-11 source requirement | ADR-020 confirmation protected; independent FinGoal path, no MX Enrichment activation |
| QMF-12 | QMF-12 source requirement | Same-account/origin overlap deduplicated only with verified continuity evidence |
| QMF-13 | QMF-13 source requirement | Actual login -> Connector -> selection -> import -> our API/UI history/balance/status -> repeat login, each upstream |
| QMF-14 | QMF-14 source requirement | Supported actual Sandbox notification + signature/replay/inbox/worker; revoked queued work cannot persist |
| QMF-15 | QMF-15 source requirement | No tokens/private payload or unnecessary identifiers in logs/traces/reports/screenshots; source scan |
| QMF-16 | QMF-16 source requirement | Mock/old-client and real nonempty migration/RLS/protected-restore regressions retain IDs/Money/history |
| QMF-17 | QMF-17 source requirement | Separate actual fallback proof within one new connect attempt; not relinking or two independent successful tests |
| QMF-18 | QMF-18 source requirement | Journaled owned session/Profile/Connection cleanup, explicit unknown outcomes; no foreign records touched |
| PLD-01 | PLD-01 source requirement | Supplied-key direct Sandbox authentication, synthetic Item connect/read and owned cleanup; missing/invalid/environment-negative checks without leaking values |
| PLD-02 | PLD-02 source requirement | Real Plaid-only Quiltt Sandbox hosted connect, backend upstream/inventory verification and our scoped import/UI |
| PLD-03 | PLD-03 source requirement | Actual same-key Sandbox configurability and use through Quiltt, or explicit unsupported/blocked finding; managed-key success kept separate |
| PLD-04 | PLD-04 source requirement | Account/balance/history/sync parity: pagination/restart, supported source changes, exact Money/provenance, no partial cursor commit |
| PLD-05 | PLD-05 source requirement | Local classification/confirmation/allocation, revision preservation and duplicate-route source-selection invariants |
| PLD-06 | PLD-06 source requirement | Cross-tenant/role/Profile/subset/consent/race/RLS negatives, protected tokens and scrubbed logs/exports |
| PLD-07 | PLD-07 source requirement | Actual permitted repair/disconnect/revoke/outage/webhook/worker and privacy lifecycle; fixture-only cases explicitly identified |
| PLD-08 | PLD-08 source requirement | Mock, MX/Finicity and old-client regressions; additive migration/rollback or forward-fix proof if needed; complete per-route QMF matrix and cleanup |
| TR-01 | Published branding for two tenants | Correct public logo/tokens/legal/method descriptors before login; unknown, closed and suspended tenant handled without private metadata. Assigned scope: L1 |
| TR-02 | Public projection and hostile input | No private settings/members/users; reject unsafe assets, injection, Host/issuer/redirect substitution. Assigned scope: L1 |
| TR-03 | Email registration to authorized destination | Signup, genuine identity-side verification, explicit join, owned empty workspace, branded destination and repeat login. Phase02 captured delivery is labeled L1; real delivery is separate. Assigned scope: L1 internal; L2 later |
| TR-08 | Enrollment policies | Closed/invite/approval/open policies, explicit consent and approve/reject/revoke; customer membership never grants staff/admin authority. Assigned scope: L1 |
| TR-09 | Invitation negative paths | Wrong actor/tenant/contact/role, expiry/replay/revocation denied; scanner prefetch GET does not accept an invitation. Assigned scope: L1 |
| TR-10 | Concurrent provisioning | Enroll/callback/retry/crash yields one membership and intended workspace, recoverable receipts, no extra financial grants. Assigned scope: L1 |
| TR-11 | Policy and lifecycle race | Changed policy/tenant/actor between begin, callback and join prevents stale authorization. Assigned scope: L1 |
| TR-12 | Link/unlink protection | Same email with different subject never auto-links; current identity plus new authenticator proof, uniqueness/conflict and last-working-method protection. Assigned scope: L1 internal; L2 later |
| TR-13 | Challenge abuse | Guess/replay/resend/expiry, aggregate failure budgets and SMS-pumping simulations remain bounded under concurrency. Assigned scope: L1 |
| TR-14 | Recovery and contact change | Reassigned number, lost methods, reauthentication/step-up, session invalidation and protected notices preserve identity and tenant restrictions. Assigned scope: L1 internal; L2 later |
| TR-15 | Tenant and financial isolation | Real RLS/API/browser/cache/export/worker negatives across tenants and actors lacking effective agreement/role/source staff-read authority; eligible administrator positives are required by TAA-01; stale tabs cleared. Assigned scope: L1 |
| TR-16 | Separate lifecycle operations | Membership suspension, scoped erasure and global identity deletion cannot touch foreign tenant/bank data; queued work cannot revive access. Assigned scope: L1 |
| TR-17 | Outage and partial failure | Delivery/issuer outage, denied consent, closed enrollment and partial provisioning show truthful retry without fail-open, mock or demo fallback. Assigned scope: L1 internal; L2 later |
| TR-18 | Accessible branded UX | Mobile/keyboard/screen reader and two-brand contrast; errors and destination respect global CLASSIC/MODERN user choice. Assigned scope: L1 |
| TR-19 | Migration and compatibility | Clean/nonempty upgrade preserves UUIDs, subjects, memberships and compatible existing username login. Assigned scope: L1 |
| TR-20 | Secrets and contact minimization | No OTP, token, invitation URL or contact PII in unapproved logs/analytics/screenshots; no financial payload to delivery vendors. Assigned scope: L1 internal; L2 later |
| TR-22 | Server-enforced configuration | Tenant method and dashboard/capability restrictions enforced by consumers/API; hiding a button is insufficient. Assigned scope: L1 |
| TR-23 | Identity is not bank authorization | Membership/contact verification gives no bank consent, KYC, financial MFA or admin bypass; exact Money and source rights preserved. Assigned scope: L1 |
| TA-01 | Management authority | Only an explicitly scoped management actor enters management functions; ordinary signup or forged role denied. Assigned scope: L1 |
| TA-02 | Minimum platform registry | Tenant list/detail excludes customer finances, financial counts, contacts and private global identity records. Assigned scope: L1 |
| TA-03 | Management tenant isolation | Own-tenant admin cannot read/write/preview another tenant or nested assets/catalog through guessed/mixed IDs. Assigned scope: L1 |
| TA-04 | Financial separation | Management authority never bypasses financial API/workspace/export/worker checks or actual non-bypass RLS. Assigned scope: L1 |
| TA-05 | Tenant bootstrap | Tenant draft/create and first-admin invitation are idempotent, with no default password, operator auto-membership or implicit financial workspace. Assigned scope: L1 |
| TA-06 | Delegation and revocation | Only permitted tenant roles are delegated; last-admin protection/recovery and lost authority prevent queued privilege gain. Platform operations enrollment remains protected manual in Phase02. Assigned scope: L1 |
| TA-07 | Versioned publication | Draft/save/validate/publish/restore and concurrent retries/timeouts preserve valid revisions, atomicity and receipts. Assigned scope: L1 |
| TA-08 | Asset safety | Unsafe logo/HTML/JS/CSS/URL, SSRF and oversized assets rejected; approved immutable assets preserve referenced versions. Assigned scope: L1 |
| TA-09 | Public versus preview | Publish updates the public allowlist; private drafts/settings/secrets remain private and preview uses scoped synthetic data. Assigned scope: L1 |
| TA-10 | Capability limits | Known catalog, defaults and platform entitlement ceilings enforced server-side; unknown keys and unreleased capabilities denied. Assigned scope: L1 |
| TA-11 | No activation checkbox | Provider/live/AI/paid/issuer/mock mode cannot be enabled by tenant checkbox or forged management payload. Assigned scope: L1 |
| TA-12 | Dashboard catalog | Preset/widget/parameter schema follows approved catalog; no arbitrary code/SQL or separate monetary calculations. Assigned scope: L1 |
| TA-13 | Presentation compatibility | Preview/actual destination preserve Money, current permissions and global principal preference; tenant presets do not set tenant-specific CLASSIC/MODERN preference. Assigned scope: L1 |
| TA-14 | Registration policy publication | Published open/invite/approval and allowed-method changes affect new/stale signup attempts without admin elevation. Assigned scope: L1 |
| TA-15 | Tenant lifecycle | Suspend/archive/reactivate preserve facts, grants and consent semantics; no remote destructive side effect or bypass of privacy controls. Assigned scope: L1 |
| TA-16 | Browser write security | Origin/CSRF/session generation/replay, role expiry and stale tabs protect mutations. Assigned scope: L1 |
| TA-17 | Attributable audit | Actor/action/revision/reason are accurate, atomic/recoverable, minimized and scoped. Assigned scope: L1 |
| TA-18 | Invalidation and restore | Caches, events, workers and restore cannot reinstate revoked capabilities or old authority. Assigned scope: L1 |
| TA-19 | Upgrade regressions | Clean/nonempty migration preserves tenant IDs/settings/read API and existing registration paths. Assigned scope: L1 |
| TA-20 | Management UI evidence | Keyboard/mobile/screen reader/contrast/error/conflict and source-bound runtime receipts; no local mock array presented as actual management. Assigned scope: L1 |
| MR-01 | Captured email path | Capture verification link, complete normal verification, explicit join and owned empty destination. Assigned scope: L1 |
| MR-02 | Captured phone path | Capture SMS challenge, validate normally, stable identity and correct tenant; real approved verifier required, not just a phone form. Assigned scope: L1 |
| MR-03 | Verification prerequisite | Contact input or capture receipt alone does not verify ownership; enrollment denied before appropriate test verification. Assigned scope: L1 |
| MR-04 | Invalid challenge | Wrong/expired/reused challenge and changed purpose/browser/tenant denied. Assigned scope: L0/L1 |
| MR-05 | Resend limits | Old challenge invalidated under the approved contract; new issue does not reset cooldown/failure budgets. Assigned scope: L0/L1 |
| MR-06 | Delivery simulation | Delay/drop/failure/rate-limit/unknown outcomes yield bounded truthful retry without real sends or fail-open. Assigned scope: L0/L1 |
| MR-07 | Captured recovery | Password reset and contact change use the normal verifier, independent recovery/step-up and actual session rules. Assigned scope: L1 |
| MR-08 | Enrollment states | Invite/approval/closed/open and recipient negatives; GET prefetch cannot accept. Assigned scope: L1 |
| MR-09 | Inbox isolation | Tenant/actor/run isolation for inbox/capture/API/membership, including direct object guesses. Assigned scope: L1 |
| MR-10 | Exactly-once local effects | Duplicate/concurrent callbacks/verification/join/retry/crash cannot duplicate identity, membership or workspace. Assigned scope: L1 |
| MR-11 | Abuse simulation | Guessing and SMS-pumping attempts remain bounded across new challenges and concurrent requests. Assigned scope: L0/L1 |
| MR-12 | Financial regressions | Synthetic exact Money, source consent and RLS remain after enrollment; no-authority/cross-tenant administrator reads are denied, while eligible ADR-027 own-tenant account/transaction reads pass TAA-01. Assigned scope: L1 |
| MR-13 | Social stubs | Cancel/missing email/same-email-different-subject/forbidden auto-link through isolated test broker; no claim of hosted provider readiness. Assigned scope: L0/L1 |
| MR-14 | No outbound delivery | Prove no external send/DNS/SMTP/API or billing dependency at delivery boundaries; internal owned issuer/DB/Redis traffic remains necessary and allowed. Assigned scope: L1 |
| MR-15 | Fail-closed release configuration | Reject mock/live mixing, missing real secrets and test inbox/issuer in production configuration; negative config tests are not a real release. Assigned scope: L0/L1 |
| MR-16 | Protected capture lifecycle | Tokens/codes never reach logs/artifacts/screenshots; protected TTL/size and nonce-owned cleanup preserve other runs. Assigned scope: L1 |
| MR-17 | Shared delivery contract | L0 contract suite is identical for mock and future real adapters; actual transport/delivery semantics require later L2 proof. Assigned scope: L0 only; L2 later |
| MR-18 | Explicit adapter transition | L0 selection never silently falls back; actual approved real-adapter transition later preserves UUID, verification, enrollment and failure semantics. Assigned scope: L0 only; L2 later |
| R2-AUTH-01 | Reconciled authority and identity contracts | Pin actual issuer/broker/verifier compatibility, enrollment purpose/role, management capabilities and lifecycle/retention decisions; no arbitrary issuer or new global role claim. Assigned scope: L0/L1 |
| R2-EMAIL-01 | Complete internal email slice | Real owned issuer/BFF/DB/browser with captured delivery verifies email signup/login/reset/change and explicit enrollment; no external sender claim. Assigned scope: L1 |
| R2-PHONE-01 | Complete internal phone slice | Real selected compatible verifier consumes captured random OTP with TTL/rate/replay and independent recovery; fake-only phone UI cannot close this step. Assigned scope: L1 |
| R2-GOOGLE-01 | Google-specific internal broker slice | Owned isolated test broker fixtures exercise Google subject/claim/nonce/cancel semantics and normal BFF/enrollment; actual Google app is separately unverified. Assigned scope: L0/L1 |
| R2-APPLE-01 | Apple-specific internal broker slice | Verify compatible adapter contract and isolated repeat/missing/relay/callback/key-lifecycle fixtures; no fictitious email or real Apple readiness. Assigned scope: L0/L1 |
| R2-FACEBOOK-01 | Facebook-specific internal broker slice | App-scoped subject, missing email/permissions, cancel/revoke and protocol-specific fixtures through trusted boundary; no fabricated OIDC contract or actual Facebook readiness. Assigned scope: L0/L1 |
| R2-MGMT-01 | Separate platform tenant management | Protected manually granted management capability creates/suspends/archives/bootstraps tenant; tenant admin stays own-tenant; operations reader cannot gain this writer or enrollment UI. Assigned scope: L1 |
| R2-PRESET-01 | Global preference precedence | Tenant catalog chooses layout/widgets only; explicit global user choice and existing/new defaults persist across tenant changes, publish and fallback without tenant override storage. Assigned scope: L1 |
| R2-LEVEL-01 | Evidence level integrity | Phase02 closes required L0/L1 slice only. TR-04/05/06/07/21 actual L2 and TR-24 L3 remain named future obligations, not passed, waived or whole-proposal completion. Assigned scope: L1 |
| R2-GUARD-01 | Safe simulated release checks | Production-mode config refuses mock sender/inbox/test issuer; real-provider error cannot enable capture. Check without deploying or trusting test claims in public runtime. Assigned scope: L0/L1 |

Acceptance requires source-bound actual results, existing financial/access/consent invariants, appropriate real PostgreSQL/broker/identity/browser evidence, migration/recovery when state changes, and updated API/client/report/manifest. Test fixtures never establish hosted provider support. Missing evidence remains not_run/blocked; exceptions require their actual authorized disposition.

## Deliverables, exclusions and documentation

Deliver reviewed source/tests and required contracts/runbooks in existing paths,
plus `reports/P2-24_REPORT.md` when work starts. The report may be
absent before execution. No new orchestration framework, duplicated domain store,
speculative provider entitlement or unrelated future-phase feature belongs here.
Update relevant API/OpenAPI/client, metric/scope, privacy/retention, migration/
recovery, UI and readiness documents with implementation. Assess downstream impact;
Phase 3 documentation is deferred until Phase 2 development under the maintainer's
current sequencing instruction. Preserve its existing provisional draft.

## Acceptance route and handoff

review_required: false.
Normal step completion follows STEP_ACCEPTANCE_POLICY: implementer_verified only with authorized-plan conformance, current required checks and no unresolved question/deviation.
No self-approval of the pack, phase transition, deployment or next task is implied.
Record actual implemented/tested source and hand off verified interfaces; future
tasks must revalidate authority rather than trusting a manifest flag alone.

## User-story handoff — 2026-12-09

[Current criterion-level map](USER_STORY_TASK_MAP.md) / [machine-readable assignments](USER_STORY_TASK_MAP.json). Accepted USR/OPD criteria retain their approved text; draft details keep their recorded approval status. The task owns only its listed interface and integration scope; partial coverage must stay visible.

Traceability: USR-04, USR-05, USR-06, USR-07, USR-08, USR-09, USR-10, USR-11, USR-12, USR-13, USR-14, USR-15, USR-16, USR-17, USR-18, USR-19, USR-20, OPD-22, OPD-23, OPD-24, OPD-25, TAD-14 (draft), TAN-08 (draft).

Collect criterion-level financial end-user UI/API/DB evidence, including reuse-only domain outputs, selected sources, history, classification/allocation, relationships, recurrence and both presentations. Integrate TAA/STAT cases touching financial readers and privacy; registration/management-specific closure also belongs to P2-51. Closed/active producers are not rewritten to backfill new UI acceptance.

Record applicable `STORY-xx-ACn` IDs and actual source-bound evidence in the task report. This planning amendment does not mark a test passed, change task status/dependencies, reopen closed tasks or change P2-11/P2-14.
