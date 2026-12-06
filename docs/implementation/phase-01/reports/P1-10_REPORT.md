# P1-10 — Webhook gateway

Status: completed. Closure mode: implementer_verified under STEP_ACCEPTANCE_POLICY.md.
Verified application/test source: `f4bc688af4b66d95c9950163f5f9c7072aac3be6`.
Approved-plan conformance: complete, with the compatible prerequisite query
optimization documented below; no unresolved scope/consent/architecture question.
This is delegated step completion, not independent phase review or invented human acceptance.
Base d324d3767fb6ceab62f2ccc458321b8ae3051d0f; branch codex/p1-10-webhooks.
Maintainer «Принял. Давай дальше» confirms P1-09 and continues one step.

## Selection, audit and baseline

Phase1 continuation; P1-03 accepted f480e5f and P1-08 accepted f7dd34e.
P1-09 verified source582f818 and follow-up confirmation retained. Root AGENTS0.5,
step/advisory policies, execution/lifecycle/planning protocols, vision, roadmap,
current phase/task/manifest/reconciliation, closed CR-0001 and relevant ADRs
inspected (014/016 accepted; older Proposed decision statuses preserved). No nested instruction file or competing P1-10
claim found. Unrelated root SOURCE-CHECKSUMS.json and transfer instructions remain
untracked; another historical provider-comparison worktree is untouched.

Baseline Windows command:
`.venv/Scripts/python.exe -m pytest -q tests/backend/unit/test_quiltt_client.py tests/backend/unit/test_worker.py tests/backend/unit/test_provider_contract.py`
exited0:71 passed. Existing inbox is immutable source-bound metadata with no
receiver, claims or dispatcher. Worker demo is intentionally not a generic importer.
Existing current consent/source/owner gates are retained; no financial facts are
written from webhook content.

## Plan and reconciliation

Reuse FastAPI, PostgreSQL inbox, Celery transport and existing restricted roles.
Add exact Quiltt v1 raw-body HMAC-SHA256/Base64 verification with symmetric300s
window, duplicate-header/size/JSON bounds and bounded current/previous key rotation.
Resolve only operator-configured subscription/environment/configuration and
verified Profile/source mappings; signed payload tenant/ownership metadata grants
nothing. Append missing subscription/delivery state and fixed limited writers;
current tenant/Owner/membership/consent/namespace/source generations are checked
at receipt, claim and consumption. Durable minimized inbox commits before204;
lease-fenced dispatcher recovers missing publication and permits safe duplicates.
A separate opt-in notification worker records an idempotent durable wakeup only;
P1-11/12 own imports and may not interpret events as source revisions/removals.
No default receiver activation, public exposure, subscription creation, financial
writer, new purpose/retention duration, vendor call or dependency change.

Migration: append p110_0018 after p107_0017, preserve all17 predecessor hashes.
No shared DB migration/reset. Run exact signature vectors independently generated
from Ruby/OpenSSL-compatible construction; negative/replay/rotation/privacy tests,
real restricted PostgreSQL scope/concurrency/crash/recovery and relevant backend
regressions. Reuse existing isolated harness; verify native capacity before runs.
Rollback: disable opt-in consumers; retain history, forward-fix or protected restore.

## Documentation impact

Create security/WEBHOOK_SECURITY.md and architecture/WEBHOOK_INBOX.md. Update
provider-storage/Quiltt integration, data inventory/retention/threat/access/consent
notes, setup/schema/client/environment instructions as changed. Update task/report/
manifest/acceptance/roadmap/public narrative after actual checks. No new retention
period or legal/commercial claim; external delivery stays unverified until enabled.

## Rolling-wave assessment

Nine closed Phase1 steps at base, projected ten only after verification. Mandatory
denominator remains unapproved; no50/75-percent milestone inferred. Phase2/3
draft specifications exist; reconcile scoped wakeups, source ordering/gaps and
privacy at their planning gates. No new pack/phase authority. P1-26 independent
phase review remains mandatory. Existing provider/security follow-ups remain.

## Initial checkpoint (historical)

At report creation, implementation/tests were pending. No source revision/test result beyond the baseline
is claimed. Stop after this one task or a real decision/technical blocker.


## Intermediate verification and corrections

Windows selected webhook/client/worker/provider units:111 passed, exit0. The
first Unicode static vector failed because the fixture reader used the Windows
legacy text encoding; explicit UTF-8 fixed the reader, leaving vector bytes and
expected Node/OpenSSL signature unchanged. Full Windows units initially reported
478 passed,2 platform skips and3 failures: new route absent from the explicit
API inventory (fixed), existing portal O_NOFOLLOW and progress fcntl requirements
(native Linux verification required). Four changed production modules pass strict
Windows mypy; full Windows mypy retains13 POSIX-only symbol errors in3 unchanged
files. No platform assertions were weakened. Current webhook/API selection45
passed, exit0.

