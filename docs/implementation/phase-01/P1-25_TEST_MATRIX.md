# P1-25 — Source-bound integration and load matrix

Status: functional execution verified for all40 requirements; final browser/load
profiles remain pending. Unit artifacts are fromfb063a1, worker/golden artifacts
fromfc799d7; runtime, fixtures and selected matrix inputs were verified byte-identical
before combining them. This matrix does not accept Phase1, enable Phase2 or claim
a production provider.
The exact machine-readable selectors are in
[the versioned matrix](../../../tests/evaluation/p1_25_matrix_v1.json).

## Functional coverage

Every F1 scenario and expected result is copied verbatim from Phase1§1.28.1.
The source validator rejects missing/duplicate IDs, changed obligations, escaping
paths and removed functions. Four parameter families were expanded using actual
pytest collection; their exact node IDs are retained in JSON. The40 requirements
have51 selector references and49 distinct executed-case identities. Related
requirements may intentionally share one lifecycle case; that does not add runs.
None of the mappings alone is passing evidence.

The actual source-qualified check on2026-12-08 passed40 requirements/49 distinct
selectors using1378 executed source cases (846 unit,531 workers,1 golden), all
without omissions. Original strict receipts were verified at their execution
revisions, XML/validator digests were checked again, and selected runtime/fixture/
catalog/test inputs were compared through Git before aggregation. See the
[current report](reports/P1-25_REPORT.md); this is not a claim that every artifact
ran at one Git revision or that pending load/browser work has passed.

