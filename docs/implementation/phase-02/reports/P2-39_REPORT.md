# P2-39 — Mock delivery and protected capture

Status: completed — maintainer accepted P2-39 and ADR-029 on 2026-12-12.
Closure mode: maintainer_accepted; implemented/tested source `36c8077dc5ffa6d3ef2807dfce4ad62fe716bb76`.
The historical checkpoints below retain their original results and pending decisions;
the final acceptance addendum supersedes their former status without rewriting evidence.
Explicit maintainer assignment on 2026-12-12, after accepted
P2-38. Base main `e485daa2e1bc33568ae90c90ff3f20c27eba6550`; branch
`codex/p2-39-mock-delivery`; worktree
`C:/Users/admin/.codex/worktrees/p239-delivery/FinCopilot`.
No task completion, external delivery or shared activation is claimed. Partial
actual verifier results and original failed runs are recorded below.

## Pre-implementation audit and scope

Reuse accepted P2-38 typed DeliveryRequest/Result/Port, canonical issuer+subject,
private manually scoped management authority, existing BFF/tenant/financial and
ADR-025/026/027 boundaries. P2-38 actual source ae840d6 passed 1818 Python,
531 frontend, 485 real PG/RabbitMQ, actual OIDC/management, 57 browser and full
restore; its accepted snapshot5546e8b and main metadata merge do not change that
runtime/test source. The requested review/synthetic publication is separate and
in progress; P2-39 must never modify its shared realm/configuration.

Read actual root instructions, execution/step/planning/documentation/infra policies,
vision, current phase/pack/spec, registration/mock plans, P2-38 report/evidence and
identity/compatibility contracts. CR-0001 remains accepted closed. Exactly one new
implementation task is P2-39. Root owns integration/config/scripts/report/manifest;
subagents own identity_capture.py, independent unit tests and resource proposal/
contract review respectively. Coordinate files explicitly; no parallel migration,
lockfile, generated API or manifest edits. No new public UI or API is planned.

Smallest scope: purpose-limited transport/capture only, private exact run/actor/
tenant/recipient/purpose/attempt/browser-generation bindings, random harness
capability, bounded memory/expiry/idempotency/concurrency and trusted deterministic
failure simulation. Capture supplies no identity verification, admission, bank
consent, membership or financial rights. No second password/OTP verifier, schema
migration or external sender is authorized. SMS remains delivery simulation; a
genuine phone verifier belongs to P2-43.

## Actual decisions and compatibility

The assigned spec/mock plan explicitly require scoped approval before starting a
private protocol sink or enabling issuer actions in an isolated fixture. Prepare
reviewable code/L0 checks and [resource proposal](../P2-39_RESOURCE_PROPOSAL.md)
before requesting that narrow launch approval. No launch or SMTP exchange is yet
performed. Existing component resource limits and all SQL/worker/scanner gates
remain unchanged; load tests stay deferred.

Pinned Keycloak email resend and alternate-browser behavior need an actual owned
probe. Source inspection indicates normal email action tokens may remain usable
across resend and explicit alternate-browser confirmation. Hiding/deleting old
capture is not issuer token revocation. MR-04/MR-05 therefore retain an explicit
verifier compatibility question; no requirement is silently weakened and no
administrative emailVerified shortcut is allowed. Capture access restrictions and
issuer authentication guarantees are reported separately.

## Plan, baseline and acceptance evidence

Baseline focused P2-38 contracts and current source hygiene: pending actual local
execution for this new task. New code/tests are being prepared; planned checks are
not passing evidence. Required cases: MR-03/04/05/06/09/11/14/15/16/17/18 and
R2-GUARD-01. L0 adapters/selection share one contract; L1 must use actual owned
issuer/BFF/PG/Redis/private capture where required. L2 actual sender/provider and
L3 controlled release remain separate. Preserve failed attempts and source-bound
receipts; do not close on mocks alone or reinterpret capture as contact ownership.

## Documentation and planning impact

Required: capture/identity architecture, access/classification/retention/threat
boundaries, private fixture resource/run/cleanup instructions, report/manifest and
factual progress. No new retention SLA or identity-deletion promise. Update API/
client only if an actual public contract changes; none is currently planned.
Traceability USR-02 and OPD-10(draft) stays scoped; full enrollment/email/recovery/
phone consumers remain P2-41/42/43 and P2-51.

Current listed Phase2 states at base:26 completed,25 pending,1 partial out of52.
Starting P2-39 adds one in-progress task, not a completed step. Mandatory denominator
and percentage remain unapproved/null, so no50/75% milestone is inferred. Phase3
broad planning/load deferrals and targeted future access/operations handoffs plus
Phase4 PLAN-04-001 remain. No next-phase implementation or phase acceptance.

## Rollback and handoff