First native Python run stopped on the repository evidence fixture's hardcoded20
broker omissions. The new real notification test increases the explicit catalog
to21; its exact expected count was updated, with no minimum reduction or broad
skip/xfail rule. The workers profile requires this new case and permits no skips.
At9fdd566 native Python checks then passed483 units, strict XML evidence,95-module
mypy and existing repository/infrastructure checks; log /tmp/fincopilot-p110-python2.log.
PostgreSQL verification at that source is in progress. Subsequent proof-immutability/
retry/regrant tests and detailed wire-schema documentation require a fresh native
run before closure. No current/future native result is inferred from those edits.


Native PG attempt1 at9fdd566 stopped after239 passed/7 broker omissions on a test
helper error: the new race test called nonexistent privacy.revoke_consent instead
of the actual list_consents/revoke API. Corrected the test to resolve the current
Owner consent and call privacy.revoke; no product assertion or security gate was
weakened. The first attempt is failed evidence, not a full integration pass.
Windows repository120 cases (21 existing platform/tool skips), hygiene587 files,
actual OpenAPI/client parity and web/client TypeScript checks exited0.

Self-review additionally bounded publisher connect/read/write and confirm waits
at2 seconds: an outer asyncio deadline alone cannot terminate an unbounded
threaded broker call. This uses the installed pinned Kombu/py-amqp transport
options and will be exercised by the real notification broker case. No timeout
or retry gate was relaxed. The final worker-only transport edit leaves SQL,
financial/API writers and migrations identical to4e11704.


## Native PostgreSQL/recovery receipt

At4e11704042611c518e4d2d9b36e1352dcb5447ef,
`uv run --frozen --no-sync python scripts/ci-check.py python` exited0:483 units,
strict XML,95-module mypy, format80 and existing repository/infrastructure checks.
`python3 scripts/verify-backend.py --isolated-only` exited0:253 passed +21 explicitly
permitted broker omissions, strict274-case current evidence; clean1/recovery1;
protected0006 pg_dump/restore→p110_0018 upgrade/idempotence, stable IDs/history/
nulls/exact currencies/Owner ACL/RLS; stopped-test-DB readiness503/liveness200.
Only nonce-owned test resources were removed. Logs:
/tmp/fincopilot-p110-python3.log and /tmp/fincopilot-p110-postgres2.log.
The only later application edit is bounded notification publisher socket/confirm
waits; SQL/API/migrations and PG cases remain identical. Final source5bcbad2
is now running native Python and the full real broker/worker suite. Completion
remains pending its actual results; no hosted provider verification is implied.


## Implemented contract and source handoff

Migration p110_0018 adds maintenance-only subscription configuration, immutable
receipt proof and bounded delivery/claim state around the existing append-only
webhook_events. Fixed SQL functions permit minimized receipt, claim, publication
and restricted-worker ready state only; all17 earlier migrations remain unchanged.
No financial writer, inferred source ordering/removal, new purpose or raw archive.

providers/webhooks.py implements exact signature verification, protected config,
minimized event selection and the durable service; webhook_routes.py adds the
default-off raw HTTP boundary. A separate worker/webhooks.py factory and explicit
webhook_dispatcher.py one-shot command use the existing Celery/RabbitMQ/tooling
without changing the demo worker or starting a scheduler. OpenAPI and generated
TypeScript document the additive wire boundary.40 new unit cases and17 PG cases
cover static independent signatures, bounds, atomicity, ambiguity/staleness, proof
immutability, retry exhaustion and consent regrant. One new real broker case is
mandatory in workers and is the21st exact backend-current-only permitted omission;
thresholds/negative checks remain unchanged.

P1-11/12 must consume ready wakeups under fresh authorization and persist actual
facts/provenance/issues/checkpoints/outbox atomically. Ready is not imported history
or current source status. P1-13 owns source/identity/removal reconciliation, P1-18
financial events, P1-21 export/deletion/queued/backup suppression, and P1-22 lag/
capacity/safe replay. Unsupported/profile-wide/unmapped events are explicit errors;
no automatic tenant fan-out, mapping or bank-field effect. External Sandbox
delivery/subscription/rotation/retry still needs the documented enablement checks;
no vendor-hosted experiment, provider rights or production readiness is claimed.

