# P1-14 — Balance Synchronization

## Status and source

Status: completed. Continuation selects one task, P1-14; P1-13 was explicitly
accepted by the maintainer on this invocation. Base: `524525c`, branch
`codex/p1-14-balance-sync`. No other active implementation claim; the two existing
untracked transfer artifacts are preserved. No push, Actions or application
deployment is part of this task.

## Audit and baseline

P1-06 account/source proof and P1-08 scoped storage are implemented and accepted;
P1-13 supplies explicit account aliases. Reuse their actual Owner/current consent,
namespace/configuration/generation and full Profile inventory guards. Reuse exact
Money and balance history/RLS/deletion. Adapt the balance DTO and read projection;
add an independent balance authority selection, not the transaction cutover policy.
The existing sync source lock selects transactions and cannot authorize balances
unchanged. Applied migrations remain immutable; append `p114_0022`.

Actual Windows baseline: `.venv/Scripts/python.exe -m pytest -q
tests/backend/unit/test_quiltt_client.py tests/backend/unit/test_provider_contract.py
tests/backend/unit/test_financial_domain.py`: exit0, 87 passed. PostgreSQL evidence
will use the existing isolated synthetic VM harness, without production records.

## Plan and boundaries

Implement a bounded trusted-service balance fetch/commit operation, with a proof
captured before reading and rechecked at persistence; no new public financial write
API, queue consumer or scheduled service activation. Persist bank record time and
precision/source separately from retrieval/recording. Keep missing values unknown,
exact amounts and original values. Confirmed account mapping and an explicit,
revisioned balance source choice control current selection; alternatives are never
summed. Keep history and current source timestamps independent of transaction
coverage. Test real restricted-role SQL and access/consent/generation negatives.

Official references inspected: https://www.quiltt.dev/api/balances and
https://www.quiltt.dev/api-reference/graphql (2026-12-07). Quiltt liability current
is debt-negative; its example limit is negative and available is positive. A
provider record timestamp is not proof of a bank settlement timestamp. No paid
refresh, live vendor experiment or unsupported upstream contract is inferred.

## Documentation and planning

Create the required balance semantics/freshness contract and golden cases. Update
task/spec/report, generated OpenAPI client if response fields change, README and
traceability in scope. P1-26 remains independent; the proposed mandatory denominator
is not approved, so 13 closed steps is a count, not a percent. Phase2/3 planning
items PLAN-02-001/PLAN-03-001 retain their reconciliation gates. P1-15 enrichment
and Phase2 analytics will consume separate bank facts/provenance, not mutate them.

## Implementation and migration

`balance_sync.py` supplies prepare/normalize/commit and the two-transaction bounded
service operation. The protected registry supplies a server-only balance reader;
the shared inventory fence runs before financial reads and checks returned IDs.
Quiltt's fixed Basic query allowlist now includes the selected account/balance
query only. No arbitrary GraphQL, session issuance or remoteData field is added.

Append0022 derives the reviewed static acquisition SQL for the balance capability,
then adds locked account-semantics proof; it does not edit the original0019 guard.
Balances retain source proof/record ID/source/raw exact values and rule, provider
time/precision separately from retrieval and recording. SQL validates the original
to canonical relationship too. Serial/concurrent replays reserve the same scoped
identity; conflicting facts fail, and a failed batch rolls back all rows.

New forced-RLS, SELECT-only source-choice metadata independently records explicit
Owner choices over confirmed account aliases. Both source scopes are checked;
known conflicting ownership, currency/type/workspace mismatch and stale revisions
deny. The invoker balance-history view retains authorized alternatives without
adding them together; current selection and cash summary use record time, not
arrival order. Current metadata changes cannot turn a known business account into
personal cash through an old alias. Unknown bank values remain null. Prior choice
and observation history remain; source choice does not cancel explicit fetchers.

Existing snapshots receive only nullable provenance columns. Updated recovery
assertions compare every predecessor value exactly and separately assert all nine
new fields are present together and null for legacy rows. Unexpected additional
columns or nonnull fabricated metadata still fail. The two touched legacy harness
files are formatted rather than added to a formatting exemption. All preexisting
format-baseline entries and 21 applied migration hashes remain unchanged.

OpenAPI and TypeScript client were regenerated. Native Node24.22.3/pnpm checked
generation and API-client/web types successfully. Windows default Node22 was
rejected by pnpm's engine gate; no engine pin was lowered. A direct generation
check also passed, but the supported Node24 check is the validation evidence.
Default Windows mypy reports existing POSIX-only platform attributes; the Linux
target and actual native Linux gate pass, with no ignores added for these errors.

## Verification history (append-only)

