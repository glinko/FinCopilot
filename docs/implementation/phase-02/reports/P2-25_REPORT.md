# P2-25 — Plaid Sandbox integration

## Status and review

Status: in_progress — server foundations verified; actual new-client transaction
flow remains failed/unverified. One owned synthetic diagnostic attempt has unresolved
Item cleanup; new Item creation is held until its exact removal is confirmed. Full
direct and Quiltt application integration is incomplete.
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