## Documentation gate and planning assessment

Created WEBHOOK_SECURITY and WEBHOOK_INBOX contracts with actual limits, scope,
wire verification, recovery and operator/consumer handoff. Updated README, env
comments, actual OpenAPI/client, provider-storage/Quiltt notes, worker runbook,
access/consent/data inventory/retention/threat notes. Both new documents' relative
links resolve; safe manifests validate schema/paths/states/DAG. Dependency/base
image/infra files match base; no new external service, public exposure or period
of retention. Existing risk register and incident/compliance gates are unchanged:
RISK-06/07 and downstream enablement/privacy obligations remain assigned.

Phase2/3 drafts are checked for source facts, coverage/freshness, event ordering
and readiness contracts. Notifications cannot serve as their authoritative financial
input or proof of complete history. No new baseline/spec/pack or scope decision is
needed for this compatible boundary. Nine closed steps at base; ten only after
actual P1-10 verification. No approved numerical denominator/50/75-percent milestone
is inferred. P1-26 independent phase acceptance remains mandatory. Public progress
will preserve [0] pack inventory; final coordination updates follow the broker
receipt. No next task, project-branch merge, GitHub push/Actions, runtime publication
or deployment is authorized/performed in this invocation.


Final test self-review pins the revocation assertion to the exact queued event ID.
A duplicate earlier ready hint may also be suppressed after revocation; counting
all suppressed rows could race or observe the wrong event. The stronger assertion
changes no application code or access gate and requires current real-broker
verification before closure.


## Real broker attempt1 — aggregate timeout, not passing evidence

At5bcbad2, final native Python checks passed483 units and the unchanged strict
checks. `python3 scripts/verify-workers.py` exited1 when the outer full-suite
600-second budget expired; it produced no complete pytest/XML verdict. This is
incomplete/failed broker evidence, not a successful run or provider issue.
/tmp/fincopilot-p110-workers1.log retains the sanitized receipt; only nonce-owned
resources were removed. The full integration inventory has grown from128 to274
cases. Increase only its aggregate command budget to900 seconds, preserving all
SQL/task/connection/retry limits, strict required cases and zero-skip workers
policy. This is test-run sizing, not an application/scanner threshold exception.
The next run includes the exact-event revocation assertion and corrected OpenAPI
requestBody-description placement (wire behavior unchanged).


Real broker attempt2 atb92f204 exited1 during collection: Git checkout under
umask077 made updated tracked test files0600, unreadable to the distinct non-root
runner UID. Native host Python483 still passed, but no integration case ran in
this attempt. Restore group/other read bits only on verified regular tracked
source paths inside the isolated checkout; ignored configuration/secrets remain
untouched. No runtime role, container user or authorization assertion is weakened.
The same unchanged source is rerun; receipt /tmp/fincopilot-p110-workers2.log.


Real broker attempt3 atb92f204 exited1 after45 passed on the existing first
Sandbox repair fixture: SQLSTATE57014 in initial Connector setup. The same full
PG path passed the isolated253-case run; no transient/root-cause conclusion is
inferred from that. Existing P1-07 report records prior planner-related timeouts,
but this occurrence is not automatically relabeled as that defect. Add a test-only
static sandbox function-name note to the existing sanitized diagnostic; never
print SQL arguments, provider responses or driver context. Per-SQL deadlines,
assertions, RLS and worker roles remain unchanged. A fresh full run must determine
whether the failure repeats and preserve the exact operation if it does.


Broker attempt4 at50c8030 repeated57014 after47 passing cases. Static operation
label confirms sandbox_connector_claim during initial connection setup (before
any P1-10 receipt). The test-only diagnostic now extracts bounded SQL/PLpgSQL
function names from the driver stack, discarding all statements/arguments/context
text. This will identify the inner predicate before a compatible performance
fix; prior accepted migration bytes and per-query deadlines remain unchanged.


## Confirmed prerequisite predicate and compatible fix

Broker attempt5 atbf9be07 reproduced57014 after47 cases. Sanitized driver stack:
sandbox_connect_valid → app.sandbox_connector_valid → app.sandbox_connector_claim.
This confirms the old initial empty-Profile validity predicate, not a webhook
receiver/financial effect. Its original SQL is a ten-way join plus exclusivity
subqueries. P1-10 appends CREATE OR REPLACE of that private boolean in the still
unaccepted p110_0018 migration, using separate protected indexed lookups under
the same STABLE/security-definer/search-path/ACL contract. All original tenant/
member/Owner versions, context/Profile/config generations and active states,
current exact scoped financial consent, expiry, one scope, no lease and no source
binding conditions remain. Missing/null records fail closed; no new permission.
The populated-Profile repair function is untouched. No applied predecessor byte,
SQL/task timeout, scanner threshold or negative assertion changes. This is a
compatible prerequisite performance correction inside the selected task, not a
new financial/consent/architecture decision. Earlier0018 migration receipts are
historical; full current migration/recovery and broker checks must be repeated.


