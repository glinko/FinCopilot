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

## Verification, closure and handoff

Pending current implementation, mandatory test matrix, migration preservation and
security checks. No completion or independent acceptance is claimed here.
