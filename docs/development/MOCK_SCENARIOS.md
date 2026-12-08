# Seeded Mock fault and recovery scenarios — P1-24

`fincopilot_api.synthetic.scenarios.ScenarioProvider` extends the accepted Mock
lifecycle through the existing FinancialDataProvider/TransactionEnrichmentProvider
ports. It is opt-in Python source/test tooling, never a new default registry,
HTTP endpoint or provider activation. The accepted synthetic-v1 personas/golden,
Mock defaults, namespace rules and canonical database remain unchanged.

## Source version and authority

Supply `ScenarioConfig(scenario=1..15, seed=0..2147483647,
reference_date=date(...))`. Version is exactly `scenario-v1`; normal scenario1
also accepts `records=1..10000`. There are no implicit clocks, network calls,
sleeps, real data or global random state. The same configuration produces the
same source IDs, financial bytes and stage progression. Distinct source IDs
preserve genuine identical purchases. Money uses integer minor units/USD2;
other currencies and source signs retain the existing synthetic-v1 test coverage.

`advance()` exposes the next finite upstream source stage. `recover()` releases
only a simulated upstream fault. Neither grants consent, repairs a bank
authorization, reenrolls a user, changes a source mapping or selects a canonical
record. Every adapter invocation still uses the accepted Mock namespace/profile/
connection checks. An old cursor cannot be moved to another context/scenario/seed.
No source row contains a classification, purpose, expected result or quality score.

The page port retains its1–100 record bound, deterministic scoped continuation
and no incremental-checkpoint claim. Rate-limit scenario9 carries a bounded37s
Retry-After. Faults fail explicitly; they never return fake empty success. Empty
source snapshots, changed IDs and unknown timestamps never prove deletion,
identity, complete bank delivery or fresh data.

## Reproducible catalog and independent outcomes

Native scenario tests use seed17 and date2026-12-01. The independent oracle is
[mock_scenarios_v1.json](../../tests/evaluation/mock_scenarios_v1.json), loaded only
by tests, not by the provider/generator/application. It fixes canonical signed
amounts/status/revision, transaction event counts and qualified history/readiness
outcomes. Input byte hashes pin deterministic source serialization; independent
signed arithmetic checks the financial totals separately. Actual source ownership,
permission and consent are established by isolated fixtures, never by the seed.
Historical runs S04/S06/S07/S11 retain partial-source issue evidence even after
successful Owner reconciliation. Their exact issue reasons are independently
asserted; resolving a canonical record never rewrites that capture history.
Overall readiness remains separately unknown where trustworthy coverage/clocks
are missing. S10 is partial during an unfinished page sequence and returns to
unknown coverage after all its pages finish with zero source issues.

| # | Source/control stimulus | Actual restricted integration assertion |
|---|---|---|
|1| Normal source; same delivery and new complete snapshot repeated | One canonical effect, stable transaction/event identity; hints replay idle |
|2| Initially empty snapshot, then delayed transaction | Empty history remains unknown; later available record appears once |
|3| Same authenticated synthetic webhook repeated | One durable inbox/notification effect; notification and sync replay do not repeat bank effects |
|4| Updated bank revision while older domain event remains pending | Explicit Owner reconciliation; actual dispatcher suppresses the stale event and publishes current revision |
|5| Pending ID replaced by a different posted ID/amount | No guessed pairing; explicit pending_posted decision retains canonical ID and bank history, with once-only posting event |
|6| Same external ID reports an amount correction | Observation cannot silently overwrite; reviewed revision CAS/idempotent decision creates one new bank version |
|7| Record absent, then explicitly removed by Mock | Absence preserves the original; explicit reviewed removal retains history and emits once |
|8| Upstream reports expired authorization | Terminal run has no facts; clearing source fault alone cannot bypass actual expired lifecycle; explicit confirmed Mock repair and new authorized run recover |
|9| Provider returns Retry-After37 | Durable cooldown/checkpoint retained; premature retry idle, authorized resumed run commits once |
|10| First page commits, second fails; abandoned worker lease | Partial history is explicit; stale lease cannot commit after takeover, recovery resumes the same checkpoint with no duplicate facts/events |
|11| Account reference changes | Unproved reference is quarantined; maintenance provides a fictional verified binding proof, then Owner explicitly links it; no inferred/recreated canonical account/transaction |
|12| Bank facts available before delayed enrichment | Failure remains failed, later suggestion is separate, bank facts and user-confirmed category remain unchanged |
|13| Consent revoked between fetch and commit | Actual revoke fences financial persistence; regrant does not revive old run; a new authorized run can proceed |
|14| Two provider-scoped representations of one purchase | Both remain distinct until explicit account and transaction links; reviewed canonical identity is stable, no automatic double counting |
|15| Wrong workspace, actor and tenant attempt source access | Actual DB/API-service permission checks deny scheduling/reads; correct Owner works without granting access to others |

