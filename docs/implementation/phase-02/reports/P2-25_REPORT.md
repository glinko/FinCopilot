# P2-25 — Plaid Sandbox integration

## Maintainer acceptance on 2026-12-20

Status: completed. Closure mode: maintainer-accepted, scoped to the
isolated read-only Plaid route through Quiltt. Decision recorded on
codex/p230-extended-sandbox at baseline 3da163c8. The maintainer chose
option 1 to split direct Plaid into [PLD-DIRECT-01](../PLD-DIRECT-01.md).

[Run 17](P2-25_MEDIATED_R17_EVIDENCE.json) at cc96d89553122b62d47ed88e99c217cbbad86894
verified two accounts with balances, 33 transactions on two pages,
unchanged replay after sign-in, zero additional transactions or issues,
and confirmed managed cleanup. This decision uses existing evidence.
No new bank session, migration, release, credential or permission change.

The original six failed checklist entries remain recorded. No direct Item
cleanup, key replacement, shared-key support, other persona, complete
history, general customer UX or broker verification is inferred. Carry
outstanding integration evidence to P2-24 and P2-52. Phase acceptance
and portal activation remain separate.

## Historical status and review

Status: in_progress — server foundations verified; actual new-client transaction
flow remains failed/unverified. One owned synthetic diagnostic attempt has unresolved
Item cleanup; new Item creation is held until its exact removal is confirmed. The maintainer prioritizes the independent Quiltt-to-Plaid route while that direct hold remains. Full
direct and Quiltt application integration is incomplete. Managed run 17 verified
one Plaid-through-Quiltt read and unchanged replay in the isolated fixture.
See the final run 17 section for current scope and remaining work.
Closure mode: none. The maintainer accepted P2-39/ADR-029 and requested continued
Phase02 development on 2026-12-12. Load/1M remains explicitly deferred.
The maintainer explicitly accepted [ADR-030](../../../decisions/ADR-030-sandbox-plaid-item-custody.md)
for Sandbox on 2026-12-13 and assigned continued P2-25 with subagents. The
credential decision is resolved. Historical pending checkpoints below retain
their original evidence; current continuation is recorded in the final addendum.
Task/phase completion, activation and deployment remain separate.

## Git, selection and environment

Base: `d0a26ea0a8545ddaa5c347b56d01e209b2a3b73b` (P2-39 acceptance recorded).
Branch: `codex/p2-25-plaid-integration`.
Worktree: `C:/Users/admin/.codex/worktrees/p225-plaid/FinCopilot`.
The original dirty checkout and previous worktrees are preserved. Desktop
attachment was attempted but returned `Worker 'git' is suspended during update
preparation`; this does not affect the Git checkout or authorize app repair.

Continuation selects exactly P2-25, the first fully auditable pending candidate
after earlier completed analytics steps. P2-23/24 need actual future integration
producers; the preliminary P2-41 agreement slice is not a full enrollment writer.
P2-40 still lacks actual publication/policy primitives. P2-32 is internally
implementable now that identity/capture exists, but is later than P2-25 in the
manifest. Existing encrypted Plaid/Quiltt custody was verified to exist before
assuming an access blocker. P2-48 is not substituted: its full operator scope
also needs statistics/finding interfaces. Recommended dependencies remain
advisory; no accepted predecessor is reopened or artificially blocked.

P2-01/02 are completed at their recorded revisions; accepted Phase1/P1-26 and
current Phase02 authorization/reconciliation remain authoritative. Current
P2-39 runtime/tests remain verified at36c8077, independently of this new work.
Root owns documentation, source freeze and actual external execution. Contract,
test and interface agents inspect the same source; the test agent edits only the
probe and its dedicated repository tests. No parallel migrations, API schema,
client generation or dependency changes are allocated.

Local execution uses the existing Python3.12 environment at
`C:/Users/admin/FinCopilot/.venv/Scripts/python.exe`, with current-worktree API and
financial-domain PYTHONPATH where required. No dependency installation, VM,
listener, shared provider configuration, Actions or deployment is introduced.

## Pre-implementation reconciliation

Read the current pack/spec/matrix, execution/step/dependency/documentation/planning
policies, relevant phase reconciliation and accepted ADR-014/016/018/019/025,
existing Plaid/Quiltt evidence, Profile/Connector custody and canonical sync seams.
The Plaid Build Kit workflow was called once (`wf_17f98b0aa50afb66`); its optional
guided interview was not answered on the maintainer's behalf. Implement/accept
guidance for Transactions/Balance was consulted. No additional product right is
inferred from this catalog or historical developer OAuth access.

| Actual component | Reconciliation / next implementation |
|---|---|
| Canonical financial facts, Money, source selection/consent, RLS and protected decisions | Reuse; no second financial ledger or browser calculation |
| Mock/Quiltt Profile/Connector registry and revocation escrow | Keep separate; Plaid Item is not a Quiltt Profile and a durable Item token is not a five-minute cleanup-only session |
| Per-page sync commit and removed-row handling | Compatible adaptation needed: stage complete Plaid added/modified/removed update, restart from initial cursor after mutation, atomically commit final checkpoint with facts |
| Existing Quiltt UI/discovery | Reuse current generations/CSRF/consent patterns; real Plaid-only configuration, verified upstream, explicit account selection/import and direct route remain missing |
| Direct disposable probe | Reuse fixed Sandbox origin/version, no redirects/proxy, exact Decimal parsing and owned Item removal; harden ambiguity, input and bounded errors before a new mutation |
| Existing encrypted key custody | CurrentUser DPAPI, ignored and machine-bound; no secret in source, arguments, logs, report or handoff |
| Long-lived direct Item credential | Actual retention/revocation/restore departure from ADR-018 escrow; concrete limited Sandbox proposal ADR-030 before persistence/writer |

Direct and mediated namespaces must remain distinct. Amount/date/name matches
cannot prove continuity or deduplicate routes. Automatic upstream fallback is
not proven by a direct fixed-Plaid route or mandated Plaid-only Connector;
QMF-17 needs a truthful route-specific disposition, not another enabled origin.