No data/schema migration. Revert unused transport modules and remove only verified
nonce-owned temporary capture/fixture resources after revoking harness authority.
Never reset shared databases/realms or restore message bodies from backup. Stop
this invocation after verified P2-39 completion or a real unresolved decision.

## P2-38 publication handoff and P2-39 baseline

P2-38 is now published as review-p238-e485daa at schema0053 with six healthy services, actual public/private browser and preserved original records/security. Publication documentation is main 86eb5de91b92919e3a604ae1073d2b6b4f277aee; the current P2-39 branch fast-forwards to this metadata-only handoff, preserving its separate uncommitted task files. Native release preparation and the actual migration/probes are source-bound to e485daa, not retroactively to this later metadata commit. The P2-39 resource remains unlaunched.

Actual local baseline: focused existing identity/enrollment/management-route checks pass43 tests in11.46s, exit0. Capture transport peer tests pass68 newcases plus28 oldcontracts (96combined); these are L0 and not current actualissuer/SMTP/PG evidence. Protocol code/tests are still being prepared before the required resource-approval request.


## Current documentation checkpoint

Added the capture architecture and access/classification/retention/threat/privacy boundaries. They explicitly distinguish prepared code/L0 from unlaunched L1, capture currentness from issuer token revocation, no production retention SLA and no shared activation. Pure core capture tests are implemented; protocol idle-expiry cleanup and its test remain required before approving the proposed component. No public API/client/schema change is needed.

## Prepared L0 implementation and review — 2026-12-12

Implemented two unused private modules: identity_capture.py and
identity_capture_protocol.py. The protocol has authenticated fixed internal SMTP,
registered immutable aliases, private Unix control and actual environment/nonce
checks before filesystem/listener creation. Source is prepared, not launched.

Root review found and fixed idle retention/shutdown gaps: periodic purge/run
closure is explicit; shutdown closes, cancels and joins accepted handlers and
clears raw alias/request maps and inbox records, even while the protocol object
remains referenced. Capture logical expiry is immediate; storage cleanup has at
most one <=1-second tick of scheduling grace under an operating event loop, with
no physical zeroization or production retention promise. Private close ACK order
is preserved. Core status metadata now repeats the current inbox authority fence.

Actual final Windows command (existing .venv Python3.12, current task PYTHONPATH):
`python -X utf8 -m pytest -q tests/backend/unit/test_identity_capture.py tests/backend/unit/test_identity_capture_protocol.py tests/backend/unit/test_identity_enrollment_contracts.py tests/backend/unit/test_platform_management_routes.py tests/backend/unit/test_privacy_admission.py`
— exit0,186passed/9.48s. Newcases:68capture +47protocol; expected full Linux
unit count1933 is not yet claimed as passed. Peer143combined includes28 existing
contracts, not143newtests. Ruff check/format on four new files and strict MyPy
`--platform linux` on both modules exit0. Repository syntax/hygiene and diffcheck
pass. These are L0 fake streams and negative startup checks; no real SMTP listener,
Unix listener, Keycloak action or new fixture resource has started.

An initial protocol test run had25passed and5Windows harness errors because
asyncio.start_unix_server is absent on Windows. Installing the forbidden-bind spy
with raising=False preserves the same negative assertion without a skip. The next
30-case run and later47-case final run pass. This was test-harness correction, not
a completed native SMTP experiment. Both retention defects and their corrective
oracles are preserved here; old/genuine issuer token revocation is not claimed.

| Required case | Current preparation evidence | Remaining actual evidence |
|---|---|---|
| MR-03 | Transport models expose no verification/admission authority | Owned issuer capture alone leaves verification/membership absent |
| MR-04/05 | Exact capture binding/expiry/consume/supersession and retained budgets in L0 | Observe genuine issuer wrong/replayed/expired/resend/browser behavior; resolve actual semantic conflict if found |
| MR-06/11 | Trusted bounded failure/guess/pumping/concurrency simulations | Owned protocol and issuer integration, without real sends |
| MR-09 | Exact run/actor/tenant/recipient/purpose/browser/capability negatives through fake private control | Actual isolated component/control/DB/browser negatives |
| MR-14 | No resolver/connect in transport; fixed internal numeric bind code | Actual approved internal network/no published ports/no external send |
| MR-15 / R2-GUARD-01 | Config and actual CLI reject wrong production/real/nonce before bind/FS | Repeat source-bound Linux and owned fixture guards; no production release claim |
| MR-16 | TTL/capacity/idempotency/idle purge/close/handler cancellation and secret-safe errors in L0 | Actual component run/cleanup/egress/artifact checks |
| MR-17/18 | Same L0 port contract for capture/future-real fixture; explicit selection/no fallback | Named later L2 actual sender/transition proof remains separate |

