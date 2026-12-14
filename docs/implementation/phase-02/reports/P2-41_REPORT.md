# P2-41 — Verified customer enrollment, approval and first-run onboarding

Status: **completed — implementer_verified**, approved internal L0/L1 scope.
Closure follows [STEP_ACCEPTANCE_POLICY.md](../../STEP_ACCEPTANCE_POLICY.md),
ADR-026 and ADR-027; this is implementer verification, not independent Phase2
acceptance or a new maintainer acceptance claim. No current P2-41 product decision
remains. P2-25 actual banking/import and P2-42 full recovery/revocation remain
in progress; no production activation, deployment, external delivery or load-test
acceptance is implied.

## Current source and verification boundary

The corrected P2-41 runtime is verified at
`f6be3e3ca83a1e63da1957dcedf4f5f6cdd7a398` (current v2 documents/API/SQL),
with genuine admission and protected restore evidence at
`70d29882ae7807bb3a6760f90fab9d2146473635`. The coordinating implementer checked
the P2-41 runtime diff through the subsequent integration candidate: these P2-41
runtime files are unchanged. Later credential-lease/import carrier changes are
not represented as new admission implementation or as a successful P2-42 run.
The implementation checkout is the existing `p225-plaid/FinCopilot` integration
worktree; the documentation-only closure does not create another runtime revision.