## Secret-scan boundary

Installed only the repository-pinned checksum-verified Gitleaks8.30.1 into ignored
private artifacts. The unchanged canary/default-detector check passed. Full fetched
history scan exited1 on4 pre-existing generic-api-key findings: a clearly marked
synthetic offline unit-test literal in c6d683d and3 public source hashes in the
P1-01 baseline snapshot at7f27f5d. All3 hashes were independently recomputed from
that snapshot's baseline revision; no values or raw detector matches are exposed.
None belongs to the P1-10 change range. The complete d324d37..HEAD P1-10 history
scan passed with unchanged default detectors and no findings. Private reports:
artifacts/ci-security/p110-secrets.json and p110-delta-secrets.json on the verifier.
No allowlist, scanner threshold, history rewrite or suppression was added. The
global historical detector alerts remain a targeted baseline follow-up before
claiming an all-green security job; they are not a new credential exposure or a
reason to rewrite accepted unrelated work. Container/dependency scans were not
rerun: dependencies and base images remain unchanged and P0-14 follow-ups retained.


## Final worker receipt

Atf4bc688 (full source SHA recorded at closure), native Python6 exited0:483 units
with strict XML,95-module mypy, format80 and repository/infrastructure checks.
`python3 scripts/verify-workers.py` attempt6 exited0:274 passed in500.69 seconds,
strict workers XML274 and zero omissions. This includes the actual separate
notification process, persistent broker handoff, duplicates, wrong principal/
tenant/claim, exact queued-event revocation and private diagnostics checks, plus
all existing broker/financial/source/consent regressions. Installed worker/source
hash audit passed; nonce-owned worker resources were cleaned, live stack unchanged.
Logs: /tmp/fincopilot-p110-python6.log and /tmp/fincopilot-p110-workers6.log.
The compatible initial-Profile predicate correction passed with original per-SQL/
task deadlines and all negative conditions. No claim of external Quiltt delivery.
Current SQL requires refreshed clean/recovery/restore evidence; backend attempt3
is running on the same immutable source before final step closure.


## Final current-source migration and closure receipt

At the verified source above, `python3 scripts/verify-backend.py --isolated-only`
exited0:253 passed +21 exact permitted broker omissions in291.74 seconds,
strict274-case evidence; clean1/recovery1; protected0006 dump/restore→p110_0018
upgrade/idempotence, Owner/ACL fidelity, stable IDs/history/nulls/exact currency
totals and runtime RLS; bounded readiness503/liveness200 after stopping only the
isolated database. Receipt: /tmp/fincopilot-p110-postgres3.log. The full workers
profile separately executed all274 without skips; no missing mandatory broker
case is hidden by the backend profile. Original source/live services were untouched.

| Final check / exact command | Environment / source receipt | Exit | Actual result |
|---|---|---|---|
| `uv run --frozen --no-sync python scripts/ci-check.py python` | Existing isolated Linux checkout, f4bc688; python6 log |0|483 units, strict XML,95-module mypy, lint/format80, frozen locks,120 repository cases (1 Windows-only DPAPI skip),22+22 infrastructure checks |
| `python3 scripts/verify-workers.py` | f4bc688; workers6 log |0|274 passed, zero omissions,500.69s; actual persistent broker/new worker, duplicates/revocation/privacy and legacy regressions |
| `python3 scripts/verify-backend.py --isolated-only` | f4bc688; postgres3 log |0|253 +21 permitted omissions; clean1/recovery1/protected restore and DB-loss pass |
| `.venv/Scripts/python.exe -m pytest -q tests/backend/unit/test_api.py tests/backend/unit/test_webhook_verification.py` | Windows, final API/schema code |0|45 passed |
| `.venv/Scripts/python.exe scripts/export-openapi.py --check` | Windows, final wire schema |0|Actual schema agrees |
| `pnpm --filter @fincopilot/api-client run check:generated`; `pnpm --filter @fincopilot/api-client run typecheck`; `pnpm --filter @fincopilot/web run typecheck` | Windows |0|Generated contract and consuming types pass |
| Pinned Gitleaks canary and full P1-10 commit-range scan | Native verifier; unchanged default detectors |0|Canary works; no P1-10 secret findings |
| Full fetched-history Gitleaks | Native verifier, restricted report |1|4 verified pre-existing synthetic/public-hash alerts; explicitly retained follow-up, no suppression/global green claim |

