# P2-23 — Analytics measurements and regression checks

**Completed by maintainer acceptance of 9ad34c72 on 2026-12-18.** Performance tests remain deferred. No measured target or hosted provider result follows.

Original report 2026-12-18 · in_progress · codex/p223-observability · p225-plaid/FinCopilot
Base 8bff667c (clean). Application and broker revision da96258b0fd5d4ea6d0bcd89718e5924948acb22.
Revision 79e33e95321704b158e47b3bcf08ee448934f34e changes only the plan test.
The maintainer postponed load testing and direct Plaid. Hosted MX and Finicity
remain on hold pending Quiltt support. No new bank calls, service, product
tracking, credentials, release, SLO claim or independent phase acceptance.

## Baseline and boundaries

Reuse the internal registry, request middleware, verified insight reader,
ADR-028 worker, canonical store, authorized UI and isolated issuer. P2-15
through 22 supply access, lifecycle, evidence, rebuilds and privacy. P2-27,
34, 37 and 51 supply presentation and organization/registration checks.
[P2-25](P2-25_REPORT.md) and [P2-30](P2-30_REPORT.md) have open external
evidence. Use the [P2-29](P2-29_REPORT.md) isolated adapter without enabling it.
Previously the generic request/task timers could not distinguish analytics
families or readiness. The advisory dependency rule permits this isolated
work. Phase 3 planning remains deferred. No migration, settings, consent,
role, new port or client change. Reverting the instrumentation restores
the previous series set without replaying jobs or rewriting source data.

## Operator interpretation

* Use the existing internal API registry. The 28 matched operation IDs
  select fixed families in telemetry/metrics.py. Group the rate of
  fincopilot_analytics_duration_seconds_bucket by le and family for a
  histogram quantile. Divide server_error count rate by all observed
  count rate within the same family and interval. With zero observations
  leave the rate unknown. Separate client errors and denied events from
  server failures. The evidence family includes evidence lookup errors.
* fincopilot_analytics_readiness_total counts one successful Owner response
  across all groups. Stale takes precedence over unknown. not_flagged
  conveys only absence of those warnings. fincopilot_analytics_events_total
  counts denied requests, successful review responses and responses with
  an invalidated insight. Retries can repeat an observation. A page with
  several invalidated items contributes one event.
* fincopilot_analytics_projection_age_seconds covers revalidated, captured
  data-quality insights with ordered clocks. The worker observes
  fincopilot_analytics_rebuild_lag_seconds after a completed transaction,
  from evaluated_at to completed_at. Neither measures bank freshness.
  The isolated analytics Celery app keeps its worker registry process-local.
  No external scrape or cross-process aggregation was enabled. Task outcomes
  separate duplicate, retry, invalid and success. Terminal includes suppressed
  and superseded work as well as exhausted and denied attempts. Do not
  interpret every terminal attempt as a failed calculation.
* Elapsed times are operational seconds. No amount, source timestamp,
  selector, route parameter, account, correlation or job identity labels.
  Keep marketing and cohort conversion estimates out of these signals.
  A rate of technical attempts cannot establish user adoption or accuracy.

## Deferred PERF-01 protocol