1. d78d11c: native Python exit0,526 units and unchanged repository/format gates.
   Isolated backend exit1 before test execution: PL/pgSQL IF needed parenthesized
   CASE expressions in SQL normalization checks. All nonce resources cleaned.
2. aa3409c: native Python exit0,529 units. Migration itself succeeds, but the old
   whole-row preservation comparison fails on the nine new null columns before
   test execution. This is not evidence of changed original financial values.
3. 3b6c368: adds the explicit null-only additive projection to both supported
   upgrade and protected restore checks, preserves original comparisons and keeps
   private transaction-choice assertions on the migration fixture connection.
   Python exit0,529 units. Backend has253 actual passes,85 omissions:17 new
   balance cases inherited the transaction fixture's broker-only skip. The
   unchanged evidence gate correctly rejects these additional omissions, exit1;
   no passing current profile is claimed. All owned resources are cleaned.
4. The balance tests now reuse actual source/Owner/Sandbox fixtures without a
   transaction-worker dependency. No broker or WorkerConfig is simulated, and
   the accepted68 broker omission list is unchanged. Verified-kind golden cases
   explicitly declare their fictional canonical type; generic DEPOSITORY/other
   observations retain exact originals with unknown canonical amounts instead
   of failing the batch or guessing checking/cash. New SQL checks bound all raw
   values and preserve this distinction. Mandatory profiles will be rerun.
   87ddab7 Python exit0,529 units. Its backend build was explicitly cancelled
   (SIGINT/exit-2) before creating test containers when the final loan rule was
   tightened: generic loan availability/limit remains original-only, with no
   inference of revolving borrowing capacity. The superseded builder finished;
   no orphan builder or test resource remained before the next checkout.
5. ddc6c50 Python exit0,529 units. Backend exit1:30 passed,1 failed. The consent
   test attempted a direct update without the mandated consent revision; immutable
   history correctly rejected the fixture mutation. No consent protection was
   weakened. f13a2e5 changes the test to the real versioned Owner revocation and
   makes invalid multi-account batches exercise post-first-insert rollback, rather
   than merely the duplicate-account input guard. Product source is unchanged.
6. Verified candidate `f13a2e569` (full source revision recorded at closure): native
   Python exit0,529 units; backend-current271 actual passes/68 exact permitted
   broker omissions, all18 new balance cases execute; evidence gate passes.
   Clean creation/idempotence1 pass. Recovery and workers are still pending here.

Private evidence under `/srv/fincopilot/deployment-records/p114-{python,backend,workers}*.log`;
only sanitized summaries enter this report. Original SQL/task/aggregate deadlines,
assertions, nonce cleanup and scanner thresholds remain enforced. No customer
records, live DB reset, paid refresh or provider experiment is performed.

## Historical checkpoint before final verification

Mandatory current SQL/worker/migration evidence and final secret/diff checks remain
pending. No completion or independent phase acceptance is claimed here. Once they
pass without an unresolved question/departure, the ordinary step completion policy
applies. P1-15 is a later invocation; no second task has started.


## Final verified evidence and closure

Closure mode: implementer_verified under STEP_ACCEPTANCE_POLICY. Exact tested
source: `f13a2e569bc3e7a808feaf6ffb8d148557074597`; branch
codex/p1-14-balance-sync, base524525c730e9606abf61fead476441a749a08bf3.
No plan departure, outstanding task question or explicit independent step-review
request remains. Independent phase acceptance is not claimed; P1-26 remains gated.
All earlier failed/cancelled candidates above remain historical evidence.

Final existing-VM native commands, in order, all exit0:

| Check | Command | Actual evidence |
|---|---|---|
| Python | `.venv/bin/python scripts/ci-check.py python` |529 units, zero omissions; lint/mypy/repository/toolchain/format gates pass.99 checked Python files,108 unchanged legacy debt files; all original baseline entries retained. |
| Real PG | `python3 scripts/verify-backend.py --isolated-only` |271 actual current passes,68 exact existing broker omissions; clean1/recovery1, protected0006-to0022 upgrade/idempotence/owner/ACL/IDs/history/nulls/exact currency totals/RLS; source DB unchanged. DB-loss readiness503/liveness200. |
| Broker | `python3 scripts/verify-workers.py` |339 actual PG/broker cases, zero omissions; all68 omitted cases execute. Installed-source hashes match. |
| Consumers | Node24.22.3 `node packages/api-client/generate.mjs --check`; `pnpm --filter @fincopilot/api-client typecheck`; `pnpm --filter @fincopilot/web typecheck` |All exit0, generated contract and consumers agree. |
| Secrets | Gitleaks8.30.1 task delta524525c..source, unchanged detector/canary |Exit0, zero findings; canary/generic-key detection retained. Prior four full-history findings remain separate, not full security green. |

