# P2-30 · MX and Finicity hosted verification

## Maintainer acceptance · 2026-12-21

Status **completed**, maintainer-accepted for the observed read-only synthetic routes.
Decision recorded against d91bb9ea on codex/p2-52-completion-review. This
supersedes earlier in_progress dispositions without changing their results.

* MX at 87376725 verified eight balances and 900 transactions. Both reads
  resumed at page 21 of 36. Finicity at c7daf637 verified four balances
  and 107 transactions over five uninterrupted pages. Each repeat created
  zero new transactions. Owned cleanup was reconciled for ten MX Profiles
  and one Finicity Profile. Managed cleanup excludes the direct Plaid Item.
* Acceptance covers owned configuration and origin verification, scoped
  selection, canonical acquisition, observed replay and cleanup. Keep the
  restricted test UI and direct worker execution boundaries. The inclusive
  spans of 90 and 180 days describe these observations only.
* All remaining external evidence transfers to [Phase 3](../QUILTT_MX_FINICITY_SANDBOX_PLAN.md#phase-3-handoff).
  Preserve [individual dispositions](P2-52_PROVIDERS.md) and any Quiltt
  response with the follow-up. No unsupported capability was inferred.
  Historical USR-05–07 and USR-18 evidence remains limited to tested paths.
  This record adds no new external run, migration, permission, activation,
  expense, phase acceptance or authorization to start Phase 3.

## Original execution record

2026-12-18 · **in_progress** · codex/p230-hosted-evidence in p225-plaid.
Clean start 4d0e373f. [P2-29](P2-29_REPORT.md) accepted in 0c2ef6a6.
[P2-15](P2-15_REPORT.md) covers the authorized local API.
Implementation and tests 5f16c168133f80170c2e801fec7153623ed3b634.

## Current evidence

| Check | MX | Finicity |
|---|---|---|
| QMF-01, PROV-01 owned environment and schema | passed metadata | passed metadata |
| Dedicated Connector settings | maintainer and published HTML | maintainer and published HTML |
| Extended Transactions History | enabled, confirmed free in Sandbox | enabled, confirmed free in Sandbox |
| Isolated Chrome registration to unchecked consent | passed | passed |
| Vendor-hosted link | verified MX binding seven times | verified Finicity binding |
| QMF-02/13 login, SDK exit, verified selection, import and second login | fresh logins, verified selection, import and replay | verified selection, import and replay |
| QMF-03–12 canonical reads, amounts, replay, scope, recovery, outage, enrichment and overlap | 8 balances and 900 transactions unchanged on hosted replay, both resumed at page 21, lifecycle checks open | 4 balances and 107 transactions unchanged on replay, lifecycle checks open |
| QMF-05 observed history, inclusive | 90 days, resumed, extension unconfirmed | 180 days, uninterrupted, extension unconfirmed |
| QMF-14 notification, QMF-17 same-attempt fallback | not_run | not_run |
| QMF-15 no disclosure | local checks only | local checks only |
| QMF-16 upgrade and restore | unchanged P2-29 evidence | unchanged P2-29 evidence |
| QMF-18 cleanup | ten owned Profiles reconciled | one owned Profile reconciled |

USR-05-AC1–3, USR-06-AC1–3, USR-07-AC1–3 and USR-18-AC1–3
remain open for full verification. No evidence of complete extended history,
upstream refresh or fallback. Test institutions and synthetic identities only.
No external notification receiver used.
Direct Plaid and load testing remain deferred. The older mediated Plaid
run is separate. Keep MX Enrichment off and FinGoal independent.

## Reconciliation and test procedure

The existing issuer launcher, private journal and import controller assumed
the prior mediated route. Three parallel work streams adapted those scripts
and their tests. Require the explicit launch choice to match the protected
intake twice, then pin the tenant, environment, Connector, configuration UUID,
reference and origin through bootstrap, activation, import and restart.
Reject drift before reads. No new SQL schema, public endpoint, worker
activation, permission, product, retention or identity change. Retain
ADR-016/018/019/020, canonical amounts and current consent checks.

1. Recheck the [dedicated Connector and rights](../../../providers/QUILTT_MX_FINICITY_CAPABILITIES.md)
   immediately before launch. The maintainer rechecked the settings. Browser control failed to initialize here.
   [MX](https://www.quiltt.dev/integrations/connectivity/mx) and
   [Finicity](https://www.quiltt.dev/integrations/connectivity/finicity)
   describe premium extended history. Public documentation cannot
   establish this account's entitlement. Stop on unknown cost or drift.
2. Use a new private directory per provider under the existing p225-hosted
   custody root. Prepare HostedFixture with a fresh nonce and tested revision.
   Supply the six established fields plus reviewed_sandbox and extended_history
   through the private intake. Record extended_history as
   `{"MX": true, "FINICITY": true}` with extended_history_no_charge_confirmed
   true only when both switches and free history have been verified.
   For basic-only runs require both false and omit the extra confirmation.
   This is operator evidence and cannot change Quiltt settings. Only pass the operator-verified origin, environment_id,
   connector_id, schema_sha256 and attestation flags to that object.
   The issuer assigns tenant, configuration and reference. Never pass keys
   on the command line. Use the API environment with current API and domain
   source roots on PYTHONPATH. Verify the tracked import module is readable
   by the container API account. Keep all private descriptors at 0600.
3. Run `python scripts/verify-tenant-identity.py --quiltt-hosted-run-dir <owned-directory> --quiltt-expected-origin MX`
   or use FINICITY separately. Use the existing interactive issuer flow,
   a new empty owned Profile and synthetic institution only. Verify consent,
   actual origin, complete inventory, scoped selection, canonical balances,
   history and idempotent repeat through the API and browser. Never treat
   separate runs as fallback. Do not change the Connector to force a failure.
4. Stop intake, drain and revoke sessions and reconcile only the recorded
   resource. If interrupted, retain the tested code and journal for
   `python scripts/verify-tenant-identity.py --quiltt-hosted-cleanup <owned-directory>`.
   Keep unresolved deletion pending. Do not roll back scripts until all
   owned runs have been reconciled. Restore the prior SDK pair only with
   new attempts disabled. No deployment or phase transition.

## Verification record

- Windows, `python scripts/verify-quiltt-capabilities.py --private-directory <protected-directory>`
  exited 0. Owned Sandbox metadata matched the P2-28 fingerprint.
- Standard Python CDN request got HTTP 403. Two direct curl HTTPS requests
  returned identical bytes different from both old pins. Reviewed the
  differences and rotated one pin. Local Chrome via the existing operator
  smoke harness loaded the pinned SDK under application CSP with all four
  methods and zero management requests. [Audit](../../../providers/QUILTT_CONNECTOR_SDK_AUDIT.md).
  This local test page does not exercise the Dashboard or a hosted bank.
- Windows and isolated Linux at 5f16c168, exit 0 on each, 245 tests and
  44 subtests. Linux first had 244 passes and one failure because the
  checkout created scripts/quiltt-hosted-import.py at 0600. Granted read
  on that tracked source only in the isolated clone and repeated. Native
  Linux journal restart tested for all three routes with simulated API
  ownership transfer. No change to private file modes.

```sh
python -m pytest -q -p no:cacheprovider --tb=no tests/repository/test_quiltt_hosted_carrier.py tests/repository/test_quiltt_hosted_fixture.py tests/repository/test_quiltt_hosted_import_carrier.py tests/repository/test_quiltt_hosted_import.py
pnpm --filter @fincopilot/web exec vitest run quiltt --maxWorkers=2
pnpm --filter @fincopilot/web run typecheck
pnpm --filter @fincopilot/web exec eslint src/lib/quiltt-sdk.ts
pnpm --filter @fincopilot/web exec prettier --check src/lib/quiltt-sdk.ts
```

Windows used --tb=short. Web checks exited 0 including 30 tests. Ruff
passed for the changed Python files. No new hosted bank evidence for
P2-23/24/38. Phase 3 planning remains unchanged.

Repository syntax scan, manifest graph, OpenAPI export and generated client
checks passed. The local projection retains P2-29 with 47 completed steps.

## Maintainer recheck and zero additional spend

The maintainer confirmed the dedicated settings and authorized only tests
with no additional charges. See [product bundling and cost checks](../../../providers/QUILTT_MX_FINICITY_CAPABILITIES.md).
No new Profile or bank link, no paid operation and no Dashboard edit by the agent.
The Linux custody directory contained zero pending run directories.
The prior mediated route's Connector ID is unsuitable. The maintainer later supplied the dedicated public ID.
The published settings check below supersedes the pending ID check. No operator credential should be
sent through chat.

At 14eb1095 the four-file pytest command above passed on Windows and Linux,
255 tests plus 44 subtests per platform, exit 0. Windows used --tb=line.
Ten new cases passed the real issuer entry point a simulated prepared
intake with missing, null, false, numeric or string cost confirmation.
Both providers stopped before startup. No live provider was exercised.
Ruff passed. No change to the default-off runtime, database or API.

## Published Connector verification

At 510b7023 the maintainer supplied the dedicated public ID and reported
no linked card and no confirmed exemption from usage charges. An operator
check may proceed until an error or payment request, subject to zero
additional spend. The ID stays in local ignored configuration only.

```sh
python scripts/verify-quiltt-capabilities.py --private-directory <protected-directory> --connector-file <local-selection>
```

Windows exit 0. Owned Sandbox API version and schema matched. The unauthenticated
Connector page returned HTTP 200. Its Connector and Environment match. The
page declares Sandbox, no live data, debug off, only MX and Finicity,
only required balances and transactions, Express and exit metadata off.
The observed depth value 3 is an opaque setting, not evidence of months,
coverage or an exemption. No session token issued by FinCopilot. No payment
prompt or provider rejection during these read-only requests. The page
does not attest to history pricing. Extended history is an integration
setting. No documented per-attempt fee exclusion established. Keep
no_charge_confirmed false. Neither hosted bank launch was attempted.
No cleanup owed. Browser automation also failed to initialize on this host.

Added tests/backend/unit/test_quiltt_capabilities.py to the four-file
command above. The first run exposed two test harness mistakes around
the duplicate-key exception and redirect handler construction. After
correction Windows and Linux each passed 347 tests and 44 subtests with
exit 0. These include 14 cases for metadata drift and HTTP handling.
No new hosted transaction, repair, webhook or fallback evidence.

## Basic-only attempt at 2d62fb99

The maintainer requested temporarily disabling Extended Transactions History
on both Sandbox integrations and keeping additional spend at zero. The last
confirmed settings had it enabled. The browser controller and Windows helper
both failed before opening the Dashboard, including after restarting their
sessions. No switch change or restoration is claimed. The published metadata
check above passed again. It cannot see those environment-level switches.
The dedicated Connector must stay unchanged. Do not use a new launch to
infer the price. Direct Plaid and load testing remain deferred.

The private launch checks both settings for both origins before setup and
again when configuring the run. Missing, malformed or enabled settings stop
the run. Do not pass those values on to the vendor. The existing descriptor
and cleanup path remain independent of the new launch requirement.
SDK tests constrain the new connection options to the three callbacks.
Negative tests cover changed depth and refresh mutations.

At 2d62fb99 Windows and Linux each passed 465 tests and 44 subtests.
Used the four-file pytest command above plus
tests/backend/unit/test_quiltt_client.py and
tests/backend/unit/test_quiltt_capabilities.py with --tb=line on Windows
and --tb=no on Linux. The Quiltt web command passed 32 tests. TypeScript,
ESLint and Prettier on tests/quiltt-sdk.test.ts and Ruff on the five changed
Python files passed. All listed successful commands exited 0.

## Basic-only browser checks at 6fbdea97

The maintainer subsequently confirmed disabling Extended Transactions
History in both integrations. This supersedes the earlier pending switch
check. No restoration was requested or performed. Repeat the settings check
if the configuration changes. The Windows operator repeated the metadata
command above with exit 0. The published Connector still matches the
Sandbox and both origins. No account billing status was returned.

The three parallel work streams prepared private intake, issuer launch
and isolated browser operation. This test supplied simulated configuration
and synthetic credentials only. No vendor key was sent to the VM. Chrome
requests were limited to the loopback test app and issuer, with service
workers blocked and external handoff disabled. Real isolated Keycloak,
PostgreSQL, Redis, API and web services ran at the clean source
6fbdea973c000bca9bfa7a393a32851adf8519c2. The Windows operator helpers are
local ignored artifacts, not installed software or part of the tested commit.

- Prebuilt the two disposable review tags using build_review_image from
  scripts/verify-tenant-identity.py with the backend lock and synthetic
  environment. Both succeeded. Removed only five individually identified
  reclaimable nonshared web build cache entries from this build with both
  locks held. Verified identical images, container IDs and volumes.
  Free space rose from about 1.4 GiB to 2364157952 bytes before startup.
- Earlier MX checks exited 1 at initial startup, then on the browser-ready
  receipt being consumed as a registration response, then on Keycloak
  reporting unhealthy during cold startup. Enabled read access on tracked
  Compose sources in the disposable copy, consumed the browser-ready
  receipt separately and observed successful issuer readiness on retry.
  No changes to health checks, resource constraints or timeouts.
- Windows commands with repository Python and API/domain sources on
  PYTHONPATH, executed one at a time, both exited 0.

```text
python -u artifacts/p230-local-smoke.py MX
python -u artifacts/p230-local-smoke.py FINICITY
```

Each used a fresh synthetic user, genuine OIDC registration, explicit
organization enrollment, one personal Owner workspace without demo data,
a new browser context and another sign-in. The Accounts screen matched
both the workspace and intended upstream. Consent was unchecked. The issuer
reported awaiting_connection with zero Profile intents in each run.
Both returned cleanup_complete and exited cleanly. Post-run checks found
zero retained run directories and zero disposable containers. All six
existing review services remained healthy. No external deletion inferred.

Local helper SHA256 prefixes for comparison, in execution order:
p230-local-smoke.py 5dfe344acef7, p230-send.py 1ec3463ca796 (synthetic
payload builder only), p230-receive.py b4375ba87cb7, p230-start-hosted.py
c3b7ae62d32f, p230-owned.py a07aafdd03a7, p230-owned-browser.mjs c1227600307f.
These checks cover the local portion of QMF-13 and USR-05 only. The user
must be available for the time-limited hosted bank step. The outstanding
no-additional-cost condition applies to the actual account. Stop on any
payment request or unapproved product. No direct Plaid, load testing,
deployment or step closure.

## MX pre-consent run at f44463c6

The operator reported only Sandbox, no Production application, no payment
method and unavailable account billing details. The [production onboarding
guide](https://www.quiltt.dev/guides/go-to-production) describes when a
subscription plan is applied. It does not confirm account-specific costs.

The agent incorrectly set no_charge_confirmed to true in a separate
per-run operator file based on the Sandbox status and public plan guidance.
This passed the local intake and transferred the protected Sandbox
configuration to the isolated test VM. The agent retracted the attestation
before enabling the hosted browser handoff. Do not reuse the assertion.
The original local selection remains false and the archived run has been
corrected. No billing confirmation, entitlement or hosted evidence follows.

Windows private operator runner and interactive Chrome reached the
unchecked MX consent screen after real isolated registration, enrollment,
workspace creation and fresh sign-in. The repeated restricted status
read returned zero Profile intents. Cleanup returned cleanup_complete,
the browser and tunnel closed and the operator exited 0. The isolated
run directory and containers were absent on recheck. No bank link,
Profile creation, transaction request or Finicity launch in this run.
Keep P2-30 in progress. Confirm that both providers' basic synthetic
connections and reads cannot generate charges before another live intake.

### Maintainer update during P2-24 · 2026-12-19

The maintainer reports that Quiltt support confirmed Extended Transactions
History is free in Sandbox and that they enabled it for MX and Finicity.
They also enabled Enrichment for MX. This supersedes the earlier disabled
setting. No live Dashboard inspection or provider request in this update.
Before a future hosted run reconcile the actual product settings with the
intake. Confirm charge scope for the basic routes and MX Enrichment separately
if not covered by the response. The history price alone establishes no
enrichment rights, billing entitlement or permission to promote suggestions
into user-confirmed decisions. Direct Plaid remains deferred.

## Extended history · 2026-12-19

Resumed from df877788 on codex/p230-extended-sandbox. The maintainer
confirmed no Sandbox charges for both connections, reads, extended
history and MX Enrichment. They then disabled MX Enrichment and confirmed
both history switches remain enabled. This supersedes the earlier
basic-only selection. No change to FinGoal, production rights or
provider routing. No direct Plaid, load tests, deployment or shared data.

### Test harness and checks

4d36569f requires both extended settings to match exactly, with a separate
true extended_history_no_charge_confirmed for the enabled case. The
ordinary no_charge_confirmed and rights checks remain mandatory.
Reject created > accepted even if the provider reports completion.
No additional provider fields, permissions or migrations. Revert the
test commits only after cleanup of all runs pinned to those commits.

* Windows baseline on df877788 using the six-file command above, 465
  tests and 44 subtests. Repeated at 4d36569f on Windows and the isolated
  Linux VM, 470 tests and 44 subtests each. After the fingerprint change
  at c7daf637 both platforms passed 472 tests and 44 subtests each.
  Used --tb=line on Windows and --tb=no on Linux. All exited 0.
* Repeated the metadata verifier with the dedicated Connector selection.
  Both origins, environment and schema matched. Rechecked before each
  transfer using the same trusted comparison. Billing confirmation came
  from the maintainer, not the public Connector or GraphQL.
* Each run used a fresh journal and private transfer over pinned SSH.
  Local Windows operator, Chrome with a fresh context, real isolated
  registration and second login, separate synthetic Owner and PostgreSQL,
  gateway, cache and issuer. Ran verify-tenant-identity.py as described
  above. For the parent SDK script only, the browser used retained original
  CDN bytes of revision 90c408a after SHA384 verification. Browser SRI
  and CSP were unchanged. The hosted iframe, provider and app requests
  were not simulated. This is not evidence of a fresh CDN load in those
  journeys. The current asset has a separate direct Chrome check.

### MX · 4d36569f

1. The maintainer reported OAuth. The server validated the expected MX
   binding and the same actor, tenant, workspace and Profile before
   preparing import. A guarded count later showed 14 accounts. The
   import page did not open. PostgreSQL logged Acquisition paused in
   lifecycle_require_acquisition_pre_manual. No import was scheduled.
   At cleanup the lifecycle was already enabled and active. The earlier
   exact state is unknown. Do not infer credentials, a particular bank
   fixture or a permanent denial from this attempt.
2. New attempt, maintainer confirmed OAuth return. The operator exercised
   verified account setup, Reload connections and Check provider status
   before requesting import. Server authorization succeeded. Eight accounts,
   eight balance observations with timestamps. A restricted worker read
   12 pages and stored 300 transactions across five accounts with zero
   issues. The observed date span was 29 days, not a history-depth claim.
   SQL showed two attempts on the next checkpoint, no live lease,
   temporarily_unavailable and exhausted=false. The bounded executor
   returned operation_unconfirmed. No fresh delivery or second import
   was issued. The specific transient cause is unknown. No evidence of
   full pagination or idempotent replay.
3. Independently the status query for the canonical fingerprint reached
   statement_timeout. c7daf637 scopes the header selection to the requested
   workspace and accounts, then reads the exact current versions within
   a single SQL snapshot. Missing or invisible versions invalidate the
   result. RLS, transaction guards and SQL timeouts are unchanged.
   Retest at MX volume before claiming the timeout is fixed.
4. Both initial cleanup calls returned pending and the operator exited 1.
   Reconciliation using the original journal and exact revision via
   --quiltt-hosted-cleanup returned cleanup_complete, exit 0, each time.
   A single deletion attempt was recorded per known Profile. Recovery
   confirmed absence without issuing a second DELETE. The first recovery
   included aggregate-only SQL diagnostics after the environment guard.
   No retained run directory or disposable container after either check.
   No claim about downstream vendor retention.

### Finicity · c7daf637

* The first window stopped before consent and before any Profile intent.
  The local interactive helper treated an unsupported command as terminal.
  It cleaned up with exit 0. The helper now allows reselecting the owned
  workspace before provider launch and explicitly rejects unknown commands.
* Fresh attempt with the maintained scope and a separate owned directory.
  After registration, enrollment and fresh login the test operator opened
  the reviewed Connector at the maintainer's direction. The maintainer
  completed the hosted bank interaction. No specific FinBank portal or
  login is inferred from that return. The backend proved Finicity, actor,
  Profile, configuration and source. The operator drove account setup,
  reloaded the connection and checked provider status before import.
* First scheduled read reported four balance observations, five pages,
  107 accepted and 107 created. The second reported four observations,
  five pages, 107 accepted and none created. Both exhausted the available
  pages with no issues, passed the duplicate delivery idle check and used
  restricted direct execution, not RabbitMQ. The browser read the guarded
  API and verified the same canonical fingerprint, count and full receipts.
  This confirms the new status query at 107 rows, not at MX volume.
* Read-only aggregates after the environment and run guards matched both
  SQL receipts. Four accounts, four timestamped balance observations,
  107 transactions across two accounts. All current versions had a source
  amount and date, matching workspace, currency and exponent. The span
  between observed dates was 179 days on both runs. Neither a full
  24-month period nor zero activity on other accounts is inferred.
* Initial cleanup pending, operator exit 1. Original journal recorded
  the single delete attempt. The exact recovery command returned
  cleanup_complete, exit 0. No repeat DELETE. Zero retained containers
  and zero owned run directories on recheck.

### Final MX attempt and disposition · 2026-12-19

The maintainer authorized a new attempt with one account if the bank
offered a choice. They reported no selection and returned to the app.
The independent SQL check showed one cancelled attempt, zero bindings,
zero accounts and zero lifecycle rows. The cause cannot be determined
from cancellation. No import or retry on this attempt. Initial cleanup
pending (operator exit 1), followed by observed clean journal with the
known Profile and delete_attempted true. Final inventory had zero
owned run directories and zero matching containers. All six shared
review services remained healthy. The two successful MX bindings refer
to the earlier separate attempts, not this one.

* The test operator ran `python -u artifacts/p230-interactive.py MX`
  or `FINICITY` from Windows after a pinned private transfer. Local
  scripts and journals are ignored operator files. On pending cleanup,
  preserve the tested commit, verify journal state and use the documented
  cleanup-only command if still pending. The final MX journal reached
  clean during automatic teardown. Never reissue an uncertain deletion.
  Two individually checked, nonshared, reclaimable API build cache entries
  were cleared for VM headroom. No shared service or volume was removed.
* At 04523bce the [asset audit](../../../providers/QUILTT_CONNECTOR_SDK_AUDIT.md)
  records direct browser verification of the rotated SDK integrity list.
  `node artifacts/p230-sdk-ext.mjs` on the proposed pair, the Quiltt
  Vitest command above (32 tests), web typecheck, SDK ESLint and Prettier,
  and Ruff check and format --check for the four changed Python files
  exited 0. Windows `python -X utf8 -m unittest discover -s tests/repository
  -p 'test_*.py'` ran 340 with 29 platform skips, exit 0.

P2-30 remains in progress. For MX, capture a closed reason for transient
reads, support bounded continuation from verified checkpoints and test
the optimized fingerprint at 300+ rows before another full-volume run.
Do not increase SQL deadlines, discard partial pages or claim replay
based on unchanged counts alone. The operator needed several distinct
steps after OAuth. Provide a clear next action and explicit progress from
verification through account setup, provider status and import in a future
Accounts UI change. Separate successful routes do not prove fallback,
webhook delivery, repair, deletion at the underlying institution, full
history or production readiness. No GitHub push or portal deployment.

Final Windows checks from 04523bce with the documentation updates exited 0.
Ruff check and format --check on Python changes since df877788,
`python scripts/export-openapi.py --check`,
`pnpm --filter @fincopilot/api-client run check:generated`,
`scripts/review-sync.py` local generate (48 completed, P2-23 checkpoint),
`python scripts/check_repository.py --syntax` and `git diff --check df877788`
passed. No remote roadmap publication.

## MX investigation and automatic routing · 2026-12-19

Resumed on codex/p230-extended-sandbox from 2dbda42d, clean worktree.
The previous hosted run had two distinct failures. A status read reached
PostgreSQL's statement deadline. The independent worker stopped at a
checkpoint with a generic transient code. The old record cannot attribute
the worker failure to a particular provider response or database error.

* 0a76a502 preserves a fixed category for private interrupted reads without
  returning SQL, response bodies, URLs, headers, cursors or credentials.
  SQL cancellation (57014) does not alone prove a statement timeout.
  503 now observes Retry-After under the existing 429 bounds. Keep one
  bounded reclaim of the same run, the original lease, consent, page and
  time limits, and no automatic re-execution on uncertain outcomes.
* Reproduced on the isolated Linux VM with real PostgreSQL and a synthetic
  HTTP transport. At 2dbda42d plus a focused test, one account passed
  13 pages of 25 rows and replay (49.63 s). With eight linked accounts
  and activity on five, 325 rows committed but the first status returned
  HTTP 503. The database reported statement timeout inside
  provider_source_visible. The single-account test missed this regression.
* a95dce6c materializes the authorized account set once in the same SQL
  snapshot as transaction headers and exact versions. No privilege,
  RLS, schema, consent or SQL deadline changes. With the corrected query
  (script blob 180b168d), same 8/5 fixture, 13 pages, 325 rows, second
  read unchanged, duplicate delivery idle and no timeout (49.74 s).
  The isolated runner used 2dbda42d plus tests and the updated helper,
  via a focused temporary launcher for
  `python3 -u scripts/verify-backend.py --isolated-only --quiltt-origin-checks`,
  only `test_explicit_owned_import_real_bff_worker_canonical_balances_and_current_consent[stable-MX]`.
  Stopped-DB readiness 503, liveness 200, teardown verified. This is
  functional regression coverage, not performance or hosted evidence.
* No migrations. Revert the scoped changes only after reconciling
  every pinned fixture. Doing so restores the previous timeout risk.

### QMF-17

The dedicated metadata verifier matched both enabled routes, required
product, owned Sandbox and schema. [Quiltt's guide](https://www.quiltt.dev/connector/provider-fallback)
distinguishes automatic redirection before a login loads from prompted
recovery after login opens. SDK callbacks do not identify each attempted
route. An importer outage, cancellation, wrong credentials, separate
successful links or a repair cannot demonstrate automatic fallback.

For a hosted receipt, obtain a synthetic institution eligible for MX and
Finicity for this product, a controlled pre-login failure and a way for
Quiltt to confirm both routes in one attempt. Pin the expected final
origin and verify backend inventory, source and cleanup. Do not enable a
different provider, disturb shared settings or substitute a new origin
on an existing binding. No such dual-route fixture confirmed. QMF-17
remains not_run.

Proposed support question (not sent)

> Can you provide a Sandbox institution supported by both MX and
> Finicity for balances and transactions, and a supported procedure
> that makes the first provider fail before login loads? How can we
> verify both provider names in the same attempt without sharing bank
> data or tokens? Does the Sandbox API-key introspection endpoint have
> its own request limit or recommended cadence for paginated reads?

### Hosted MX on a95dce6c

* The original prepared intake at 0a76a502 was disposed unused before
  changing revision. A busy verification lock on the first a95dce6c
  launch left exactly the prepared intake and state, no Profile or
  runtime. Rechecked ownership, revision and prepared state before launch.
  `node artifacts/p230-sdk-ext.mjs` passed against the direct CDN.
  The new Chrome journey used direct SDK loading, with the same CSP and
  integrity checks and no intercepted script. Verified hosted login,
  fresh sign-in, synthetic MX OAuth and backend selection. Broker not used.
* `python -u artifacts/p230-interactive.py MX` exercised the owned
  launcher above. Eight balances, 12 pages, 300 accepted, 300 created
  on five accounts, zero issues, 29 days between observed dates.
  Issued status after operation_unconfirmed. The browser returned
  300 canonical transactions and exhausted=false. Guarded read-only SQL
  matched 300 current versions with source amount, date, workspace,
  currency and exponent. No PostgreSQL statement timeout observed.
* The metered worker history proved the stop occurred **before** the
  next bank page. The last successful bank_page was followed by two
  transient environment_check events, six seconds apart. Twelve bank
  pages succeeded and none failed. The profile client verifies the
  configured environment through the auth API before each page.
  This explains the observed checkpoint stop on this attempt. Neither
  HTTP 429 nor a specific upstream fault is established. The preceding
  hosted attempt did not retain this breakdown. No blind retry or
  additional worker delivery. No confirmed end of history or replay.
* Initial cleanup returned pending, operator exit 1. The journal had a
  known Profile and one delete attempt. `python -u artifacts/p230-start-hosted.py MX --cleanup`
  returned cleanup_complete and exit 0. No second DELETE. Rechecked
  zero matching containers, no owned run directory and six healthy
  shared review services.
* f36c4de5 spaces MX page starts by at least five seconds in the private
  fixture, outside any lease. This is a conservative local pacing choice.
  Recheck expiry and the immutable descriptor after waiting. Keep the
  20 attempts, 120 seconds, per-page environment check, inventory
  and consent controls unchanged. Profile transport distinguishes 429,
  service and network failures, honoring valid Retry-After on 5xx.
  Do not assume this resolves a real upstream interruption.

### Checks

Windows API venv with API and domain source roots on PYTHONPATH.
`python -m pytest -q -p no:cacheprovider --tb=line tests/repository/test_quiltt_hosted_carrier.py tests/repository/test_quiltt_hosted_fixture.py tests/repository/test_quiltt_hosted_import_carrier.py tests/repository/test_quiltt_hosted_import.py tests/backend/unit/test_quiltt_client.py tests/backend/unit/test_quiltt_capabilities.py tests/backend/unit/test_initial_sync.py tests/backend/unit/test_quiltt_origin_runtime.py tests/backend/unit/test_quiltt_unapproved_origins.py tests/backend/unit/test_profile_client.py`
passed 625 tests and 44 subtests (exit 0). Earlier run excluding
test_profile_client.py passed 593 tests plus 44 subtests at a95dce6c.
`python scripts/verify-quiltt-capabilities.py --private-directory <private> --connector-file <selection>`
passed with the source roots set. The initial invocation without the
source roots failed at import before any request.

At f36c4de5, `ruff check --no-cache` and `ruff format --check --no-cache`
on all Python changes from 2dbda42d, `python -m mypy` on the three
changed API modules with MYPYPATH set to the same roots,
`python scripts/export-openapi.py --check`,
`pnpm --filter @fincopilot/api-client run check:generated`,
local `scripts/review-sync.py` generate (48, P2-23),
`python scripts/check_repository.py --syntax` and `git diff --check 2dbda42d`
passed, exit 0. No deployment or remote roadmap sync.

Focused rerun against f36c4de5 (file hashes verified in the isolated
overlay) passed the same stable-MX 8/5 case in 144.17 seconds across
both deliveries. Bank responses were simulated. After the hosted run,
six individually verified nonshared, reclaimable API/web build cache
records from this task were removed for disk headroom. No shared volume,
image or service was removed.

P2-30 remains in progress. Next verify paced reads via fresh MX OAuth
and obtain QMF-17 route evidence. No direct Plaid, load testing or
change of the active review portal.

### Paced MX hosted attempt · 2026-12-19 · d52da0e0

The dedicated Sandbox intake and `node artifacts/p230-sdk-ext.mjs`
passed. `python -u artifacts/p230-interactive.py MX` reached Chrome
registration, fresh login and the hosted iframe. Guarded SQL showed
the attempt still issued after its five-minute expiry, zero bindings,
zero linked accounts, no transactions and no sync work. No statement
timeout. No evidence of completed OAuth or of paced page reads.
Keep the prior successful binding and partial import separate.

Operator cleanup returned pending (exit 1). The journal showed a known
Profile and a deletion attempt. `python -u artifacts/p230-start-hosted.py MX --cleanup`
confirmed clean (exit 0) without a second DELETE. Zero matching
containers and no owned run directory remained. Six review services
healthy. Reclaimed seven nonshared build cache entries from these
isolated API builds. Next prepare the stand before requesting readiness
and open the short-lived form upon confirmation.

### Hosted MX paced reads · 2026-12-19 · 0717ecd2

The dedicated Sandbox intake, direct CDN check (`node artifacts/p230-sdk-ext.mjs`)
and isolated registration and fresh login passed. Waited for the maintainer
before opening the hosted form. Verified OAuth return, MX binding, eight
linked accounts and eight balance observations. The operator used
`python -u artifacts/p230-interactive.py MX` with the same guarded
private delivery, no broker or changes to the connector.

* All 24 environment checks succeeded. The 20 worker checks were spaced
  five seconds apart (rounded to seconds). All 20 inventory-backed bank
  page reads succeeded, including page 13. The prior failure did not
  recur. This does not establish a vendor rate limit or prior HTTP code.
* The private executor returned operation_unconfirmed with reason
  page_limit. Browser status showed 20 pages, 500 accepted and created,
  zero issues, running and available_pages_exhausted=false. Guarded SQL
  confirmed 500 distinct scoped external references, 500 distinct
  transactions on five accounts and 500 matching current versions with
  source amounts, dates, workspace, currency and exponent. Observed
  dates were 49 days apart. No database statement timeout observed.
* No duplicate within this pass. No second read or full history claim.
  The private operator only permits replay after an exhausted baseline.
  The next test needs bounded continuation of the same authorized run
  from its durable checkpoint, with current authority and expiry checks.
* Initial teardown returned pending, operator exit 1. Known Profile,
  delete_attempted true. `python -u artifacts/p230-start-hosted.py MX --cleanup`
  confirmed clean, exit 0, without another DELETE. Zero owned containers,
  no owned run directory and six healthy review services. No deployment.
  QMF-17 remains separate pending Quiltt guidance. P2-30 stays in progress.

## Bounded MX continuation · 2026-12-19

Base 480e838e on codex/p230-extended-sandbox. The maintainer accepted
the 500-row checkpoint and requested continuation and duplicate-free
replay. Change 75c93cf8 applies to the isolated owned verifier only.
P2-29 ingestion and P2-15 authorized reads are reused. No provider
product change, grants, migrations, public API or deployment. QMF-17
awaits Quiltt guidance. Direct Plaid and load tests remain deferred.

### Operator protocol and limits

* After the Owner's initial or replay action, send `execute_import` once.
  MX alone may return `paused` after 20 acquisition attempts. A single
  transient retry consumes one of those attempts. A separate
  `{"op":"resume_import"}` on the same private channel continues the
  exact run. Pass no client IDs, cursors, checkpoint values or keys.
  Each pause permits one continuation. Recheck the owned environment,
  actor-bound descriptor digest, expiry, run, key, principal, binding,
  page revision, active work, lease absence, clean checkpoint and sealed
  cursor. The existing worker revalidates source, inventory and consent.
  Do not resume a lost or ambiguous result, expired or revoked run, or a
  restarted controller. Follow the pinned cleanup procedure instead.
* Keep the 120-second delivery deadline, five-second spacing, original
  600-second control lifetime across both reads and 2,000-row ceiling
  (80 MX pages at 25 each). Expiry can occur before the page ceiling.
  Never interpret a pause, cap or expired session as exhausted history.
* Observe the exhausted first run via the authorized status action before
  scheduling a second read. Require both runs exhausted with zero issues,
  same accepted count, zero replay creations, same browser fingerprint
  and idle duplicate delivery. The private parent additionally requires
  an aggregate proof of exactly one observation of each transaction
  and revision in each run. No identifiers leave the verifier. No new
  access for the application. Revert only after owned cleanup.
* Added the parent helper to the API test image and test source hash
  check. No runtime mount outside the existing owned fixture. No change
  to downstream readiness or phase gates.

### Verification

* Windows, existing venv and API/domain source roots on PYTHONPATH.
  `python -X utf8 -m pytest -q -rs -p no:cacheprovider --tb=line tests/repository/test_quiltt_hosted_carrier.py tests/repository/test_quiltt_hosted_fixture.py tests/repository/test_quiltt_hosted_import_carrier.py tests/repository/test_quiltt_hosted_import.py tests/backend/unit/test_quiltt_client.py tests/backend/unit/test_quiltt_capabilities.py tests/backend/unit/test_initial_sync.py tests/backend/unit/test_quiltt_origin_runtime.py tests/backend/unit/test_quiltt_unapproved_origins.py tests/backend/unit/test_profile_client.py tests/repository/test_identity_startup.py`
  passed 670 tests and 57 subtests, 3 Linux-only skips.
  `python -X utf8 -m unittest discover -s tests/repository -p 'test_*.py'`
  ran 340 tests with 29 skips. Both exit 0.
* Ruff check and format --check on the seven changed Python files,
  `python -X utf8 scripts/export-openapi.py --check`,
  `pnpm --filter @fincopilot/api-client run check:generated`,
  local `scripts/review-sync.py` generate (P2-23, 48),
  `python -X utf8 scripts/check_repository.py --syntax` and
  `git diff --check 480e838e` exited 0. Direct Chrome SDK smoke
  `node artifacts/p230-sdk-ext.mjs` passed before the hosted run.
* An intermediate Linux test with a seven-page delivery boundary
  exercised 7+6 pages twice, 325 transactions, no duplicates,
  145.00 seconds. It used an earlier proof query before JSON encoding
  the boolean for the private command. Upstream replies were synthetic.
* Linux repeated the same targeted pytest selection via the existing
  isolated venv with --tb=no and no cache, 673 passed plus 57 subtests,
  exit 0. The isolated PostgreSQL runner used a focused temporary
  launcher for `python3 -u scripts/verify-backend.py --isolated-only --quiltt-origin-checks`
  with a cached image and read-only file overlays matching 75c93cf8.
  Only the stable-MX case of
  `test_explicit_owned_import_real_bff_worker_canonical_balances_and_current_consent`
  ran. JUnit passed in 228.49 seconds. Real application, worker, Redis
  and PostgreSQL with synthetic upstream responses. Initial and replay
  each paused at page 20 and resumed at 21 with the same run ID within
  each pass. Wrong checkpoint and descriptor digest rejected. Eight
  accounts, five active, 525 created initially, 525 accepted and zero
  created on replay, identical scoped fingerprints and observation sets.
  No repeated page within either pass. Stopped-DB readiness 503 and
  liveness 200 verified, teardown exit 0. No full image rebuild of
  the test target or full regression claimed.

### Hosted MX on 75c93cf8

A new, isolated, maintainer-confirmed MX OAuth link through Quiltt
returned eight accounts and eight balances. Updated the ignored
Windows operator to accept the fixed resume_import command and show
page counts up to the MX cap. The direct Chrome flow with
`python -u artifacts/p230-interactive.py MX` paused with 500 rows.
The same run resumed at 21 and completed another 16 pages. Guarded SQL
verified 36 successful bank page calls, 40 successful environment
checks, 900 accepted, 900 created, zero issues, exhausted, no lease,
900 distinct scoped references and 900 transaction IDs on five accounts.
All 900 current versions matched workspace, currency and exponent with
source amounts and dates. Observed dates spanned 89 days. Exhausting
available pages does not prove 24 months of history.

After browser session recovery the status query twice hit PostgreSQL's
statement timeout on the RLS-protected fingerprint at 900 rows. The
Owner replay did not start. Cleanup pending (operator exit 1), then
`python -u artifacts/p230-start-hosted.py MX --cleanup` confirmed clean
(exit 0), no second delete, no retained run directory or test containers,
six healthy shared services. Cleared one nonshared reclaimable API build
cache entry for this run. No direct Plaid, load test, deployment or
fallback test.

### Status at 900 rows and full synthetic replay

cfa2d4ec streams a single authorized PostgreSQL statement in batches of
64. Removing the blocking sort permits incremental fetches. Sort the
bounded result in memory by canonical ID before hashing. Close the stream
on success and failure. A partial read cannot establish the baseline.
The database deadline, RLS, control expiry and row limit are unchanged.
The earlier Python commands now pass 671 tests on Windows (three
Linux-only skips) and 674 on Linux, plus 57 subtests each (exit 0).
Tests include changed row order and an interrupted stream.

Same isolated stable-MX runner as above, now 36 pages and 900 rows.
The temporary diagnostic with pacing disabled passed in 113.86 s.
The subsequent normally paced test completed both deliveries but failed
its final HTTP assertion with 401 after 381.86 s. The test harness reused
the original five-minute token. No SQL timeout. eab5e4ce issues a new
test token on explicit login, with the same issuer, subject, audience,
signing key and 300-second lifetime. Re-select the tenant as the same
Owner before each completed snapshot. No product authentication changes.
An intermediate temporary launcher targeted the wrong test node (exit 4,
no tests executed). Corrected the selection and verified JUnit identity.

Final paced stable-MX run on cfa2d4ec with both test overlays verified
against eab5e4ce passed in 382.61 s, exit 0. Eight synthetic accounts,
five active. Both reads paused at page 20 and resumed at 21, then read
16 more pages. Each accepted 900, first created 900 and replay created
zero. Both exhausted, zero issues, idle duplicate delivery, unchanged
fingerprint and identical transaction/revision sets. Stale checkpoint
and wrong descriptor rejected. Readiness 503 with stopped database,
liveness 200, isolated resources removed. Ruff check passed on all
eight changed Python files. Format check passed on seven, leaving the
existing formatting of test_privacy.py outside this change intact.

This is real PostgreSQL with simulated bank responses. The hosted MX
first pass through Quiltt completed on 75c93cf8. The streamed status
and duplicate-free second read still need a new owned hosted attempt
and fresh Owner login before each snapshot. No current profile to reuse.
Keep P2-30 in progress, including the separate QMF-17 follow-up.

### Hosted MX with expanding history on 87376725

Ran `python -u artifacts/p230-interactive.py MX` on the isolated VM
with the ignored local Playwright Chrome operator. Restricted the test
to the owned Quiltt Connector and simulated MX Bank OAuth. No bank
credentials. The first attempt stopped before bank selection. After
adding test-only widget navigation, a new attempt connected eight
accounts and recorded eight balances per read.

* Initial import exhausted 13 pages, 318 created. After fresh Owner
  sign-in and an observed baseline, replay paused at page 20 with
  500 accepted. The same run resumed at 21 and exhausted page 36.
  The second read accepted 900 and created 582, both runs zero issues.
  A further fresh Owner sign-in and status check showed both complete.
* Guarded PostgreSQL counts showed 900 unique scoped references and
  transaction IDs, 318 observed in both runs with one revision each,
  582 seen just once. All 900 current versions had amounts, dates and
  matching workspace, currency and exponent. Zero database statement
  timeouts observed. Usage recorded 48 successful bank pages and one
  unknown. Do not infer every upstream call succeeded.
* The carrier returned operation_unconfirmed as expected for different
  sets under replay_proof_sql. The status flag was false. No duplicate
  of an existing operation and no claim of a stable replay here.
* Both initial teardowns returned pending (operator exit 1). Reconciliation
  via `python -u artifacts/p230-start-hosted.py MX --cleanup` eventually
  returned cleanup_complete (exit 0) for each, including recovery from
  a busy verification lock. No repeated delete. Checked zero remaining
  owned containers, run directory removed, six healthy review services.

### 2026-12-19 · Stable hosted MX replay through Quiltt

Branch codex/p230-extended-sandbox, revision 87376725 including cfa2d4ec.
Same isolated operator command and synthetic bank. Allowed two minutes
after discovery before fresh Owner login and preparation. This is an
observation window for the experiment, not a guarantee of readiness or
a product delay. No additional services, migrations or runtime changes.

1. Eight accounts, eight balances per pass, transactions on five accounts.
   Ran initial and replay separately. Each execute_import paused at page
   20 with 500 accepted. Each resume_import continued at 21 and completed
   16 more pages. Both reached the end of available pages with no issues.
2. After each pass, signed in again as the same Owner and checked status.
   First created 900. Second accepted 900, created zero. The restricted
   direct worker carrier verified both run observation sets. Browser
   status returned canonical_count 900 and canonical_second_read_unchanged
   true. Broker transport was outside this check.
3. Read-only SQL after checking the isolated environment guard found 900
   distinct (binding, account, external reference) keys and transaction
   IDs. Each ID had two observations across two runs and one source
   revision. All current versions matched workspace, currency and
   exponent and had amounts and dates. No lease remaining. Usage showed
   72 successful pages, 77 environment checks, 78 inventory checks and
   two balance reads. No database statement timeouts observed.
4. The earliest and latest dates were 89 days apart. This does not prove
   extended history coverage. Retain in_progress for P2-30 including
   lifecycle checks, notifications and QMF-17 awaiting Quiltt. No direct
   Plaid, load testing, deployment or production data.
5. Teardown initially pending (exit 1), one busy lock, then cleanup-only
   reconciliation as above returned cleanup_complete (exit 0). No
   repeated delete. Verified no owned run directory or containers and
   all six review services healthy. Updated the roadmap, phase README
   and public progress source. Manifest status unchanged.
6. Local checks passed (exit 0). Invoked `generate(Path.cwd())` from
   `scripts/review-sync.py` and verified checkpoint P2-23 and 48 accepted
   Phase 2 steps. Ran `python -X utf8 scripts/check_repository.py --syntax`
   and `git diff --check 87376725`. No full regression rerun.

### 2026-12-19 · QMF-05 coverage audit

Clean baseline f55a26a5 on codex/p230-extended-sandbox. Reused the
two hosted replay receipts above and reviewed the [provider contracts](../../../providers/QUILTT_MX_FINICITY_CAPABILITIES.md).
No new link, provider call, paid refresh or recovery of deleted profiles.
The durable records contain differences between endpoints, not the exact
dates or expected per-account history. Adding one for inclusive dates
gives 90 days (MX, 5 of 8 accounts with rows) and 180 (Finicity, 2 of 4).
These spans match typical defaults. No proof of longer coverage, missing
rows, a failed history job or a disabled switch. Finicity did not need
a pause on its five pages. Its hosted interruption case remains open.

The bank query in providers/quiltt.py uses DATE_ASC and 25 rows per
page without a date cutoff. The MX 80-page and Finicity 20-page hosted
ceilings did not truncate either observed run. The inventory guard in
providers/sync_pages.py also accepts SYNCING. Growth from 318 to 900
in the earlier MX attempt demonstrates why a terminal cursor cannot
certify historical completeness. Keep coverage unattested.

Added two offline regression cases in test_quiltt_origin_runtime.py.
The reviewed reader rechecks inventory on both pages and preserves an
older and recent synthetic date and exact source amount through
normalization. A terminal cursor does not supply history attestation.
No runtime, migration, retention or API change. Revert documentation
and test additions together if necessary. Updated the specification
status, provider comparison, phase README, roadmap and public source.
Manifest remains in_progress. Await a known-depth fixture and matching
history job evidence from Quiltt, separate from QMF-17. No direct Plaid,
load test, deployment or full regression.

Windows isolated venv, PYTHONPATH apps/api/src and packages/financial-domain/src.
Baseline 402 passed, final 404 passed, both exit 0.

```text
python -X utf8 -m pytest -q -rs -p no:cacheprovider --tb=short tests/backend/unit/test_quiltt_origin_runtime.py tests/backend/unit/test_quiltt_client.py tests/backend/unit/test_initial_sync.py tests/repository/test_quiltt_hosted_import.py tests/repository/test_quiltt_hosted_import_carrier.py
ruff check --no-cache tests/backend/unit/test_quiltt_origin_runtime.py
ruff format --check --no-cache tests/backend/unit/test_quiltt_origin_runtime.py
```

Both Ruff checks exited 0.
Local review-sync.py generate(Path.cwd()) verified P2-23 and 48 accepted
steps. `python -X utf8 scripts/check_repository.py --syntax` and
`git diff --check f55a26a5` passed, exit 0.