`tests/backend/integration/test_mock_scenarios.py` contains all15 corresponding
cases. Source/referral proof maintenance is fictional fixture setup, not a new
product enrollment/sharing API. Tests call the real restricted sync worker,
reconciliation, inbox, event dispatcher, enrichment and readiness services. They
do not replace SQL writers or app authorization with fake success. Simulated
abandoned lease is not falsely called a killed OS process: the unchanged real
broker/worker crash-after-commit-before-ACK and restart tests run in the separate
full worker profile and complement this deterministic catalog.

## Exact10000 golden and replay

`test_mock_golden.py::test_ten_thousand_golden_pages_replay_keeps_ids_versions_events`
streams200 bounded50-record pages, then repeats a new full snapshot. This
test-only PageRequest size preserves the provider's100-row maximum and leaves
production paging configuration unchanged. It reads
the resulting bank records under actual Owner scope and asserts10000 distinct
canonical/source IDs,10000 single bank versions and10000 creation events,
unchanged fingerprints after replay, no update/removal effects and no data loss.
The fixed independent totals are2000 inflows/2121787 minor units,8000 outflows/
-4908408 minor units, net-2786621 USD2. This is an exact complete Mock dataset,
not proof of complete real-bank coverage, upstream causal ordering or an FX sum.
The expected quality remains unknown where source/history clocks are unverified.

## Verification and reproduction

Use existing owned disposable services, locks and frozen dependencies:

```sh
uv run --frozen --no-sync pytest -q tests/backend/unit/test_mock_scenarios.py
python3 scripts/verify-backend.py --isolated-only
python3 scripts/verify-workers.py
```

The backend harness provides a protected, generated least-privilege scenario-worker
login only to its own nonce-owned PostgreSQL through
`FINCOPILOT_SCENARIO_WORKER_DATABASE_URL`. The full worker harness can supply its
existing `FINCOPILOT_WORKER_DATABASE_URL`. The fixture fails, rather than skips,
when neither is available; it verifies the real database role has no superuser or
RLS bypass. Its inert syntactically valid broker URL is never used to connect.
No credentials or financial payloads are printed.

`verify-backend.py --isolated-only` includes current, explicit golden, clean and
recovery profiles. Only `test_mock_golden.py` is separated from routine current/
worker runs; the mandatory backend-golden profile executes its exact case with
zero omissions. No financial SQL timeout, assertion, skip allowance or security
threshold is relaxed. Preserve per-profile exact evidence and combined-source
regression results in [P1-24's report](../implementation/phase-01/reports/P1-24_REPORT.md).

The scenario/oracle unit suite and collection can run locally. PostgreSQL/broker
results are claims only after those harnesses actually execute successfully.
Mock success does not establish Quiltt/FinGoal behavior, commercial rights or
production readiness. P1-25 consumes this catalog and source-bound combined
evidence; P1-21 lifecycle and P1-22 telemetry retain their independent contracts.
# Exact golden test resources

The mandatory owned `backend-golden` profile uses a512MiB temporary PostgreSQL
data filesystem and768MiB PostgreSQL memory cap for both full10000-record
observation replays. Other backend profiles retain192MiB/384MiB. The harness
checks at least1.5GiB available memory, serializes on the existing VM lock and
removes only its nonce-labelled resources. This changes test storage capacity,
not source counts, assertions, application SQL deadlines or the deployed stack.
The earlier192MiB run genuinely failed with SQLSTATE53100; it is retained in
the task/batch evidence and is not reported as a passing golden test.