Private logs: p114-python6.log, p114-backend6.log, p114-workers6.log under the
existing deployment-records directory. All owned nonce containers/networks were
cleaned; original SQL/task/aggregate deadlines and assertions remain unchanged.

| Acceptance / scenario | Evidence |
|---|---|
| P1-14-TEST-001 / F1-027,F1-028 | Exact USD/EUR, large integers/context-independent Decimal, null versus zero, card/loan debt signs and capacity distinction; actual SQL golden cases and original-value relationship checks. Unknown canonical types retain raw exact observations without invented cash/debt. |
| P1-14-TEST-002 / F1-040 | Serial/concurrent replay and conflict; atomic multi-account rollback after first insert; source record time versus retrieval, old/untimed observations, authorized history; independent confirmed-source cutover and rollback without changing transaction selection. |
| P1-14-TEST-003 | Actual app-role denials for wrong Owner/tenant/direct writes; real versioned consent revocation, stale binding/configuration/lifecycle/account semantics; authenticated HTTP history/current cash and revoked visibility. Pre-fetch/post-fetch Profile inventory fencing in synthetic wire tests. |
| Migration/API/docs |0022 additive;21 predecessors unchanged; null-only legacy provenance and exact supported recovery; OpenAPI/client and balance contract updated. |
| Closure |Required checks and documentation complete, approved plan unchanged; delegated step completion applies. |

## Limitations, documentation and handoff

Synthetic/offline verification is not a new live Quiltt or aggregator experiment.
The bounded internal service and protected reader are implemented; no public write
API, timer/consumer, provider refresh, subscription or live banking is activated.
A source choice changes selection, not paid vendor links or existing fetch callers.
Both source rights must be verified at selection; unknown canonical types cannot
be treated as known cash/debt aliases. Original observations remain, and later
metadata correction must preserve structural type/currency history. Full scoped
erasure/restore suppression remains P1-21. No new retention purpose is introduced.

Created BALANCE_SYNCHRONIZATION contract/golden cases; updated API contracts and
README, task/report/traceability/manifest, acceptance log, roadmap and curated
public progress. No accepted ADR is superseded or new vendor capability inferred.
Fourteen steps are closed; no approved mandatory denominator, percentage or phase
acceptance is inferred. PLAN-02-001/PLAN-03-001 still require Phase2/3 reconciliation:
analytics must consume selected source facts, qualified time, currency and ownership
without adding alternate copies. This is input/handoff, not Phase2 implementation.

Append0022 is pinned after verification. Rollback is protected restore or reviewed
forward repair, preserving observations and source-choice history. Apply migration
before new read projection when a rollout is separately authorized. Actual deployed
application remains P1-10/23ea159/p110_0018, review/synthetic. P1-11 through P1-14
remain source work. No GitHub push, main merge, Actions or application deployment.
P1-15 FinGoal enrichment is next on a fresh invocation. Stop after this one step.

## Committed metadata and portal publication receipt

Metadata6bd91112a5e8c5a268639975db8a60e78f2d610a preserves the tested product/test
sourcef13a2e569 unchanged. Safe-YAML schema/status/path/dependency-DAG checks pass:
Phase0 sixteen scoped completions, Phase1 fourteen; P1-15 pending and P1-26 remains
independent. All22 migration pins match;21 predecessors and every original format
debt entry are unchanged. The final format gate checks98 files/108 unchanged debt
files (0022 is now pinned). Native unchanged scanner/canary and Gitleaks task delta
through6bd9111 exit0/zero findings. Existing full-history findings are retained.

Windows final repository hygiene exits0/620 text files; repository tests exit0,
120 collected with21 expected platform omissions (99 executed). Native final
committed projection/publisher regressions exit0:28 passed/12 subtests,zero
omissions. The first operator-helper invocation used system Python lacking the
project package; it stopped before projection/publication. Repeating with the
actual project .venv interpreter passed; no product source or check was changed.

At2026-12-07T11:57:14.172469Z published only progress.json/sync-state.json from
6bd9111, previousbd0c70f. The actual deployed API parsed the staged snapshot and
then read live current_phase1/checkpointP1-14/stale=false. Canonical HTTPS/roadmap/
returns200 with normal TLS verification. Existing operation→sync locks, protected
previous pair and atomic replacement/rollback were used. Exact six service IDs,
images/start times and release/deployment marker hashes are unchanged; application
remains P1-10/23ea159/p110_0018. No migration, financial DB read/write, application
restart, worker/provider/subscription activation or scheduling change occurred.
Protected recovery pair/minimal receipt: deployment-records/p114-6bd9111-publication/.
No authenticated browser journey is claimed. The automatic main polling publisher
remains an uninstalled candidate; this authorized one-off metadata refresh is not
timer activation or main integration. No GitHub push/merge/Actions/deployment.
