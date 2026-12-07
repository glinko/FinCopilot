# P1-14 — Balance Synchronization

## Status and source

Status: in_progress. Continuation selects one task, P1-14; P1-13 was explicitly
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

Private evidence under `/srv/fincopilot/deployment-records/p114-{python,backend,workers}*.log`;
only sanitized summaries enter this report. Original SQL/task/aggregate deadlines,
assertions, nonce cleanup and scanner thresholds remain enforced. No customer
records, live DB reset, paid refresh or provider experiment is performed.

## Verification, closure and handoff

Mandatory current SQL/worker/migration evidence and final secret/diff checks remain
pending. No completion or independent phase acceptance is claimed here. Once they
pass without an unresolved question/departure, the ordinary step completion policy
applies. P1-15 is a later invocation; no second task has started.