Contract and test peers reviewed current source with no remaining concrete defect.
The remaining real gate is the spec-required scoped launch decision in
[P2-39_RESOURCE_PROPOSAL](../P2-39_RESOURCE_PROPOSAL.md). Pending native L0 and all
actual L1 checks remain unpassed; P2-39 stays in_progress. No task/phase acceptance,
P2-39 push/main publication, shared SMTP or external delivery is claimed.

## Current native L0 evidence and launch checkpoint

Frozen source `c4809e41bd86bdb7c19f8f75331256da41301308` actually passes
`/srv/fincopilot/p239-l0-r1-verification/.venv/bin/python scripts/ci-check.py python`
on the existing Linux host, exit0/179.36s. This includes1933Python units with zero
skips (131.68s pytest), MyPy216sources, Ruff/format and repository/bootstrap/infra
checks. Full source binding, XML/log hashes and the explicit L0-only boundary are
in [P2-39_L0_EVIDENCE.json](P2-39_L0_EVIDENCE.json). No protocol listener/component,
new issuer or database resource was launched by this carrier. It does not prove
MR-03/04/05/09/14/16 L1 or complete P2-39. Existing dependency manifests/locks,
OpenAPI/client and all55 predecessor migration seals remain unchanged.

An asynchronous question requests exactly the temporary component described in
[P2-39_RESOURCE_PROPOSAL](../P2-39_RESOURCE_PROPOSAL.md), after code,143peer checks
and186root local checks were ready/reviewed. No affirmative answer has yet been
recorded. The first suggested UI option is not approval. Do not start the sink or
enable temporary issuer email actions until that explicit reply arrives. This is
the spec's actual isolated-resource decision, not another independent step review.
Load remains deferred. No external provider credentials or real recipient needed.

Next safe implementation after approval: reuse the existing identity carrier with
one fixed opt-in capture mode, preserve its entire default OIDC/catalog/browser
regression, then lazily start the one internal capture service only for a separate
fixed identity-capture browser case after issuer readiness. Do not duplicate the
900-line harness or alter the old control stdout=ok/len(ids)==6 contract. Use a
separate nonce/source/image-checked private control helper; bind alias before new
synthetic signup. Admin GET may observe emailVerified=false but must never set it.
Parse bounded MIME only to the exact approved issuer action-token origin/path,
without arbitrary URLs, userinfo/fragments or duplicate query keys. Complete the
normal issuer action, check real callback/canonical UUID and no implicit tenant
membership. Keep old-token-after-resend and alternate-browser observations exact;
a capture deletion cannot resolve a genuine verifier mismatch. Original SQL and
per-request limits remain. Clean only the journaled owned component before ordinary
fixture down; no global orphan/prune/shared realm operation.

All three peer streams are finished; runtime/test files are frozen. The only next
required external action is the pending scoped resource authorization. P2-39 stays
in_progress with mandatory L1 evidence open; no independent phase approval or
future-step implementation is claimed. Later metadata changes must preserve
runtime/tests byte-identical to the tested c4809e4 until a new candidate is frozen.

## Approved temporary-resource continuation — 2026-12-12

The maintainer explicitly authorized the proposed temporary capture. Historical pending-approval descriptions above remain prior checkpoints, superseded by this decision. P2-39 remains in_progress, not accepted/completed. Resume from local036ab38 with frozen L0 runtimec4809e4; prepare one opt-in owned identity harness and fixed browser case, then freeze a new source for actual L1 verification. Three peer streams own Python harness, browser case and independent harness tests/review; root owns integration/native execution/documentation. No shared release change, actual sender, financial data, extra phase or load test is authorized.

### Owned L1 carrier prepared

The identity verifier now has explicit `--capture-delivery` selection; the default
six-service catalog and all existing browser checks remain intact. Only after
those cases does the approved seventh component start, with immutable image,
nonce, resource, environment and network checks. Configuration/challenges travel
through private pipes; the temporary component has logging disabled. Bounded
in-memory checks inspect capture-era service logs without exporting matches.
Issuer configuration is journaled before mutation and restored during cleanup;
parent cleanup also runs after a partial begin or browser failure.

The browser uses genuine issuer email actions and checks unverified/no-admission,
normal verification/OIDC, stable canonical UUID, tampering, reuse, resend,
alternate-browser confirmation and expiry. A private 0600 observation journal
retains only closed enums/booleans even if a later check fails. Observing a
successful old token after resend is not reported as MR-05 compliance.

Preflight found the protocol accepted only uppercase optional `SIZE=`, while
standard SMTP clients emit lowercase `size=`. The minimal compatible correction
accepts case-insensitive SMTP keywords while preserving the exact fixed sender;
the prior L0 source evidence is historical and a new frozen source is required.
No dependency, schema, financial API, shared issuer or public release change.