| Actual evidence | Result and scope |
|---|---|
| [CI67](https://github.com/glinko/FinCopilot/actions/runs/49407657639), source `f6be3e3` | Python/web quality: 2,839 Python and 624 frontend tests, typed/generated contracts and build passed. Restricted DB: 876 passed with 81 explicitly broker-only skips; real broker/worker: 957 passed. Skips are not counted as passing DB cases. Ordinary hosted OIDC/financial/privacy/management/presentation/browser regression passed, including visible Refuse → fresh server read → Accept → withdrawal. |
| Native Linux entry profile, source `f6be3e3` | 46 actual cases, zero skips, 26.25s; source/export validation, stopped-DB readiness503/liveness200 and exact owned-resource cleanup passed. Includes direct SQL document attacks, v1→v2 pending/approved renewal, completed v1 preservation and restore-quarantine cases. |
| Native admission milestone, source `70d2988` | Genuine signed email verification, post-verification password setup, fresh normal login and all 12 admission proof booleans passed. Capture/log verification and owned cleanup passed. The enclosing full email/recovery run failed later in independent pre-change code-lease preparation; its overall result remains failed. |
| Native Linux migration/privacy profile, source `70d2988` | Clean/recovery, protected real nonempty0006 dump/restore → p241_0058 upgrade/idempotence, full privacy/management/membership/presentation restore and stopped-DB checks passed. Admission records revoked after the dump were restored to old pending/approved snapshots and then denied by protected replay; completed receipts, membership/workspace and unrelated financial evidence survived repeated equal-head replay. Exact owned resources were removed. |

Exact native invocations, recorded by the coordinating implementer:

```text
.venv/bin/python scripts/verify-backend.py --isolated-only --entry-checks --evidence-dir /srv/fincopilot/deployment-records/p241-entry-f6be3e3
# f6be3e3: exit0; 46passed/0skipped, 26.25s.
.venv/bin/python scripts/verify-backend.py --isolated-only --migration-checks --evidence-dir /srv/fincopilot/deployment-records/p241-migrations-70d2988
# 70d2988: exit0; clean1/recovery1/privacy1, actual protected dump/restore/replay.
.venv/bin/python scripts/verify-tenant-identity.py --email-lifecycle
# 70d2988: exit1 in later P2-42 lease preparation; P2-41 admission12 milestone and capture/log cleanup pass.
```

The 12 native admission fields are `closed_denied`, `open_customer_join`,
`invitation_captured`, `capture_alone_unenrolled`,
`invitation_prefetch_unconsumed`, `approval_requires_customer_confirmation`,
`exactly_once_workspace`, `customer_admin_denied`,
`existing_member_not_rejoined`, `browser_get_without_origin`,
`financial_isolation` and `fixture_cleanup`. They are source-bound admission
evidence; they do not attest password recovery, credential revocation or a hosted
bank connection.

## Required criterion map

The [assignment matrix](../TEST_ACCEPTANCE_MATRIX.md#p2-41) assigns exactly the
following 12 IDs to this task's interface. Shared full-matrix repetition belongs
to P2-24/P2-51 and independent closure to P2-52.

| Mandatory ID | Implemented behavior and actual current evidence |
|---|---|
| TR-08 | Closed/invite/approval/open policy writers, current explicit v2 confirmation and approve/reject/revoke paths. Restricted `test_customer_enrollment.py` policy cases and native closed/open/invitation/approval booleans pass; membership is fixed `tenant_user`, never staff/admin. |
| TR-09 | Contact/actor/tenant/role-bound invitation, expiry, replay and revocation negatives execute in restricted SQL. Native capture alone grants nothing and actual prefetch GET leaves the invitation unconsumed. |
| TR-10 | Real concurrent join, idempotent receipts and deferred no-half-workspace commit cases execute; native exactly-once workspace and existing-member non-rejoin pass. Partial provisioning rolls back membership; no source/bank grants are created. |
| TR-11 | Current published-policy CAS, suspension and revoked-membership tests deny stale joins/resurrection. Current ordinary hosted callback/publication/lifecycle regression remains passing. |
| TR-15 | Actual restricted RLS/API/browser and worker/privacy regression preserves tenant/actor boundaries, stale-scope invalidation and eligible ADR-027 staff-read predicates. Native customer-admin denial and financial-isolation proof pass; enrollment supplies no financial authority. |
| TR-16 | Membership suspension and existing scoped privacy operations preserve foreign data. Actual protected0058 dump/restore/replay quarantines restored pending invitation/approval authority without undoing completed receipts or reviving access. Global identity deletion remains unavailable, not a newly implemented destructive operation. |
| TR-17 | Unconfigured/capture-outage, denied/closed enrollment and partial-workspace failures execute with truthful unknown/no-grant behavior; no automatic delivery retry or mock/demo fallback. Current API/UI failure states preserve that boundary. External L2 delivery remains future scope. |
| TR-23 | Native and restricted SQL prove no automatic accounts, transactions, processing consent, staff role, KYC/MFA or bank permission from membership/contact verification. Existing exact-Money, source-rights and financial regressions pass. |
| MR-03 | Fresh canonical verified contact is required; stale/unverified identity negatives execute in SQL. Native genuine email verification/password login precede admission, while protected capture alone remains unenrolled. |
| MR-08 | All four enrollment modes and recipient/approval/invitation negatives execute; native scanner-prefetch and second explicit customer confirmation are verified. |
| MR-10 | Real duplicate/concurrent joins, receipt replay and atomic provisioning failure preserve one membership/intended workspace. Native repeated action and protected completed-receipt restore preserve canonical identity and local effects. |
| MR-12 | Full restricted DB/real-worker financial and staff-authorization regression passes, including exact source facts and current consent/RLS; native cross-customer/admin and zero-financial-grant checks pass. Agreement alone never activates provider/source rights. |

`test_customer_enrollment.py` also executes the seven current-document/version
upgrade cases and four restore-quarantine cases. Current authoritative writers,
SQL constraints, RLS and protected restore are exercised, not replaced by UI
fakes or collected-only test counts.

## Story, consent and documentation handoff

USR-03/USR-19 AC1–AC3 are delivered within P2-41's assigned shared scope: current
registration v2 terms disclose identified account/transaction review by tenant
administrators and authorized specialists. The customer makes a separate explicit
agreement decision using the actual document ID/version/digest, selected owned
workspaces, period and individual fields with current revision CAS. No choices or
acceptance are preselected; refusal is available without checking acceptance.
Actual browser Refuse → fresh read → Accept → withdrawal passes. Financial
processing, source/provider rights, membership and marketing remain separate;
refusal/withdrawal neither erase stored data nor recall already released data.
Unknown responses require a fresh read and are not blindly replayed.

USR-04 AC1–AC3 are scoped to the intended owned empty context, later explicit
continuation and exactly-once provisioning; the existing P2-16/P2-17 context UI is
reused. Choosing a household/business context never creates access to foreign
accounts. Shared TAD draft criteria remain shared-scope handoffs, not a claim that
P2-31/P2-34/P2-49 or their complete story catalogues are delivered by this task.

Documentation impact is covered by current enrollment API/generated contracts,
the [customer runbook](../../../operations/CUSTOMER_ENROLLMENT_RUNBOOK.md),
protected capture/key lifecycle and0058 privacy recovery, this specification/report,
the manifest and public roadmap description. Earlier failures and partial-slice
evidence are retained below. Phase3 planning and load retain their already
recorded deferrals; this closure does not authorize a new phase or deployment.

Documentation-closure checks: local JSON/YAML validation confirms52unique tasks,
29completed/21pending/2in_progress, all12mandatory-ID rows and current public
P2-41 acceptance/checkpoint consistency;197local documentation links exist.
`node --test tests/browser-contracts/tenant-progress.test.mjs` passes8cases
(exit0). These local checks do not rerun native evidence or publish `/roadmap`;
no Git, VM or network action was performed by this documentation audit.

## Security and release limitations

CI67 security and aggregate status remain **failed**. The coordinating implementer
classified the history finding at
`d0e3f4558783eb92265ca89b1c87c7d9547ee038:tests/browser-contracts/email-lifecycle.test.mjs:jwt:419`
as the previously approved invented verify-email test vector: an RS256 header,
only the `typ` payload field, a literal nine-byte `signature`, and no
`iss`/`sub`/`aud`/`exp`. Exact-fingerprint maintenance is recorded at `15b4b0f`;
scanner rules/thresholds are unchanged. The subsequent actual Gitleaks history
scan passes293refs with zero findings; its unchanged self-test still rejects the
generic/canary secrets as expected. CI67 itself retains its original failed
security/aggregate result. This history recheck is not a fresh image-security
result or a claim that overall CI is green; the earlier container findings retain their own dated
evidence and follow-ups. Actual owned capture log/cleanup checks passed within
their recorded scope.

## Historical checkpoints — preserved, superseded as current status

The following original records describe their own revisions and execution dates.
Their partial/pending/failed statements remain historical evidence; the current
closure and required-ID map above are authoritative for this step's state.

### Initial customer-analysis prerequisite slice

Status: **in_progress — partial only**. The maintainer explicitly authorized the
minimal P2-38/P2-31/P2-41 parts needed for P2-15 in parallel, with separate reports
and without closing these entire steps. This is that authorization, not a new
phase, deployment or full-task-completion claim. Integration branch
`codex/p2-15-analytics-api`, base `c7acfbe8803e706dfaaa00d450dc7b3e14ed4b25`.

## Reconciliation and implemented scope

Customer-owned explicit Sandbox human-review acceptance/refusal/withdrawal with actual document version/digest, fields/workspaces/period and explicit later-source selection. Separate synthetic Mock source rights. No legacy backfill or admin acceptance for customer. Enrollment, approval and first-run onboarding UI remain outside this slice.

Current Owner financial consent and tenant metadata privileges are reused only
for their actual purpose; they do not substitute for customer human-review
agreement or source rights. New isolated authority functions preserve Owner RLS,
separate recipient projection and non-impersonation. Only synthetic Mock source
rights can be established; no claim of hosted provider or production entitlement.
One owner coordinates migration0042; all earlier migrations stay immutable.

## Evidence and lifecycle

Current implementation and actual source-bound verification are tracked in the
[P2-15 integration report](P2-15_REPORT.md). Tests are pending at this initial
checkpoint. No actual DB/API/identity/browser test is claimed by creating this
report. The new state must participate in existing erasure/export/restore/reset
controls without a new retention SLA. Database rollback is forward repair or
protected restore, preserving historical consent/audit records; no destructive
rollback of accepted history is authorized.

## Remaining work and handoff

This limited interface does not complete the full P2-41 specification or its
story map. Keep remaining enrollment/management/UI and final integrated requirements
visible and revalidate this seam at the next task continuation. P2-15 receives only
this verified contract after its current native checks pass. No phase acceptance,
load testing, external service activation, push/main merge or deployment is included.

## Verified prerequisite handoff

Actual minimum implementation source `0c3dbc0525680d873a1645d0922c45b90f703cd2` passes the P2-15 native
1566unit/361restricted PG-RabbitMQ regression and clean/upgrade/protectedrestore,
including actual customer authority, scoped delegation/read/races/audit and
same-head restore quarantine. Full source-bound receipt custody and failed
attempts are in [P2-15](P2-15_REPORT.md). Those receipts prove only the listed
minimum slice here. **P2-41 remains partial in_progress**; no full-step acceptance,
UI/enrollment/management completion or phase approval is asserted.

## Authorized public customer enrollment continuation — 2026-12-14

Current whole-step status: in_progress, not completed by the earlier ADR-027
foundation subset. Batch base71eefd0; same integration branch as P2-40. The earlier
source-bound partial evidence above is retained unchanged.

Implemented additive0057 customer-only policies closed/invite/approval/open,
fresh signed OIDC contact proof+canonical issuer/subject binding, current published
policy, explicit terms/privacy version/digest confirmation, CAS/idempotency,
transaction-bound proof context, and deferred no-half-provision commit guard.
Membership is fixed tenant_user and existing owned-workspace creation runs in the
same transaction. Existing deactivated membership cannot be reactivated by joining.
Pending approval grants no membership or source rights; a new explicit bounded
request can resume eligible expired/rejected attempts, never revoked authority.

Invitations are contact/purpose/tenant bound random256-bit capabilities,10-minute
L1 lifetime, hashes plus independently encrypted capture-only outbox. GET never
consumes; no raw contact/link/token is returned by ordinary APIs. Unknown delivery
is not retried. Expired unused ciphertext requires the bounded explicit disposal
operation; logical expiry does not claim automatic physical erasure. An independent
private operator file activates enrollment; default is unavailable and no real
sender/public inbox is configured. Exact terms/privacy text lives in
`enrollment_documents.py`; human financial review/marketing/banking consent remain
separate, and existing customer agreement acceptance remains its own action.

A real25-row offset page fixes the initially discovered expired-prefix queue gap.
Administration retains selected-tenant current admin/CSRF/generation checks and
customer-only decisions. New UI is mounted in organization settings; explicit
confirmation, recipient clearing, uncertain-write recovery and stale-scope masking
reuse existing controls. Browser join uses private session intent, no caller-selected
tenant binding. Current SQL22cases are collected only; agent40unit cases pass.
New admin UI and incumbent member regression33tests pass. Native RLS/concurrency/
provisioning/delivery/expiry negatives, actual join/approval/invite browser journeys
and final complete regression are still pending. Source-bound completion is not
claimed from generated code or collection.

Documentation impact: generated API/client, customer enrollment runbook, protected
key/capture lifecycle and access-control/threat-model updates required. No schema
reset, legacy acceptance backfill, source consent, financial visibility, production
retention or external delivery is authorized. Preserve0057 receipt history on
forward-fix; optional activation can be disabled without transferring any data.


### Review fixes and actual integrated baseline (2026-12-14)

Independent source review found two compatible gaps: a stale/expired/rejected
customer request could not be explicitly renewed in the UI, and expired secret
disposal depended unnecessarily on a published head. The candidate now offers
explicit renewal with current documents/policy, a new request UUID and prior
record CAS; uncertain retry preserves that UUID. Revoked/completed/joining
records and current pending requests cannot be silently renewed. Disposal alone
can run without publication after current active-tenant/administrator/version
checks; issue/review/delivery keep publication fences.

CI60 at8d535e0 passed pinned Python/web quality (2653Python units,591web tests,
types/generated contracts/build). SQL and hosted-browser startup failed on an
unprovided SQLAlchemy bind named1 in the two new0057 JSON document literals.
The isolated VM reproduced migration failure before identity/capture startup and
cleaned its owned resources. A JSON-whitespace-only fix preserves document
semantics; a regression compiles both actual0056/0057DDL/function texts and
requires zero bind parameters. Accepted older migrations are untouched.

Local repair checks:15frontend tests,42Python contract tests, whole-web TS and
relevant lint/format passed.24SQL scenarios were collected only; native execution
of this repaired revision remains required. No task completion is claimed.

## Current scoped verification carrier (2026-12-14)

The authorized join/audit tenant-context repair and current26SQL cases remain
distinct from the still-unexecuted full admission browser journey. The real owned
email carrier at805147b reached verified signup/fresh password login but stopped
in reset preparation before open/invite/approval browser enrollment. Its resources
and private capture were cleaned; that failed run is not P2-41 L1 acceptance.

`verify-backend.py --isolated-only --entry-checks` now selects exactly the9public
brand and26customer-enrollment cases in a fresh guarded restricted SQL fixture.
The separate source-bound backend-entry-checks exporter requires all35identities
with no failure/skip/substitution, while full backend/worker evidence also requires
them. This diagnostic does not replace clean/upgrade/restore or browser/issuer
proof. Native execution is pending. Local strict validator/export tests38passed
with209subtests; focused selector tests also exercise actual harness control flow
using fake Docker and are not reported as SQL executions. SQL/resource/deadline
and nonce-owned cleanup controls are unchanged. README/evidence runbook updated.

The subsequent complete9ea8889 CI DB/worker job passed865DB cases with81allowed
broker-only skips,946real-broker cases/zero skips, clean/golden/recovery/privacy
and protected nonempty0006→p241_0057 restore. Its26current admission SQL cases
execute in both full collections and their source is unchanged. The actual
email/admission browser sequence remains incomplete; a green SQL job does not
substitute for that missing L1 journey. Security/overall CI remain failed at the
unchanged High threshold.

The actual659a201 `--isolated-only --entry-checks` Linux run passes35SQL
cases/zero skips in19.81s, strict evidence validation/export, stopped-DB503 and
liveness200 and exact owned-resource cleanup. Re-reading the saved receipt
verifies its source against the clean committed checkout. This includes all26
admission cases, not merely collection.

The next candidate places genuine verified signup/fresh password login and the
P2-41 browser carrier before independent recovery tests. A separate
`--customer-enrollment` invocation performs that scope and the existing full
baseline, explicitly leaving recovery/revocation unexecuted. A closed nonsecret
milestone survives an unrelated later recovery failure; its output is gated by
actual private log/component/resource cleanup and retains whole-run failure.
No user/contact/password/token is saved in that milestone. Linux custody
verification and the actual admission-only browser run remain pending; local
Windows permission skips are not passing native evidence. Full P2-42 validation
and production/phase boundaries are unchanged.

## Actual independent admission run at201960e

On the isolated Linux VM, `.venv/bin/python scripts/verify-tenant-identity.py --customer-enrollment` at201960e9cfaeb4c5a99d7d2a4158535ccf8e41ed returned0. Genuine signed email verification, post-verification password setup and fresh normal password login pass. All12 admission booleans pass: closed/open policies, captured invitation without automatic enrollment, unconsumed prefetch GET, customer confirmation after approval, exactly-once Owner workspace, customer/admin isolation, existing-member non-rejoin, current browser GET and fixture cleanup. Automatic financial grants remain0; recovery/revocation are explicitly not_executed, not inferred passes. Full existing identity/financial/privacy/management/member/presentation baseline also passes. Capture cleanup/log verification are true with no findings; exact disposable resources removed, permanent realm/users/DB/runtime unchanged.

Linux native milestone custody tests5/5 and customer-mode dispatch/closed-proof tests5/5 pass; Node milestone tests9pass/1 non-Linux-only skip. These are custody/carrier checks distinct from the genuine issuer run above.

Before closure, source review identified two real assigned-contract gaps: registration/onboarding lacked an actual customer accept/refuse UI for ADR-027's identified human review agreement, and restored pending invitations/approved requests lacked an independent recovery quarantine. Compatible fixes reuse the existing staff agreement API and protected offline replay boundary. Additive0058 and targeted restore-negative cases are prepared, not yet verified in native SQL. Neither requires changing financial/source rights or obtaining redundant product approval. This task remains in_progress pending those current-source checks.

## Compatible agreement and restore repair candidate

0058 adds only the private protected recovery function; replay_authority invokes it even at an equal journal head. Four new restricted SQL cases cover old pending invitation/approval row snapshots, completed-receipt/membership/foreign-bank preservation and app-role denial. Existing full pg_dump/restore flow now also prepares and revokes real admission records around its actual host dump, then tests stale authority denial and completed receipt preservation after restore and repeated equal-head replay. These native checks are prepared, not yet passed. Restored revoked requests require deliberate protected reconciliation; automatic revival is intentionally unavailable.

The UI reuses the existing agreement document/authority/CAS endpoint. A customer explicitly selects owned workspaces/date/fields, then accepts with affirmation or refuses; no default selection, source grant, staff role or bank/marketing consent. Stale tenant/session/document/workspace responses are invalidated; unknown writes require fresh read. Original transparency/withdrawal remain. The actual browser carrier now performs refusal→fresh current state→acceptance through visible controls before its existing withdrawal tests; direct API acceptance is removed.35 focused frontend tests,42 enrollment contract tests,6 carrier contracts, TypeScript/lint/format pass. Root MyPy passes230 production source files. Current native rerun still required before closure.

## Native document mismatch found and forward version repair

Actual8a66ae3 restricted entry run returns1failed/9passed: app.customer_enrollment_documents rejects current API confirmations. The Python disclosure changed while0057 retained hardcoded old document digests. This is a concrete API/SQL synchronization defect, not a consent bypass or SQL capacity failure. Exact disposable resources were removed; no passing export was written. An initial invocation stopped before resources because the opt-in evidence directory had not been created; the corrected invocation reached the actual failure above.

[CI66](https://github.com/glinko/FinCopilot/actions/runs/49404511189), same8a66ae3, passes quality (2833Python tests/620frontend tests/build) and full ordinary hosted identity/browser, including actual visible Refuse→fresh state→Accept→withdrawal, all11public-brand booleans and57preview tests. Full DB stops at the same document defect (1failed/246passed/1skipped); worker/remaining profiles are not inferred passed. Security/aggregate remain failed.

The forward0058 candidate now publishes current terms/privacy asv2, replaces the private exact SQL verifier with matching current digests and expires only noncurrent pending/approved consent attempts with CAS increments. Historicalv1payloads/commandreceipts/completedmembership are preserved. Explicit new current confirmation is required; no legacy consent is fabricated. Seven new direct-SQL/version-upgrade cases join the four restore cases; fixed entry catalog is46cases. Content-to-SQL hash tests prevent this drift recurring.53backend units,19UI tests and13browser contracts pass (4POSIX-only skips on Windows); root91focused Python cases/231subtests and regenerated-client TypeScript pass. OpenAPI/client regenerated from actualv2DTO. Native current46case and fullrestore/browser runs remain pending.

Atf6be3e3ca83a1e63da1957dcedf4f5f6cdd7a398 the corrected native Linux entry profile passes all46cases/zero skips in26.25s, strict source-bound export validation, stopped-DB readiness503/liveness200 and exact test container/network/data-volume cleanup. This includes actual v2 SQL confirmation, four direct-SQL document attacks, pending/approved v1 explicit renewal, completed v1 preservation and restore-quarantine row snapshots. These results replace the8a document failure for that corrected scope; actual full pg_dump/restore and current branded signup/browser remain separate pending checks.

At70d29882ae7807bb3a6760f90fab9d2146473635, the genuine signed email/password/signup and completev2admission carrier again produce all12positive minimized milestone fields after verified capture/log cleanup. The whole email run remains failed in independent pre-change code-lease preparation; it is not a complete recovery pass. The original current ordinary hosted baseline is separately passing in CI67 atf6be3e3.

The same70 source's local Linux migration profile returns0: clean installation, recovery, protected real0006pg_dump/restore→p241_0058 upgrade/idempotence and the full privacy dump/restore pass. Prepared live pending invitation/approved request were genuinely revoked after dump, restored to their old valid states, then denied by protected replay; completed receipt/membership/workspace and unrelated financial evidence survive, including repeat equal-head replay. Existing management/membership/presentation restores and stopped-DB readiness503/liveness200 also pass; exact owned resources removed. Broader Phase3 authoring/load retain approved deferrals; phone/social consumers must reuse currentv2 confirmation and the same independent authority boundaries.