| Requirement | Source scenario | Primary test carrier |
|---|---|---|
| F1-001 | Create provider profile | [test_profile_management.py::test_profile_context_is_explicit_and_idempotent](../../../tests/backend/integration/test_profile_management.py) |
| F1-002 | Connect bank | [test_sandbox_connector.py::test_account_connection_is_verified_not_just_success_callback](../../../tests/backend/integration/test_sandbox_connector.py) |
| F1-003 | Discover multiple accounts | [test_account_setup.py::test_complete_inventory_beyond_default_list_page_is_not_truncated](../../../tests/backend/integration/test_account_setup.py) |
| F1-004 | Connect business account | [test_attribution.py::test_personal_purchase_on_business_card_stays_private_after_review](../../../tests/backend/integration/test_attribution.py) |
| F1-005 | Designate mixed-use account | [test_account_setup.py::test_designation_history_does_not_move_source_ownership_or_grant_access](../../../tests/backend/integration/test_account_setup.py) |
| F1-006 | Initial synchronization | [test_initial_sync.py::test_all_available_pages_partial_history_exact_metadata_and_idempotence](../../../tests/backend/integration/test_initial_sync.py) |
| F1-007 | Historical backfill | [test_initial_sync.py::test_verified_historical_wakeup_real_broker_crash_and_duplicate_recovery](../../../tests/backend/integration/test_initial_sync.py) |
| F1-008 | Repeated webhook | [test_webhook_inbox.py::test_atomic_durable_receipt_duplicates_and_out_of_order_are_only_hints](../../../tests/backend/integration/test_webhook_inbox.py) |
| F1-009 | Invalid webhook signature | [test_webhook_verification.py::test_http_verify_before_parse_commit_before_ack_default_off_and_private_errors](../../../tests/backend/unit/test_webhook_verification.py) |
| F1-010 | Out-of-order webhook | [test_domain_events.py::test_competing_dispatchers_claim_once_and_reordering_suppresses_old_revision](../../../tests/backend/integration/test_domain_events.py) |
| F1-011 | Lost webhook | [test_incremental_sync.py::test_lost_notification_periodic_snapshot_recovers_available_changes](../../../tests/backend/integration/test_incremental_sync.py) |
| F1-012 | Failure during pagination | [test_initial_sync.py::test_interrupted_page_retries_keep_checkpoint_and_fence_expired_claim](../../../tests/backend/integration/test_initial_sync.py) |
| F1-013 | Pending to posted | [test_reconciliation.py::test_pending_posted_preserves_identity_decisions_history_and_revalidates_allocations](../../../tests/backend/integration/test_reconciliation.py) |
| F1-014 | Transaction amount correction | [test_finance.py::test_source_correction_reopens_and_preserves_history](../../../tests/backend/integration/test_finance.py) |
| F1-015 | Provider removes transaction | [test_reconciliation.py::test_explicit_mock_removal_retains_history_and_absence_never_removes](../../../tests/backend/integration/test_reconciliation.py) |
| F1-016 | Two genuine identical purchases | [test_reconciliation.py::test_identical_genuine_purchases_stay_distinct_until_explicit_confirmation](../../../tests/backend/integration/test_reconciliation.py) |
| F1-017 | Account reconnects | [test_reconciliation.py::test_reconnection_reference_maps_without_recreating_canonical_account_or_transaction](../../../tests/backend/integration/test_reconciliation.py) |
| F1-018 | Same account through two providers | [test_reconciliation.py::test_confirmed_cross_provider_account_and_transaction_identity_cutover_and_rollback](../../../tests/backend/integration/test_reconciliation.py) |
| F1-019 | FinGoal unavailable | [test_enrichment.py::test_unavailable_distinct_does_not_block_bank_import](../../../tests/backend/integration/test_enrichment.py) |
| F1-020 | Late enrichment arrives | [test_enrichment.py::test_replay_partial_late_and_atomic_outbox_preserve_confirmed_decisions](../../../tests/backend/integration/test_enrichment.py) |
| F1-021 | Unknown provider category | [test_taxonomy.py::test_mapping_releases_exact_unknown_late_and_explicit_retraction](../../../tests/backend/integration/test_taxonomy.py) |
| F1-022 | User changes category | [test_taxonomy.py::test_category_only_confirmation_conflict_and_owner_correction_preserve_dimensions](../../../tests/backend/integration/test_taxonomy.py) |
| F1-023 | Mixed transaction | [test_attribution.py::test_atomic_mixed_review_preserves_bank_category_economic_and_tax](../../../tests/backend/integration/test_attribution.py) |
| F1-024 | Business purchase on personal card | [test_attribution.py::test_business_purchase_on_personal_card_preserves_ownership_and_partial_disclosure](../../../tests/backend/integration/test_attribution.py) |
| F1-025 | Personal purchase on business card | [test_attribution.py::test_personal_purchase_on_business_card_stays_private_after_review](../../../tests/backend/integration/test_attribution.py) |
| F1-026 | Internal transfer | [test_attribution.py::test_transfer_candidates_never_merge_or_reclassify_and_keep_stale_history](../../../tests/backend/integration/test_attribution.py) |
| F1-027 | Missing available balance | [test_data_quality.py::test_zero_available_is_known_and_credit_capacity_is_never_cash](../../../tests/backend/integration/test_data_quality.py) |
| F1-028 | Multiple currencies | [test_data_quality.py::test_currencies_are_separate_and_never_aggregated](../../../tests/backend/integration/test_data_quality.py) |
| F1-029 | Consent revoked during sync | [test_initial_sync.py::test_current_consent_at_schedule_start_commit_and_regrant](../../../tests/backend/integration/test_initial_sync.py) |
| F1-030 | Disconnect bank | [test_connection_lifecycle.py::test_local_disconnect_persists_blocks_writes_and_old_callbacks_preserves_history](../../../tests/backend/integration/test_connection_lifecycle.py) |
| F1-031 | Delete financial data | [test_privacy_lifecycle.py::test_owner_erase_after_revocation_preserves_other_scope_and_has_truthful_backup_receipt](../../../tests/backend/integration/test_privacy_lifecycle.py) |
| F1-032 | Access another user's connection ID | [test_sandbox_connector.py::test_partial_profile_stale_generation_actor_and_tenant_cannot_obtain_token](../../../tests/backend/integration/test_sandbox_connector.py) |
| F1-033 | Accountant views business expense | [test_attribution.py::test_projection_is_exact_allowlist_and_scoped_business_part_only](../../../tests/backend/integration/test_attribution.py) |
| F1-034 | Provider rate limit | [test_incremental_sync.py::test_retry_after_survives_stop_new_run_and_other_binding](../../../tests/backend/integration/test_incremental_sync.py) |
| F1-035 | Worker restarts during import | [test_initial_sync.py::test_verified_historical_wakeup_real_broker_crash_and_duplicate_recovery](../../../tests/backend/integration/test_initial_sync.py) |
| F1-036 | Import 10,000 records | [test_mock_golden.py::test_ten_thousand_golden_pages_replay_keeps_ids_versions_events](../../../tests/backend/integration/test_mock_golden.py) |
| F1-037 | Permission changes | [test_browser_tenants.py::test_lifecycle_or_membership_generation_invalidates_active_session](../../../tests/backend/integration/test_browser_tenants.py) |
| F1-038 | Incomplete bank snapshot | [test_initial_sync.py::test_unordered_history_and_incomplete_snapshots_preserve_confirmed_state](../../../tests/backend/integration/test_initial_sync.py) |
| F1-039 | Inspect application logs | [test_telemetry.py::test_untrusted_library_messages_names_extras_and_tracebacks_are_ignored](../../../tests/backend/unit/test_telemetry.py) |
| F1-040 | Stale financial data | [test_data_quality.py::test_missing_stale_future_balance_never_uses_local_recording_time](../../../tests/backend/integration/test_data_quality.py) |