Root Windows checks before that final correction: 219 focused Python cases pass
in2.57s using the existing project virtual environment;17 browser contract cases
pass304.91ms, both JavaScript syntax checks and repository hygiene pass. Initial
root attempts used dependency-free system Python and then a nonexistent old
test filename; neither executed tests, and neither is counted as passing evidence.
Native full Python and actual owned L1 execution remain pending at this checkpoint.

Final local candidate:222 focused cases pass in1.71s; Ruff and formatting pass for
all five changed Python runtime/harness/test files. Three new real-protocol cases
cover lowercase/mixed-case MAIL/FROM/SIZE and deny a changed sender. Full unit
inventory is2012 collected cases (collection is not a full-suite pass). The next
native carrier runs that complete inventory and preserves original failed stages.

### First approved native carrier

Frozen source `36fa4d37df532d451cae51b217dbece04ae74827` is prepared in
`/srv/fincopilot/p239-l1-r1-verification`. Actual full Python CI passes2012 unit
cases with zero skips, exit0/170.02s; browser contracts pass17 cases, exit0/0.27s;
OpenAPI `--check` passes, exit0/4.53s. Dependencies are reused only after byte checks
of pinned manifests/workspace package inputs; no dependency installer, schema or
shared runtime mutation. Actual identity/capture integration is still running at
this checkpoint and is not yet counted as passing.

Criterion-level peer review identified remaining assigned L1 coverage for trusted
delivery failures, bounded aggregate abuse and negative release startup. A second
local candidate adds fixed authenticated simulation/counter controls in the SAME
temporary component, without resetting its inbox/lease/attempt/failure budgets.
Only metadata counters are observable, under current authority and the existing
lock. Remaining probes run after genuine verification and before final cleanup;
exhaustion is last and authenticated close remains available. Production/real
negative entrypoint checks execute inside an existing owned container, never as
a deployed production profile. This is completion of MR-06/11/15, not another
task, an additional component or a load test. The first native source stays frozen.

The second candidate passes254 focused Python tests in2.23s, Ruff/format on all
five changed Python files and17 Node contracts in340.93ms. Its complete inventory
is2044 collected Python tests; native execution is still pending. The actual idle
cleanup oracle reads non-purging metadata counters before the existing30-second
wait and again BEFORE any expired read, requiring disposal independently from
read-triggered cleanup. Actual faults use one fixed component exec, at most four
concurrent connections and the same32-entry lifetime budget. These functional
boundary checks do not measure throughput, capacity or a production SLA.

### First actual L1 failure retained

R1 identity/capture carrier exits1 after612.06s. Its original sanitized failure is
`identity capture normal verifier and real OIDC completion ... TimeoutError`.
The private closed journal is `probe_stage=verified, complete=false`: real SMTP
capture, no verification/admission from capture alone, cross-scope denial and
tampered-token rejection passed before the normal-link callback wait failed.
Normal verification/canonical UUID, resend, expiry and later transport checks are
NOT passing evidence from this run. A trailing issuer `invalid token` event also
occurred during the intentional tamper case and is not proof of the normal-link
failure's cause. Inspect the genuine confirmation/continue flow rather than
change verifier settings or increase request/SQL timeouts.

The nonce-owned temporary component and six fixture services were removed;
the six original shared review services remain healthy. Keep the original failed
source/status/log and minimized observations. The next candidate also records
closed lifecycle/log-check status on failure so a preceding browser exception
cannot conceal an independent cleanup or secret-log check failure.

The checked source binding, XML/log hashes, original stage exits and partial
closed observations are preserved in [R1 evidence](P2-39_L1_R1_EVIDENCE.json).

### Follow-up candidate for actual confirmation

Pinned issuer source permits a confirmation/info/continue screen instead of an
immediate OIDC callback. The browser now handles only fixed trusted issuer action
links, observes actual verification/admission/coarse page category before waits,
and performs an ordinary explicit login when a verified contact has no application
session. It never constructs a callback, supplies claims or sets emailVerified.
Only real OIDC completion with the same subject/canonical UUID, no active tenant
and zero memberships can count as success. The private journal retains closed
observations on error; these are not silently promoted into a passing summary.

Final local candidate:267 focused Python tests pass1.92s; all five changed Python
files pass Ruff/format;19 Node contracts pass281.50ms, including strict continuation
targets and secret-free coarse diagnostics. One interim old Node proof fixture
lacked the four newly mandatory primary observations and was correctly refused
(16/17); its valid fixture and partial/false-result negatives were updated before
the19-case pass. Python peers independently pass267 tests and collect2057 full
unit cases; collection alone is not native full-suite evidence. Native R2 remains
pending at this source checkpoint; R1's failure is retained unchanged.

### Frozen R2 static/unit results