Phase 3 performance engineering owns these measurements by maintainer decision on 2026-12-21. See the [exit reconciliation](../../../phases/PHASE_02_RECONCILIATION.md#phase-2-exit-scope--2026-12-21).

No benchmark or load generation was run. Before measurement pin the target
hardware, CPU and memory limits, database version, storage class, revision,
migration head and generator version/seed. Use 40 isolated synthetic profiles
of 25,000 transactions each, one million total. Keep the identical authorized
selection and currency for cold and warm overview, filtered breakdown,
evidence pagination and recurrence rebuild. Proposed comparison uses one
client per serial path, a separate four-client event burst, five warm-ups
and 100 measured attempts per warm path. Record cold first calls separately
after isolated restart, cache state, failures, row counts, plan and exact
financial parity against recomputation. Use nearest-rank p95 of raw elapsed
times for each population. Compare warm overview below 500 ms and breakdown
below 1 s. The current functional VM has 4 vCPUs and 5925 MiB RAM. It is
not the approved benchmark machine. No timing threshold was evaluated.

## Checks and evidence

Windows worktree, Python from the existing FinCopilot .venv with apps/api/src
and packages/financial-domain/src on PYTHONPATH. Baseline and post-edit
`python -m pytest -q -p no:cacheprovider tests/backend/unit/test_{analytics_routes,relationship_routes,recipient_analytics_routes,analytics_lifecycle_contracts,telemetry}.py`
(expanded file list) each exited 0 with 140 passed, one Linux-only skip.
`pnpm --filter @fincopilot/web exec vitest run --maxWorkers=2` exited 0,
716 passed in 63 files. Web and packages are unchanged from the base.
`ruff check --no-cache` and `ruff format --check --no-cache` on the 12
changed Python files, `python scripts/export-openapi.py --check`,
`pnpm --filter @fincopilot/api-client run check:generated` and
`git diff --check 8bff667c` exited 0. The first
`python -X utf8 scripts/check_repository.py --syntax` caught three links
to the report during drafting. After creation the repeat exited 0.
Safe YAML, path and DAG checks cover all 52 tasks and P1-26. Local
review-sync.generate kept 47 completed and P2-29 as the latest checkpoint.
No public sync performed. Initial mypy without MYPYPATH could not resolve
the typed local financial package. With MYPYPATH equal to PYTHONPATH,
`python -m mypy --platform linux --follow-imports=silent` on the eight
changed application files exited 0.

* F2-052 checks include the USD -9007199254740993 minor-unit string in
  recipient API and financial-browser formatting, edit and round trip.
* F2-054 tests exercise denied routes, unknown dimensions, exception paths,
  multiple readiness groups, rollback and collector failure. Negative
  checks cover observed metrics and structured logs only.
* MOD-02 and UI-01 have component evidence for presentation switching,
  browser money, navigation, staff and management states. Preserve the
  [criterion ledger](P2-51_STORIES.md) for TAA, STAT, workflows and NAV.
  No blanket claim of matching all cross-presentation IDs or decisions,
  accessibility at every zoom level, or completion of every story.
* PROV-01 preserves distinct origin outcomes. Direct Plaid is deferred.
  Quiltt-Plaid has earlier P2-25 evidence only. MX and Finicity have
  separate synthetic fixtures, with hosted reads and billing unresolved.
  No synthetic fixture establishes production rights.
* R2-LEVEL-01 and R2-GUARD-01 retain [P2-51](P2-51_REGISTRATION.md)
  L0/L1 scope. Real TR-04/05/06/07/21 L2 and TR-24 L3 remain outstanding.
  Production-mode refusal checks do not change deployed settings.

## Isolated regression environment

Linux VM. Local Git bundle into a separate detached checkout with synthetic
credentials and per-run cleanup. To respect compact disk capacity, in-memory
launchers used the existing local test images with the tested code mounted
read-only, keeping the existing verification lock. PostgreSQL and worker
runners used apps/api/src, packages/financial-domain/src, scripts,
tests/backend and tests/evaluation under /app. Runtime PYTHONPATH selected
the two source roots. Source hash checks passed. No image rebuild, live tag
change, shared portal operation or subscription action.

* F2-053 and the delivery portion of F2-045. `python scripts/verify-workers.py`
  focused via the exact union of DOMAIN_EVENT_BROKER_IDENTITIES and
  ANALYTICS_JOB_BROKER_IDENTITIES from scripts/ci-pytest-evidence.py.
  Worker test image 5b4a9e4ae6e4. Ran only those pytest node IDs and matched
  the full JUnit identity list, disallowing any error, skip or failure.
  8 passed, exit 0, cleanup complete. Includes persistent restart, duplicate
  and dirty recovery, reordered events, lost ACK replay and revocation.
  This is focused evidence, outside full CI certification.
* `python scripts/verify-backend.py --isolated-only --rebuild-checks`,
  API test image 65c6a831246c. At da96258b, 60 passed and one failed,
  exit 1. The new retry test required both grant and attempt in Index Cond.
  The installed schema also has a competing grant-leading generation index.
  The first run did not retain raw plans or literal values. At 79e33e95
  independently verify the exact valid, ready, immediate, unfiltered unique
  B-tree on both keys, an indexed grant condition and the attempt predicate
  in the index condition or filter. Compare the probe with the installed
  scheduler statement and replay the same attempt through the actual service
  role. SET LOCAL enable_seqscan=off applies only to the test transaction.
  This demonstrates index capability, without measured production cost.

  Repeat at 79e33e95 exited 0, 61 passed, exact backend-rebuilds evidence
  with zero broker skips. The isolated database stop returned readiness
  503 and liveness 200. Both runs removed owned resources. For F2-045
  test_actual_rebuild_persists_ready_insights_then_duplicate_is_metadata_only
  compares refreshed recurring insight ID, facts and evidence revision,
  with unchanged bank digest. Correction and removal cases withhold stale
  results. The broker and rebuild cases separately establish ordering and
  recomputation properties. They do not compare every metric in one replay.
* Linux checkout 79e33e95, API and domain sources on PYTHONPATH,
  existing test venv. The following exited 0, 1,412 passed, including
  prefork telemetry, registration refusal and delivery failure boundaries.

```sh
files=$(find tests/backend/unit -name 'test_*.py' | grep -E '/test_[^/]*(telemetry|projection_metrics|analytics|domain_event|identity|capture|readiness|quiltt_origin|presentation|relationship_routes|insight_rules|money|platform_registry|organization|management|statistics|dashboard|enrollment)[^/]*\.py$')
../p251-integration-b6e951a/.venv/bin/python -m pytest -q -p no:cacheprovider --tb=no --show-capture=no $files
```

### Authenticated browser checks

Linux at 79e33e95 with Node and Playwright from the existing test environment.
The initial launcher clean-tree guard then review-sync rejected a symlink
at the dependency root before startup. Moved dependency resolution to
@playwright/test inside the ignored node_modules directory. No change to
snapshot validation. A stale launcher precondition also stopped a second
command before startup. Both checks use the same clean-tree launcher.

`python scripts/verify-tenant-identity.py --platform-registry` exited 0.
Actual isolated OIDC, PostgreSQL, Redis and Chromium. Verified management,
organization overview, publication, presets, staff and protected statistics
using platform-registry.mjs, including registry layout at 320/390/768/1280,
keyboard, accessible name and contrast checks. Owned resources removed.
Web source fingerprint matched. In-memory launcher mounted application
and domain sources read-only for the API and migrator on cached test
image 2863c3ce70f8, PYTHONPATH=/p223/api:/p223/domain. The eight changed
application files matched checkout SHA-256 inside the running test API.
The disposable issuer used JAVA_OPTS_APPEND=-XX:TieredStopAtLevel=1.
No shared realm or public runtime changes.

`python scripts/verify-tenant-identity.py` without flags exited 0 on
the same source and launcher. All 11 named groups passed. Includes
registration without implicit membership, separate organization sessions,
revocation, cross-tenant and admin denial, exact large money and unknown
balances, recipient minimization, multi-business currencies, persisted
Modern and canonical transaction parity, fallback, reauthentication,
one-use export, directory and mobile privacy. Cleanup completed.

## Handoff

At handoff P2-23 was in progress. The subsequent acceptance above supersedes that status. Repeat on the intended integrated revision when
the deferred PERF-01 environment is authorized. Retain outstanding
provider and UI breadth limits above. Recheck the broker, access and
financial equivalence on any change to those interfaces. No further
task or deployment was started.