The complete expanded selectors include both actual broker notification delivery
for F1-008 and actual private worker diagnostic checks for F1-039. The baseline
reports contain784 Linux units,524 actual PG/RabbitMQ cases, separate exact10k
replay, hosted OIDC/preview, clean migration and genuine privacy restore. Root must
pin installed source hashes and retain the new run's artifacts; a prior count or
a new matrix file does not establish current execution.

The strict new evidence helper accepts1–8 bounded JUnit artifacts, rejects
failure/error/skipped cases and duplicate identities within each artifact, and
requires every exact selector. XML containing DTD/entities is rejected. Example
inside the owned source image, after root's normal strict profile/source checks:

```text
python tests/backend/integration/p125_matrix_support.py --revision <verified-40-char-sha> /tmp/units.xml /tmp/workers.xml /tmp/golden.xml
```

The revision argument is administrative metadata: this helper cannot prove a Git
revision from XML alone. Existing image/source fingerprint verification remains
mandatory. Synthetic XML unit checks establish validator behavior only.

## Explicit load profiles

The non-default `p125_load_cases.py` module has six explicit cases. The root-owned
native harness must select each required profile on a fresh nonce-owned synthetic
database and register strict executed-case evidence; no default skip is added.
Use `FINCOPILOT_P125_PROFILE` exactly as shown. Source/money/authority assertions
and existing app1500ms, worker3000ms and pool limits remain unchanged.

| Profile | Exact case in p125_load_cases.py | Geometry and measured boundary |
|---|---|---|
| capacity | test_capacity_ten_thousand_before_million | 10000 constrained canonical fixture rows, per-table data/index/total and DB size, WAL growth, setup time; not ingestion evidence |
| profile | test_profile_twenty_five_thousand_actual_writer_replay | One25000-record source; two complete500-page50-row actual writer passes, exact IDs/versions/events/reference totals |
| connections | test_hundred_logical_connections_use_bounded_actual_sync | 100 logical source connections offered; at most3 execution slots, actual observed peak/backlog geometry recorded |
| webhooks | test_thousand_signed_webhook_events_real_broker_handoff | 10 signed raw-body requests ×100 events; durable inbox and actual RabbitMQ/CLI handoff for1000 notices |
| aggregate | test_million_aggregate_exact_scoped_currency_results | 1000000 constrained fixture records; current authorized50-row reference folds, distinct USD/EUR totals and repeatability |
| api | test_fifty_authenticated_api_clients_preserve_local_reads | 50 independent authenticated ASGI clients, real BFF/PG and10000 fixture rows, provider acquisition forbidden |

The capacity/aggregate/API fixture setup directly inserts canonical facts using
maintenance authority with every constraint and event trigger enabled. This is
explicitly setup, not provider acquisition or an end-to-end ingestion benchmark.
Each selected setup transaction contains at most10 records and uses a local1500ms statement
budget. Setup and measured operations are timed separately. The actual25000 writer
case is the end-to-end ingestion load evidence. These inputs do not change the
accepted Mock scenario10000 ceiling or its golden oracle.

The protected reference fold materializes up to50 authorized candidate IDs before
looking up exact current versions and evaluating posted/reconciliation eligibility.
First/next keyset statements use explicit tenant/workspace and stable ID order;
fully filtered windows still advance the candidate cursor. Both underlying tables
retain RLS. This test-only query hardening is not a confirmed diagnosis of the
intermittent capacity timeout, nor a new product aggregate endpoint. Complete
counts, both writer passes and exact currency/identity/event oracles remain.

Only capacity/aggregate use `maintenance_ledger` before the unchanged legacy
ledger finalizer. After all source/read/event oracles it validates the exact
disposable synthetic instance/tenant/workspace/Mock namespace and load prefix,
rejects unexpected subscriptions/derived children, drains existing envelopes by
keyset and commits at most128 source IDs per cleanup batch. Real deletion triggers
and deferred current-version FKs remain active; emitted deletion envelopes and
stream revision increments are verified before their scoped cleanup. Other scopes
and load profiles are unchanged. This bounds live teardown additions, not physical
MVCC/WAL high-water; native10k rehearsal and the owned resource watchdog remain
required before1M. No DDL, trigger suppression or product deletion API is used.