Source `26e0d592fd417ebee5191db91e2d9a2e88aa5f3b`, native checkout
`/srv/fincopilot/p239-l1-r2-verification`, actually passes full Python CI with2057
unit cases and zero skips (exit0/198.31s),19 Node browser contracts (exit0/0.27s)
and OpenAPI check (exit0/4.48s). Actual identity/capture is still executing at this
checkpoint; no success or MR-04/MR-05 resolution is inferred from these checks.

### Resend observation consistency

Read-only review found the same genuine confirmation screen also needed handling
on the old/new resend links. A new shared browser helper follows at most two
approved confirmation actions and rereads actual verification state. Unverified
counts only after genuine issuer error/expiry evidence; pending/unresolved info
throws before recording `not_verified`. Thus an unclicked confirmation can never
be mistaken for token invalidation. Primary behavior and the observation schema
are unchanged. Only the capture browser module, its contract test and report
changed from frozen R2; every Python runtime/test/CI input is byte-identical.

Twenty current Node contracts pass355.44ms, including actual-confirmed versus
pending/unresolved/rejected/expired classification oracles. Current native L1 of
this helper is pending. If no further Python input changes are needed, reuse the
explicit source-bound R2 full2057-case evidence by checked unchanged-input
transfer; do not claim those cases were rerun on the later JS-only revision.

### R2 baseline interruption retained

R2 identity carrier exits1/540.19s BEFORE capture, at the existing
`P2-17 Unified retains exact current context across session verification`
assertion (Error; last HTTP200; zero reported server/client errors). This same
baseline passed before capture in R1. No cause is inferred from a single failure.
The bounded Unified observation shows balance200/691ms, no classified access
error and one aborted request. No token/financial DTO is exported.

`capture_started=false, cleanup_verified=true, logs_verified=false,
log_failure_category=none`: no capture-era scan was needed or passed because the
component never started. The six owned fixture services were removed. Preserve
[R2 evidence](P2-39_L1_R2_EVIDENCE.json); do not describe this run as actual normal
email verification or as a passing complete identity regression. Repeat the
current JS-only candidate with all original baseline assertions/timeouts intact,
while peer analysis inspects this interruption without unrelated product edits.

Read-only peer analysis found five assertions share that stage label; the
existing artifact cannot identify which failed. The source intentionally retains
same-proof actor/tenant/workspace/report state. A verification deadline/remount
under concurrent focus/poll is plausible but unproven; no deterministic cause or
authorization leak was established. Do not claim a fix or change product UI on
that hypothesis. R3 repeats the unchanged mandatory baseline and its deadlines.

R3 source `9a629b5cc83303ff38117219e0ccad7ba346c5aa` actually passes repository
checks (exit0/3.69s),20 Node contracts (exit0/0.32s) and OpenAPI (exit0/5.58s).
The carrier mechanically verifies its complete changed-path set from R2 is only
the two capture JS test files and report/evidence documentation. It transfers R2's
source-bound2057-case Python evidence and XML/log hashes with an explicit
`current_full_python_rerun=false`; all Python/runtime/CI inputs remain identical.
Both production API/web image fingerprints match and are reused without build
or dependency changes. Current R3 actual L1 is still executing at this checkpoint.

### R3 genuine confirmation and signin failure

R3 actual identity exits1/531.18s after passing the complete original baseline,
including unchanged Unified retention. The earlier R2 failure remains a visible
unresolved intermittent observation, not a claimed fixed defect. R3 establishes
real email verification: `primary_action_email_verified=true`, but application
admission remains false on the genuine issuer login screen. The following normal
login is rejected with `invalid user credentials`. Actual capture-era log checks
pass and both component/controller cleanup pass. [R3 evidence](P2-39_L1_R3_EVIDENCE.json)
preserves the exact source, reused unit proof, current checks, partial observation,
original failure and independent cleanup/log results. Resend/remaining probes are
still unpassed. Email verification alone is not application admission.

Pinned Keycloak also has a genuine password-only login form. The old helper
silently skipped it when no username field existed. The next candidate supports
that normal form, requires registration fields, verifies filled/submitted
credentials only in memory and reads only an owned user's password-credential
presence boolean. Metadata/secret data is discarded, never output or modified.
No administrative credential setting, new password engine or claims shortcut.

For faster truthful diagnosis, the explicit capture mode now runs after initial
canonical transport/catalog checks and BEFORE the unchanged old baseline. It must
finish by restoring issuer configuration and removing the component before any
old six-service control runs. Default mode/order is unchanged. Empty-member capture
actors grant no tenant/financial authority. All old baseline checks are still
mandatory for a passing carrier; failure is retained, not suppressed. Resource,
retention and timeout bounds are unchanged. Native functional-first verification
runs focused checks before actual L1, then full Python CI only after identity
passes, preserving exact source and all failed stages.