Official references checked on 2026-12-12:
[Quiltt Plaid](https://www.quiltt.dev/integrations/connectivity/plaid) documents
Sandbox enablement and separately Production bring-your-own keys, not this owned
Sandbox's same-key verdict. [Plaid Link](https://plaid.com/docs/api/link/) defines
server-issued Link tokens and server-side session results; actual Hosted Link or
complete-event capability still needs verification before trusting callback data.
Only Transactions/account observations are in scope; no Auth, Identity, payments,
Enrich, paid refresh, production or public webhook ingress is selected.

## Baseline and access checks

Test agent baseline:
`python -X utf8 -m unittest discover -s tests/repository -p test_plaid_sandbox_probe.py -v`
exits0:8 tests/0.161s, no network. Existing assertions are preserved.

Root decrypted the existing Plaid configuration in memory and authenticated a
read-only `/institutions/get_by_id` request to `https://sandbox.plaid.com`, pinned
version2020-09-14 and public synthetic institution ins_109508. Authentication
passed; no Item was created and no financial record read in this first check.
No replacement keys are required for that direct route. An initial loader used
base64 for the hex-encoded PowerShell DPAPI payload and failed closed; correcting
the encoding succeeded. That failed local decoding was not an invalid-key or
provider failure and caused no network request. No secret/ciphertext/hash printed.

Browser automation could not initialize: CUA getState and the independent native
runtime both returned `failed to write kernel assets: The system cannot find the
path specified. (os error 3)`. One documented CUA reset/reinitialization produced
the same error. No page, existing session or Dashboard setting was accessed;
there is no evidence of a bad Quiltt login. No hidden browser fallback, arbitrary
app repair or new secret request is made. Full hosted/same-key verification needs
working browser access; documentation alone cannot pass PLD-02/03/09.

## Implementation plan / current scope

1. Harden the existing opt-in disposable probe and test actual fail-closed paths.
2. Read the existing encrypted local pair without echoed prompts or plaintext
   files; preserve ordinary hidden interactive mode only with a real TTY.
3. Freeze the intended source; run one bounded direct synthetic Item probe and
   verify removal/rejected-token outcome, with minimized receipts only.
4. Record separate direct/Quiltt/same-key verdicts and the actual partial matrix.
5. Resolve ADR-030 before long-lived persistence, and restore browser access for
   hosted proofs. Then implement the full route-specific application adapters,
   selected account acquisition, canonical persistence, API/UI and lifecycle.

## Contracts, migration and rollback

Current changes affect only the operator diagnostic probe, its repository tests
and documentation. No database migration, API endpoint, public client, runtime
route, consent or financial fact changes. Rollback is reverting the probe changes;
it must not reset a database or alter an unrelated Item/Profile. Each actual
disposable Item must be independently removed; ambiguous issuance/exchange cannot
be falsely reported as `not_needed`, blindly retried or counted as cleaned.

## Acceptance matrix and limitations

| Requirement | Current result |
|---|---|
| PLD-01 direct supplied-key capability | Actual one-Item create/exchange/read, exact numeric observations and confirmed removal/rejected access passed; negative safety cases are fixtures, not fabricated hosted errors |
| PLD-02 Quiltt-Plaid hosted route | not_run; browser runtime unavailable, no upstream/import/UI proof |
| PLD-03/09 same supplied keys through Quiltt | unverified, not verified_unsupported; current private configuration not observed |
| PLD-04/05 and HIST-01/02 | Canonical route adapter, persistence, revisions, selection and generation-bound coverage not implemented by a raw probe |
| PLD-06/07/08 and PRIV-01 | Full direct route RLS/consent/race/worker/privacy/migration/browser regressions not yet run |
| QMF-01–18 / PROV-01 | Partial direct fixed-origin/cleanup observations only; no complete route parity/fallback or mediated capability conclusion |

No green probe or earlier P2-39/P2-38 counts establish P2-25 completion.
No production rights, real bank data, paid product, new ingress, additional
infrastructure, load test, shared activation or deployment is claimed.

## Documentation impact assessment

| Trigger | Document / action | State |
|---|---|---|
| Real credential lifecycle departure | ADR-030 bounded direct Item custody proposal | proposed; maintainer decision before affected persistence |
| Safer probe/input/cleanup and current access evidence | scripts README, provider Plaid notes and this report/receipt | update with actual results |
| New selected task and incomplete status | Phase02 manifest/README, roadmap and public progress description | in_progress, no new acceptance/checkpoint |
| Full adapter/public/API/storage behavior | gateway/source/ingestion/access/threat/retention/privacy contracts and generated client | deferred to affected implementation, no false present capability |

## Rolling-wave planning assessment

Roadmap, Phase02 reconciliation and current52-step manifest were inspected at
base d0a26ea. After explicit P2-39 acceptance:27 completed,24 pending,1 preliminary
in_progress. Starting P2-25 gives27 completed,23 pending,2 in_progress; no new step
is accepted. The mandatory denominator/percentage remains unapproved/null, so
neither50% nor75% is inferred. Phase03 broader authoring retains its maintainer
deferral; current delivery-register follow-ups and provisional Phase03 design are
preserved. Phase04 predictive planning remains its existing separate proposal;
this task implements neither future phase. No duplicate pack or scheduler.

## Handoff

Continue this same task after the concrete custody decision and working hosted
browser access. Recheck the actual current key/configuration and real provider
capabilities rather than treating historic configuration as import evidence.
The direct disposable capability is now verified; do not repeat acquisition
merely to replace hosted/application evidence. Next implement the affected full
integration only after its concrete decision, and perform the actual owned hosted
verification when browser access works. P2-52 retains independent Phase02 review/acceptance.

## R1 source-bound capability result — 2026-12-12 America/New_York

Implemented/tested probe source: `6f7a93e3e41e4d9d64291f87689e9d51b157cb06`.
[Minimized capability receipt](P2-25_CAPABILITY_EVIDENCE.json) binds the probe,
existing shared DPAPI primitive and dedicated tests by normalized source hashes.
UTC observation2026-12-13T04:38:33 is December12 in the client's time zone.

| Command / observation | Actual result |
|---|---|
| Existing local Python `-X utf8 -m unittest discover -s tests/repository -p test_plaid_sandbox_probe.py -v` | exit0;27 tests/0.353s, zero skips. Independent peer repeat27/0.527s also passes |
| Existing Ruff `check scripts/probe-plaid-sandbox.py tests/repository/test_plaid_sandbox_probe.py` | exit0 |
| `python scripts/probe-plaid-sandbox.py --synthetic-disposable --use-local` | exit0/6.078s; actual direct Sandbox credential+synthetic Item create/exchange,14 accounts/18 unknown balance fields,16 additions/0 modifications/0 removals in1 complete page |
| Owned `/item/remove`, then `/accounts/get` | removal confirmed and ITEM_NOT_FOUND; old token rejected, passed=true; no Item token persisted, stderr empty |
| Existing Quiltt DPAPI loader + `check_access` on a fresh absent Profile | invalid credential401/current key404; no Profile listing/creation, financial data read or mode/configuration claim |
| `python scripts/check_repository.py --syntax` | exit0;1235 text files, no findings at that checkpoint |

The actual direct command was run once at the frozen source; it is not a hosted
Link flow, canonical database import or complete history/freshness proof. No
transaction payload, account/provider identifier, token, credential value or
credential hash is retained in the receipt. Its hashes identify source files only.
Default provider/worker activation and shared review/synthetic release are unchanged.

Changes add19 meaningful tests to the previous8: ambiguous mutation disposition,
input echo refusal, bounded error/success bodies, strict DPAPI custody metadata,
HEX/UTF16LE-or-UTF8 parsing, duplicate/nonfinite/extra fields, missing/oversized/
nonregular/linked/replaced files and minimized foreign-user failures. Real keys
were accessed only by the root's authorized actual probes; tests use fake decrypt.

The optional whole-application Build Kit acceptance check was reported honestly:
12 incomplete/failed checklist items,0 unreported. Full Link, durable custody,
repair, canonical delta persistence, webhook/freshness, hosted browser and two
application-persona journeys are not implemented by this probe. That verdict is
not27 failing unit tests and does not invalidate the actual disposable receipt.
The checklist also flags historical user-supplied credentials in this conversation;
no new credential was exposed by these changes. Prior credential-exposure hygiene
remains a known follow-up, not a claim of Production readiness or a new local leak.

The root's first broader repository run found two harness errors: the new checkout
lacked the local `.venv` path expected by test_ci_controls. Adding PATH alone did
not fix the checkout-relative interpreter. A junction now reuses the existing
installed environment; no packages/configuration were installed or changed. The
original failed runs (191 collected,2errors,21platform/tool skips) are preserved
here rather than relabeled as probe regressions or passes. Repeat outcome below.

## Final local verification and format-only R2 checkpoint — 2026-12-12

Current tested source: `aa22f47a0d3146bab60460eded6855d7ca967dd0`. The changed-file
CI formatting gate correctly rejected the two historically unformatted scripts;
no exemption/baseline was expanded. Ruff formatted only the two allocated files.
An explicit `ast.dump(..., include_attributes=False)` comparison to6f7a93e proves
identical executable AST for both. Focused tests repeat27/0.310s/zero skips, Ruff
check and `format --check --output-format concise` all exit0 at this source.

Actual fixed-origin disposable probe repeated at that exact frozen source exits0
in8.750s:14 accounts,48 additions,0 modifications/removals,1complete page,18unknown
balance fields, confirmed Item removal and subsequent ITEM_NOT_FOUND. Stderr is
empty. [Current receipt](P2-25_CAPABILITY_EVIDENCE.json) binds aa22f47 and source
file hashes; [R1 receipt](P2-25_CAPABILITY_R1_EVIDENCE.json) preserves the earlier
16-addition result unchanged. Both owned Items were individually removed; neither
token was persisted. Different initial counts are observed readiness/fixture
variation, not a claim of complete historical coverage or a change in money math.
The current Quiltt auth receipt explicitly labels its Dashboard-mode proof as
historical; this invocation did not access Dashboard or verify current config.

The broader repository command was repeated with the existing dependency
environment linked at the checkout's expected `.venv`: exit0,191collected,170run
successfully,21existing platform/tool-conditional skips/8.803s. This is honestly
Windows-scoped evidence, not a zero-skip native integration or Python backend/PG
regression. Earlier missing-checkout-venv errors remain recorded above. No test
assertion or skip rule was changed; no dependencies were installed.

P2-25 remains in_progress, with the concrete ADR-030 question still pending. All
authorized independent capability hardening and actual disposable checks at this
checkpoint are done. Runtime/migrations/financial pipeline/API/frontend remain
unchanged. No source push/main merge, Actions, load test or deployment occurred.

Final metadata validation exits0: safe YAML and existing `review-sync.generate`
produce Phase2/checkpoint P2-39 with27completed/23pending/2in_progress; actual
probe-input hashes and confirmed disposal match the current receipt. Repository
syntax/hygiene scans1236 text files with no findings; diff whitespace passes.
Snapshot validation is local only. Subsequent metadata changes do not alter
the tested aa22f47 probe. Pending decision remains unanswered at this checkpoint.

## Authorized ADR-030 continuation — 2026-12-13

The maintainer accepted the bounded Sandbox Item-custody contract and explicitly
requested P2-25 with subagents; load remains deferred. Resume base3df92e4, same
clean task worktree/branch and existing dependencies. Root owns integration,
shared contracts/API/migrations/docs and actual external runs; isolated new-file
streams own token custody, direct transport/delta contracts and integration tests.
No parallel shared migration or generated-client edits. Former pending-decision
checkpoints are superseded; browser availability must be rechecked rather than
assuming its earlier failure persists. Exactly P2-25 continues, no other step.

### Implemented independent server foundations

The resumed work adds default-off `providers/plaid.py`, protected
`plaid_custody.py` and pure `plaid_normalization.py`, each with isolated unit
tests. Root adds the actual opt-in `verify-plaid-sandbox-client.py` bridge and its
cleanup/input tests. See the [integration contract](../../../architecture/PLAID_SANDBOX_INTEGRATION.md).
No database/API/frontend/runtime activation is hidden in these modules.

Peer review found and corrected two credential-kernel defects before activation:
current proofs now pin state+tombstone as well as binding/revision, and counter
exhaustion/lost key cannot prevent immediate local denial/quarantine. Transport
review also rejects ambiguous duplicate delta/session/account identities and
separates actual Item-not-found from Sandbox Item-expired; an expired token is
not removal proof. Malformed successful mutation responses remain unknown.
These are new tests/fixes, not waived security gates.

Current browser retry on2026-12-13 still fails initialization with the same
kernel-assets path error. Desktop attachment remains update-suspended. Existing
shared review has six healthy services; native test VM has about3GB free disk
and4.3GB available memory. Only existing dependencies/disposable verification
resources may be reused. No resizing, new listener, shared realm/provider setting
or load/capacity test is introduced.

Actual SQL audit identifies a coordinated remaining integration: source bindings
currently require Profile FK; generic writers and per-page sync commits cannot
safely be widened to pretend an Item is a Profile or promote a partial cursor.
The direct association, atomic durable batch, current-source lock, privacy erase/
export/restore hooks and actual authorized API/UI stay explicit not_implemented.
Migration0054 is reserved conceptually, not created. No PostgreSQL/RLS/durable
restart claim follows from pure proofs or ephemeral ciphertext serialization.

Validation plan at this checkpoint: freeze source, run current full Python CI on
the existing native dependencies, actual new-client disposable verification and
strict source-bound sanitized receipts. Results are recorded below when observed.

### Foundation R1 native pass and actual wire failure — 2026-12-13

Frozen `c4adb9d1960a7a2247e0715dea4cf8dc48d03460` passes full native Python CI
(exit0/178.284s),2257 backend units/zero skips (pytest131.21s), types/style/lock/
repository/bootstrap/infrastructure checks; OpenAPI check exits0/4.378s and
existing browser-contract command exits0/0.265s. These do not establish hosted or
SQL integration. [R1 evidence](P2-25_FOUNDATION_R1_EVIDENCE.json) pins the source
digest, exact stages, log/XML hashes and the failed real-client receipt.

The first actual new-client bridge at this source exits1/5.188s during
complete_update. Its own Item is removed, old access rejected and ephemeral
escrow discarded; stderr contains no diagnostics. A bounded second owned
schema-only diagnostic observes a legitimate initial response: all3delta arrays
empty, cursor string length0, boolean has_more and a recognized update status.
No response/token/financial values were printed or persisted. That second Item
is also removed with old-access rejection and discarded envelope.

The client wrongly required every returned cursor to be nonempty, rejecting an
initial not-ready response documented in Plaid's Transactions guidance. It is
being corrected only for an initial terminal empty NOT_READY update; noninitial,
ready, nonempty-delta or continuation empty cursors still fail closed. This is
wire compatibility, not an exception to atomic checkpoint or history coverage.
The operator verifier additionally bounds fixture readiness to3attempts with2s
wait, only on NOT_READY. It is not an application polling driver or a substitute
for its future freshness/webhook contract. No request, SQL, scan or deadline
threshold is increased. Keep this R1 failure unchanged; rerun after source freeze.

The precise empty-initial correction adds14 transport cases; bounded operator
readiness adds2 cleanup-preserving cases. Current focused suite257passes, no
skips, and Ruff/format pass. Full current collection is2273 (collection only
until native R2 finishes). R1 stays frozen and its original failed actual wire
result is not relabeled. Current source is being frozen for exact R2 verification.

### R2 native results and real operational cleanup hold — 2026-12-13

Native frozen `de57cc46c4cc33a50c43c07add007f19f7dd7c6f` passes full Python CI
and2273 backend unit cases/zero skips, OpenAPI and existing browser contracts.
[Exact R2 evidence](P2-25_FOUNDATION_R2_EVIDENCE.json) retains stage durations,
hashes and source binding. The actual new-client verifier still exits1/6.938s
at complete_update with closed invalid_response; its exact Item IS removed, old
access rejected and ephemeral envelope discarded. This remains failed, not passed
by a green unit suite or the first narrow wire correction. No complete functional
client/normalization or application import claim is made.

Root then made an avoidable instrumentation error in an ad-hoc schema diagnostic:
its override of the private generic `_model` omitted `outcome_unknown=...`,
which can raise after exchange before returning an ItemCredential. The diagnostic
ended before any sync observation with unknown_no_access_token. Actual successful
creation/exchange was not independently retained, so it is not asserted as proven;
one Item may exist and its cleanup is unresolved. There is no retained handle
for exact recovery. Observation17:06:59.031075UTC /12:06:59 NewYork,
2026-12-13, First Platypus Bank. No transaction/account payload or token was
printed or persisted, and no financial query occurred in that diagnostic. Its
cleanup is **unknown**, not verified removed or expired. The exact Item cannot
be identified/recovered by the documented public API without its lost handle;
no broad deletion, guessed token, Production diagnostics or replacement creation
is permitted. A future diagnostic must preserve the original generic signature
and never interfere with the exchange/cleanup path.

Root informed the maintainer of the mistake and requested working browser access
(restart Codex) or manual verification/removal of ONLY that owned synthetic Item
through Sandbox Dashboard. Current CUA/native-browser initialization still fails.
Available developer MCP tools expose build guidance and Dashboard configuration,
not a Sandbox Item-list/recovery API. No undocumented endpoint is attempted.
Documented [Item cleanup](https://plaid.com/docs/api/items/) and
[Dashboard debugging](https://support.plaid.com/hc/en-us/articles/16124071331479-How-do-I-check-the-status-of-an-Item-using-the-Plaid-Dashboard)
remain the recovery path; expiry is not removal proof.

New external Item creation has stopped. An ignored CurrentUser operational hold
is recorded at `C:/Users/admin/FinCopilot/artifacts/plaid-cleanup-hold.private.json`
with closed task/time/reason metadata only, no provider identifier/secret. Both
operator CLIs will fail before input/decryption/network, and the legacy creator
rechecks immediately before its create request. Existing read/cleanup operations
remain possible; no bypass/automatic clear is added. Remove the hold only after
exact owned cleanup is actually confirmed and recorded. Existing application
provider/worker settings and unrelated authorized sources remain unchanged.

Independent deterministic checks/guard hardening may finish while waiting; no
more Sandbox Item is created and no other phase task is started. Load remains
deferred. The actual wire failure and pending cleanup must be revalidated on
resume; neither the historic capability nor native CI closes P2-25.

### Final current-source deterministic verification / recovery handoff

Tested source: `2a1f1508aabc4b80a159e053447f6bda622403a5`.
[Current foundation receipt](P2-25_FOUNDATION_EVIDENCE.json) binds source/digest
and exact stage/log/XML hashes. Native existing-dependency commands all exit0:

| Command | Actual current result |
|---|---|
| `.venv/bin/python scripts/ci-check.py python` |178.395s;2274 backend unit cases, zero skips; locked dependencies, full Ruff/format/MyPy, repository/bootstrap/infra checks |
| `.venv/bin/python scripts/export-openapi.py --check` |4.428s; API unchanged |
| `node --test tests/browser-contracts/tenant-progress.test.mjs` |0.215s; unchanged contracts pass |
| Windows current focused pytest (4new suites +existing normalization) |258cases/2.56s, zero skips |
| Windows repository disposable-probe suite |34cases/0.412s, no real keys/network |

Native repository unittest retains its existing Windows-only DPAPI skip; the
zero-skip assertion refers to all2274 backend units, not a fabricated native
Windows capability. The first two native source runs remain valid only for
their frozen revisions; the latest guard changes were reverified in R3 rather
than borrowing stale green results. All actual Items after the diagnostic hold
remain not_created: root invoked both current CLIs once, each exits1 with
PRIOR_CLEANUP_REQUIRED/prior_cleanup_pending=true/cleanup=not_attempted before
credential reading or HTTP. These expected denial checks are not provider passes
and do not resolve the prior unknown diagnostic resource.

Full Build Kit acceptance was rerun for current source:13failed/incomplete items,
0unreported. Human cleanup is pending in addition to unimplemented application/
SQL/hosted/freshness/persona evidence; deterministic tests are separately green.
No new source/current secret exposure is found; historical supplied-key hygiene
remains recorded, with no Production-readiness claim.

Stop this invocation at the real operational recovery action already requested
from the maintainer. No answer/confirmation has been received at this checkpoint.
After browser restoration: first inspect the exact2026-12-13 around12:06:59NY
diagnostic request/owned synthetic Item outcome in Sandbox. If it exists, remove
only that Item and obtain authoritative confirmation. If absent, prove the failed
issuance outcome; do not infer absence from a search timeout. Record the actual
result before explicitly clearing the fixed hold. No token/secret in chat/logs.
Only then repeat a safely instrumented, source-bound new-client read/cleanup to
resolve the remaining invalid_response, without monkeypatching exchange/parser
signatures or broadening the request/product/budget gates.

Next code remains within P2-25: durable source/Item association+custody+atomic
staging/privacy/restore; real current BFF/consent/inventory admission; authorized
API/UI; distinct owned Plaid-only Quiltt and same-key verdict. No missing private
key is invented, no blanket independent step review is added, and no predecessor
is reopened. P2-25 remains in_progress with27completed/23pending/2in_progress
listed tasks; mandatory denominator/phase acceptance unchanged. Load deferred.
No GitHub push/main merge, Actions, application deployment, new infrastructure
or shared realm/provider activation occurred. Source/evidence are local commits.

Final metadata checks exit0: safe manifest/progress generator keepsPhase2 and
accepted P2-39 checkpoint,27completed/23pending/2in_progress. Repository syntax/
hygiene scans1248 text files without findings, diff whitespace passes. Runtime,
script, test and package contents still match tested2a1f150 (normalized checkout
line endings); only documentation/evidence changed afterward. Six shared review
services remain healthy. The ignored operational hold remains present and
manual recovery remains unconfirmed. No background verifier is still running.

## Restarted browser / authorized recovery continuation — 2026-12-13

The maintainer restarted Codex and explicitly requested Dashboard cleanup and
continued P2-25 with subagents; load stays deferred. Resume source5a87f91, clean
task worktree. Browser inventory and navigation now work, superseding the earlier
kernel-assets availability blocker. The opened Plaid Dashboard redirects to its
normal signin page; no Dashboard/session/request/Item has yet been inspected.
Manual sign-in is required. The fixed CurrentUser cleanup marker remains present.
Root owns the browser and exact recovery; peers are read-only on wire diagnosis,
durable SQL interface design and cleanup evidence/tests. No remote creation,
financial payload read, marker clear or application/runtime change occurred.
After authentication, first verify the exact17:06:59UTC diagnostic outcome and
remove ONLY its owned synthetic Item if present before any new acquisition.

### Maintainer steering: mediated Plaid through Quiltt first

The maintainer explicitly requests «продолжай пока с plaid через quiltt».
Continue exactly P2-25's separate Quiltt-Plaid route while the direct diagnostic
cleanup remains unresolved; do not clear or bypass the direct CurrentUser hold.
The direct held binding does not imply a blanket stop of independent authorized
Quiltt work. Keep route namespaces, provider credentials, owned Profiles and
access evidence separate. No direct operational source or production is enabled.

The restored browser opens https://dashboard.quiltt.dev and reaches its normal
login page. Current Sandbox/Connector configuration is not yet observed. Manual
Quiltt login is required; the live tab is handed off. Peers now read only the
Quiltt-Plaid origin/config/schema/source boundaries; no new Profile/session,
remote Item, integration toggle, financial read or credential access has occurred.
The earlier direct-signin request is paused for this priority change. Load remains
deferred; no additional phase task, deployment or infrastructure is authorized.


## Authenticated Quiltt Sandbox / mediated origin implementation — 2026-12-13

The restarted desktop worktree attachment succeeded. The authenticated Dashboard
explicitly identifies the expected Environment as Sandbox. Existing Mock,
Finicity, MX connectivity and FinGoal are visible; MX Enrichment remains disabled.
The existing Profile and Connectors were not modified or opened for financial reads.

Plaid was initially unconfigured. Set up provisioned a disabled integration with
**Managed by Quiltt** credentials, and Enable returned “Plaid is now being
activated. This may take some time.” Subsequent fresh reads still show
**Activating**, with Disable and credential replacement disabled. This is an
activation request, not proof of an enabled provider or hosted connection.
A blank credential-replacement dialog was inspected and closed: this owned Sandbox
UI DOES offer Client ID and Secret fields. No values were typed or submitted.
Consequently same-key configurability is UI-observed, actual supplied-key use is
unverified; no verified_unsupported verdict is justified from the documentation alone.

A separately named **FinCopilot Plaid-only Sandbox P2-25** Connector was created.
Its exact identifier remains in the ignored operator configuration / live Dashboard,
not a public financial receipt. Defaults observed: Session token only, Skip Enroll,
required Account Balances & Transactions, no account numbers/owners/statements/
investments/liabilities, Express off. All providers are currently unselected;
Plaid cannot be selected while Activating. This Connector is incomplete and has
NOT passed a Plaid-only publication or SDK test. No new Profile, Session or
connection was created in these Dashboard steps. Existing Profiles were untouched.

### Compatible implementation and documentation impact

The existing Quiltt pipeline had Mock-only DTOs and hardcoded mock discovery.
Reuse adapter=quiltt/environment=sandbox and normalize_quiltt; never apply direct
Plaid's opposite amount sign. Protected configuration now declares a singleton
expected_connectivity_origin (MOCK default for old clients; PLAID opt-in). Every
connector/account/bank-page/enrichment read checks actual origin; mixed, unknown
and wrong upstreams fail closed. Browser-displayed origin is only a consent pin,
never source proof. API availability/attempts expose safe origin metadata before
consent; changed origin or tenant/session invalidates the displayed launch.

Additive0054 keeps existing configuration/receipt identities as mock. A distinct
immutable Quiltt/Plaid configuration is required, with origin pinned to each
attempt and server-verified receipt; legacy five-argument SQL finish remains
Mock-only. Discovery preserves verified origin in immutable canonical source
bindings, checks replay identity and retains outer lifecycle/history locks.
Reader claims/scopes pin source origin and reject runtime mismatch before HTTP;
source locks recheck origin before persistence. Existing encrypted cleanup,
consent/generations, tenant RLS, privacy restoration and exact financial facts
are reused. No migration was run on the shared review database.

Required updates: this report and PLAID_SANDBOX_INTEGRATION.md (current mediated
contract/operational limitations), generated OpenAPI/client, source-bound
regression evidence. Phase03/04 planning readiness unchanged by this in-scope
provider implementation; no new phase or task is dispatched. Load remains deferred.
Direct cleanup hold remains present and independent. No push, merge, Actions,
application deployment, new external ingress or Production is performed.
Validation below is appended only after actual execution; existing foundations
at2a1f150 are historical evidence and do not attest the new0054 source.


### Actual metadata proof and observed limitations

Existing protected Quiltt key successfully passed the fixed official API-key
introspection: exact expected Environment, SANDBOX and apiVersion2026-04-01.
Metadata-only GraphQL introspection confirms Connection/Account/Transaction.provider
is ConnectionProvider including PLAID. Current status enum has INITIALIZING,
SYNCING, SYNCED, repair/provider/institution/service errors and disconnect states;
CONNECTED is not an observed enum value. Account.kind is nullable and coarse
(DEPOSITORY, INVESTMENT, CREDIT, LOAN, INSURANCE); current unsupported subtype
mapping stays canonical other with qualified unavailable cash/debt semantics,
not invented checking or credit. Decimal wire parsing remains required despite
GraphQL Float metadata. No Profile/session/list/create/financial read was used.
The first overly narrow metadata projection rejected a CurrencyCode enum length;
a second fixed minimized projection succeeded. This is not a provider outage.

Review found that repair also needed the protected origin gate; the central SQL
require/valid chain now preserves earlier lifecycle predicates and checks repair
binding origin. Connect vs repair branches remain explicitly separated to avoid
reintroducing the documented0017 large-RLS planner timeout. No SQL deadline changed.

One attempted frontend package-manager exec unexpectedly began materializing
cached ignored dependencies; it was immediately interrupted (no downloads).
Tracked lock/package manifests remain unchanged. Subsequent frontend checks use
direct installed Node tooling and checked dependency junctions. This operational
side effect is not represented as a planned dependency upgrade or test evidence.


### Local regression checkpoint (before native SQL proof)

Current-worktree PYTHONPATH/MYPYPATH; existing Python3.12 and installed Node only.
Ruff API/tests0, repository syntax/hygiene0, MyPy --platform linux0 (220 files).
Focused provider/reader137 passed; focused new runtime18 passed; focused
provider/runtime/connector88 passed plus1 native-Linux file-boundary skip.
Evidence guard19 tests plus111 subtests passed. OpenAPI export and exact generated
client check passed. Full frontend TypeScript uses temporary current-worktree
api-client/UI source aliases rather than stale workspace links; exit0.

A full Windows unit run finished exit1:2298 passed,11 skipped,2 failed/359.53s.
The failures are unchanged Linux-only dependencies: portal_storage O_NOFOLLOW and
review-sync fcntl. They are retained as failed Windows evidence, not fixed by
weakening checks or removing no-follow/locking. This run started before the final
18 new runtime cases were added; those18 passed separately. Native current-source
unit/database/worker regression is required and recorded separately when executed.
The complete P2-25 task remains in_progress; no hosted success is claimed.


### Frontend/current API verification completed

Agent-owned source was frozen after exact OpenAPI generation, generated-client
check0, full current-worktree TypeScript0, targeted ESLint/Prettier0.
Full frontend:47 files/542 tests passed, exit0/445.89s on Windows. A final SDK/panel
focused run after the required DTO fixture field addition passed21 tests/14.29s.
Source aliases in a temporary removed TypeScript config pointed at this checkout's
api-client/UI sources; no strictness, SQL deadline or scanner threshold changed.
These are deterministic UI contracts, not a real hosted SDK/browser result.

Documentation impact disposition: report, task caption, architecture contract,
provider notes and ROADMAP updated; OpenAPI/typed client regenerated. Existing
ACCESS_CONTROL/CONSENT_MODEL/RETENTION/DATA_CLASSIFICATION contracts remain
applicable: no new role/grant, consent purpose/version, data destination/retention
or credential class is introduced by mediated origin metadata. Their original
Owner, whole Profile, current consent/generation, revocation/restore and minimization
gates remain mandatory; no_change for those policies. Direct ADR-030 SQL custody
work is paused, not silently repurposed as a Quiltt Profile. No phase gate changed.


### Later Dashboard publication supersedes the earlier incomplete Connector

A subsequent fresh Builder load made the Plaid checkbox selectable. Root selected
ONLY Plaid, preserving every other provider off, required Account Balances &
Transactions only, other products off and Express off. Publish completed with
“Connector published / Your changes are live”; published state shows Plaid checked
and all changes published. The separate ignored owned-Connector journal was
updated. The integration detail page still shows Activating/managed credentials,
so those UI surfaces disagree; neither badge nor publication alone proves an
actual hosted connection. No Profile/session/connection was created. Do not stop
independent verification solely on the old disabled-checkbox observation or claim
Enabled from publication alone. The current protected configuration/journey and
exact owned cleanup must be tested before admission.

Native frozen source b339797 passed full Python CI (including Linux-only tests),
OpenAPI and browser-contract checks. Two isolated-runner preparation failures are
preserved: R1 nested the harness lock (no DB start), R2 omitted the required existing
mode0700 evidence directory (no DB start). R3 corrects only ignored operator runner
setup and reuses the identical successful source-bound Python/OpenAPI/contracts;
no application source, harness policy or SQL deadline was changed. Its real isolated
PostgreSQL run is currently pending; no passing SQL result is assumed.


### Native R3 regression finding / compatible Mock repair

The source-bound b339797 backend run failed honestly on the first actual Mock
history scenario:26 passed/1 failed; provider_source_origin rejected a historical
Mock-adapter/synthetic binding whose optional origin was NULL. This is a legacy
Mock schema convention, not a Plaid/Quiltt origin proof. No SQL syntax error,
expanded role, timeout or provider call was involved. Existing nullable Mock
bindings must remain usable under their verified synthetic Mock adapter.

The0054 helper now derives mock only for adapter=mock/environment=synthetic,
expected=mock and binding origin NULL or mock. Quiltt requires explicit matching
binding/config origin, retaining fail-closed NULL/foreign denial. Existing bank
facts/bindings are not relabelled. R3 failed receipt is retained; updated source
must run fresh native unit/database/worker regression. No passing SQL evidence
is inherited across this change, and no shared schema/runtime was modified.


### Actual hosted carrier preparation within this task

Audit did not find a previously verified live BFF→Quiltt carrier. The P0 helper
is a separate two-Profile Mock page; P1-05 explicitly retained live SDK/callback
E2E as unverified. Reusing that probe would not satisfy the assigned hosted app
journey. [Concrete run plan](../../../operations/P2-25_HOSTED_SANDBOX_RUN.md)
reuses the current six-service isolated identity harness, genuine BFF/Owner/
consent, actual pinned SDK panel and fixed Quiltt clients. Root reconciled its
same-VM/ceiling, loopback-only forwarding, run-local native0600 Sandbox secret
file and cleanup-bound recovery state as compatible authorized P2-25 testing.
No new phase/ADR/independent step permission gate is invented. No shared review
runtime/public ingress or Production is changed. Actual acquisition is ordered
after verified source, custody and cleanup wiring. Code/tests for that narrow
opt-in carrier are now coordinated with separate file owners; no new Profile has
been created, and actual hosted/import/cleanup remains unverified.


### Hosted custody review correction (no real Profile created)

Root found a concrete first-review omission: a404 for a committed but uncertain
create with no confirmed remote ID cannot establish that an in-flight POST will
not complete. The new fixture helper now keeps that intent pending across reopen;
only known/reconciled created identity plus actual404 can establish absence.
Generic410 is not accepted as Profile-purge evidence. Two focused regression
oracles were added; unknown-delete reconciliation never sends a second DELETE.
Initial peer all-clear is superseded by this correction. Native positive file/
restart tests and the integrated carrier still need verification before live use.


### Native R4 and remaining full-regression result (source0b9f0fa)

Full native Python CI passed198.667s, OpenAPI4.628s and browser contracts0.215s.
The unchanged backend unit collection is2329 cases, zero native skips (XML is
verified separately when retained). Full PostgreSQL current profile failed after
333 passed and9 permitted broker-only skips: the existing eight-concurrent-import
scenario hit QueuePool(size3,overflow0,checkout0.50s). No SQL error/timeout, changed
financial assertion or duplicate fact was reported. The failing direct ledger
import has no provider_source_binding, so the new source-origin helper is not on
that path; a baseline timing cause is not claimed without reproduction. Full
regression remains FAILED at that revision. No timeout/pool/SQL/scanner setting
was changed, no case skipped, and no full-pass verdict is substituted.

A dedicated `--quiltt-origin-checks`/`backend-quiltt-origin` profile now runs the
34 exact new origin/pipeline cases plus existing Connector/discovery/lifecycle
files on the same real restricted PostgreSQL. It requires every origin identity,
rejects all skips/failures and preserves full-current/workers requirements. This
is scoped task evidence, not a replacement for the failed full regression.

### Hosted carrier source and resource preparation

Implemented the opt-in existing identity carrier, protected fixture helper and
cleanup-only recovery. Default identity/capture behavior remains separate. The
new carrier's45 behavioral cases are explicitly executed by Python CI in addition
to all prior repository/backend checks. Native run parent is
`deployment-records/p225-hosted`0700; the shared records parent is0775 and is not
silently chmodded. Descriptor, retained SQL data and privacy control/head/keys
stay together until confirmed exact cleanup. Config starts disabled; genuine
isolated registration/login must produce exactly one canonical issuer principal,
then explicit fixture enrollment and actual UI-owned workspace precede durable
arm and activation. No password is printed or copied into a browser handoff file.

After build verification the VM had1.465GB free, below the unchanged2GiB identity
carrier gate. A first conservative cache-filter attempt selected no useful
records. The subsequent inspected exact-ID selector targeted45 reclaimable,
nonshared regular build-cache records; no image/container/volume removal was
issued. Free disk became3.313GB. Before/after image/container/volume inventories
were identical for that successful cleanup; minimized receipt retained under
`deployment-records/p225-cache-headroom-receipt.json`. No test limit was reduced.

Root current-worktree focused operator/carrier/evidence run:101 passed,
152 subtests, exit0/4.07s on Windows; platform-positive native custody remains
required before secrets/acquisition. Ruff and diff checks pass. API/domain/web/
client/OpenAPI inputs are unchanged from0b9f0fa; current operator edits are a
separate source checkpoint. No actual Profile/session/connection or secret
handoff has yet occurred. No push/merge/Actions/shared deployment/load test.


### Operator carrier final local checkpoint

Root independently ran the frozen fixture/carrier/evidence tests:101 passed,
152 subtests/4.07s, exit0. All changed operator scripts passed Ruff and diff checks.
The dedicated native parent is `deployment-records/p225-hosted`0700; shared records
permissions remain unchanged. The actual user will register/sign in through the
isolated issuer without a printed random password. Bootstrap requires no existing
canonical issuer users; enrollment pins exactly one genuine canonical principal,
then the UI creates its Owner workspace. Invalid/multiple/changing identities deny.
Additional recovery review fixed count/projection disagreement: existing committed
contexts cannot disappear merely because privacy removed their scope rows. Privacy
startup rewrite is coupled to exact reviewed patterns and compiled, never silently
resetting an existing control/head. Operator stdin permits fixed zero-argument
operations only. Actual native run/source proof and real provider journey remain
pending; no new Profile or secret transfer occurred during implementation.


### Native R5 scoped finding / history oracle correction

Sourcec59cda2 passed full native Python CI174.989s, OpenAPI4.830s and browser
contracts0.266s. This includes real POSIX custody paths and explicit45 carrier
behavioral cases; backend units2329 pass. The new scoped PostgreSQL run failed
honestly after32 passes at pipeline[MOCK]: its terminal un-attested page reported
history_coverage=unknown, while the new test incorrectly expected partial.

Existing P2-13 history proof and sync_commit semantics require unknown/unattested
when no provider interval attestation exists. Exhausted pagination is not a
coverage guarantee. Only the new test oracle was corrected: retain actual observed
Dec1 date, absent total/percentage and provider timestamps, assert unknown /
unattested with no invented origin/start/end/observed-at in current history proof.
No app, SQL, privacy or financial contract changed. The corrected history/unit
checks pass38 cases; exact two pipeline identities still collect, Ruff0. R5 failed
receipt remains retained; the current scoped PostgreSQL rerun is still required.
Earlier full R4 QueuePool failure remains open and is not reclassified as a pass.

### Native R6 checkpoint and protected hosted preparation

Frozen source `3c286478af4461b33590f3621468ad14cf6b8793` passed native Python
CI (exit0,172.083s;2329 backend units, no native skips, plus custody and the
45 explicit carrier cases), OpenAPI (exit0,5.898s), and browser contracts
(exit0,0.266s). The scoped real PostgreSQL origin profile passed104 cases with
zero skips, including all34 required origin/pipeline identities (exit0,171.695s).
The existing clean/legacy-upgrade/full-restore/privacy-restore migration profiles
passed (exit0,283.236s). Real PostgreSQL/RabbitMQ task checks are still running;
these results do not replace the failed R4 full-current regression.

The authenticated Quiltt Sandbox integration page now visibly reports Plaid
**Enabled**, using credentials managed by Quiltt; the previous Activating badge
was an earlier observation. The owned Plaid-only Connector remains the intended
hosted route. This is configuration evidence, not proof of a bank connection.

After native custody and origin verification, the existing approved Sandbox key
was decrypted only in memory and sent over SSH stdin into the exact owned0700
native fixture, with an exclusive0600 protected intake and durable directory
entries. The private resume journal binds its nonce and source revision. No key
was printed or put into shell arguments, repository files or evidence. This
supersedes the earlier implementation-time statement that no transfer had yet
occurred. No Profile, session, connection or financial read was created by the
intake operation. The fixture remains prepared, pending isolated carrier startup
and genuine user authentication. Direct-Plaid cleanup hold remains unchanged.

### R6 worker result / strict-origin test fixture correction

The real PostgreSQL/RabbitMQ `scripts/verify-workers.py --task-checks` run ended
exit1 after1539.055s:484 passed,1 failed,0 skipped (pytest1483.39s). The failed
case was `test_retry_after_survives_stop_new_run_and_other_binding`.
Its hand-written second binding INSERT omitted `connectivity_origin` while
copying a verified Quiltt/Sandbox Mock binding. The new strict guard correctly
rejected that NULL origin with42501. This is distinct from the earlier R4
QueuePool admission failure.

The test now copies the existing verified binding's origin as well. No SQL or
application guard changed; Quiltt NULL/mixed/foreign origins remain denied. Every
cooldown, second-binding and claim assertion is retained. Ruff and syntax checks
pass; actual database verification of the corrected test is still pending. The
failed exact-source R6 receipt is preserved in `P2-25_MEDIATED_R6_EVIDENCE.json`.
All owned worker resources were removed by that harness before hosted startup.

The isolated hosted carrier was then started against the frozen, clean R6
source, whose application/SQL are unchanged by this test-only correction.
Its current step is building separate test image tags; this is not a connection
or end-to-end pass. New acquisition still requires genuine BFF login, the exact
Owner workspace and durable recovery fence. No shared runtime, image tag,
database, public listener, Actions, push or deployment was changed.

The Plaid Build Kit whole-integration acceptance check was rerun with all15
explicit statuses:14 failed,0 unreported; only the current human-task inventory
passes. This is an explicit incomplete whole-P2-25 assessment, not14 newly found
regressions. Direct app Link/custody/cursors/webhooks/OAuth, actual hosted
connection/product/cleanup journeys, second-persona goal evidence and complete
regression are still missing. Historical chat-exposed direct credentials require
rotation before direct-key use resumes; the direct cleanup hold remains enforced.
The current independent Quiltt route uses the separately protected Quiltt key.
Neither Dashboard activation nor unit/SQL passes are promoted to end-to-end
provider success or task closure.

### Hosted native startup / genuine-login handoff

The isolated six-service carrier reached `register_and_login_required` on frozen
source3c28647. Separate runtime test tags were built; actual PostgreSQL migration,
API/web/issuer startup and installed issuer-catalog checks completed. No external
identity delivery/login is claimed by the catalog result. Owned SSH forwards bind
Windows127.0.0.1:13000 and127.0.0.1:18080 only, with the exact process/remote-port/
run/source binding retained in the ignored private resume journal. No shared
service or public ingress was altered.

The next action is genuine isolated registration/login, then enrollment of exactly
that canonical principal, a UI-created Owner workspace, and durable arm before
activating the disabled provider configuration. Browser verification and actual
hosted Profile/session/connection/product read/cleanup remain pending at this
checkpoint. The live operator pipe and owned SQL/keys must be resumed from the
private journal, not replaced by a second fixture. The one-line retry fixture
correction remains unverified on real PostgreSQL; neither it nor the historical
R4 concurrency failure is hidden by this successful isolated startup.

### Actual registration callback and embedded-browser findings

The maintainer completed isolated registration, but its first callback returned
the generic unauthorized JSON. A fresh ordinary `/api/auth/login` immediately
used the existing issuer session and reached the real signed-in application;
there was no repeat registration or credential bypass. This proves the account
was created and the current issuer/client/token settings work. The precise first
failure branch was not logged; expired/overwritten/consumed temporary login state
is a hypothesis, not a proven cause. No TTL or token validation was relaxed.

The operator enrolled exactly that canonical principal. The real UI selected the
authorized organization and created one Owner workspace, without activating Mock
sample records. The fixed `arm` operation durably fenced that Owner/workspace and
enabled only the owned Plaid-via-Quiltt configuration.

Actual in-app browser observation confirmed `window.parent !== window` and a
non-null frame element. The existing SDK loader correctly rejects this embedded
context before intent generation/connector POST. Opening Quiltt showed the
generic unconfirmed message; the exact native SQL projection confirmed zero
Profile intents twice. No Profile/session/bank connection or financial read is
claimed. A full external browser is required; the SDK frame/debug/SRI guards must
not be bypassed to make the preview work.

Compatible recovery changes now keep JSON401 for API/fetch callers, but failed
HTML browser navigation (document or iframe) receives a fixed303 to
`/login?auth=retry`. Only the temporary login cookie is cleared; existing sessions,
300-second state, one-use binding, nonce, PKCE and token verification remain
unchanged. The generic login message and fixed fresh-login link never reflect
issuer errors, codes or arbitrary redirect parameters. OpenAPI still matches.
Current-source identity/session tests pass36 cases, zero skips/8.55s; Ruff passes.
UI recovery passes9 cases/6.21s with current-source TypeScript, ESLint and format
checks. The new embedded-context UX check is separate from upstream failures.

During this work the bounded1800-second operator loop expired. The existing
cleanup path confirmed the zero-intent case and removed only its owned fixture.
The process exited0; exact fixture directory, owned containers and owned networks
were absent. The exact owned Windows SSH tunnel was then stopped after command/
port ownership validation. The ignored run1 journal is preserved as historical
cleanup evidence. Its disposable registration/workspace no longer exists. This
does not prove the remote-Profile DELETE path, since none was created.

A fresh source-verified isolated fixture will be prepared for a full external
browser. No direct-Plaid hold was cleared, no shared runtime was deployed and no
load test, push, merge or Actions run occurred. Full P2-25 and the earlier failed
regressions remain open.

Current-source recovery verification: root repeated identity/session tests with
the explicit current checkout PYTHONPATH:36 passed,0 skips/5.61s. Combined frontend
recovery+SDK+panel:32 passed/15.04s; TypeScript, ESLint and formatting pass.
Embedded rejection now has its own closed type and full-browser instruction.
Tests preserve the frame/debug/SRI guards and prove no intent, CSRF, connector
POST, SDK authentication/open or automatic window launch from that rejection.
Unknown upstream outcomes retain the unconfirmed-result message. Repair behavior
is unchanged. Full regression and actual provider success are not inferred from
these focused checks.

Native R7 at8c647f5 stopped honestly at the existing content-based format gate:
the edited identity test no longer qualified for its unchanged-legacy formatting
baseline. The entire touched test file was formatted with the pinned tool, with
no assertion/behavior change and no baseline exception update. Root repeated the
36 identity/session cases successfully (5.66s). R7's failed receipt is retained;
current native CI must be rerun against the formatted revision before a new
credential intake or hosted launch is reported ready.

### R8 current-source verification / second isolated fixture

Frozen sourcea47b35e passed native Python CI (exit0,179.939s), including2346
backend unit cases with zero skips, native custody checks and45 explicit carrier
cases. OpenAPI passed exit0/4.783s and browser contracts exit0/0.215s. The scoped
receipt is `P2-25_AUTH_RECOVERY_R8_EVIDENCE.json`; it explicitly excludes full
regression, hosted-provider and load/deployment acceptance. The earlier origin /
migration evidence concerns unchanged SQL/provider inputs; the R6 retry fixture
and R4 full-current failures still require real reruns and remain open.

An initial owned R8 Git checkout encountered the depth limit of inherited shared
object stores. Only that owned checkout's alternate-object reference file was
flattened to existing verified stores under the same native root, without
deleting or changing any source repository. Detached HEAD, clean source and
identical locked dependencies were verified before the passing R8 checks.

The second cache-only operation selected35 inspected reclaimable, nonshared,
immutable regular BuildKit records. Images and volumes were unchanged; the
all-container inventory differed because an independent ephemeral `portal-scan`
was created, started, exited and removed during the operation. Closed Docker
events show no lifecycle action on the shared six runtime services in that
window. No image/container/volume prune was invoked. Free disk rose from
2160861184 to2538610688 bytes, above the unchanged2GiB startup gate; the3GB cache
target was not reached and is not claimed. The native minimized receipt retains
the original inventory difference and its observed explanation.

After source verification and confirmed run1 absence, a new nonce-owned private
intake was created with the same approved Quiltt key through protected SSH stdin.
No Profile was created by intake. The new live carrier uses frozen R8 source and
is building separate test images; its exact resume data is in the ignored current
run journal, with the distinct run2 journal preserved. Current build/startup is
not a hosted connection, cleanup or task-completion claim.

### R8 actual browser recovery / current external-browser handoff

The second six-service carrier reached `register_and_login_required` and owned
loopback forwards were verified. Actual in-app browser navigation to the
deliberately invalid callback (synthetic invalid state/code, no token exchange)
visibly reached `/login?auth=retry`, with the generic recovery message and fixed
sign-in link. Thus the failed iframe navigation now has an observed browser
recovery path. This does not establish the unlogged cause of the original error
or successful registration in the new fixture.

After image builds, free disk fell to797458432 bytes. An exact-ID cache-only
cleanup was performed within this same owned carrier operation after verifying
the common lock belongs to this carrier, builds have finished, and no Profile
intent exists. It selected35 reclaimable, nonshared regular BuildKit records,
including unused mutable cache records. Free disk became3370049536 bytes. Shared
six-service container identities, all image identities and volumes were unchanged;
no image/container/volume prune was invoked. The exact native receipt is
`deployment-records/p225-hosted-r2-postbuild-cache-receipt.json`.

Current resume data identifies the active run2, frozen R8 source, operator pipe
and exact loopback forwarding process. The provider configuration remains disabled
until genuine registration/login, exact enrollment, Owner workspace and arm.
The next human action must occur in a full external browser, not this embedded
preview. Old run1's account was disposable and is gone. No new Profile/session/
bank connection or financial import is claimed at handoff.

The whole-P2-25 Build Kit check was rerun after these changes:13 failed,
0 unreported. CHECK-009(current human-task inventory) and CHECK-013(actual served
application/current browser recovery) pass; whole integration/persona/provider/
direct-key/regression requirements remain incomplete. This is not permission to
ignore the historical direct credential rotation/cleanup hold or existing failed
regressions. No shared deployment, push, merge, Actions or load run occurred.

### Run2 genuine login / Owner setup / external SDK handoff

The maintainer reported registration and login in ordinary Chrome. The active
run2 operator successfully resolved exactly one genuine canonical issuer user and
enrolled that user as tenant_user. In the available authenticated app tab, root
verified the FinCopilot organization, created one Personal workspace named
`Plaid Sandbox P2-25` through the normal Owner UI, and continued without activating
Mock sample records. The fixed `arm` operation returned `connect_ready` with
expected origin PLAID after its durable actor/workspace fence. The current
Accounts page visibly names Plaid via Quiltt and that exact Owner workspace.

Chrome is not exposed to the current browser-control tool (`Browser is not
available: chrome`); inventory exposes only the embedded browser. The hosted SDK
must therefore be opened manually in the maintainer's top-level Chrome tab. No
iframe guard is removed or simulated callback supplied. The exact operator status
still reports zero Profile intents before that handoff, not a bank connection.
Private current/run2 journals retain the actual enrollment/workspace/armed flags,
operator session, source and loopback ports; no actor/external identifiers or
credentials enter this report.

Next: reload `/accounts` in ordinary Chrome, select the authorized organization
and prepared workspace, authorize the Plaid-via-Quiltt Sandbox attempt, connect
only the test bank and use `Set up verified accounts` if it appears. Callback
verification, canonical account discovery and financial import are separate
steps. The operator will verify bound upstream metadata and exact aggregate SQL
evidence afterward; neither user-reported completion nor staged identities alone
prove financial import. The existing bounded run/cleanup, direct hold, full
regression limitations and deferred load testing remain unchanged.

### Maintainer-requested main integration and review publication

The maintainer reported the temporary address unavailable and explicitly requested
GitHub push, main merge and deployment. The bounded run2 operator had ended with
exit0 and its controlled cleanup. Its exact owned directory, containers and
networks are absent; the exact loopback SSH tunnel was stopped after ownership
validation. Final upstream sub-results were not separately retained outside the
disposed fixture, so no successful bank journey or specific Profile creation /
deletion count is inferred. The prior zero-intent observation remains historical.

Current origin/maine85f16e was merged into this task branch at a7b0bc6, preserving
its documentation-only accepted-P2-39 publication audit. No unrelated worktree was
changed. Delivery authorization is for the existing permanent review/synthetic
application, not P2-25 or Phase2 acceptance or live provider activation. Public
roadmap wording now distinguishes verified safeguards from missing hosted proof.

Pre-release read-only inspection verifies the shared healthy release remains
review-p238-e485daa/schema0053. Aggregate source inventory contains only two
Mock/synthetic bindings with explicit mock origin; no historical Quiltt NULL
binding needs migration interpretation. The0054 default-Mock compatibility was
reviewed, and existing runtime configurations will be preserved. Current-source
complete database/worker/identity/frontend and secret checks are required before
main publication and guarded rollout; old failed checks are not declared green.


## Release R2 full-suite orchestration deadline

Frozen 0ee1e1e passed scanner controls (including fresh-commit false-positive
controls), full Git history scanning, Python CI (2346 native backend unit tests),
frontend quality/types and 553 tests, and generated OpenAPI/client checks.
The full PostgreSQL current process exceeded its 900-second whole-suite deadline;
the backend carrier exited1 after1024 seconds without a final JUnit report. This
is preserved as a failed/incomplete check, not passing regression evidence.
Native collection against that frozen source found911 integration cases in8.04s,
versus the historical519-case budget comment. Only the complete current-suite
process budget is raised to1800s, matching the existing full-worker carrier.
Task-checks remains900s and other profiles600s; SQL, lock, pool, per-task limits,
assertions and required coverage are unchanged. A fresh frozen release rerun is
required, including real broker and authenticated browser regressions. Load tests
remain deferred. No permanent deployment has occurred at this point.


## Release R3/R4 failures and atomic reset repair

Frozen0e6cb9c repeated complete static/unit/frontend/history checks successfully.
R3 current failed after68 passed in157.77s: initial analytics insight publication
raised transient SQLSTATE57014 under the unchanged1500ms service limit, before
any removed/corrected branch. All three exact parameters then passed focused
pytest in57.86s. The diagnostic carrier correctly refused its unrelated full
104-case origin-profile cardinality; this is not full-carrier passing evidence.
R4 reused hashed/source-identical R3 static receipts and retried complete database
regression once. It reached749 passed/67 skipped and failed family24mo reset in
1778.76s (carrier1817.804s). Earlier analytics and8-way import cases passed, but
this remains a failed/incomplete complete regression, not a green release.

The actual513-transaction family fixture passed alone in41.72s with unchanged
1500ms SQL limit. Closed timing instrumentation measured a reset batch at1.463s
and finalizer at0.1309s. The historical full-run inner SQL context was not retained;
no claim is made that P2-25 origin checks caused the failure. The measured batch
has insufficient headroom as Phase2 adds per-row derived cleanup. Forward-only
migrationp225_0055 changes only the existing private leaf's fixed transaction
chunk128→32. Exact single-needle validation fails closed on an unexpected body;
function identity/owner/ACL/guards, every later wrapper, complete dataset scope,
outer savepoint and deferred no-partial-commit marker remain unchanged. Previously
applied migrations are sealed. Existing real partial-commit/finalizer-rollback
checks retain their datasets; all six24mo personas remain required, and now also
assert SHOWstatement_timeout=1500ms. Private leaf access remains denied.

Only the aggregate complete-current process allowance becomes2400s (the first818
cases already took1778s); runner lifetime2700s and backend parent3600s cover the
remaining golden/restore profiles. Task-checks900s, workers1800s, other backend
profiles600s, SQL/lock/pool/per-task limits, test assertions, mandatory case lists
and hosted Actions job45-minute hard cap are unchanged. No workflow is manually
dispatched, no load test/VM resize/provider activation is added. A new frozen source
needs real reset, full regression and migration/recovery proof before publication.


### Coordinated R5 stop before database execution

Independent review of e2df087 found five head-sensitive integration fixtures still
pinned to0054. R5 scanner controls/history passed; the wrapper was stopped during
its static Python stage, before backend, runtime or migration execution. Its
existing static child is allowed to finish under the retained verification lock;
R5 is incomplete and not passing release evidence. The five fixtures now explicitly
accept0055 because it owns only the unrelated private demo-reset leaf. Unknown
future heads still fail closed; exact function/ACL/data fingerprints, original
restoration bodies and all access guards are unchanged. A new frozen R6 source
will run the complete canonical checks. No user data or deployed source changed.


## R6 pool-admission evidence and scoped test-caller correction

Frozend98c1c0 passed current secret controls/history, Python CI,553 frontend tests,
types/lint and generated API checks. Real current regression failed again at the
historical eight-caller finance test:333 passed,9 skipped,1 failed in723.06s
(carrier907.743s). SQLAlchemy QueuePool(size3,overflow0,checkout0.50s) refused a
caller before verified tenant context entry. This is not a SQL statement failure
and is not passing regression evidence. Actual0055 metadata was observed in the
nonce-owned test database: bound32 and direct private-leaf execution denied.

The idempotency test still launches eight logical callers and retains every
original same-ID/revision1/distinct-namespace/single-version assertion. A new
TEST-ONLY helper permits at most three exact QueuePoolTimeout admission attempts,
with50/100ms backoff only after the failed context fully rolls back/closes and
only before it yields. Domain/SQL/auth/consent/assertion/cancellation/subclass and
post-entry/commit errors are never retried. TaskGroup waits for/cancels every
sibling before ledger teardown; the old gather-first-error path left siblings
running during cleanup. Runtime/API/SQL/pool settings are untouched. This is a
clarified bounded caller-retry/idempotency check, not a production pool-capacity
fix or proof of automatic HTTP mutation retry/503 behavior. Some bare later-route
pool errors can still reach generic500; HTTP overload handling remains a visible
separate follow-up, not a claimed repair or throughput guarantee.

The22 focused helper unit cases passed on Windows (root1.03s, no skips), covering
exact pre-entry cleanup ordering, body/exit replay denial, fixed exhaustion and
cancellation. Independent source review found no assertion/replay relaxation.
Changing the legacy finance test requires its existing formatting debt to be
formatted under the unchanged content-based CI rule. AST comparison verifies all
other test definitions and every original financial assertion are identical;
functional changes are the one helper import, admission-only wrapper and eight
TaskGroup writers. No formatting baseline exception/threshold was added.

New frozen R7 first runs an explicitly separate nine-case real PostgreSQL fix
selection (eight-caller idempotency, both atomic-reset guards, all six24mo personas)
with an exact XML oracle and owned cleanup. Its receipt explicitly cannot satisfy
any canonical full profile. Complete current/golden/migration/recovery, full real
broker task checks and identity/browser checks remain required afterwards. Prior
failures and deferred load/provider acceptance remain unchanged.


## R8 verified Current / bounded Golden verifier and mixed-revision evidence

Frozen841a60d passed2368 native Python units,553 frontend tests and all static/
secret/generated-contract checks. The nine targeted real fix cases passed207.99s
(carrier261.751s). Canonical backend-current then passed830 cases with81 explicitly
designated worker-harness skips in1950.81s. Its successful receipt/XML were verified
against the clean frozen841 checkout and remain immutable/source-bound there.
R8 nevertheless failed the following Golden profile: first10000 import counters
passed, then restricted financial_fingerprint query250 timed out at SQL1500ms
(test443.89s). It is a failed aggregate, never a passing complete R8 claim.

Only the read-only Golden verifier is adapted:50-row UUID-keyset pages,201-page
integer bound, explicit tenant from the verified context, same RLS/reconciliation/
version join and all20 original assertion ASTs exactly unchanged. All10000 records,
both replays, original IDs, revisions, events and exact money remain mandatory.
Golden whole-process allowance1200s covers both replays and extra observation
roundtrips; individual SQL/lock/pool limits and the Current path stay unchanged.
A canonical isolated --golden-checks selector allows actual strict Golden exports;
it does not substitute for Current. Hosted Actions hard job limits stay unchanged.

Independent subagents confirm relevant-input evidence reuse is legitimate here.
The new verification matrix must keep Current bound841 and validate its original
receipt only against that frozen checkout. Exact Git diff restricts changes to
this ignored Golden verifier, Golden-only harness additions and these two reports.
AST normalization proves the default/non-Golden harness path identical; all
application/build/dependency/migration/client/current-test/fixture/evaluation and
validator bytes remain unchanged, with production input fingerprints compared.
No old receipt is relabeled or accepted at newHEAD by weakening the standard tool.
New Golden, migration/recovery, complete worker and identity/browser checks run on
the new frozen test source and get their actual own receipts. The final report
must identify the mixed revision matrix, not claim a one-commit complete rerun.
All financial/authorization gates remain required; P2-25 and Phase2 are not accepted.

R7's targeted launcher stopped before any database execution because parent/child
log names collided. The corrected private R8 child uses a distinct carrier log;
R7 failure remains preserved and all identical-source static reuse is hash-checked.
The earlier prefix count is817 (749passed+67skipped+1failed), correcting the prior
818 wording without changing any budget or test evidence. Load stays deferred.


### R9 Golden finding / exact paired read

R9 current-input equivalence and unchanged API/web production fingerprints passed;
current receipt stays841. New2368 native units,553 frontend and all quality/secret/
generated checks passed. Golden50 still failed the SAME verification join (SQL
QueryCanceled at financial_fingerprint,424.33s); no successful Golden claim.
Smaller LIMIT alone did not resolve the restricted join plan. The verifier now
uses the established demo-oracle pattern: a bounded50-header UUID-keyset RLS read
with tenant/workspace/reconciliation_current, followed by a same-transaction RLS
read of exact(id,revision) pairs with explicit source/tenant and ID-index locality.
No version LIMIT can hide duplicate rows. Cardinality, pair uniqueness and exact
pair-set checks reconstruct the original seven-field rows in header order. The
original20 assertions and both10000-record replays remain unchanged; five extra
per-page checks strengthen completeness. Closed stage/page/SQL diagnostics retain
no raw query values. No application, SQL/lock/pool limit, migration, test source
fixture, volume, oracle or whole-profile1200s allowance changes.

R10 explicitly reuses only the independently validated unchanged Current841
receipt. Compatibility now also proves Golden's other module control flow,
10000 fixture size/two-replay loop and post-read fingerprint/money/event suffix
unchanged, with all original20 asserts retained plus exactly five additions.
Changed Golden and every remaining required profile need actual new receipts.


### Actual code-progress publication / R10-R13 findings

Published main/runtime6fe9385, review-p225-progress-6fe9385, schema p225_0055. See
[publication](../../review-environment/P2-25_PROGRESS_PUBLICATION.md) and its public
minimized receipt for exact mixed-source regression and actual rollout proof.
P2-25 remains in_progress; no provider/task/phase acceptance is inferred.

R10 Golden passed667.90s (both actual10000 imports/replays); clean/recovery/privacy
restore passed. R10 workers failed one recurring-history setup request,484pass;
FinancialConflict did not identify its SQLSTATE, so no cause is claimed. The
unchanged exact diagnostic passed1case65.23s, all130 reviews retained; its only
closed23514 was the expected partial-reset rejection. One bounded unchanged-source
canonical retry then passed485worker cases/zero skips, carrier1581.256s. Original
R10 failed evidence remains retained; an unreproduced setup conflict is a follow-up.

R11 identity refused before resources at its unchanged2GiB disk guard. Exactly15
superseded ignored native Next build outputs were removed under existing locks,
verified ownership/process/mount and Docker-inventory guards, preserving all
source/Git/dependencies/data/images/containers/volumes. Free space increased from
1379217408 to4135297024 bytes; no broad pruning, resizing or lowered floor.

R12 exposed a stale browser assertion: document callback replay expected401,
whereas the already unit-tested recovery contract is303 fixed/login?auth=retry
ending200; fetch remains401. Browser-only6fe9385 now verifies the real303 hop,
exact destination/no-store/no-referrer, recovery text, unchanged principal,
generation/CSRF/session cookie, removed login cookie and genuine fetch401.
Independent source review confirmed contract alignment; Windows syntax and20
contract cases passed. Native R13 full identity434.902s and frontend181.235s pass.
No runtime contract changed in this oracle repair. Whole-module exact replacement
and three-root image-input equivalence preserve Current841 and DB/worker210 receipts
at their original sources; they were never rebound to6fe. All16 native matrix
stages pass, including new full-history secret scan; earlier failed matrices stay
failed. This is not a one-source full-rerun claim.

Actual encrypted consistent backup/isolated restore preceded0053->0055. An initial
rollout gateway health failure was forward-resumed only after all six approved
services, expected sealed head, original recovery/data/security and exact reset
leaf OID/owner/ACL/body-except128->32 were verified. The original post-deploy suffix
was preserved by AST comparison. Actual private/public HTTPS browser checks,
owned-probe cleanup, source-bound schedules and healthy markers then passed.
No SQL/pool/task limits or scanner thresholds were raised. Current provider,
privacy and worker processing stay disabled; load remains deferred.

Automatic Actions run49256668827 remains a separate failing CI result: quality
passed, hosted identity passed, frontend preview failed, and API-image audit
failed exit2 at the unchanged high threshold. Neither current CI nor image audit
is reported passing; retain this follow-up with the conditional P0-14 posture.
The first external registration's original upstream cause and actual mediated
bank journey/cleanup uncertainties remain unproven; this code publication makes
no bank-connection success or temporary-user migration claim.


### Maintainer-authorized shared review registration activation

On2026-12-14 the maintainer authorized enabling registration for checking on the
existing portal. [Operational evidence](../../review-environment/REVIEW_REGISTRATION_ACTIVATION.md)
records the one-field live realm change and protected seed update, exact equality
of all other realm fields, normal HTTPS signup form200 and its genuine credential
fields. No user was created/submitted, no membership assigned, and no provider,
SMTP/capture, recovery or application deployment activated. The existing scheduled
operation lock was respected; the first nonblocking attempt made no change while
another scheduled operation owned it. A bounded subsequent acquisition succeeded.
P2-25 remains in_progress, P2-41 partial/P2-42 pending; this is not their completion.
Documentation impact: created the scoped activation/rollback/handoff record and
updated the deployment runbook; canonical default-off source remains unchanged.
Latest hostedCI56 is separately failed (backend maximum24mo small_business case,
frontend preview and API-image audit); retained native success does not waive or
relabel those actual failures. Load testing remains deferred.


### Nearest-plan continuation evidence (2026-12-14)

See [the source-bound continuation record](CONTINUATION_BATCH_2026-12-14.md) for
CI58/59, the strictly reviewed dual SDK revision integrity pin and failed managed
runs4/5. CI59 passed quality, PostgreSQL/worker and hosted identity/browser at
71eefd0; security retained0Critical/64High and a failed aggregate gate. Managed
run5 opened the genuine Quiltt modal but BFF expiry interrupted bank selection.
Its one owned Profile was reconciled, sessions cleared, deletion and GET404
confirmed; exact fixture resources were removed. No connected-bank/import pass
is claimed. Default cleanup transport now uses the same verified-TLS HTTP stack,
with no retries/redirects/proxy fallback or ownership/version relaxation.

Alex's exact enabled canonical review identity received one explicit tenant_user
membership in fincopilot under the protected operation lock/transaction. There
were and remain zero financial memberships or platform grants; no automatic
workspace/consent/source authority was created. No other identity/account field
changed. P2-40/41/42 are in_progress candidates on the isolated stand, not active
shared registration/enrollment/recovery features. No current-candidate deployment
or phase acceptance is implied.

## Explicit canonical-import carrier candidate

Account discovery is metadata, not canonical financial import. The candidate now adds a clearly labelled fixture-only authenticated action page and separate fixed private executor, rather than silently changing discovery or claiming a worker ran. Genuine BFF/CSRF/session/current Owner proof schedules exactly the owned source and reads/commits balances; the existing restricted worker executes canonical transaction pages through SyncRuntime with exact Profile/inventory/origin/consent fences. No product/default route, broker service, broader SQL grants or provider mutation is introduced. Source/code paths, keys, actor/tenant/workspace/binding and two request IDs are server-pinned; browser bodies cannot choose them.

New isolated helper bootstrap preserves privacy initialization/CLI logging and original resource limits. Worker login is created before migrations, one actual worker principal is enrolled, and its independent password is held only privately. Old three-field/new UUID-only four-field recovery metadata are supported. Unknown process recovery is cleanup-only; an existing fixed sync_run prevents implicit balance reacquisition. Descriptor custody rejects links and changes during read. Cleanup revokes source/principal, clears escrow and stops the API before upstream Profile deletion; uncertain outcomes retain private recovery state.

134 focused local cases/32 subtests, Ruff/compile and independent bounded source review pass. The two new real PostgreSQL/BFF/worker scenarios are collected, not executed yet; only their upstream HTTPS is simulated. Exact new IDs are included in the focused36-case Quiltt-origin profile and full mandatory inventory. The module is copied/hashed only in the backend test image; it enters no product runtime image by that COPY. Native provider/initial import, direct transport and remaining QMF evidence are not claimed. The next action is actual restricted SQL verification before creating another owned vendor Profile.

### Actual restricted import verification — source15b4b0f

The candidate paragraph above records the earlier unexecuted checkpoint. At
`15b4b0ffbc05dbbf3f911dcc0ee8b11ecca47671`, actual Linux invocation
`.venv/bin/python scripts/verify-backend.py --isolated-only --quiltt-origin-checks --evidence-dir /srv/fincopilot/deployment-records/p225-pipeline-15b4b0f-r2`
returns0: **106passed/zero skips,114.80s**, including all36mandatory origin/import
identities and70existing connector/account/lifecycle cases. The source-bound
export was revalidated using the current strict validator. The two new cases
execute genuine signed test identity/BFF, current Owner scope, restricted worker
login and canonical database writes with only upstream HTTPS mocked. Exact Money,
balance uncertainty, duplicate delivery/re-read idempotency, actor/CSRF/scope
denials and consent revoked during fetch before commit all pass. Stopped isolated
PostgreSQL yields sanitized readiness503/liveness200; exact test resources are
removed. This is internal integration evidence, not a hosted bank connection.

The earlier b69ff9d run stopped after34passes on a test-only `tuple(...).one()`
mistake after the first real canonical write;2f79ad3 corrects that row extraction.
The first15b4b0f invocation stopped before tests because the operator's checkout
umask made that one public tracked test file unreadable to the non-root image.
After exact Git-blob/mode verification, only that file was restored to0644 and
the rerun above passed. Neither failed attempt is relabelled as successful.
Actual hosted Plaid-through-Quiltt selection/import/owned cleanup remains next;
direct Plaid remains maintainer-deferred. No shared deployment or timeout change.

### Managed run6: genuine application setup, SDK drift before acquisition

At15b4b0f a new owned loopback-only fixture, genuine Chrome incognito signup,
normal signed BFF callback, fixed explicit customer enrollment and UI-created
one empty Personal workspace all succeed. After durable arm, a fresh ordinary
same-subject SSO login and current organization/workspace selection precede the
single explicit Plaid-through-Quiltt action. Chrome rejects the current vendor
script for SRI mismatch; its native Console-computed SHA384 matches an independently
fetched normal-TLS/no-redirect64270-byte body. No Profile intent exists (count0),
no vendor session/bank selection/import success is asserted, and no blind retry
is made.

The exact comparison to the previous reviewed body proves only the40-byte vendor
revision changed; the32421-byte prefix and31809-byte suffix are identical, with
no storage-surface change. The current pin candidate retains exactly two reviewed
hashes (previous/current), removing the oldest. No fallback/CSP/lifetime/permission
change is introduced.23 SDK/panel tests pass; actual new-body browser load and
hosted bank/import still need execution. [Audit](../../../providers/QUILTT_CONNECTOR_SDK_AUDIT.md)
and [closed comparison](../../../providers/QUILTT_SDK_REVISION_DRIFT_RUN6.json)
retain the asset evidence separately from provider capability.

Owned cleanup returns0/clean. The exact run directory and test containers are
verified absent, the private browser window and exact loopback tunnel are closed,
and all six shared review services remain healthy. This is a failed pre-acquisition
managed run, not a successful bank connection. Load/direct Plaid remain deferred.

### Later owned startup and managed run9

At2c5edf5, run7 failed before the issuer catalogue; the original generic parent
handler did not preserve its cause. Its owned resources were removed, with no
browser/acquisition enabled. A separate noninteractive run8 startup diagnostic
at that same source returned0, reached the genuine issuer catalogue/login-ready
handoff and removed its resources. It did not run a bank journey and does not
establish run7's cause. The subsequent bbdbb9f parent diagnostic retains only
fixed exception types/repository source locations; messages, secrets and raw
paths remain excluded.31 focused parent/import-carrier tests pass with3existing
Windows POSIX-only skips,11subtests; production API/web fingerprints are unchanged.

Actual run9 atbbdbb9f successfully loads the reviewed SDK pair in private full
Chrome, mints its one owned Quiltt Profile/session and opens genuine Plaid
Sandbox. Continue-without-phone → First Platypus Bank(non-OAuth) → the official
public user_good/pass_good test login reaches the14synthetic-account screen.
The ordinary BFF expires before final continuation/callback; no verified backend
inventory, canonical import or second-read provider result is claimed. The
unchanged five-minute lifetimes are not extended and the expired attempt is not
resumed by a fresh login.

The first owned cleanup retains pending after its one deletion attempt. Actual
restricted SQL proves unresolved session escrow0; a subsequent exact owned
metadata GET returns404 without sending another DELETE. The operator is stopped
with its private recovery state retained. Existing cleanup-only recovery
`scripts/verify-tenant-identity.py --quiltt-hosted-cleanup <exact-private-run>`
atbbdbb9f returns0/clean and reconciles absence. Exact run directory/containers
are then verified absent; the private Chrome window and exact tunnel are closed,
and six shared review services remain healthy. The initial pending result is
preserved; no inferred original DELETE response or direct-Plaid erasure is stated.

This exposes a bounded carrier retry defect: cleanup unnecessarily executes into
an already stopped API before checking its already empty escrow. The compatible
repair first reads the same exact configuration-scoped predicate, skips execution
only for confirmed0, retains at most3drains, stops API and rechecks before Profile
cleanup. Unknown/nonzero/uncertain results remain pending with no Profile call;
known-creation404 reconciles without repeating DELETE.97 focused cleanup cases/
39subtests pass; independent bounded source review finds no concrete defect.
The repaired lifecycle still requires its actual next managed run.

### Managed run11: verified connection, import-page failure, confirmed cleanup

At e73f782 the isolated issuer is awaited before API/web/gateway startup. This
actual run reaches ready without changing individual health deadlines, service
resource caps or SQL limits; it does not prove the cause of prior intermittent
startup failures. Genuine private Chrome registration, explicit enrollment, one
empty owned workspace and ordinary fresh SSO precede the single connector action.
Plaid Sandbox First Platypus Bank with its public test login completes all14
accounts and the genuine callback. Backend origin/inventory verification and the
normal **Set up verified accounts** action create14 canonical account metadata
records. This proves connection/discovery, not transaction import.

The fixed600-second import descriptor is prepared once. The web gateway serves
the fixture-only helper path as Next404 because this private prefix has no web
proxy. The operator temporarily switches only the owned Windows loopback tunnel
to the existing isolated Caddy API listener8081, retaining localhost13000 browser
origin, genuine cookies, current selected tenant and all authorization checks.
The authenticated helper GET then returns sanitized500. No initial/replay import
action runs; transaction/balance import and idempotent second read are unverified.
No descriptor, session or connector lifetime is extended. The new regression
exercises actual cookie-only HTML/JS navigation against PostgreSQL rather than
mocking page_guard; its native execution is still pending at this checkpoint.

Cleanup first preserves pending after its one delete attempt. A read-only exact
owned Profile GET returns404 with Sandbox environment verification; subsequent
cleanup returns clean/exit0 without repeating DELETE. This actually exercises the
repaired stopped-API retry path. The exact private run directory and owned
containers are absent, the owned tunnel/private Chrome window are closed, and
all six shared review services remain healthy. No vendor mutation response is
inferred from absence. Direct Plaid/load remain deferred; no portal deployment.

The new cookie-only helper regression is subsequently executed at
f6100878c61a6900bfc6faeb0792164c3fdbab3a: actual isolated origin profile106passes,
zero skips,115.11s; carrier exit0/168.01s. It includes real unauthenticated and
foreign-actor HTML/JS denials and successful genuine-owner navigation with no
provider calls. This does not reproduce or explain the managed500. The separate
fixture-only exact-prefix gateway overlay fixes the confirmed Next404 routing
gap;79 local parent/carrier/startup tests pass (3 existing Windows POSIX skips,
13subtests), with independent bounded source review and no product gateway,
port, network, resource, SQL or authorization change.

The helper now retains only a private fixed failure category, a closed SQLSTATE
allowlist (otherwise null) and up to4 integer source lines from this module.
No exception text, model input, query/parameters, credential, financial value,
identifier, URL or arbitrary class name is emitted. HTML/JS still fail500 on
unexpected errors; actions/status still fail503 and expected HTTP/ImportUnavailable
denials are unchanged. Diagnostics cannot enable acquisition or retry it. Root
combined checks pass177cases/52subtests with3existing Windows POSIX skips;
Ruff/format and repository syntax/hygiene pass (1367text files). Actual managed
failure classification and the new gateway overlay require the next owned run.

### Reconciled missing initial lifecycle producer

Source inspection confirms a concrete prerequisite gap independent of the
remaining managed500 diagnosis: initial `SandboxConnector.complete` verifies real
Connection status/at but stores only inventory/origin; account discovery creates
no lifecycle observation. `lifecycle_require_acquisition` correctly denies a new
Quiltt source without that observation. The previous integration setup manually
called `lifecycle_observe('SYNCED',NULL)`, masking the absent producer. The repaired
test instead exercises the existing authenticated Owner check endpoint before
the helper/import, with only upstream HTTP mocked. No fabricated status, new
grant/migration, acquisition-gate bypass or timeout increase is proposed.

The compatible candidate extends that existing explicit check to an installed
matching Quiltt Sandbox source. Server-only current Profile/Connection metadata
is pinned to one Owner, tenant, consent, configuration, profile, binding and whole
inventory; fresh pre-read/meter/pre-commit proof and lifecycle CAS persist only
the real raw status and nullable provider timestamp. No browser session, bank
refresh, financial import, source authorization, history or enrichment is created
by checking connectivity. The UI exposes the existing button only with the
matching installed capability. Six focused UI cases and lint/type checks pass.
Two new exact SQL negative identities are mandatory in both focused and full
evidence inventories (38 focused identities);38 validator/export cases with
231subtests pass. Actual producer/RLS/consent-loss/cleanup evidence is pending.

Independent source review finds that visible RLS row counts cannot prove complete
Profile cardinality: revoking consent on a second workspace can hide its scope
while leaving it globally bound. The candidate therefore adds additive0059
`app.profile_single_source(context,workspace,binding)`. It invokes the existing
current-Owner/consent/configuration resolver and, under its context lock, checks
complete unfiltered single-scope/single-binding cardinality and exact source pins.
It returns only a boolean, revokes PUBLIC execution and grants only scoped
execution to the existing application role; no SELECT grant or RLS policy changes.
The earlier no-migration candidate above is superseded by this concrete review
repair, not relabelled as already proved. No stored financial data is rewritten.
Although the old code does not call the new function, readiness requires an exact
packaged schema head. An image-only rollback across0059 is therefore not proved
compatible. Use a verified forward repair at the current head or consistent
protected restore with its matching source; do not improvise a downgrade or
weaken readiness checks.

An actual workflow-based hidden-secondary-scope negative is added alongside the
two metadata-read transition negatives;39 exact origin identities are mandatory.
The unchanged financial DDL/ACL fingerprint oracles now recognize0059 as an
additive unrelated head; their body/hash assertions are preserved. Actual clean,
upgrade/restore, restricted-role execution and hosted connection/import evidence
for this revised source remain pending.

Frozen core ece6e912bd0d3587f90b426debf9735456a9f1bc and the dedicated orchestration
unit follow-up pass root combined247 Python cases/283subtests, with3 existing
Windows POSIX-only skips. The20 new status units plus12 existing lifecycle units
exercise actual metering context, separate source transactions, exact remote
identity/inventory/origin, unknown/null, pre-read and post-read authority loss,
false CAS and pre-commit proof change. API schema export matches the unchanged
generated client; six connection-panel tests, ESLint/type and Linux-targeted
MyPy pass. Independent core review closes the concrete hidden-scope source
finding, while retaining actual PostgreSQL as mandatory pending evidence.

### Actual producer, migration and restore verification at39f1a3f

At39f1a3f269c8831de39e2a082a14d26619f6decd, actual command
`.venv/bin/python scripts/verify-backend.py --isolated-only --quiltt-origin-checks --evidence-dir /srv/fincopilot/deployment-records/p225-status-39f1a3f-r1-origin`
returns0:109passed/zero skips in121.56s (whole stage396.44s). The strict
sanitized inventory contains all39 mandatory origin identities. Actual restricted
PostgreSQL exercises the genuine Owner status endpoint, metadata-read consent
revocation/disconnect races, and the RLS-hidden second-scope negative. Serving
the authenticated helper HTML/JavaScript and canonical import/replay use real
database state; upstream HTTP responses in this profile remain controlled test
responses, not hosted-provider proof.

The same source command with `--migration-checks --evidence-dir
/srv/fincopilot/deployment-records/p225-status-39f1a3f-r1-migrations` returns0
(284.05s whole stage). Clean creation, demo recovery and privacy restore each
pass their actual case. Protected nonempty0006 dump/restore then0059
upgrade/idempotent replay preserves stable IDs, source facts, history, nullable
values, exact currency totals and RLS/ACL. Membership/management/presentation
and privacy restore checks pass. Stopped-database readiness503/liveness200 and
owned resource cleanup pass. Protected status receipt
`p225-status-39f1a3f-r1.status.json` records both stage exits0/complete true.

Laterd762cf77aaac1f2b2841bb766acb0372153b9264 changes only P2-42 browser test
helpers/tests and these execution reports relative to39f1a3f. The actual database
evidence remains pinned to39f1a3f; it is not renamed as an exact later-source run.

### Owned hosted run12 atd762cf7: gateway verified, bank flow expired, clean

The first startup refuses insufficient free disk before creating synthetic.env,
containers or an upstream Profile (1895MiB, unchanged2GiB floor). Read-only
inventory confirms the same prepared intake and no resources. Under the existing
verification and review-operation locks, two exact unused/unshared/immutable
leaf build-cache records are removed; a mutable candidate is preserved. A prior
targeted parent-cache attempt removes nothing and is not counted. Free disk is
2264MiB afterwards; image/container/volume inventories remain identical at the
asserted checkpoints. No image, volume, data, backup, runtime or threshold is
changed. Only that same source-pinned prepared intake is retried, with no extra
nonce, Profile or credential intake. Private cache receipts preserve details.

Sequential startup passes. Real loopback web/login return200 and the fixture
helper returns401 before authentication, confirming the exact-prefix gateway
repair rather than the previous Next404. Genuine captured synthetic signup,
ordinary SSO, explicit tenant admission and one empty Personal workspace pass.
No demo is activated. The explicitly authorized Plaid-through-Quiltt flow loads
with the reviewed SDK integrity pair and reaches the real Plaid Sandbox bank
selection. While searching First Platypus Bank, the unchanged300-second session
expires and the application returns its login page. There is no verified bank
callback/account discovery, import descriptor, import action or replay in run12.
The attempt/session is not renewed or extended. This is failed hosted evidence,
not a successful provider test or a diagnosed import failure.

Owned cleanup retains pending after one DELETE attempt. A separate exact-Profile
GET verifies Sandbox and404. Subsequent cleanup returns clean/exit0 without
repeating DELETE; the mutation's original HTTP outcome is not inferred. The
exact run directory and owned containers are absent, only the owned incognito
window/tunnel are closed, and all six permanent review services remain healthy.
Source status/migration tests above pass independently; a fresh bounded hosted
flow still must complete bank selection, real status observation, nonempty
canonical import and unchanged second read before P2-25 closure. Direct Plaid,
load tests, feature-to-main merge and permanent deployment remain outside this
checkpoint.

### Hosted run 13 — partial managed import

On the isolated VM at d762cf77aaac1f2b2841bb766acb0372153b9264, the owned
`scripts/verify-tenant-identity.py --quiltt-hosted-run-dir <owned-run>` carrier
completed genuine registration, explicit enrollment, one empty Personal workspace
and normal fresh login. The same Plaid Sandbox attempt through Quiltt first
returned unconfirmed. Status then allowed verification of the same attempt.
The backend verified 14 account identities and the Owner configured them.
Check provider status changed unknown to active with acquisition enabled.
The normal fixture web gateway then served the authenticated import UI.
This did not reproduce run 11's 500 or establish its historical cause.

The single prepare_import and browser initial action returned scheduled with
14 balance observations. execute_import returned operation_unconfirmed.
Browser status and a read-only, synthetic-instance-guarded sync_work query
confirmed 11 pages, 275 accepted, 275 created, 275 canonical records, zero
issues, active and unleased, one temporary failure and incomplete coverage.
The precise upstream, transport or database cause remains unknown. No second
acquisition, full history, unchanged replay or broker delivery is claimed.
Cleanup initially remained pending. An independent Sandbox check saw HTTP 410
after the one deletion attempt. The normal reconciliation subsequently
returned clean (carrier exit 0), which requires observed absence for a known
Profile. Exact directory and container absence, closure of the owned browser
and tunnel, and six healthy shared services were verified.

At cc4f4d1, the isolated helper now requires the balance commit to succeed
before a completed worker run can establish the baseline or certify replay.
Two regressions reproduced the false positives before repair. With API and
domain sources on PYTHONPATH, `python -X utf8 -m pytest tests/repository/test_quiltt_hosted_import.py -q --tb=short`
passed 64 cases. This change postdates the hosted run. No product schema,
provider permissions, permanent deployment or direct Plaid change follows.

The subsequent fixture-only change permits one delayed retry of an explicit
SyncTemporaryFailure within the same delivery, rechecking the immutable
descriptor and expiry before each claim. Failed calls count toward the same
20 acquisition attempts and 120 seconds. Unknown errors and the separate
duplicate-idle check are never retried. Five of nine added cases reproduced
failures before repair. The same pytest command now passes 73 tests, with
Ruff check and format passing. A fresh hosted run is required to verify
completion and a duplicate-free second read. P2-25 remains in progress.

## Hosted runs 14 and 15 and replay criteria

Both used 3f29de5 on the isolated synthetic VM with
`scripts/verify-tenant-identity.py --quiltt-hosted-run-dir <owned-directory>`.
Run 14 stopped before connection because the API account could not read the
tracked helper checked out with mode 0600. Its resources were removed. After
correcting only that public source file, run 15 reached login, no automatic
membership, explicit enrollment, Owner workspace without demo, fresh login
and the First Platypus Bank form via Quiltt. Browser control failed during
form submission and took 299 seconds to reconnect. The attempt window
elapsed. No callback, account selection, import or repeat is certified.
Cleanup went pending, exact Sandbox GET returned 404 for the known Profile,
then reconciliation finished clean with exit 0. The private run directory,
containers, incognito window and loopback tunnel were removed. All six
review services were healthy. No unknown mutation was repeated.

At 8cc890e the isolated receipt now requires two committed balance reads,
two clean exhausted positive reads with equal accepted counts, stable
first-pass counters, unchanged canonical fingerprint and zero new records
on replay. Eight of ten new regressions failed before repair and all 83
import cases passed after repair. A follow-up adds a read-mode preflight
before mounting the helper. See the continuation report for combined checks.
The existing 20 attempts at 25 rows each give an upper bound of 500 rows,
or 475 with one temporary failure. The total source size is unknown.
P2-25 remains in progress. The mediated path cannot certify direct Plaid.

## 2026-12-15 · mediated verification deferred

[Review publication](../../review-environment/P2-25_P2-42_PROGRESS_D1E522D.md)
does not certify the provider. The maintainer deferred manual confirmation
of the test institution. No additional connection was started for this check.
R13 remains partial (14 balances and 275 transactions), and R15 did not
complete the bank form. Prior cleanup stands. Resume with an owned synthetic
connection, prove exhaustion on both reads, unchanged replay and cleanup.
Direct Plaid remains deferred. Status remains in_progress.
Cleanup here covers the mediated runs alone. The earlier direct Item
removal is still unconfirmed and new direct Items remain on hold.

## 2026-12-15 · managed Plaid through Quiltt verified for one synthetic journey

Branch codex/p2-25-plaid-integration from 7fb196b, p225-plaid worktree.
The maintainer resumed the manual hosted step, then explicitly retained the
direct-route deferral. Status **in_progress** for full P2-25. This replaces
the earlier manual hold for this managed scenario alone.

R16 at 7fb196b reached the owned browser with zero profile intents. The
CDN body no longer matched either reviewed digest. The only change in
64,270 bytes was the embedded revision. [SDK audit](../../../providers/QUILTT_CONNECTOR_SDK_AUDIT.md)
records the exact check and rollback. cc96d89 rotates the two-entry
integrity list, with unchanged CSP and no bypass. Chrome surface check
passed. No schema, environment, provider permission or portal change.

[R17 reduced evidence](P2-25_MEDIATED_R17_EVIDENCE.json) at cc96d89.
Both isolated Linux runs used
`.venv/bin/python scripts/verify-tenant-identity.py --quiltt-hosted-run-dir <owned-directory>`
with a private command pipe, and both exited 0 after cleanup.

- Genuine synthetic registration, explicit enrollment, one Personal Owner
  workspace without demo and fresh login. The maintainer completed hosted
  test phone verification and reported Student Account. Do not attribute
  this to First Platypus Bank or infer a specific institution.
- The first return did not confirm success. Status and verification of the
  same attempt enabled account setup. Reload connections and Check provider
  status enabled acquisition. Guarded isolated SQL confirmed one binding
  with Plaid origin, two account references and balances for both.
- First read scheduled two balance observations. Two pages yielded 33
  accepted, 33 new and zero issues. The first replay click produced no
  confirmed response. A guarded read showed only one completed run. The
  application required sign-in. After normal SSO, organization/workspace
  selection and a second status check the sole run was still complete.
  The maintainer clicked replay once. Exactly one pending run was observed.
- Second read exhausted two pages with 33 accepted, **zero new**, zero issues.
  The fixture verified two successful balance reads, stable first-pass
  counters and unchanged canonical fingerprint. SQL confirmed two completed
  runs and 33 transactions. Both duplicate deliveries were idle. Execution
  used the restricted database worker entry point. No broker delivery,
  complete historical time range or full product import UX is implied.
- R17 cleanup initially pending. The exact known Sandbox profile returned
  410 after one delete attempt. Normal reconciliation then confirmed absence
  and exited clean without another DELETE. Temporary Chrome, ports, owned
  containers and directory were gone. Six review services remained healthy.

Windows checks exited 0. In apps/web, `vitest run tests/quiltt-sdk.test.ts tests/quiltt-panel.test.tsx`
passed 23 tests. At repository root with project Python and API/domain
source paths, `python -X utf8 -m pytest -q --tb=short tests/repository/test_quiltt_hosted_import.py tests/repository/test_quiltt_hosted_import_carrier.py`
passed 106 tests. The managed scenario supports PLD-02 acquisition and
replay. R13 remains partial for the larger inventory. The private test
page is not a general customer import flow.

The full provider checklist failed six of fifteen checks (003, 009, 010,
011, 012, 015). See [workflow state](../../../../PLAID_PLAN.md).
Retain direct Item reconciliation, credential replacement, same-key
evidence, other persona, recovery UX and remaining delivery/lifecycle
checks. Do not create new direct Items while the old one is unresolved.
No phase acceptance, public deployment or load testing.