No frontend behavior changed; no new browser/vendor-hosted test is claimed. Prior
UI/browser receipts remain historical. No container/dependency upgrade or scanner
threshold change. Final documentation/hygiene/projection validation follows below.

## Acceptance mapping

| Criterion / obligation | Current evidence |
|---|---|
| P1-10-TEST-001; F1-008/009/010 | Independent static Node/OpenSSL-compatible byte vectors, bad signatures/headers/replay/future/rotation/size/JSON negatives; duplicate receipt/semantic conflict and out-of-order hints never overwrite facts/status/coverage |
| P1-10-TEST-002; F1-035 | Real whole-batch PG commit before HTTP204; restarted service sees pending receipt; simulated lost publication receipt, expired claims, stale ACK and bounded exhaustion retain durable state; actual persistent queue before consumer startup yields idempotent ready wakeup |
| P1-10-TEST-003 | Exact environment/config/Profile/source resolution, unknown/foreign refs reject atomically; current tenant/member/Owner/consent/namespace/source generations checked at receipt/claim/consumer; consent revoke serialization/regrant fencing; wrong worker principal/tenant/claim denied |
| F1-039 | DataModel/closed error diagnostics, minimized actual HTTP storage, no raw archive/queue body; actual separate-worker log private-marker checks pass |
| Provider/consent contracts | Only documented selected scoped Sandbox hints; no browser impersonation, implicit grant, source switch, raw financial update, live banking or additional purpose |
| Compatibility/migrations |17 predecessor hashes unchanged; additive0018, private initial-Profile predicate keeps all old conditions; fresh/nonempty/protected restore/role/RLS tests pass with original SQL/task limits |
| Required docs/closure | Security/inbox contracts, setup/API/client/provider/worker/privacy notes and source-bound coordination updated; ordinary delegated completion applies; phase closure remains independent |

## Final limitations and handoff

Receiver/notification worker are opt-in and remain unactivated. Vendor-hosted
subscription/delivery/rotation/retry and rights checks must precede external use.
Unsupported/profile-wide/unmapped events fail explicitly; whole batches are atomic.
A ready hint is not ingestion, complete history, a source revision, current
connectivity, confirmed removal or a new consent. P1-11/12/13 must apply current
scope, authoritative retrieval, canonical identities and atomic facts/provenance/
issues/checkpoints/outbox. P1-18/21/22 retain event delivery, privacy/restore and
operational follow-ups. The four historical scanner alerts remain a targeted
baseline disposition; no actual secret value is included in this report.

Ten Phase1 steps now close under their recorded routes. No approved numerical
denominator/50/75-percent milestone, phase acceptance or next-phase authority.
P1-26 requires independent phase acceptance. P1-11 is the next candidate on a
fresh continuation; no second task started. No GitHub push, project-branch/main
merge, hosted Actions, runtime progress publication, deployment, new infrastructure
or vendor mutation occurred. Two unrelated user transfer files remain untouched.


## Final documentation validation

After closure edits, Windows repository unittest discovery exited0:120 cases,
21 existing platform/tool skips. `scripts/check_repository.py --syntax` exited0
with587 text files and no findings. Safe YAML checks verified both manifests'
schema, unique IDs, paths, allowed states and DAG; Phase0 remains15 completed,
Phase1 has10. P1-11 remains pending; P1-26 independent review remains required.
All17 predecessor hashes and formatter-debt values match base; the actually tested
18th migration is now pinned. Contract/spec relative links resolve. Public pack
inventory remains [0], Phase1 narrative says ten closed steps with no numerical
denominator. `git diff --check` and application/test/tooling/schema/lock parity
against f4bc688 exited0. Committed progress projection is verified separately below.


Committed projection receipt:86ff873cdd0ecd5acf6e8c343bc1a1a5c2ffe2ae.
A clean detached temporary worktree passed `scripts/review-sync.py: generate`
and `ProgressSnapshot.validate_consistency()`, exit0: source_state=committed,
Phase1 ten-closed narrative, mandatory/progress null. The verified temporary
worktree was removed. At that same revision the native formatter/migration gate
passed79 changed files and all18 pins; the complete P1-10 commit-range scan with
unchanged default detectors passed0 findings. No runtime artifact was published.
This final report-only receipt leaves tested application/test source f4bc688 intact.