R3 interpretation correction: the parent appended the last provider error from
the common issuer log, which may belong to an intentional earlier baseline
negative. `invalid user credentials` was not correlated to the captured actor's
signin and does not establish password rejection. The confirmed observations
are email verified, no local admission and issuer login screen; source inspection
establishes the helper could skip a genuine password-only form. Preserve R3's
original receipt/error text, but treat its `signin_rejected` descriptive label as
the earlier unproven interpretation. Current classification is signin incomplete;
the strict credential-submission probe must determine the actual next result.

The current candidate passes280 focused cases in1.95s and22 Node contracts
in350.44ms, plus Ruff/format for changed helper/verifier/test files. Native current
L1 runs first after these checks; a successful carrier must then also pass the
complete2070-case Python CI on the same frozen source. Collection of2070 alone
remains only inventory, not a full-suite pass.

### R4 startup-only interruption and bounded identical retry

Frozen source `b0299b31f6bbe046bfcfc1208a8eda3fd4e0ae46` passes current native
repository,280 focused Python,22 Node and OpenAPI checks. Actual identity exits1
after250.49s during original issuer startup, before browser/capture: Keycloak
running/unhealthy, API starting, no service OOM. Original limits remain. No new
credential preflight or full2070 Python execution is attributed to this attempt.
Component/controller cleanup is verified; six shared review services remain
healthy and host has3.2GiB disk/4.3GiB available RAM after cleanup. Source-bound
[R4 evidence](P2-39_L1_R4_EVIDENCE.json) preserves the failed startup separately.

One bounded R5 retry uses the exact same frozen source/images/limits. No profile,
SQL, startup, request, scanner or browser assertion is relaxed. Initial R5 source
preparation omitted the required same-source bundle, so neither its preparation
nor the following missing-module invocation ran tests/resources. The fresh empty
checkout was resumed only after checking its sole .git entry and exact known
origin, copying the correct bundle and redoing all dependency/source guards;
no deletion or user-file reset. Actual R5 checks/run are recorded separately.

The same-source R5 retry passes issuer startup, but the newly strict browser
preflight fails before registration submission (`capture_only`, filled=false,
submitted=false). It establishes neither a missing credential nor a rejected
password: a fixed-field count/value check failed before POST. Actual capture-era
log verification and component/controller cleanup both pass. No independent
confirmation/resend/remaining success or complete2070 suite is claimed. A minimal
JS-only follow-up reports known form/field counts and fixed failure reason through
the already sanitized stage channel, without expanding the evidence schema or
recording inputs. Current Node22 tests cover those fixed failure reasons.

### Assigned-scope correction and P2-42 handoff

R6 actually reports `registration counts 1/1/0/0 password missing`, exits1 after
224.21s, and passes independent capture-era log/component/controller cleanup.
Its owned form presents username/email but no password/confirmation fields.
[Preflight evidence](P2-39_L1_PREFLIGHT_EVIDENCE.json) preserves R5/R6, source
bindings, original failure exits and log hashes; neither is relabeled as a pass.

Exact assignment audit confirms P2-39 does NOT own MR-01/R2-EMAIL-01 or full new
email/password signup/login/repeat-login; P2-42 does. The implementer introduced
those extra conditions into the carrier and they must not become project gates.
This is correction to the assigned scope, not waiver of a mandatory test. Preserve
all assigned MR-03/04/05/06/09/11/14/15/16/17/18 and R2-GUARD-01 requirements.

The corrected fixture fills/checks only known fields actually presented by the
genuine issuer, never fabricates password/verification/claims or uses admin writes
for a user. Genuine primary action must still verify email, retain the exact
issuer subject and zero memberships. Capture alone remains unverified,401/no
local principal. An actual callback, if offered normally, is checked; a fresh
password/BFF login is not required by P2-39. Unchanged default full OIDC/financial
baseline stays mandatory. Password metadata reads and future-only signup/login
success gates were removed. P2-42 must reconcile the observed password-free form
before claiming its own full email/password implementation.

Current scope-corrected local checks:273 focused Python cases pass1.52s,20 Node
contracts pass262.87ms; Ruff/format pass. Peer inventory is2063 full unit cases,
collection only. The next source-bound functional-first carrier must complete all
assigned real verifier/transport cases and the unchanged baseline, then actual
full2063 Python CI. Native MR-04/MR-05 semantics remain an unresolved observation,
not relaxed by this scope correction. No P2-42 completion or actual delivery claim.

### R7 actual issuer semantics — partial observation

At frozen `31bada555d6fe01cc5506811938031dbda20e096`, normal issuer email action
completes for the same subject with no membership/local admission. The actual
old action AFTER cooldown/new resend is `verified`; another browser is
`confirmation_then_verified`. These observations survive in the closed journal;
they are not MR-04/MR-05 compliance under the current stronger wording. Expiry,
remaining transport/baseline/CI checks are still running at this checkpoint.

