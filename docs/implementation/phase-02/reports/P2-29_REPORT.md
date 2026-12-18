# P2-29 · Quiltt MX and Finicity ingestion

Maintainer accepted 4d0e373f on 2026-12-18. Hosted evidence remains separate.
Completed under [implementer_verified](../../STEP_ACCEPTANCE_POLICY.md) for isolated implementation.
2026-12-18 · codex/p229-quiltt-ingestion · p225-plaid worktree.
Base 4f08bd8c records [P2-28 acceptance](P2-28_REPORT.md). Source b1a3e40f,
configuration binding 23b45904, repair regression 809af782 and signed
notification coverage ad9189502e2615748f51163635380e12d3047eb3.

## Scope and reconciliation

The maintainer reported no Quiltt settings changes and requires a fresh
check immediately before connecting a test institution. No such connection
was attempted. No rights, costs or fresh Dashboard observation inferred.
[Operator requirements](../../../providers/QUILTT_MX_FINICITY_CAPABILITIES.md)
apply independently to each origin. P2-28 checked metadata only. The old
runtime denied MX and Finicity. A broader enum alone would have let a
different configuration with the same reference reach a reader.

Parallel work covered reader validation, SQL and pipeline tests. Reuse
ADR-016/018/019, the protected Connector, one canonical store, scoped
workers and existing owner permissions. Extend QuilttConfig, Sandbox
consent and availability, sync_runtime, sync_pages, initial_sync,
balance_sync, enrichment and the isolated import service. The generated
OpenAPI and TypeScript client and the Quiltt panel carry the selected
origin. Only the trusted server can attest to the reviewed configuration.
Reject a wrong origin or configuration before acquisition. Keep Mock
and the prior Quiltt route compatible. No automatic provider switch,
background activation, new public receiver, credential persistence,
retention rule or financial metric.

## Evidence by criterion

Both MX and FINICITY below mean separate synthetic test parameters.
Real PostgreSQL and application code were used with simulated upstream
responses. Neither route has hosted evidence from this step.

- QMF-03/04, USR-05-AC1–3 and USR-06-AC1–3. test_quiltt_origin,
  test_quiltt_origin_pipeline and test_quiltt_hosted_import_pipeline
  cover availability, consent, callback, inventory, discovery, binding,
  GraphQL parsing, canonical worker writes and scoped reads. The panel
  rejects unknown or substituted origins. No bank credential field.
  test_account_setup exercises workspace restrictions and usage. One
  fixture writes one transaction. The precision case preserves
  -900719925474099301 minor USD units. Current 12665.66 retains missing
  available balance and observation time. No credit limit becomes cash.
- QMF-05/06/07/12, USR-07-AC1–3. Shared initial/incremental and
  reconciliation tests cover page checkpoints, retry, late claims, pending
  to posted, explicit removal, conflicting revisions and verified alias
  cutover. Similar purchases stay distinct. An absent page cannot delete
  history. These are deterministic cases only. No 24-month claim.
- HIST-01/02. Reuse existing generation-bound coverage and metric ages.
  The pipeline verifies unattested history is unknown with no total or
  percentage. The observed interval cannot certify coverage. No additional
  proof producer or change to the freshness rules.
- QMF-08/09/10, PRIV-01 and USR-18-AC1–3. test_sandbox_connector,
  test_connection_lifecycle and the import tests exercise consent, tenant,
  actor, Profile, stale generation, cancel, repair and disconnect controls.
  Preserve local history during outages subject to current permissions.
  Existing export, erase and restore rules apply to the same entities.
  Local disconnect, provider revocation and erasure remain distinct.
- QMF-11. Keep MX Enrichment off. Embedded FinGoal remains subject to
  current rights and revision checks. Shared enrichment/reconciliation
  tests protect confirmed decisions under ADR-020.
- QMF-14. test_webhook_worker routes synthetic signed HTTP through the
  minimized inbox and durable queue for Mock, MX and Finicity. Check
  duplicate delivery, wrong scope and revoked work. Actual upstream
  notification delivery is not_run for both origins.
- QMF-15/18. Fixed labels and minimized responses, no-store carrier,
  synthetic payload sentinel and restricted cleanup tests. Reuse the
  owned cleanup journal. Unknown outcomes require reconciliation before
  retry. No new remote resources or screenshots. No evidence of external
  deletion for either origin is claimed.