The50-client boundary is in-process internal HTTP/ASGI plus actual database and
BFF authorization; it does not measure TCP/TLS/browser transport. The existing
API P95<500ms and webhook ACK P95<2s targets remain explicit assertions. Notification
completion lag is an observable conservative bound on start, not a fabricated
exact processing-start timestamp. The P95<30s start and defined-workload incremental
P95<60s targets need their own measured boundary before claiming fulfillment.
Future production monthly99.9% availability is not demonstrated by these runs.

### Capacity and execution safety

The first capacity case writes only a technical0600 receipt at
`/tmp/p125-capacity.json`. Root must copy it before destroying the owned profile.
It records the exact fixture file SHA256, observed PG/table/index sizes and actual
WAL LSN growth. The default conservative envelope for1M remains baseline DB +
twice projected relation growth + all projected WAL unrecycled. A separately
selected `checkpoint-bounded` test model uses baseline DB + projected relation
growth +10% relation headroom (rounded up) +192MiB checkpoint reserve. It requires
actual PG max/min WAL64/32MiB, fsync/full-page writes on, archive mode off and no
slots; the test reads and verifies settings without changing the server. Both
models also retain the harness's buffers/connection settings. Neither projection
is a guaranteed filesystem bound; the owned volume cap is the enforced ceiling.
No unrelated image/log/history pruning is allowed.

The1M profile requires the copied receipt via
`FINCOPILOT_P125_CAPACITY_RECEIPT` and root's measured/approved owned volume budget
via `FINCOPILOT_P125_VOLUME_LIMIT_BYTES`; it checks the fixture hash and byte
budget before setup. `FINCOPILOT_P125_BUDGET_MODEL` selects `conservative` (default)
or the explicit `checkpoint-bounded` model; observations retain actual settings
and the calculated minimum. This is not production capacity approval. Parent-supplied
host figures (6GiB total,4.3GiB available, initially6.2GiB disk free) are not a new
measurement by this lane. After the fresh build root reported5270736896 free
bytes and retains4GB reserve. No1M provisioning/execution is inferred from that.

Existing default limits are PG384MiB/192MiB tmpfs/0.5CPU/max20 connections;
app pool3/pool timeout0.5s; worker login4 and pool1; runner512MiB/0.75CPU;
RabbitMQ256MiB/0.5CPU/64MiB tmpfs. The accepted10k golden separately used
PG768MiB/512MiB tmpfs after a fresh available-memory guard. Bank connections and
API clients are not physical PostgreSQL sockets. Root serializes native work
under the existing common lock; this lane does not alter infrastructure.

## Privacy recovery and history-plan handoff

`p125_privacy_cases.py::test_two_live_erasures_then_old_authority_replay_stays_quarantined`
is selected by `FINCOPILOT_P125_PROFILE=privacy`. It performs two actual Owner
reauthenticated jobs and restricted worker erasures with an explicit regrant and
new source data between them. It then injects an old authority/job snapshot in
SQL, observes the known40001 repeated-fence replay conflict, and requires API503
and worker denial while metadata stays available. The injected fault is restored
to the already-tested live state in cleanup. This SQL simulation is not a genuine
backup restore and not a supported recovery workaround.

A passing quarantine security negative does not establish successful automatic
recovery of two deletion intents from a snapshot predating both. That operational
limitation was explicitly retained from accepted P1-21. Genuine single-deletion
PG dump/restore is separate accepted evidence; a repeated genuine restore remains
an explicit handoff/limitation, never a fabricated pass or an implicit source
contract extension. P1-26 must preserve that distinction.

HIST-02 scoped-range optimization and HIST-04 enrichment reuse remain proposed;
P1-25 tests adopted behavior without silently implementing those optimizations.
The existing local history test already forbids Quiltt._request and asserts zero
provider calls. Protected artifacts/journal and true restore do not prove that a
named DB volume is encrypted, or that RPO/RTO/backup-retention terms are approved.
No production provider/commercial/storage rights are inferred. Historical managed
FinGoal/Quiltt Sandbox observations remain separate from Mock load and fresh
provider experiments. Unsupported refresh403, business-bank coverage, external
imports/deletion and production/retention terms retain their recorded limitations.

P1-23 manual/CSV is a separately owned optional lane with0032 reserved. These
required profiles do not write its APIs, migration, generated client or tests.
Root integrates optional behavior and reruns affected final source evidence.
Independent phase review and next-phase authorization remain separate gates.