Prepared [ADR-029](../../../decisions/ADR-029-sandbox-email-verification-semantics.md)
as a narrow explicit choice: ordinary owned-L1 email contact semantics versus a
reviewed stronger genuine identity-side solution. It is proposed, not accepted;
no requirement, password/phone/recovery assurance or shared release is changed.

R7 subsequently completes all12 functional observations, ten original transport
guards and ten remaining fault/budget/config guards. Actual idle content disposal
is observed before expired read. The final secret-log guard fails
`secret_material`; component/controller cleanup passes. This is NOT a passing
carrier or MR-16. Raw matches were never exported; the removed fixture's exact
matched service/kind was not retained, so no retrospective field-level cause is
claimed. Full baseline/2063-unit stage after the early case did not execute.

Pinned Keycloak source shows its default org.keycloak.events WARN logger writes
email details on exactly the already-verified action path exercised here. The
next candidate prevents this known unnecessary console output ONLY for the owned
explicit capture fixture (`KC_LOG_LEVEL=INFO,org.keycloak.events:OFF`). Default
mode, shared runtime, verifier and all actual secret checks remain unchanged.
This is not a production security-audit policy or real-delivery readiness claim.
Future actual delivery must review privacy-safe audit output separately.
Closed findings now retain only fixed service/kind enums, never matching content.
Bare fixed route text without query/secret is harmless; actual credentials,
recipient aliases, JWTs and action query/path material still fail closed.

The prepared owned-only logger fix and closed findings diagnostics pass289 focused
Python cases in1.65s, plus Ruff/format. Peer inventory is2079 full Python cases
(collection only). [R7 evidence](P2-39_L1_R7_EVIDENCE.json) retains the actual
failed secret guard, successful functional probes and cleanup; it is not relabeled
as a pass. ADR-029 was submitted as a single real requirements choice while
independent privacy/regression checks continue; no affirmative reply is presumed.

## Final verified implementation and outstanding decision — 2026-12-12

Implemented/tested revision: `36c8077dc5ffa6d3ef2807dfce4ad62fe716bb76`;
branch `codex/p2-39-mock-delivery`. All current source-bound carrier stages pass:

| Actual command on owned Linux checkout | Exit / observed result |
|---|---|
| `.venv/bin/python scripts/check_repository.py --syntax` | 0 /2.97s |
| `.venv/bin/python -m pytest -q tests/backend/unit/test_identity_capture.py tests/backend/unit/test_identity_capture_protocol.py tests/backend/unit/test_identity_capture_harness.py tests/backend/unit/test_identity_enrollment_contracts.py` | 0 /289 cases /2.82s |
| `node --test tests/browser-contracts/identity-capture.test.mjs tests/browser-contracts/tenant-progress.test.mjs` | 0 /20 cases /0.22s |
| `.venv/bin/python scripts/export-openapi.py --check` | 0 /5.84s; API/client unchanged |
| `.venv/bin/python scripts/verify-tenant-identity.py --capture-delivery` | 0 /665.67s; actual issuer/capture AND unchanged full browser baseline |
| `.venv/bin/python scripts/ci-check.py python` | 0 /170.97s;2079 unit cases, zero skips, MyPy216, style/repository/bootstrap/infra checks |

Unit pytest itself takes129.12s. Native source is
`/srv/fincopilot/p239-l1-r8-verification`; no dependency/lock installation or
mutation. [Current strict evidence](P2-39_EVIDENCE.json) binds source commit/digest,
XML/log hashes, exact12 observations,20 live transport/fault/config guards,
clean secret checks/findings[], component/controller/fixture cleanup and six
healthy original shared review services. Peers independently review the intended
source/receipt and find no concrete defect; they do not accept ADR-029 or the phase.

### Criterion disposition

| Assigned criterion | Current evidence / disposition |
|---|---|
| MR-03 | Actual capture receipt alone leaves contact unverified,401/no local principal and zero memberships. Normal issuer action verifies the same subject; no membership appears. |
| MR-04 | Signature tamper/expiry and private purpose/scope substitution deny; reused action is idempotent info and another browser uses explicit confirmation. These actual native semantics differ from stronger current wording; ADR-029 decision OPEN. |
| MR-05 | Actual issuer cooldown denies another message before its bound. New message/token differs, but OLD token still verifies. Aggregate transport budgets do not reset. Old-token revocation requirement remains OPEN, not passed by deleting captures. |
| MR-06 | Actual internal SMTP delay/drop/failure/rate-limit/unknown outcome probes plus typed L0 retry/state checks; no false captured result or real fallback. |
| MR-09 | Live valid second binding cannot read the first actor capture; all binding axes covered in L0. Real default tenant A/B/API/membership negatives remain passing. No separate multi-run live matrix is claimed. |
| MR-11 | Live four-connection bounded issue,32 lifetime entries across consume/reissue/mode changes and32 private guesses across connections. This is fixture transport abuse simulation, not a real phone verifier or production authentication SLA. |
| MR-14 | Actual private-only network/no host ports and fixed internal SMTP; no external sender/DNS/MX/API/billing boundary. Internal real issuer/DB/Redis remain necessary. |
| MR-15 / R2-GUARD-01 | Actual forbidden environment/real-mode entrypoints inside existing owned API process reject with zero bind/capture-FS effects; actual nonce/image/resource ownership guards. No production release is claimed. |
| MR-16 | Current secret guard passes, findings[]; logical TTL/size refusal, observed idle disposal BEFORE expired read, close/cancel/inode cleanup and no shared fixture modification. R7's original failure stays preserved; current owned-only logger prevention is not production audit readiness. |
| MR-17 / MR-18 | Current shared L0 delivery-port/selection contracts pass, without silent fallback. Actual real-adapter transition remains later L2 as assigned. |

