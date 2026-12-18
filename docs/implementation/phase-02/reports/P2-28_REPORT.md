# P2-28 · Quiltt MX and Finicity capability contracts

2026-12-18, completed by maintainer acceptance of a6fe38fc. The maintainer confirmed no changes in Quiltt since the December 7 receipt. Recheck the dedicated Connector and both integrations **before** any test bank connection. No fresh Dashboard observation is claimed. Branch codex/p228-quiltt-capabilities, p225-plaid
worktree. Clean base ceb2d272, code and tests cc8aaef0. P2-01 and P2-02
are verified. Phase 1 and CR-0001 are closed. P2-28 has no dependency on
direct Plaid or load tests. P2-23 still needs downstream coverage.
P2-51 was accepted and [published separately](../../review-environment/P2-51_PUBLICATION.md).

## Reconciliation

Three parallel work streams covered configuration evidence, offline proof
validation and runtime denial. Reuse the protected Windows key loader,
fixed introspection transport, ADR-016/018/019 and the existing one-origin
runtime. Baseline test_quiltt_origin_runtime.py and test_quiltt_client.py
passed 87 cases. Missing pieces were exact current schema evidence and
independent per-route constraints. Added an operator metadata probe, a pure
comparison function and negative tests. No persisted authority, migration,
API, web, retention, source mapping or deployment change. Reverting the
standalone additions removes the checks. No external resources to delete.

## Evidence

- PROV-01 and QMF-01. See the [four-route matrix](../../../providers/QUILTT_MX_FINICITY_CAPABILITIES.md).
  The existing key matched its independently expected SANDBOX Environment
  and API version 2026-04-01. GraphQL introspection returned HTTP 200.
  Connection, Account and Transaction each returned non-null ConnectionProvider
  with MX and FINICITY. Required SYNCING and SYNCED are present. CONNECTED
  is absent. The selected structural SHA-256 is
  `c9e8fa059d3c2328f7a3a272e46b8e74f86e956032e58cf4966e69f62d06dac1`.
  No profile, session, financial query, paid refresh or history request.
- The December 7 Dashboard receipt documents both integrations, the dedicated
  Connector and its product selection. December 13 reconfirmed integrations.
  The metadata API does not attest to current Dashboard selections. Current
  Connector check pending because browser automation failed to initialize.
  Reconfirm dedicated Sandbox Connector, only MX and Finicity, only Account
  Balances & Transactions, extended history settings and MX Enrichment off.
  Do not infer pricing or authorize usage from this observation.
- QMF-04 and QMF-05. Confirmed balance at/source/current/available/limit,
  signed amount, currency, date, entry type, status, account reference and
  cursor structure in the actual schema. GraphQL Float still requires the
  existing Decimal path. Exercised null versus zero, exact money, duplicate
  and cycling pages, incomplete history, checkpoint bindings and resume
  contracts on synthetic fixtures. Zero hosted MX or Finicity transactions
  requested. Actual volume, days and history depth remain unknown for each.
- QMF-08. The approved pin and observation must match tenant, configuration,
  Environment, Connector, selected provider and reviewed digest. Test fixtures
  reject wrong origin, mixed siblings, stale attempts, nonempty prior Profiles,
  consent loss, paid operations, production and forged settings. The pure
  check returns no authority. The existing SQL and reader paths retain their
  current authorization boundary. No hosted assertion for these new routes.
- QMF-15. Fixed output only, no account references, credentials, personal
  records or provider payload in evidence. Negative probes verify transport
  ordering and diagnostic suppression. No outbound data beyond approved
  authentication and a fixed introspection selection.

## Commands and checks

Operator shell with project Python and API and financial-domain sources on
PYTHONPATH. Commands exited 0 unless noted. Exploratory minimized metadata
queries checked type names and field signatures before pinning.

```text
python scripts/verify-quiltt-capabilities.py --private-directory <protected-directory>
python -m mypy --follow-imports=silent apps/api/src/fincopilot_api/quiltt_capabilities.py scripts/verify-quiltt-capabilities.py
ruff check apps/api/src/fincopilot_api/quiltt_capabilities.py scripts/verify-quiltt-capabilities.py tests/backend/unit/test_quiltt_capabilities.py tests/backend/unit/test_quiltt_unapproved_origins.py
```

Initial mypy exited 1 on missing annotations and mixed dictionary types in
the operator script. Corrected types and repeated successfully. On Windows
275 passed with one skip. On Linux at cc8aaef0 276 passed without skips.

```sh
files=$(find tests/backend/unit -name 'test_*.py' | grep -E '(quiltt|profile_client|sandbox_connector|initial_sync|incremental_sync|balance_sync|reconciliation)')
python -m pytest -q -p no:cacheprovider --tb=no $files
```

Linux PostgreSQL profile `python scripts/verify-backend.py --isolated-only --quiltt-origin-checks`
used an in-memory launcher with previously built test image 65c6a831246c,
read-only source, tests and scripts from ceb2d272 and checked source hashes.
Unchanged runtime, migration and SQL tests. 109 passed in 147.86 seconds
without skips, including tenant isolation, callbacks, hosted import and
lifecycle. Stopping the isolated database yielded readiness 503 and
liveness 200. Test resources removed. No worker change. The separate 81
broker cases on unchanged worker sources are in [P2-51](P2-51_REPORT.md).

Ruff format --check, scripts/export-openapi.py --check, pnpm --filter
@fincopilot/api-client run check:generated, scripts/check_repository.py --syntax,
manifest graph and local snapshot (P2-51, 45 accepted) passed.

No direct Plaid, load testing, external delivery or production rollout.
P2-29 owns connector and ingestion changes. P2-30 requires independent
hosted evidence and cleanup per route. Phase 3 and 4 planning remain
unchanged. No phase acceptance.