## QMF-16 and recovery

Apply p229_0070 after p233_0069 before enabling either route. Two origin
checks widen without rewriting amounts, IDs or bank history. The private
provider_reader_pin adds a configuration UUID for new origins only.
The existing balance, enrichment and sync wrappers retain their inner
locks, grants and ownership. test_quiltt_origin replays the migration
against populated prior constraints, checks unchanged receipt IDs and
origins, forced RLS and restricted function execution. Disable opt-ins
before recovery. Forward repair or restore a protected compatible backup,
reapply withdrawals and deletions and recheck configuration and consent
before resuming. No destructive downgrade.

## Verification


Successful commands below exited 0. Selected regression only. Windows
used the repository virtual environment with API and financial-domain src
on PYTHONPATH. Linux used the isolated test virtual environment. For unit
and repository tests on ad918950 the selection was

```sh
files=$(find tests/backend/unit tests/repository -maxdepth 1 -name 'test_*.py' | grep -E '/test_[^/]*(quiltt|connector|profile_client|initial_sync|incremental_sync|balance_sync|reconciliation|enrichment|ci_pytest|progress_snapshot|webhook|history_coverage)[^/]*\.py$')
python -m pytest -q -p no:cacheprovider --tb=no $files
```

Linux 703 passed, 267 subtests passed, one Windows DPAPI skip. Windows
equivalent with --tb=line and -k "not test_failed_sync_preserves_last_valid_snapshot_and_shows_staleness"
passed 702, 267 subtests, one O_NOFOLLOW skip. The latter and the fcntl
case ran on Linux. Earlier local failures identified the Linux-only case
and a stale evidence guard count. Updated the guard to require the expanded
origin and worker cases. No CI exclusion added.
python -m mypy --platform linux --follow-imports=silent on ten changed API
sources passed. Web panel 23 tests, ESLint, Prettier, typecheck and the
full web Vitest suite with --maxWorkers=2 passed on the unchanged web
sources. These are component tests, no hosted browser run.

Linux in-memory launchers pinned cached images and mounted matching API,
domain, scripts and test sources read-only. No rebuild or SQL timeout
change. Each driver removed its own test resources only.

- python scripts/verify-backend.py --isolated-only --quiltt-origin-checks
  with API image 65c6a831246c. 153 passed before and after the UUID check.
  At 809af782 all 165 passed in 244.59 s with no skips, including twelve
  additional repair cases. Stopped database readiness 503 and liveness
  200. The later commit changed webhook tests and their CI evidence only.
- python scripts/verify-workers.py with worker image 5b4a9e4ae6e4 at
  ad918950. In-memory selection used sorted BROKER_TESTS from
  scripts/ci-pytest-evidence.py as exact pytest nodes. Asserted JUnit
  identity equality and no skips, errors or failures. All 83 passed in
  598.07 s on real PostgreSQL and RabbitMQ. This is the broker subset,
  not the complete worker suite.
- python scripts/verify-backend.py --isolated-only --migration-checks
  at ad918950 with the same API image. Clean, recovery and privacy-restore
  passed without skips. Protected pg_dump and restore from 0006 through
  p229_0070 preserved ownership, ACLs, IDs, history, nulls and exact currency
  totals. Privacy suppression and membership, management and presentation
  restore checks passed.

Ruff check and format --check passed on 29 Python files. The OpenAPI
export check, generated client check, repository syntax scan and git diff
--check passed. Manifest graph validated for all 52 tasks. Local review-sync
projection shows P2-29 and 47 completed steps. After the documentation update the snapshot suite
passed 28 cases on Windows with the fcntl case failing to import. All 29
passed on Linux with the same staged documents. No publication.

## Handoff

P2-30 stages E and F own both hosted proofs. Recheck the dedicated
Connector immediately before connecting any test institution, verify
rights and cost, and adapt the separate P2-25 operator launcher before use.
For each provider independently record the actual SDK, inventory,
transactions, balances, history limits, notification support and owned
cleanup. These external results remain not_run. Do not infer fallback.
Direct Plaid and load testing stay deferred. No deployment, external
activation, Phase 2 acceptance or Phase 3 implementation.