The unchanged actual browser baseline also proves existing OIDC/PKCE/session,
canonical principals, explicit tenant A/B, revocation/suspension, exact financial
money/source access, context/Modern/Unified, recipient/privacy, management/member
and customer-withdrawal behavior. No new531 frontend/485 PG-broker full-suite rerun
is claimed; those earlier figures remain attributable to P2-38 only. No migration,
public API, financial domain, source/consent, role or production runtime change.

### Review and handoff

Only actual contract disposition of MR-04/MR-05 remains: [proposed ADR-029](../../../decisions/ADR-029-sandbox-email-verification-semantics.md).
It is not approved by elapsed time, a suggested default or a green carrier.
Manifest status is review because of that real decision, not mandatory independent
step acceptance. Once resolved, amend affected requirement text precisely and
close under the normal step policy if no new gap remains. Independent Phase2
acceptance stays P2-52. Do not infer it from this carrier.

P2-42 owns the observed genuine password-free registration-form reconciliation
and full email/password signup/login/recovery. L2 delivery/provider applications,
future privacy-safe production audit output and all deferred load/1M checks stay
explicitly separate. Advisory dependencies do not prevent technically independent
later work on a new maintainer invocation.

No P2-39 GitHub push, main merge, Actions dispatch or application deployment was
performed. Original P2-38 review/synthetic release remains untouched by this task.
Rollback is removal of unused capture code or only the nonce-owned disposable
fixture; no database/shared realm reset is needed or allowed. All authorized
implementation and current mandatory runtime checks are concrete and reviewable;
no credentials or operator action is missing for this bounded capture scope.

Final metadata validation: safe manifest parsing and the existing customer-safe
progress generator pass with26completed/24pending/1in_progress/1review. One initial
status-edit indentation error was caught before commit and corrected; the repeat
parse/projection passes. Repository syntax/hygiene and diff whitespace pass.
These are documentation/progress/evidence-only changes after tested36c8077;
runtime/tests remain byte-identical. The snapshot is validated locally, not
published. The public completion checkpoint stays accepted P2-38 while this real
decision remains pending. No affirmative ADR-029 reply has been received.

## Maintainer acceptance and requirement reconciliation — 2026-12-12

The maintainer answered «да. принимаю. продолжай» to the explicit ADR-029
email-semantics decision and accepted P2-39. ADR-029 is now accepted; the mock
plan, test matrix, task and registration contract carry its narrow L1
email-contact exception. This supersedes the former OPEN MR-04/MR-05 disposition:
signature/expiry/scope failures still deny; alternate-browser explicit confirmation,
idempotent already-verified information and earlier signed-token validity until
expiry are the accepted native behavior. Other methods/actions keep their stronger
requirements. Capture never supplies identity, membership or financial authority.

The complete R8 receipt remains pinned to tested `36c8077dc5ffa6d3ef2807dfce4ad62fe716bb76`,
not to a later documentation revision. Runtime/tests are unchanged since that
verified source. Original failed runs remain unchanged. Closure is
`maintainer_accepted` under STEP_ACCEPTANCE_POLICY; there is no unresolved task
decision or additional independent step gate. Phase2 review/acceptance stays P2-52.

27 of52 listed steps are completed,24 pending and1 preliminary in_progress; the
mandatory denominator remains unapproved/null. Load/1M, actual external delivery,
production audit readiness and P2-42 complete password signup remain explicit
follow-ups. No P2-39 push/merge, Actions, deployment, shared SMTP activation or
next-phase acceptance follows from this decision.

Acceptance-only validation: existing `review-sync.generate(Path.cwd())` with
worktree PYTHONPATH and safe YAML parsing exits0; checkpoint P2-39, Phase2 counts
27completed/24pending/1in_progress. `scripts/check_repository.py --syntax` exits0
(1232 text files); `git diff --check` exits0. No snapshot publication or runtime
rerun was needed for these documentation-only decision changes.
