#!/usr/bin/env python3
"""Fail closed on absent, partial, failed or unexpectedly skipped pytest evidence.

Only backend-current may omit the enumerated broker-only cases; the workers
profile must execute them successfully. Never print testcase diagnostics: JUnit
can contain private SQL parameters or credentials on an assertion failure.
"""

import argparse
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

WORKER_REASON = "Requires the dedicated isolated verify-workers.py harness"
WORKER_CASES = {
    "test_analytics_jobs_workers": {
        "test_actual_analytics_worker_process_persistent_restart_duplicate_and_dirty_recovery[trusted_history_source0]"
    },
    "test_privacy_lifecycle_workers": {
        "test_actual_privacy_export_runtime_persistent_restart_and_duplicate_delivery",
        "test_actual_privacy_delete_budget_independence_with_queued_history_and_revocation",
    },
    "test_data_quality": {"test_worker_cannot_execute_human_quality_authorization"},
    "test_domain_events": {
        "test_broker_receipt_commit_serializes_before_successful_revocation",
        "test_broker_receipt_duplicate_reorder_and_privilege_negatives",
        "test_broker_late_claim_cannot_recreate_revoked_or_deleted_data[consent]",
        "test_broker_late_claim_cannot_recreate_revoked_or_deleted_data[deleted]",
        "test_broker_late_claim_cannot_recreate_revoked_or_deleted_data[principal]",
        "test_broker_late_claim_cannot_recreate_revoked_or_deleted_data[tenant]",
        "test_actual_event_worker_persistent_queue_and_lost_ack_replay",
    },
    "test_reconciliation": {
        "test_confirmed_category_on_shadow_prevents_implicit_reconciliation_loss",
        "test_confirmed_purpose_on_shadow_prevents_implicit_reconciliation_loss",
        "test_confirmed_alias_enrichment_keeps_both_sources_and_current_bank_revision",
        "test_reconnection_reference_maps_without_recreating_canonical_account_or_transaction",
        "test_partial_and_multiple_captures_are_not_automatically_paired",
        "test_page_failure_rolls_back_bank_observations_facts_and_checkpoint",
        "test_pending_posted_preserves_identity_decisions_history_and_revalidates_allocations",
        "test_source_revision_cas_and_competing_observation_cannot_overwrite",
        "test_explicit_mock_removal_retains_history_and_absence_never_removes",
        "test_identical_genuine_purchases_stay_distinct_until_explicit_confirmation",
        "test_confirmed_cross_provider_account_and_transaction_identity_cutover_and_rollback",
        "test_reconciliation_denies_wrong_or_revoked_authority[owner]",
        "test_reconciliation_denies_wrong_or_revoked_authority[tenant]",
        "test_reconciliation_denies_wrong_or_revoked_authority[consent]",
        "test_reconciliation_runtime_cannot_read_or_mutate_private_evidence",
    },
    "test_incremental_sync": {
        "test_lost_notification_periodic_snapshot_recovers_available_changes",
        "test_inflight_requests_coalesce_without_crossing_captured_barrier",
        "test_initial_import_delays_but_does_not_drop_incremental_request",
        "test_retry_after_survives_stop_new_run_and_other_binding",
        "test_circuit_and_retry_exhaustion_require_explicit_new_policy",
        "test_revoked_polling_authority_cannot_resume[consent]",
        "test_revoked_polling_authority_cannot_resume[configuration]",
        "test_revoked_polling_authority_cannot_resume[principal]",
        "test_polling_owner_tenant_principal_and_private_writers_denied",
        "test_page_failure_keeps_poll_barrier_checkpoint_and_circuit_state",
        "test_unordered_changed_snapshot_is_gap_not_stale_overwrite",
        "test_generic_verified_notice_real_broker_crash_and_duplicate_recovery",
    },
    "test_initial_sync": {
        "test_all_available_pages_partial_history_exact_metadata_and_idempotence",
        "test_interrupted_page_retries_keep_checkpoint_and_fence_expired_claim",
        "test_current_consent_at_schedule_start_commit_and_regrant[schedule]",
        "test_current_consent_at_schedule_start_commit_and_regrant[start]",
        "test_current_consent_at_schedule_start_commit_and_regrant[commit]",
        "test_current_consent_at_schedule_start_commit_and_regrant[regrant]",
        "test_owner_cross_tenant_principal_and_direct_dml_denied",
        "test_same_source_schedules_and_deliveries_are_serialized",
        "test_unordered_history_and_incomplete_snapshots_preserve_confirmed_state",
        "test_corrupt_page_rolls_back_facts_metadata_checkpoint_and_outbox",
        "test_verified_historical_wakeup_real_broker_crash_and_duplicate_recovery",
        "test_source_generation_lifecycle_and_identity_changes_cancel_stale_work[binding]",
        "test_source_generation_lifecycle_and_identity_changes_cancel_stale_work[profile]",
        "test_source_generation_lifecycle_and_identity_changes_cancel_stale_work[configuration]",
        "test_source_generation_lifecycle_and_identity_changes_cancel_stale_work[context]",
        "test_source_generation_lifecycle_and_identity_changes_cancel_stale_work[disconnect]",
        "test_source_generation_lifecycle_and_identity_changes_cancel_stale_work[namespace]",
        "test_source_generation_lifecycle_and_identity_changes_cancel_stale_work[tenant]",
        "test_source_generation_lifecycle_and_identity_changes_cancel_stale_work[membership]",
        "test_source_generation_lifecycle_and_identity_changes_cancel_stale_work[principal]",
        "test_retry_after_is_durable_and_does_not_advance_source_checkpoint",
        "test_existing_mock_port_uses_same_writer_without_rescaling_or_currency_merge",
    },
    "test_webhook_worker": {
        f"test_persistent_notification_queue_duplicates_revocation_and_worker_scope[{origin}]"
        for origin in ("MOCK", "MX", "FINICITY")
    },
    "test_workers": {
        "test_durable_duplicate_and_scoped_worker_privileges",
        "test_real_broker_duplicate_delivery",
        "test_actual_runtime_entrypoint_completes_authorized_demo",
        "test_crash_after_commit_before_ack_is_redelivered_without_second_effect",
        "test_worker_restart_processes_queued_persistent_task",
        "test_real_transient_lock_retries_then_commits_once",
        "test_retry_exhaustion_goes_to_failed_queue_with_no_effect",
        "test_revocation_denies_queued_task_without_effect[scope]",
        "test_revocation_denies_queued_task_without_effect[principal]",
        "test_revocation_denies_queued_task_without_effect[tenant]",
        "test_revocation_denies_queued_task_without_effect[owner]",
        "test_scope_roots_are_immutable_and_revocation_serializes_with_commit",
        "test_malformed_payload_does_not_reach_storage_or_failed_queue",
    },
    "test_observability": {
        "test_actual_api_to_prefork_worker_correlation_and_private_metrics",
        "test_duplicate_delivery_prefork_metrics_are_attempts_not_financial_effects",
    },
    "test_privacy_workers": {
        "test_revoked_consent_denies_real_broker_delivery_and_regrant_does_not_resurrect_scope",
        "test_inflight_worker_commits_before_successful_consent_revocation",
        "test_missing_or_wrong_purpose_consent_binding_fails_closed",
        "test_worker_consent_binding_cannot_be_rewritten_to_resurrect_a_queued_scope",
        "test_namespace_worker_principal_and_scope_changes_are_audited_as_private_operator_events",
    },
}
BROKER_TESTS = frozenset(
    ("tests.backend.integration." + module, name)
    for module, names in WORKER_CASES.items()
    for name in names
)
MIGRATION = (
    "tests.backend.integration.test_database",
    "test_clean_migration_idempotence_and_runtime_role",
)
RECOVERY = ("tests.backend.integration.prepare_recovery", "test_checkpoint")
PRIVACY_RESTORE = (
    "tests.backend.integration.prepare_privacy_restore",
    "test_checkpoint",
)
GOLDEN = (
    "tests.backend.integration.test_mock_golden",
    "test_ten_thousand_golden_pages_replay_keeps_ids_versions_events",
)
LOAD_CASES = {
    "capacity": "test_capacity_ten_thousand_before_million",
    "profile": "test_profile_twenty_five_thousand_actual_writer_replay",
    "connections": "test_hundred_logical_connections_use_bounded_actual_sync",
    "webhooks": "test_thousand_signed_webhook_events_real_broker_handoff",
    "api": "test_fifty_authenticated_api_clients_preserve_local_reads",
    "aggregate": "test_million_aggregate_exact_scoped_currency_results",
}
LOAD_IDENTITIES = {
    "phase1-load-" + name: ("tests.backend.integration.p125_load_cases", case)
    for name, case in LOAD_CASES.items()
}

BATCH_INVARIANTS = frozenset(
    {
        (
            "tests.backend.integration.test_mock_scenarios",
            "test_s01_normal_sync_and_replayed_hint_have_one_effect",
        ),
        (
            "tests.backend.integration.test_mock_scenarios",
            "test_s02_delayed_delivery_is_unknown_then_arrives",
        ),
        (
            "tests.backend.integration.test_mock_scenarios",
            "test_s03_duplicate_webhooks_and_sync_replay_have_one_effect",
        ),
        (
            "tests.backend.integration.test_mock_scenarios",
            "test_s04_out_of_order_events_cannot_publish_old_bank_revision",
        ),
        (
            "tests.backend.integration.test_mock_scenarios",
            "test_s05_s06_source_changes_require_explicit_canonical_review[5-pending_posted]",
        ),
        (
            "tests.backend.integration.test_mock_scenarios",
            "test_s05_s06_source_changes_require_explicit_canonical_review[6-revise]",
        ),
        (
            "tests.backend.integration.test_mock_scenarios",
            "test_s07_absence_never_deletes_and_explicit_mock_removal_retains_history",
        ),
        (
            "tests.backend.integration.test_mock_scenarios",
            "test_s08_expired_authorization_requires_explicit_repair_and_new_run",
        ),
        (
            "tests.backend.integration.test_mock_scenarios",
            "test_s09_s10_rate_limit_and_partial_page_failure_recover_without_duplicate_effects[10]",
        ),
        (
            "tests.backend.integration.test_mock_scenarios",
            "test_s09_s10_rate_limit_and_partial_page_failure_recover_without_duplicate_effects[9]",
        ),
        (
            "tests.backend.integration.test_mock_scenarios",
            "test_s11_account_reference_change_is_quarantined_until_explicit_proof_and_link",
        ),
        (
            "tests.backend.integration.test_mock_scenarios",
            "test_s12_delayed_enrichment_preserves_bank_and_manual_confirmation",
        ),
        (
            "tests.backend.integration.test_mock_scenarios",
            "test_s13_consent_revocation_during_fetch_fences_commit_and_old_run_after_regrant",
        ),
        (
            "tests.backend.integration.test_mock_scenarios",
            "test_s14_cross_provider_duplicate_needs_explicit_account_and_transaction_link",
        ),
        (
            "tests.backend.integration.test_mock_scenarios",
            "test_s15_foreign_workspace_actor_and_tenant_cannot_read_or_schedule_then_owner_recovers",
        ),
        (
            "tests.backend.integration.test_privacy_http_guard",
            "test_async_financial_transactions_serialize_authority_and_recheck_failed_intent",
        ),
        (
            "tests.backend.integration.test_privacy_http_guard",
            "test_configured_privacy_preserves_metadata_denials_during_financial_session_fanout",
        ),
        (
            "tests.backend.integration.test_privacy_http_guard",
            "test_admitted_financial_waiters_leave_pool_available_for_metadata",
        ),
        (
            "tests.backend.integration.test_privacy_http_guard",
            "test_session_cleanup_failure_releases_authority_after_physical_close[runtime]",
        ),
        (
            "tests.backend.integration.test_privacy_http_guard",
            "test_session_cleanup_failure_releases_authority_after_physical_close[cancelled]",
        ),
        (
            "tests.backend.integration.test_privacy_http_guard",
            "test_session_connection_failure_before_checkout_does_not_strand_authority",
        ),
        (
            "tests.backend.integration.test_privacy_lifecycle",
            "test_erasure_preflight_conflict_keeps_intent_job_head_and_foreign_attribution_unchanged",
        ),
        (
            "tests.backend.integration.test_privacy_lifecycle",
            "test_live_connector_escrow_survives_cleanup_failure_until_verified_revoke",
        ),
        (
            "tests.backend.integration.test_privacy_lifecycle",
            "test_owner_erase_after_revocation_preserves_other_scope_and_has_truthful_backup_receipt",
        ),
        (
            "tests.backend.integration.test_privacy_lifecycle",
            "test_owner_export_uses_restricted_worker_encrypted_chunks_current_session_and_expiry",
        ),
        (
            "tests.backend.integration.test_privacy_lifecycle",
            "test_privacy_action_requires_real_signed_fresh_same_actor_and_exact_one_use",
        ),
        (
            "tests.backend.integration.test_privacy_lifecycle",
            "test_private_job_tables_and_worker_capabilities_are_not_app_grants",
        ),
        (
            "tests.backend.integration.test_privacy_lifecycle",
            "test_projection_export_is_exactly_eight_fields_and_recipient_cannot_erase_or_read_source",
        ),
        (
            "tests.backend.integration.test_privacy_lifecycle",
            "test_projection_revoke_cancels_queued_export_and_denies_prepared_download",
        ),
        (
            "tests.backend.integration.test_privacy_lifecycle",
            "test_projection_revoke_replay_keeps_grant_denied_with_source_consent_active",
        ),
        (
            "tests.backend.integration.test_privacy_lifecycle",
            "test_replayed_source_revoke_suppresses_old_restored_consent",
        ),
        (
            "tests.backend.integration.test_privacy_lifecycle",
            "test_sandbox_shared_profile_erase_is_local_only_preserves_other_binding_and_staging_is_gone",
        ),
        (
            "tests.backend.integration.test_privacy_lifecycle",
            "test_private_binding_audit_rejects_missing_foreign_and_stale_proof[missing]",
        ),
        (
            "tests.backend.integration.test_privacy_lifecycle",
            "test_private_binding_audit_rejects_missing_foreign_and_stale_proof[foreign_workspace]",
        ),
        (
            "tests.backend.integration.test_privacy_lifecycle",
            "test_private_binding_audit_rejects_missing_foreign_and_stale_proof[stale_claim]",
        ),
        (
            "tests.backend.integration.test_privacy_lifecycle",
            "test_private_binding_audit_rejects_missing_foreign_and_stale_proof[stale_registration]",
        ),
        (
            "tests.backend.integration.test_privacy_lifecycle",
            "test_unverified_private_erasure_receipt_cannot_commit",
        ),
        (
            "tests.backend.integration.test_privacy_lifecycle",
            "test_worker_rejects_another_principal_claim_and_actual_current_authority",
        ),
        (
            "tests.backend.integration.test_privacy_worker_guard",
            "test_existing_engine_denies_new_unacknowledged_suppression_before_statement",
        ),
        (
            "tests.backend.integration.test_privacy_worker_guard",
            "test_generic_worker_cannot_acknowledge_or_read_private_suppression_state",
        ),
        (
            "tests.backend.integration.test_privacy_worker_guard",
            "test_native_worker_lock_spans_commit_and_release_after_checkin",
        ),
        (
            "tests.backend.integration.test_privacy_worker_guard",
            "test_old_database_watermark_denies_existing_worker_after_previously_valid_head",
        ),
        (
            "tests.backend.integration.test_provider_usage",
            "test_actual_worker_cannot_choose_foreign_or_revoked_usage_scope[consent]",
        ),
        (
            "tests.backend.integration.test_provider_usage",
            "test_actual_worker_cannot_choose_foreign_or_revoked_usage_scope[lease]",
        ),
        (
            "tests.backend.integration.test_provider_usage",
            "test_actual_worker_cannot_choose_foreign_or_revoked_usage_scope[null_lease]",
        ),
        (
            "tests.backend.integration.test_provider_usage",
            "test_actual_worker_cannot_choose_foreign_or_revoked_usage_scope[principal]",
        ),
        (
            "tests.backend.integration.test_provider_usage",
            "test_actual_worker_cannot_choose_foreign_or_revoked_usage_scope[privacy_operation]",
        ),
        (
            "tests.backend.integration.test_provider_usage",
            "test_actual_worker_cannot_choose_foreign_or_revoked_usage_scope[tenant]",
        ),
        (
            "tests.backend.integration.test_provider_usage",
            "test_actual_worker_receipt_and_assigned_workload_have_no_source_fields",
        ),
        (
            "tests.backend.integration.test_provider_usage",
            "test_caller_cannot_select_privacy_exemption_or_execute_private_seam",
        ),
        (
            "tests.backend.integration.test_provider_usage",
            "test_exact_priced_budget_and_immutable_quote_version",
        ),
        (
            "tests.backend.integration.test_provider_usage",
            "test_explicit_quota_serializes_concurrent_reservations",
        ),
        (
            "tests.backend.integration.test_provider_usage",
            "test_metadata_before_financial_consent_and_revoked_bank_acquisition",
        ),
        (
            "tests.backend.integration.test_provider_usage",
            "test_only_trusted_privacy_authority_can_record_exempt_usage",
        ),
        (
            "tests.backend.integration.test_provider_usage",
            "test_quote_version_cannot_change_denomination_or_provenance_by_adding_operation[EUR-synthetic-contract]",
        ),
        (
            "tests.backend.integration.test_provider_usage",
            "test_quote_version_cannot_change_denomination_or_provenance_by_adding_operation[USD-different-evidence]",
        ),
        (
            "tests.backend.integration.test_provider_usage",
            "test_replayed_attempt_key_cannot_dispatch_or_charge_twice",
        ),
        (
            "tests.backend.integration.test_provider_usage",
            "test_reservation_survives_caller_rollback_and_unknown_completion",
        ),
        (
            "tests.backend.integration.test_provider_usage",
            "test_scope_direct_tables_foreign_actor_and_stale_policy_are_denied",
        ),
        (
            "tests.backend.integration.test_provider_usage",
            "test_unknown_estimate_is_not_zero_and_priced_caps_fail_closed",
        ),
    }
)

QUILTT_ORIGIN_IDENTITIES = (
    frozenset(
        ("tests.backend.integration.test_quiltt_origin", name + "[" + origin + "]")
        for origin in ("MOCK", "PLAID", "MX", "FINICITY")
        for name in (
            "test_origin_survives_complete_discover_parallel_replay_without_financial_import",
            "test_display_origin_mismatch_is_rejected_before_any_profile_or_session",
            "test_availability_exposes_only_configured_origin_and_bff_rejects_different_consent",
            "test_protected_config_cannot_reinterpret_existing_database_configuration",
            "test_configuration_and_bound_origin_are_immutable_even_for_maintenance",
        )
    )
    | frozenset(
        ("tests.backend.integration.test_quiltt_origin", name + "[" + option + "-" + origin + "]")
        for origin in ("MOCK", "PLAID", "MX", "FINICITY")
        for name, options in (
            (
                "test_backend_wrong_origin_cannot_stage_or_bind_account",
                ("connection", "account", "both"),
            ),
            (
                "test_config_generation_change_invalidates_receipt_before_canonical_import",
                ("issued", "verified"),
            ),
            (
                "test_sql_finish_cannot_forge_origin_and_legacy_overload_stays_mock_only",
                ("False", "True"),
            ),
            (
                "test_origin_receipt_remains_actor_browser_nonce_and_tenant_scoped",
                ("actor", "browser", "nonce", "tenant"),
            ),
        )
        for option in options
    )
    | frozenset(
        (
            "tests.backend.integration.test_quiltt_origin_pipeline",
            "test_actual_origin_claim_http_normalization_and_canonical_writer_pipeline["
            + origin
            + "]",
        )
        for origin in ("MOCK", "PLAID", "MX", "FINICITY")
    )
)
QUILTT_ORIGIN_IDENTITIES |= frozenset(
    (
        "tests.backend.integration.test_quiltt_hosted_import_pipeline",
        "test_explicit_owned_import_real_bff_worker_canonical_balances_and_current_consent["
        + mode
        + f"-{origin}]",
    )
    for origin in ("PLAID", "MX", "FINICITY")
    for mode in ("stable", "consent_revoked_before_commit")
)
QUILTT_ORIGIN_IDENTITIES |= frozenset(
    (
        "tests.backend.integration.test_quiltt_hosted_import_pipeline",
        "test_quiltt_lifecycle_metadata_revalidates_real_owner_consent_and_current_revision["
        + mode
        + f"-{origin}]",
    )
    for origin in ("PLAID", "MX", "FINICITY")
    for mode in ("consent_revoked", "disconnect")
)
QUILTT_ORIGIN_IDENTITIES |= frozenset(
    {
        (
            "tests.backend.integration.test_quiltt_hosted_import_pipeline",
            f"test_quiltt_lifecycle_denies_hidden_secondary_profile_scope_before_metadata_read[{origin}]",
        )
        for origin in ("PLAID", "MX", "FINICITY")
    }
)

QUILTT_ORIGIN_IDENTITIES |= frozenset(
    ("tests.backend.integration.test_connection_lifecycle", case)
    for route in ("MOCK", "MX", "FINICITY")
    for case in (
        f"test_sandbox_repair_reuses_exact_ids_and_escrow_cleanup_without_profile_revocation[{route}]",
        *(
            f"test_sandbox_repair_rechecks_identity_and_authority_before_finish[{route}-{cause}]"
            for cause in ("replacement", "disconnect", "consent", "configuration", "namespace")
        ),
    )
)

REQUIRED_INTEGRATION = (
    BROKER_TESTS
    | BATCH_INVARIANTS
    | {
        *{
            (
                "tests.backend.integration.test_session_cache",
                f"test_short_cache_contention_preserves_session_and_scope[{scope}]",
            )
            for scope in ("unselected", "mismatched", "stale")
        },
        (
            "tests.backend.integration.test_session_cache",
            "test_persistent_cache_contention_fails_closed_and_recovers",
        ),
        (
            "tests.backend.integration.test_session_cache",
            "test_cancelled_cache_wait_does_not_leak_capacity_or_session",
        ),
        (
            "tests.backend.integration.test_demo_reset_batches",
            "test_batch_cannot_commit_partial_reset_and_cannot_read_private_marker",
        ),
        (
            "tests.backend.integration.test_demo_reset_batches",
            "test_finalizer_sql_failure_rolls_back_all_batches_inside_live_outer_transaction",
        ),
        (
            "tests.backend.integration.test_data_quality",
            "test_local_success_and_empty_history_are_not_bank_completeness",
        ),
        (
            "tests.backend.integration.test_data_quality",
            "test_foreign_tenant_admin_and_no_consent_never_leak_account_references",
        ),
        (
            "tests.backend.integration.test_data_quality",
            "test_quality_locks_authorization_through_commit_and_revoke_removes_all_counts",
        ),
        (
            "tests.backend.integration.test_domain_events",
            "test_atomic_rollback_idempotent_source_retry_and_strict_envelope",
        ),
        (
            "tests.backend.integration.test_domain_events",
            "test_dispatch_crash_windows_reclaim_fences_and_bounded_poison",
        ),
        (
            "tests.backend.integration.test_domain_events",
            "test_competing_dispatchers_claim_once_and_reordering_suppresses_old_revision",
        ),
        (
            "tests.backend.integration.test_domain_events",
            "test_bulk_physical_deletion_keeps_atomic_tombstones_and_no_replay",
        ),
        MIGRATION,
        (
            "tests.backend.integration.test_finance",
            "test_atomic_exact_allocations_and_invalid_prior_state",
        ),
        (
            "tests.backend.integration.test_financial_tenants",
            "test_cross_tenant_every_financial_lineage_fk",
        ),
        (
            "tests.backend.integration.test_tenancy",
            "test_real_runtime_rls_context_grants_and_no_admin_write_bypass",
        ),
        (
            "tests.backend.integration.test_privacy",
            "test_inflight_financial_write_serializes_before_successful_revocation",
        ),
        (
            "tests.backend.integration.test_provider_gateway",
            "test_foreign_source_and_tenant_are_denied_before_adapter_call",
        ),
        (
            "tests.backend.integration.test_workspaces",
            "test_membership_revocation_serializes_with_workspace_write",
        ),
    }
)
MANUAL_IDENTITIES = {
    (
        "tests.backend.integration.test_manual_import",
        "test_actual_bff_manual_endpoints_reject_wrong_tenant_and_validate_stream",
    ),
    (
        "tests.backend.integration.test_manual_import",
        "test_manual_stable_identity_replay_and_exact_financial_events",
    ),
    (
        "tests.backend.integration.test_manual_import",
        "test_privacy_erases_receipts_in_128_row_steps_and_preserves_other_scope",
    ),
    (
        "tests.backend.integration.test_manual_import",
        "test_concurrent_same_request_commits_once_and_account_payload_is_cas",
    ),
    (
        "tests.backend.integration.test_manual_import",
        "test_identical_purchases_without_ids_require_review_and_stay_distinct",
    ),
    (
        "tests.backend.integration.test_manual_import",
        "test_manual_provenance_export_and_erasure_follow_existing_privacy",
    ),
    (
        "tests.backend.integration.test_manual_import",
        "test_foreign_owner_provider_account_and_revocation_cannot_import",
    ),
}
ANALYTICS_IDENTITIES = {
    (
        "tests.backend.integration.test_analytics_scope",
        "test_owner_header_metadata_prunes_only_ineligible_hydration_under_real_rls",
    ),
    (
        "tests.backend.integration.test_analytics_scope",
        "test_empty_filtered_header_pages_keep_cursor_and_revision_correction_fence",
    ),
    (
        "tests.backend.integration.test_analytics_scope",
        "test_owner_views_use_only_current_authorized_source_kind[personal]",
    ),
    (
        "tests.backend.integration.test_analytics_scope",
        "test_owner_views_use_only_current_authorized_source_kind[business-a]",
    ),
    (
        "tests.backend.integration.test_analytics_scope",
        "test_owner_views_use_only_current_authorized_source_kind[household-existing-owner]",
    ),
    (
        "tests.backend.integration.test_analytics_scope",
        "test_unified_preserves_owner_sources_and_canonical_account_dedup",
    ),
    (
        "tests.backend.integration.test_analytics_scope",
        "test_membership_and_context_labels_never_authorize_sources[wrong-kind]",
    ),
    (
        "tests.backend.integration.test_analytics_scope",
        "test_membership_and_context_labels_never_authorize_sources[unshared-household]",
    ),
    (
        "tests.backend.integration.test_analytics_scope",
        "test_membership_and_context_labels_never_authorize_sources[other-owner]",
    ),
    (
        "tests.backend.integration.test_analytics_scope",
        "test_foreign_tenant_admin_and_account_references_are_denied",
    ),
    (
        "tests.backend.integration.test_analytics_scope",
        "test_owner_scope_cache_and_evidence_never_collide_across_workspaces",
    ),
    (
        "tests.backend.integration.test_analytics_scope",
        "test_owner_period_scope_is_bound_to_evidence_and_cache",
    ),
    (
        "tests.backend.integration.test_analytics_scope",
        "test_owner_source_revision_invalidates_saved_evidence_and_cache",
    ),
    (
        "tests.backend.integration.test_analytics_scope",
        "test_revoked_owner_consent_denies_saved_scope_evidence_and_cache",
    ),
    (
        "tests.backend.integration.test_analytics_scope",
        "test_owner_cache_validation_delivers_fresh_authorized_payload",
    ),
    (
        "tests.backend.integration.test_analytics_scope",
        "test_recipient_totals_are_exact_selected_expense_parts_and_eight_fields",
    ),
    (
        "tests.backend.integration.test_analytics_scope",
        "test_recipient_selected_grant_evidence_and_cache_are_scope_bound",
    ),
    (
        "tests.backend.integration.test_analytics_scope",
        "test_recipient_saved_selection_evidence_and_cache_cannot_survive_changed_authority[grant]",
    ),
    (
        "tests.backend.integration.test_analytics_scope",
        "test_recipient_saved_selection_evidence_and_cache_cannot_survive_changed_authority[consent]",
    ),
    (
        "tests.backend.integration.test_analytics_scope",
        "test_recipient_saved_selection_evidence_and_cache_cannot_survive_changed_authority[source]",
    ),
    (
        "tests.backend.integration.test_analytics_scope",
        "test_recipient_saved_selection_evidence_and_cache_cannot_survive_changed_authority[membership]",
    ),
    (
        "tests.backend.integration.test_analytics_scope",
        "test_owner_or_foreign_tenant_is_not_a_recipient_grant_bypass",
    ),
    (
        "tests.backend.integration.test_analytics_scope",
        "test_recipient_cache_validation_rereads_instead_of_delivering_cached_payload",
    ),
    (
        "tests.backend.integration.test_analytics_scope",
        "test_unproven_duplicate_contribution_withholds_total_without_source_writes",
    ),
}
ANALYTICS_RACE_IDENTITIES = {
    ("tests.backend.integration.test_analytics_races", name)
    for name in (
        "test_analytics_function_only_downgrade_upgrade_preserves_nonempty_data_and_acl",
        "test_owner_read_serializes_consent_revocation_and_denies_saved_authority",
        "test_recipient_read_serializes_grant_revocation_and_denies_saved_authority",
        "test_analytics_functions_keep_fixed_search_path_and_no_private_table_authority[owner-authority]",
        "test_analytics_functions_keep_fixed_search_path_and_no_private_table_authority[recipient-selected]",
    )
}
ECONOMIC_RELATIONSHIP_IDENTITIES = frozenset(
    [
        (
            "tests.backend.integration.test_economic_relationship_invariants",
            "test_partial_refunds_conserve_purchase_and_each_refund",
        ),
        (
            "tests.backend.integration.test_economic_relationship_invariants",
            "test_refund_endpoint_cannot_be_consumed_twice",
        ),
        (
            "tests.backend.integration.test_economic_relationship_invariants",
            "test_parallel_refunds_cannot_overconsume_one_purchase",
        ),
        (
            "tests.backend.integration.test_economic_relationship_invariants",
            "test_rejection_survives_reproposal_and_auto_attempt",
        ),
        (
            "tests.backend.integration.test_economic_relationship_invariants",
            "test_relationship_request_replay_is_current_and_collision_is_denied",
        ),
        (
            "tests.backend.integration.test_economic_relationship_invariants",
            "test_source_revision_invalidates_link_without_rewriting_allocations",
        ),
        (
            "tests.backend.integration.test_economic_relationship_invariants",
            "test_pending_source_cannot_be_manually_confirmed",
        ),
        (
            "tests.backend.integration.test_economic_relationship_invariants",
            "test_saved_relationship_and_evidence_do_not_survive_consent_revocation",
        ),
        (
            "tests.backend.integration.test_economic_relationship_invariants",
            "test_incompatible_source_pair_cannot_be_confirmed[refund-needs-negative-purchase]",
        ),
        (
            "tests.backend.integration.test_economic_relationship_invariants",
            "test_incompatible_source_pair_cannot_be_confirmed[refund-needs-positive-credit]",
        ),
        (
            "tests.backend.integration.test_economic_relationship_invariants",
            "test_incompatible_source_pair_cannot_be_confirmed[no-implicit-fx]",
        ),
        (
            "tests.backend.integration.test_economic_relationship_invariants",
            "test_incompatible_source_pair_cannot_be_confirmed[transfer-needs-full-pair]",
        ),
        (
            "tests.backend.integration.test_economic_relationship_invariants",
            "test_business_projection_does_not_grant_economic_source_access",
        ),
        (
            "tests.backend.integration.test_economic_relationship_invariants",
            "test_relationship_and_history_keysets_preserve_every_current_receipt",
        ),
        (
            "tests.backend.integration.test_economic_relationship_invariants",
            "test_economic_private_tables_and_internal_proof_functions_are_not_app_grants",
        ),
        (
            "tests.backend.integration.test_economic_relationship_privacy",
            "test_owner_export_merges_economic_and_purpose_history_without_keyset_loss",
        ),
        (
            "tests.backend.integration.test_economic_relationship_privacy",
            "test_erasure_drains_economic_receipts_in_bounded_batches_before_source_rows",
        ),
        (
            "tests.backend.integration.test_economic_relationship_privacy",
            "test_cross_workspace_erasure_removes_derived_links_preserves_other_bank_and_invalidates_export",
        ),
        (
            "tests.backend.integration.test_economic_relationship_privacy",
            "test_cross_workspace_export_rechecks_other_endpoint_after_revoke",
        ),
        (
            "tests.backend.integration.test_economic_relationship_privacy",
            "test_actual_export_read_fences_new_cross_workspace_relationship_then_cancels_old_proof",
        ),
    ]
)
ECONOMIC_READ_RACE_IDENTITIES = frozenset(
    {
        (
            "tests.backend.integration.test_economic_relationship_invariants",
            "test_waiting_relationship_getter_returns_committed_review_not_stale_confirmed_header",
        )
    }
)
ANALYTICS_HISTORY_IDENTITIES = frozenset(
    [
        (
            "tests.backend.integration.test_analytics_history_proof",
            "test_actual_mock_pages_publish_only_exhausted_current_declared_interval",
        ),
        (
            "tests.backend.integration.test_analytics_history_proof",
            "test_new_acquisition_immediately_invalidates_previous_complete_proof",
        ),
        (
            "tests.backend.integration.test_analytics_history_proof",
            "test_exhausted_bare_source_rows_remain_unknown_instead_of_date_inference",
        ),
        (
            "tests.backend.integration.test_analytics_history_proof",
            "test_inconsistent_attestation_across_actual_pages_cannot_publish_complete",
        ),
        (
            "tests.backend.integration.test_analytics_history_proof",
            "test_current_history_reader_rechecks_owner_and_revoked_consent",
        ),
        (
            "tests.backend.integration.test_analytics_history_proof",
            "test_history_proof_table_and_private_producer_are_not_app_writable",
        ),
        (
            "tests.backend.integration.test_analytics_history_proof",
            "test_history_read_serializes_source_correction_and_old_proof_becomes_unknown",
        ),
    ]
)
ANALYTICS_ADDITIONAL_IDENTITIES = frozenset(
    [
        (
            "tests.backend.integration.test_economic_relationship_reset",
            "test_demo_reset_batches_economic_children_atomically_and_preserves_other_provenance",
        ),
        (
            "tests.backend.integration.test_economic_relationship_reconciliation",
            "test_pending_posted_existing_canonical_transition_revalidates_relationship_without_double_count",
        ),
        (
            "tests.backend.integration.test_analytics_history_proof",
            "test_actual_mock_pages_publish_only_exhausted_current_declared_interval",
        ),
        (
            "tests.backend.integration.test_analytics_history_proof",
            "test_new_acquisition_immediately_invalidates_previous_complete_proof",
        ),
        (
            "tests.backend.integration.test_analytics_history_proof",
            "test_exhausted_bare_source_rows_remain_unknown_instead_of_date_inference",
        ),
        (
            "tests.backend.integration.test_analytics_history_proof",
            "test_inconsistent_attestation_across_actual_pages_cannot_publish_complete",
        ),
        (
            "tests.backend.integration.test_analytics_history_proof",
            "test_current_history_reader_rechecks_owner_and_revoked_consent",
        ),
        (
            "tests.backend.integration.test_analytics_history_proof",
            "test_history_proof_table_and_private_producer_are_not_app_writable",
        ),
        (
            "tests.backend.integration.test_analytics_history_proof",
            "test_history_read_serializes_source_correction_and_old_proof_becomes_unknown",
        ),
        (
            "tests.backend.integration.test_analytics_history_proof",
            "test_route_away_and_back_cannot_resurrect_old_verified_history",
        ),
    ]
)
METRIC_RECIPIENT_IDENTITIES = frozenset(
    [
        (
            "tests.backend.integration.test_metric_recipient_readiness",
            "test_recipient_readiness_uses_real_deduplicated_selected_contributions_without_owner_fields",
        ),
        (
            "tests.backend.integration.test_metric_recipient_readiness",
            "test_recipient_missing_profile_is_unknown_without_fabricating_unavailable_grant_evidence",
        ),
        (
            "tests.backend.integration.test_metric_recipient_readiness",
            "test_recipient_saved_readiness_selection_denied_after_real_grant_revoke_even_without_profile",
        ),
        (
            "tests.backend.integration.test_metric_recipient_readiness",
            "test_recipient_readiness_withholds_unproven_overlap_from_existing_projection_producer",
        ),
    ]
)
METRIC_PENDING_IDENTITIES = frozenset(
    [
        (
            "tests.backend.integration.test_metric_pending_evidence",
            "test_actual_complete_source_proves_known_empty_pending_window_only_when_selected",
        ),
        (
            "tests.backend.integration.test_metric_pending_evidence",
            "test_actual_pending_rows_are_collected_without_fabricating_complete_source_proof",
        ),
    ]
)
METRIC_READINESS_IDENTITIES = frozenset(
    [
        (
            "tests.backend.integration.test_metric_readiness_scope",
            "test_missing_metric_profile_recollects_current_owner_and_never_bypasses_revoke",
        ),
        (
            "tests.backend.integration.test_metric_readiness_scope",
            "test_metric_owner_collector_keeps_exact_account_currency_scope_and_current_source_revision",
        ),
        (
            "tests.backend.integration.test_metric_readiness_scope",
            "test_actual_available_null_zero_and_same_clock_new_balance_have_distinct_readiness",
        ),
    ]
)
TRANSFER_MATCHING_IDENTITIES = frozenset(
    [
        (
            "tests.backend.integration.test_transfer_matching",
            "test_card_purchase_and_confirmed_repayment_keep_one_expense_and_literal_cash",
        ),
        (
            "tests.backend.integration.test_transfer_matching",
            "test_internal_transfer_reverse_anchor_reuses_one_confirmation_and_net_zero_cash",
        ),
        (
            "tests.backend.integration.test_transfer_matching",
            "test_cross_entity_transfer_keeps_selected_entity_cash_without_hidden_leg_cancellation",
        ),
        (
            "tests.backend.integration.test_transfer_matching",
            "test_equal_merchant_purchases_are_preserved_as_two_genuine_bank_records",
        ),
        (
            "tests.backend.integration.test_transfer_matching",
            "test_ambiguous_candidates_page_by_visible_counterpart_without_auto_confirmation",
        ),
        (
            "tests.backend.integration.test_transfer_matching",
            "test_candidate_sql_obeys_exact_selected_accounts_currency_period_and_posted_state",
        ),
        (
            "tests.backend.integration.test_transfer_matching",
            "test_missing_and_private_counterparts_have_the_same_nonrevealing_search_result",
        ),
        (
            "tests.backend.integration.test_transfer_matching",
            "test_legacy_reverse_rejection_cannot_be_reoffered_or_bypassed_with_a_second_header",
        ),
        (
            "tests.backend.integration.test_transfer_matching",
            "test_source_correction_invalidates_transfer_exclusion_and_preserves_literal_bank_history",
        ),
        (
            "tests.backend.integration.test_transfer_matching",
            "test_one_sided_current_manual_settlement_uses_existing_confirmation_and_no_fake_counterpart",
        ),
        (
            "tests.backend.integration.test_transfer_matching",
            "test_source_minimum_has_no_overflow_or_impossible_positive_counterpart",
        ),
        (
            "tests.backend.integration.test_transfer_matching",
            "test_matching_read_holds_real_consent_fence_then_saved_selection_is_denied",
        ),
        (
            "tests.backend.integration.test_transfer_matching",
            "test_saved_owner_selection_is_denied_to_another_tenant_member",
        ),
        (
            "tests.backend.integration.test_transfer_matching",
            "test_legacy_reverse_confirmed_header_is_reused_without_double_consumption",
        ),
        (
            "tests.backend.integration.test_transfer_matching",
            "test_matching_index_private_guard_and_owned_ddl_roundtrip_preserve_existing_data",
        ),
    ]
)
ECONOMIC_CONTRIBUTION_IDENTITIES = frozenset(
    [
        (
            "tests.backend.integration.test_economic_contributions",
            "test_confirmed_financing_principal_and_explicit_interest_stay_separate",
        ),
        (
            "tests.backend.integration.test_economic_contributions",
            "test_current_refund_uses_its_own_month_and_authorized_out_of_period_reference",
        ),
        (
            "tests.backend.integration.test_economic_contributions",
            "test_partial_and_multiple_refunds_conserve_source_and_reject_actual_overmatch",
        ),
        (
            "tests.backend.integration.test_economic_contributions",
            "test_concurrent_refund_confirmation_cannot_double_consume_a_purchase",
        ),
        (
            "tests.backend.integration.test_economic_contributions",
            "test_refund_rejection_idempotency_and_source_change_keep_current_evidence_truthful",
        ),
        (
            "tests.backend.integration.test_economic_contributions",
            "test_confirmed_refund_becomes_unresolved_after_original_source_correction",
        ),
        (
            "tests.backend.integration.test_economic_contributions",
            "test_unknown_owner_related_and_unselected_original_do_not_create_supported_income",
        ),
        (
            "tests.backend.integration.test_economic_contributions",
            "test_current_contribution_scope_and_refund_search_deny_revoked_or_other_owner",
        ),
        (
            "tests.backend.integration.test_economic_contributions",
            "test_explicit_partial_credit_larger_than_original_retains_unresolved_remainder",
        ),
        (
            "tests.backend.integration.test_economic_contributions",
            "test_refund_index_private_source_and_owned_ddl_roundtrip_preserve_current_evidence",
        ),
    ]
)
SPENDING_ANALYTICS_IDENTITIES = frozenset(
    [
        (
            "tests.backend.integration.test_spending_analytics",
            "test_actual_historical_golden_spending_matches_source_and_purpose_axes",
        ),
        (
            "tests.backend.integration.test_spending_analytics",
            "test_actual_refund_in_next_month_produces_negative_net_without_rewriting_purchase",
        ),
        (
            "tests.backend.integration.test_spending_analytics",
            "test_current_mixed_allocation_is_exact_and_multiple_currency_sources_stay_separate",
        ),
        (
            "tests.backend.integration.test_spending_analytics",
            "test_actual_mock_history_and_current_personal_proof_enable_only_the_verified_period",
        ),
        (
            "tests.backend.integration.test_spending_analytics",
            "test_unassigned_economic_purpose_remains_visible_under_default_targets_and_revocation",
        ),
        (
            "tests.backend.integration.test_spending_analytics",
            "test_actual_later_enrichment_cannot_replace_the_current_manual_spending_category",
        ),
        (
            "tests.backend.integration.test_spending_analytics",
            "test_actual_current_personal_pending_survives_purpose_filters_without_posted_spending",
        ),
        (
            "tests.backend.integration.test_spending_analytics",
            "test_actual_legacy_personal_classification_and_business_allocation_stay_unresolved[False]",
        ),
        (
            "tests.backend.integration.test_spending_analytics",
            "test_actual_legacy_personal_classification_and_business_allocation_stay_unresolved[True]",
        ),
    ]
)
SPENDING_RECIPIENT_IDENTITIES = frozenset(
    [
        (
            "tests.backend.integration.test_spending_recipient",
            "test_spending_recipient_uses_deduplicated_current_eight_field_grants",
        ),
        (
            "tests.backend.integration.test_spending_recipient",
            "test_spending_recipient_withholds_real_unproven_derived_overlap",
        ),
        (
            "tests.backend.integration.test_spending_recipient",
            "test_spending_recipient_rechecks_grant_revoke_and_rejects_owner_impersonation",
        ),
    ]
)
INCOME_CASHFLOW_IDENTITIES = frozenset(
    [
        (
            "tests.backend.integration.test_income_cashflow",
            "test_actual_golden_income_surplus_cash_and_entity_legs_reconcile",
        ),
        (
            "tests.backend.integration.test_income_cashflow",
            "test_actual_income_purpose_filter_does_not_rewrite_source_cash",
        ),
        (
            "tests.backend.integration.test_income_cashflow",
            "test_actual_unknown_deposit_and_financing_remain_separate_from_income",
        ),
        (
            "tests.backend.integration.test_income_cashflow",
            "test_actual_income_correction_invalidates_manual_meaning_and_keeps_literal_cash",
        ),
        (
            "tests.backend.integration.test_income_cashflow",
            "test_actual_cash_and_income_keep_currency_and_large_minor_units_exact",
        ),
        (
            "tests.backend.integration.test_income_cashflow",
            "test_real_mock_history_enables_only_its_actual_current_income_cash_period",
        ),
        (
            "tests.backend.integration.test_income_cashflow",
            "test_current_owner_income_read_fences_revoke_and_no_other_actor_bypass",
        ),
        (
            "tests.backend.integration.test_income_cashflow",
            "test_actual_pending_income_is_separate_and_removed_source_is_not_counted",
        ),
    ]
)
BALANCE_ANALYTICS_IDENTITIES = frozenset(
    [
        (
            "tests.backend.integration.test_balance_analytics",
            "test_actual_cash_zero_available_and_credit_capacity_have_separate_owner_groups",
        ),
        (
            "tests.backend.integration.test_balance_analytics",
            "test_actual_new_unknown_balance_does_not_backfill_but_untimed_arrival_keeps_timed_selection",
        ),
        (
            "tests.backend.integration.test_balance_analytics",
            "test_actual_history_has_only_real_snapshots_exact_source_delta_and_no_interpolation",
        ),
        (
            "tests.backend.integration.test_balance_analytics",
            "test_actual_bound_normalizer_establishes_debt_sign_without_credit_as_cash",
        ),
        (
            "tests.backend.integration.test_balance_analytics",
            "test_actual_balance_inventory_keeps_unknown_accounts_and_currency_precision",
        ),
        (
            "tests.backend.integration.test_balance_analytics",
            "test_current_balance_read_fences_revocation_and_saved_selection_never_bypasses",
        ),
        (
            "tests.backend.integration.test_balance_analytics",
            "test_actual_comparable_snapshot_delta_warns_on_cash_mismatch_without_balancing_records",
        ),
        (
            "tests.backend.integration.test_balance_analytics",
            "test_actual_alias_balance_source_choice_is_unique_and_noop_selection_changes_revision",
        ),
    ]
)
PERIOD_TREND_IDENTITIES = frozenset(
    [
        (
            "tests.backend.integration.test_period_trends",
            "test_acquisition_generation_and_source_age_invalidate_saved_comparability[trusted_history_source0]",
        ),
        (
            "tests.backend.integration.test_period_trends",
            "test_actual_finite_mock_acquisition_proves_two_comparable_periods[trusted_history_source0]",
        ),
        (
            "tests.backend.integration.test_period_trends",
            "test_actual_observed_periods_keep_date_only_and_partial_absolute_change",
        ),
        (
            "tests.backend.integration.test_period_trends",
            "test_current_category_correction_rebuilds_both_evidence_sets_without_source_rewrite[trusted_history_source0]",
        ),
        (
            "tests.backend.integration.test_period_trends",
            "test_current_owner_comparison_fences_revoke_and_rejects_other_actor",
        ),
        (
            "tests.backend.integration.test_period_trends",
            "test_new_account_without_trusted_history_cannot_prove_a_decline[trusted_history_source0]",
        ),
    ]
)

RECURRING_SERIES_IDENTITIES = frozenset(
    [
        (
            "tests.backend.integration.test_recurring_demo_reset",
            "test_demo_reset_drains_recurring_children_atomically_and_preserves_other_namespace",
        ),
        (
            "tests.backend.integration.test_recurring_series",
            "test_actual_current_enrichment_hint_is_low_evidence_and_never_backfilled_after_change[latest_false]",
        ),
        (
            "tests.backend.integration.test_recurring_series",
            "test_actual_current_enrichment_hint_is_low_evidence_and_never_backfilled_after_change[route_off]",
        ),
        (
            "tests.backend.integration.test_recurring_series",
            "test_actual_current_enrichment_hint_is_low_evidence_and_never_backfilled_after_change[source_revision]",
        ),
        (
            "tests.backend.integration.test_recurring_series",
            "test_actual_finite_mock_acquisition_proves_only_its_fresh_monthly_interval[trusted_history_source0]",
        ),
        (
            "tests.backend.integration.test_recurring_series",
            "test_actual_monthly_detection_persists_once_without_rewriting_bank_facts",
        ),
        (
            "tests.backend.integration.test_recurring_series",
            "test_app_role_cannot_write_or_read_private_candidate_payload_tables",
        ),
        (
            "tests.backend.integration.test_recurring_series",
            "test_current_series_read_rechecks_owner_and_fences_consent_revocation",
        ),
        (
            "tests.backend.integration.test_recurring_series",
            "test_other_tenant_cannot_use_a_saved_selection_or_series_identity",
        ),
        (
            "tests.backend.integration.test_recurring_series",
            "test_owner_confirmation_override_and_dismissal_survive_automatic_refresh",
        ),
        (
            "tests.backend.integration.test_recurring_series",
            "test_owner_privacy_export_contains_minimized_series_and_manual_revision_history",
        ),
        (
            "tests.backend.integration.test_recurring_series",
            "test_removed_source_returns_only_minimal_review_state_and_preserves_owner_override",
        ),
        (
            "tests.backend.integration.test_recurring_series",
            "test_review_is_idempotent_and_stale_revision_cannot_overwrite_manual_state",
        ),
        (
            "tests.backend.integration.test_recurring_series",
            "test_saved_automatic_candidate_requires_new_evaluation_on_get_and_list[trusted_history_source0]",
        ),
        (
            "tests.backend.integration.test_recurring_series",
            "test_scoped_erasure_removes_series_history_and_receipts_preserving_other_workspace",
        ),
        (
            "tests.backend.integration.test_recurring_series",
            "test_source_correction_invalidates_candidate_evidence_without_losing_owner_override",
        ),
        (
            "tests.backend.integration.test_recurring_series",
            "test_unknown_history_never_automatically_ends_a_missing_observation",
        ),
    ]
)

PLANNING_INSIGHT_IDENTITIES = frozenset(
    [
        (
            "tests.backend.integration.test_planning_inputs",
            "test_plan_and_occurrence_replay_preserve_single_stable_identity_and_bank_facts",
        ),
        (
            "tests.backend.integration.test_planning_inputs",
            "test_real_reserve_overlap_is_removed_once_and_expected_income_is_separate",
        ),
        (
            "tests.backend.integration.test_planning_inputs",
            "test_unknown_inputs_are_persisted_for_review_and_never_default_to_known_zero",
        ),
        (
            "tests.backend.integration.test_planning_inputs",
            "test_card_currency_and_multi_context_accounts_do_not_become_personal_eligible_cash",
        ),
        (
            "tests.backend.integration.test_planning_inputs",
            "test_pending_to_posted_same_canonical_source_is_one_occurrence_without_double_future_deduction",
        ),
        (
            "tests.backend.integration.test_planning_inputs",
            "test_amount_correction_requires_review_and_explicit_manual_unmatch_preserves_history",
        ),
        (
            "tests.backend.integration.test_planning_inputs",
            "test_actual_pending_posted_link_cannot_settle_an_alias_as_a_second_obligation",
        ),
        (
            "tests.backend.integration.test_planning_inputs",
            "test_one_bank_posting_cannot_settle_two_occurrences_across_plans",
        ),
        (
            "tests.backend.integration.test_planning_inputs",
            "test_explicit_reconciliation_after_two_settlements_withholds_both_colliding_occurrences",
        ),
        (
            "tests.backend.integration.test_planning_inputs",
            "test_simultaneous_explicit_settlement_review_has_one_cas_winner_and_one_effect",
        ),
        (
            "tests.backend.integration.test_planning_inputs",
            "test_api_and_fixed_sql_cannot_forge_settlement_state_without_a_canonical_posting[settled]",
        ),
        (
            "tests.backend.integration.test_planning_inputs",
            "test_api_and_fixed_sql_cannot_forge_settlement_state_without_a_canonical_posting[matched_pending]",
        ),
        (
            "tests.backend.integration.test_planning_inputs",
            "test_current_calendar_fences_consent_revocation_and_old_requests_cannot_restore_access",
        ),
        (
            "tests.backend.integration.test_planning_inputs",
            "test_other_tenant_cannot_use_saved_plan_or_occurrence",
        ),
        (
            "tests.backend.integration.test_planning_inputs",
            "test_private_planning_state_has_no_direct_app_dml_or_public_helper_authority",
        ),
        (
            "tests.backend.integration.test_insight_rules",
            "test_actual_current_acquisition_produces_exact_price_facts_and_captured_reads_require_refresh[trusted_history_source0]",
        ),
        (
            "tests.backend.integration.test_insight_rules",
            "test_price_dismissal_replay_and_clock_only_refresh_never_resurface_same_facts[trusted_history_source0]",
        ),
        (
            "tests.backend.integration.test_insight_rules",
            "test_actual_source_correction_or_removal_withholds_old_price_and_resolves_generation[trusted_history_source0-corrected]",
        ),
        (
            "tests.backend.integration.test_insight_rules",
            "test_actual_source_correction_or_removal_withholds_old_price_and_resolves_generation[trusted_history_source0-removed]",
        ),
        (
            "tests.backend.integration.test_insight_rules",
            "test_quality_read_requires_actual_evaluation_and_rechecks_current_owner",
        ),
        (
            "tests.backend.integration.test_insight_rules",
            "test_stale_dismiss_revision_cannot_overwrite_new_suppression",
        ),
        (
            "tests.backend.integration.test_insight_rules",
            "test_current_insight_read_serializes_consent_revocation_and_saved_dismissal_is_denied",
        ),
        (
            "tests.backend.integration.test_insight_rules",
            "test_different_current_workspace_and_other_tenant_cannot_open_saved_insight",
        ),
        (
            "tests.backend.integration.test_insight_rules",
            "test_private_insight_tables_and_fixed_function_acl_are_not_app_write_authority",
        ),
        (
            "tests.backend.integration.test_insight_rules",
            "test_category_rule_reuses_actual_two_period_contributors_and_requires_both_thresholds[trusted_history_source0]",
        ),
        (
            "tests.backend.integration.test_insight_rules",
            "test_actual_confirmed_planning_occurrence_updates_and_resolves_upcoming_insight",
        ),
        (
            "tests.backend.integration.test_insight_rules",
            "test_feedback_replay_cas_and_review_never_resurrect_dismissed_financial_facts",
        ),
        (
            "tests.backend.integration.test_insight_rules",
            "test_actual_phase1_purpose_flag_requires_review_and_confirmation_resolves_it",
        ),
        (
            "tests.backend.integration.test_insight_rules",
            "test_actual_relationship_candidate_is_review_only_and_rejection_resolves_insight",
        ),
        (
            "tests.backend.integration.test_insight_rules",
            "test_actual_finite_history_supports_robust_purchase_and_covered_income_timing[trusted_history_source0]",
        ),
        (
            "tests.backend.integration.test_planning_insight_demo_reset",
            "test_mixed_demo_plan_blocks_reset_before_child_changes_then_explicit_revision_preserves_manual_scope",
        ),
    ]
)

LIQUIDITY_IDENTITIES = frozenset(
    {
        ("tests.backend.integration.test_liquidity", "test_actual_example_a_and_dated_observation"),
        (
            "tests.backend.integration.test_liquidity",
            "test_actual_available_null_zero_and_reflected_hold[None-None]",
        ),
        (
            "tests.backend.integration.test_liquidity",
            "test_actual_available_null_zero_and_reflected_hold[0-0]",
        ),
        (
            "tests.backend.integration.test_liquidity",
            "test_actual_available_null_zero_and_reflected_hold[90000-90000]",
        ),
        (
            "tests.backend.integration.test_liquidity",
            "test_actual_conditional_income_cannot_replace_primary",
        ),
        (
            "tests.backend.integration.test_liquidity",
            "test_current_clock_policy_is_required_not_a_new_default[options0-reporting_calendar_unconfigured]",
        ),
        (
            "tests.backend.integration.test_liquidity",
            "test_current_clock_policy_is_required_not_a_new_default[options1-metric_policy_unconfigured]",
        ),
        (
            "tests.backend.integration.test_liquidity",
            "test_current_clock_policy_is_required_not_a_new_default[options2-fresh_balance_required]",
        ),
        (
            "tests.backend.integration.test_liquidity",
            "test_current_consent_and_foreign_actor_deny_cash",
        ),
        (
            "tests.backend.integration.test_liquidity",
            "test_other_business_cash_not_in_personal_plan",
        ),
        (
            "tests.backend.integration.test_liquidity",
            "test_unproven_ownership_withholds_even_when_user_can_read_account",
        ),
        (
            "tests.backend.integration.test_liquidity",
            "test_liquidity_delivery_serializes_concurrent_consent_revocation",
        ),
        (
            "tests.backend.integration.test_liquidity_insights",
            "test_actual_shortfall_facts_refs_and_priority_are_from_current_plan",
        ),
        (
            "tests.backend.integration.test_liquidity_insights",
            "test_balance_correction_invalidates_saved_shortfall_then_resolves",
        ),
        (
            "tests.backend.integration.test_liquidity_insights",
            "test_shortfall_dismissal_is_stable_until_actual_facts_change",
        ),
        (
            "tests.backend.integration.test_liquidity_insights",
            "test_no_fabricated_ready_or_foreign_saved_cash_insight",
        ),
        (
            "tests.backend.integration.test_liquidity_insights",
            "test_plan_revision_invalidates_current_cash_warning",
        ),
        (
            "tests.backend.integration.test_liquidity",
            "test_planning_uses_only_its_own_explicit_balance_age_rule[observed_only]",
        ),
        (
            "tests.backend.integration.test_liquidity",
            "test_planning_uses_only_its_own_explicit_balance_age_rule[planning_only]",
        ),
        (
            "tests.backend.integration.test_liquidity",
            "test_planning_uses_only_its_own_explicit_balance_age_rule[stricter_planning]",
        ),
        (
            "tests.backend.integration.test_liquidity",
            "test_business_uses_operating_cash_policy_without_personal_or_observed_default",
        ),
    }
)

ANALYTICS_API_IDENTITIES = frozenset(
    {
        (
            "tests.backend.integration.test_analytics_http",
            "test_owner_analytics_bff_auth_csrf_tenant_and_generation_are_current",
        ),
        (
            "tests.backend.integration.test_analytics_http",
            "test_actual_owner_evidence_preserves_large_money_date_and_revision",
        ),
        (
            "tests.backend.integration.test_analytics_http",
            "test_actual_personal_business_a_business_b_scopes_do_not_share_evidence",
        ),
        (
            "tests.backend.integration.test_analytics_http",
            "test_actual_other_owner_and_forged_account_cannot_select_analytics",
        ),
        (
            "tests.backend.integration.test_analytics_http",
            "test_actual_owner_evidence_revision_fails_after_bank_correction",
        ),
        (
            "tests.backend.integration.test_analytics_http",
            "test_actual_owner_evidence_is_denied_after_processing_consent_revocation",
        ),
        (
            "tests.backend.integration.test_analytics_http",
            "test_actual_analytics_producer_http_schema_never_invents_readiness[spending]",
        ),
        (
            "tests.backend.integration.test_analytics_http",
            "test_actual_analytics_producer_http_schema_never_invents_readiness[cashflow]",
        ),
        (
            "tests.backend.integration.test_analytics_http",
            "test_actual_analytics_producer_http_schema_never_invents_readiness[balances]",
        ),
        (
            "tests.backend.integration.test_analytics_http",
            "test_actual_analytics_producer_http_schema_never_invents_readiness[trends]",
        ),
        (
            "tests.backend.integration.test_analytics_http",
            "test_actual_analytics_producer_http_schema_never_invents_readiness[readiness]",
        ),
        (
            "tests.backend.integration.test_analytics_lifecycle_http",
            "test_planning_http_prepare_write_retry_cas_calendar_and_occurrence",
        ),
        (
            "tests.backend.integration.test_analytics_lifecycle_http",
            "test_liquidity_http_uses_actual_server_policy_and_reports_unavailable",
        ),
        (
            "tests.backend.integration.test_analytics_lifecycle_http",
            "test_recurring_and_insight_refresh_are_explicit_and_reads_do_not_refresh",
        ),
        (
            "tests.backend.integration.test_analytics_lifecycle_http",
            "test_recipient_http_exact_minimized_paging_and_immediate_revoke",
        ),
        (
            "tests.backend.integration.test_analytics_lifecycle_decisions_http",
            "test_real_recurring_candidate_confirmation_capture_cas_and_incompatible_delivery",
        ),
        (
            "tests.backend.integration.test_analytics_lifecycle_decisions_http",
            "test_real_quality_insight_dismiss_feedback_replay_and_history_preserve_source_facts",
        ),
        (
            "tests.backend.integration.test_analytics_lifecycle_decisions_http",
            "test_real_price_insight_exact_content_and_captured_incompatible_states[trusted_history_source0]",
        ),
        (
            "tests.backend.integration.test_staff_analysis",
            "test_administrator_reads_two_eligible_customers_without_self_grants",
        ),
        (
            "tests.backend.integration.test_staff_analysis",
            "test_legacy_customer_has_owner_access_but_no_implicit_staff_acceptance",
        ),
        (
            "tests.backend.integration.test_staff_analysis",
            "test_customer_agreement_is_explicit_versioned_and_admin_cannot_accept_for_owner",
        ),
        (
            "tests.backend.integration.test_staff_analysis",
            "test_withdrawn_customer_agreement_immediately_denies_saved_detail",
        ),
        (
            "tests.backend.integration.test_staff_analysis",
            "test_source_human_review_right_is_separate_and_revocable",
        ),
        (
            "tests.backend.integration.test_staff_analysis",
            "test_covered_later_linked_mock_source_appears_for_administrator",
        ),
        (
            "tests.backend.integration.test_staff_analysis",
            "test_uncovered_later_source_is_denied_until_customer_updates_agreement",
        ),
        (
            "tests.backend.integration.test_staff_analysis",
            "test_transaction_delegation_is_limited_by_customer_account_fields_and_period",
        ),
        (
            "tests.backend.integration.test_staff_analysis",
            "test_account_reviewer_does_not_gain_transaction_or_delegation_writes",
        ),
        (
            "tests.backend.integration.test_staff_analysis",
            "test_delegation_cannot_exceed_current_customer_agreement",
        ),
        (
            "tests.backend.integration.test_staff_analysis",
            "test_revoked_delegation_and_membership_invalidate_existing_staff_session",
        ),
        (
            "tests.backend.integration.test_staff_analysis",
            "test_staff_query_search_count_pagination_and_minimized_customer_audit",
        ),
        (
            "tests.backend.integration.test_staff_analysis",
            "test_statistics_only_profile_never_grants_identified_reads_or_drilldown",
        ),
        (
            "tests.backend.integration.test_staff_analysis",
            "test_staff_current_read_serializes_authority_revocation_on_actual_database_locks[agreement]",
        ),
        (
            "tests.backend.integration.test_staff_analysis",
            "test_staff_current_read_serializes_authority_revocation_on_actual_database_locks[source-rights]",
        ),
        (
            "tests.backend.integration.test_staff_analysis",
            "test_staff_current_read_serializes_authority_revocation_on_actual_database_locks[delegation]",
        ),
        (
            "tests.backend.integration.test_staff_analysis",
            "test_staff_functions_do_not_expose_tables_or_public_execute[app.staff_read(jsonb)]",
        ),
        (
            "tests.backend.integration.test_staff_analysis",
            "test_staff_functions_do_not_expose_tables_or_public_execute[app.staff_agreement(jsonb)]",
        ),
        (
            "tests.backend.integration.test_staff_analysis",
            "test_staff_functions_do_not_expose_tables_or_public_execute[app.staff_source_rights(jsonb)]",
        ),
        (
            "tests.backend.integration.test_staff_analysis",
            "test_staff_functions_do_not_expose_tables_or_public_execute[app.staff_delegate(jsonb)]",
        ),
        (
            "tests.backend.integration.test_staff_analysis",
            "test_staff_functions_do_not_expose_tables_or_public_execute[app.staff_audit(integer,integer)]",
        ),
        (
            "tests.backend.integration.test_staff_analysis",
            "test_staff_cross_tenant_objects_and_caller_widened_contract_are_denied",
        ),
        (
            "tests.backend.integration.test_staff_analysis",
            "test_staff_revision_changes_with_authority_even_when_bank_values_stay_equal",
        ),
        (
            "tests.backend.integration.test_staff_analysis",
            "test_staff_read_does_not_authorize_owner_detail_or_classification_mutation",
        ),
        (
            "tests.backend.integration.test_staff_analysis",
            "test_namespace_generation_reactivation_does_not_revive_old_human_review",
        ),
        (
            "tests.backend.integration.test_staff_analysis",
            "test_recipient_membership_reactivation_requires_fresh_staff_delegation",
        ),
        (
            "tests.backend.integration.test_staff_analysis",
            "test_financial_processing_consent_regrant_does_not_revive_staff_authority",
        ),
        (
            "tests.backend.integration.test_staff_analysis",
            "test_staff_restore_quarantine_is_private_to_migrator",
        ),
    }
)

TASK_CHECK_IDENTITIES = (
    MANUAL_IDENTITIES
    | ANALYTICS_IDENTITIES
    | ANALYTICS_RACE_IDENTITIES
    | ECONOMIC_RELATIONSHIP_IDENTITIES
    | ECONOMIC_READ_RACE_IDENTITIES
    | ANALYTICS_HISTORY_IDENTITIES
    | ANALYTICS_ADDITIONAL_IDENTITIES
    | METRIC_READINESS_IDENTITIES
    | METRIC_PENDING_IDENTITIES
    | METRIC_RECIPIENT_IDENTITIES
    | TRANSFER_MATCHING_IDENTITIES
    | ECONOMIC_CONTRIBUTION_IDENTITIES
    | SPENDING_ANALYTICS_IDENTITIES
    | SPENDING_RECIPIENT_IDENTITIES
    | INCOME_CASHFLOW_IDENTITIES
    | BALANCE_ANALYTICS_IDENTITIES
    | PERIOD_TREND_IDENTITIES
    | RECURRING_SERIES_IDENTITIES
    | PLANNING_INSIGHT_IDENTITIES
    | LIQUIDITY_IDENTITIES
    | ANALYTICS_API_IDENTITIES
    | {
        (
            "tests.backend.integration.p125_privacy_cases",
            "test_two_live_erasures_then_old_authority_replay_stays_quarantined",
        )
    }
)
# Static reviewed testcase inventory is part of the frozen validator source.
WORKER_ANALYTICS_CASES = {
    "tests.backend.integration.test_attribution": [
        "test_atomic_mixed_review_preserves_bank_category_economic_and_tax",
        "test_invalid_split_and_target_leave_previous_valid_state",
        "test_same_key_replay_and_competing_reviews",
        "test_manual_conflict_rejection_and_source_change_keep_history",
        "test_membership_alone_never_grants_source_or_business_projection",
        "test_owner_review_queue_is_local_qualified_and_clears_only_current_feedback",
        "test_projection_is_exact_allowlist_and_scoped_business_part_only",
        "test_grant_requires_independent_current_expense_and_purpose_confirmation",
        "test_changed_rights_or_inputs_cannot_revive_old_projection[source]",
        "test_changed_rights_or_inputs_cannot_revive_old_projection[allocation]",
        "test_changed_rights_or_inputs_cannot_revive_old_projection[purpose]",
        "test_changed_rights_or_inputs_cannot_revive_old_projection[consent]",
        "test_changed_rights_or_inputs_cannot_revive_old_projection[membership]",
        "test_changed_rights_or_inputs_cannot_revive_old_projection[tenant_member]",
        "test_explicit_revocation_serializes_with_read_and_leaves_bank_access",
        "test_other_owner_cross_tenant_and_revoked_source_denials[snapshot]",
        "test_other_owner_cross_tenant_and_revoked_source_denials[history]",
        "test_other_owner_cross_tenant_and_revoked_source_denials[review]",
        "test_other_owner_cross_tenant_and_revoked_source_denials[grant]",
        "test_other_owner_cross_tenant_and_revoked_source_denials[context]",
        "test_other_owner_cross_tenant_and_revoked_source_denials[queue]",
        "test_private_tables_helpers_and_foreign_projection_deny",
        "test_source_change_racing_grant_never_publishes_stale_projection",
        "test_transfer_candidates_never_merge_or_reclassify_and_keep_stale_history",
        "test_one_sided_explicit_transfer_has_no_fabricated_partner",
        "test_version_anchor_preserves_exact_source_workspace_and_revision",
        "test_business_purchase_on_personal_card_preserves_ownership_and_partial_disclosure",
        "test_personal_purchase_on_business_card_stays_private_after_review",
    ],
    "tests.backend.integration.test_data_quality": [
        "test_local_success_and_empty_history_are_not_bank_completeness",
        "test_missing_stale_future_balance_never_uses_local_recording_time[None]",
        "test_missing_stale_future_balance_never_uses_local_recording_time[when1]",
        "test_missing_stale_future_balance_never_uses_local_recording_time[when2]",
        "test_newer_unknown_balance_never_backfills_old_value",
        "test_zero_available_is_known_and_credit_capacity_is_never_cash",
        "test_current_confirmed_categories_and_purposes_use_posted_period_denominator",
        "test_currencies_are_separate_and_never_aggregated",
        "test_scope_bounds_are_sample_flags_not_fabricated_complete_denominators",
        "test_hidden_same_tenant_accounts_are_filtered_before_limits_and_counts",
        "test_authorized_account_overflow_is_explicit_not_a_total_bank_count",
        "test_foreign_tenant_admin_and_no_consent_never_leak_account_references",
        "test_accountant_and_stranger_cannot_use_source_readiness_as_access_grant",
        "test_quality_locks_authorization_through_commit_and_revoke_removes_all_counts",
        "test_source_revision_mismatch_refuses_a_false_ready_report",
        "test_upstream_outage_preserves_bank_facts_without_bypassing_enrichment_authority",
        "test_worker_cannot_execute_human_quality_authorization",
    ],
    "tests.backend.integration.test_initial_sync": [
        "test_all_available_pages_partial_history_exact_metadata_and_idempotence",
        "test_interrupted_page_retries_keep_checkpoint_and_fence_expired_claim",
        "test_current_consent_at_schedule_start_commit_and_regrant[schedule]",
        "test_current_consent_at_schedule_start_commit_and_regrant[start]",
        "test_current_consent_at_schedule_start_commit_and_regrant[commit]",
        "test_current_consent_at_schedule_start_commit_and_regrant[regrant]",
        "test_owner_cross_tenant_principal_and_direct_dml_denied",
        "test_source_generation_lifecycle_and_identity_changes_cancel_stale_work[binding]",
        "test_source_generation_lifecycle_and_identity_changes_cancel_stale_work[profile]",
        "test_source_generation_lifecycle_and_identity_changes_cancel_stale_work[configuration]",
        "test_source_generation_lifecycle_and_identity_changes_cancel_stale_work[context]",
        "test_source_generation_lifecycle_and_identity_changes_cancel_stale_work[disconnect]",
        "test_source_generation_lifecycle_and_identity_changes_cancel_stale_work[namespace]",
        "test_source_generation_lifecycle_and_identity_changes_cancel_stale_work[tenant]",
        "test_source_generation_lifecycle_and_identity_changes_cancel_stale_work[membership]",
        "test_source_generation_lifecycle_and_identity_changes_cancel_stale_work[principal]",
        "test_retry_after_is_durable_and_does_not_advance_source_checkpoint",
        "test_existing_mock_port_uses_same_writer_without_rescaling_or_currency_merge",
        "test_same_source_schedules_and_deliveries_are_serialized",
        "test_unordered_history_and_incomplete_snapshots_preserve_confirmed_state",
        "test_verified_historical_wakeup_real_broker_crash_and_duplicate_recovery",
        "test_corrupt_page_rolls_back_facts_metadata_checkpoint_and_outbox",
    ],
    "tests.backend.integration.test_incremental_sync": [
        "test_lost_notification_periodic_snapshot_recovers_available_changes",
        "test_inflight_requests_coalesce_without_crossing_captured_barrier",
        "test_initial_import_delays_but_does_not_drop_incremental_request",
        "test_retry_after_survives_stop_new_run_and_other_binding",
        "test_circuit_and_retry_exhaustion_require_explicit_new_policy",
        "test_revoked_polling_authority_cannot_resume[consent]",
        "test_revoked_polling_authority_cannot_resume[configuration]",
        "test_revoked_polling_authority_cannot_resume[principal]",
        "test_polling_owner_tenant_principal_and_private_writers_denied",
        "test_page_failure_keeps_poll_barrier_checkpoint_and_circuit_state",
        "test_unordered_changed_snapshot_is_gap_not_stale_overwrite",
        "test_generic_verified_notice_real_broker_crash_and_duplicate_recovery",
    ],
    "tests.backend.integration.test_reconciliation": [
        "test_pending_posted_preserves_identity_decisions_history_and_revalidates_allocations",
        "test_source_revision_cas_and_competing_observation_cannot_overwrite",
        "test_explicit_mock_removal_retains_history_and_absence_never_removes",
        "test_confirmed_category_on_shadow_prevents_implicit_reconciliation_loss",
        "test_confirmed_purpose_on_shadow_prevents_implicit_reconciliation_loss",
        "test_identical_genuine_purchases_stay_distinct_until_explicit_confirmation",
        "test_confirmed_cross_provider_account_and_transaction_identity_cutover_and_rollback",
        "test_confirmed_alias_enrichment_keeps_both_sources_and_current_bank_revision",
        "test_reconciliation_denies_wrong_or_revoked_authority[owner]",
        "test_reconciliation_denies_wrong_or_revoked_authority[tenant]",
        "test_reconciliation_denies_wrong_or_revoked_authority[consent]",
        "test_reconciliation_runtime_cannot_read_or_mutate_private_evidence",
        "test_partial_and_multiple_captures_are_not_automatically_paired",
        "test_page_failure_rolls_back_bank_observations_facts_and_checkpoint",
        "test_reconnection_reference_maps_without_recreating_canonical_account_or_transaction",
        "test_scoped_reference_constraints_and_concurrent_parent_deletion",
    ],
    "tests.backend.integration.test_privacy_lifecycle": [
        "test_privacy_action_requires_real_signed_fresh_same_actor_and_exact_one_use",
        "test_owner_export_uses_restricted_worker_encrypted_chunks_current_session_and_expiry",
        "test_owner_erase_after_revocation_preserves_other_scope_and_has_truthful_backup_receipt",
        "test_private_job_tables_and_worker_capabilities_are_not_app_grants",
        "test_worker_rejects_another_principal_claim_and_actual_current_authority",
        "test_replayed_source_revoke_suppresses_old_restored_consent",
        "test_projection_export_is_exactly_eight_fields_and_recipient_cannot_erase_or_read_source",
        "test_projection_revoke_cancels_queued_export_and_denies_prepared_download",
        "test_projection_revoke_replay_keeps_grant_denied_with_source_consent_active",
        "test_sandbox_shared_profile_erase_is_local_only_preserves_other_binding_and_staging_is_gone",
        "test_erasure_preflight_conflict_keeps_intent_job_head_and_foreign_attribution_unchanged",
        "test_live_connector_escrow_survives_cleanup_failure_until_verified_revoke",
        "test_private_binding_audit_rejects_missing_foreign_and_stale_proof[missing]",
        "test_private_binding_audit_rejects_missing_foreign_and_stale_proof[foreign_workspace]",
        "test_private_binding_audit_rejects_missing_foreign_and_stale_proof[stale_claim]",
        "test_private_binding_audit_rejects_missing_foreign_and_stale_proof[stale_registration]",
        "test_unverified_private_erasure_receipt_cannot_commit",
    ],
}
WORKER_ANALYTICS_REGRESSIONS = frozenset(
    (module, name) for module, names in WORKER_ANALYTICS_CASES.items() for name in names
)
PRESENTATION_IDENTITIES = frozenset(
    ("tests.backend.integration.test_presentation", name)
    for name in (
        "test_principal_choice_crosses_tenant_contexts_not_principals",
        "test_cas_concurrent_devices_and_reset_no_aba",
        "test_rollout_cutover_defaults_disable_and_reenable",
        "test_direct_tables_and_activation_denied_to_runtime",
        "test_no_actor_denied_and_no_financial_mutation",
    )
)
TODAY_IDENTITIES = frozenset(
    ("tests.backend.integration.test_analytics_lifecycle_http", name)
    for name in (
        "test_today_plan_picker_reads_current_owner_only_and_does_not_write",
        "test_today_plan_picker_rechecks_source_consent_and_has_no_worker_or_raw_table_grant",
    )
)
METRIC_EVIDENCE_IDENTITIES = frozenset(
    ("tests.backend.integration.test_metric_evidence_http", name)
    for name in (
        "test_metric_evidence_replays_exact_cashflow_source_and_preserves_bank_provenance",
        "test_metric_evidence_rejects_changed_amount_without_reusing_a_stale_chart",
        "test_metric_evidence_rejects_changed_interpretation_even_when_bank_amount_is_unchanged",
        "test_metric_evidence_denies_processing_consent_revocation",
        "test_metric_evidence_does_not_expand_to_another_business_or_unknown_record",
        "test_metric_evidence_keeps_real_bff_origin_csrf_and_session_generation_checks",
        "test_comparison_evidence_replays_both_exact_producer_queries_and_rejects_stale_previous",
    )
)
RELATIONSHIP_HTTP_IDENTITIES = frozenset(
    ("tests.backend.integration.test_relationship_http", name)
    for name in (
        "test_actual_relationship_bff_authentication_csrf_generation_and_tenant",
        "test_actual_refund_review_replay_rejection_and_exact_bank_fact_preservation",
        "test_actual_relationship_selected_account_and_period_do_not_expand_to_workspace",
        "test_actual_source_correction_invalidates_confirmation_and_stale_review_is_atomic",
        "test_actual_parallel_partial_refunds_cannot_overmatch_purchase_via_http",
        "test_actual_processing_consent_revocation_denies_prior_relationship_requests",
        "test_actual_other_owner_cannot_read_or_review_saved_relationship",
    )
)
CONTRIBUTION_BATCH_IDENTITIES = frozenset(
    ("tests.backend.integration.test_contribution_batches", name)
    for name in (
        "test_actual_full_window_batch_equivalence_preserves_cross_batch_graph_and_exact_revision",
        "test_actual_batch_helper_rejects_invalid_full_selection_even_when_output_is_allowed",
        "test_actual_batch_helper_keeps_fixed_owner_role_consent_and_private_table_guards",
        "test_actual_batch_helper_rejects_canonical_alias_in_nonoutput_selection",
        "test_actual_batch_fence_spans_statements_and_blocks_consent_revocation",
        "test_actual_late_batch_failure_never_returns_partial_contributions",
    )
)

DOMAIN_EVENT_DB_IDENTITIES = frozenset(
    ("tests.backend.integration.test_domain_events", name)
    for name in (
        "test_atomic_rollback_idempotent_source_retry_and_strict_envelope",
        "test_existing_financial_writers_emit_classification_allocation_balance_and_posting",
        "test_dispatch_crash_windows_reclaim_fences_and_bounded_poison",
        "test_competing_dispatchers_claim_once_and_reordering_suppresses_old_revision",
        "test_runtime_cannot_read_publish_enroll_or_cross_route",
        "test_bulk_physical_deletion_keeps_atomic_tombstones_and_no_replay",
        *(
            "test_revoke_restore_never_revives_pending_delivery[" + root + "]"
            for root in ("consent", "membership", "namespace", "owner", "subscription", "principal")
        ),
    )
)
DOMAIN_EVENT_BROKER_IDENTITIES = frozenset(
    ("tests.backend.integration.test_domain_events", name)
    for name in WORKER_CASES["test_domain_events"]
)
REBUILD_IDENTITIES = frozenset(
    ("tests.backend.integration.test_analytics_rebuild", name)
    for name in (
        "test_actual_rebuild_persists_ready_insights_then_duplicate_is_metadata_only[trusted_history_source0]",
        "test_actual_source_change_denies_old_rebuild_and_resolves_stale_insight[trusted_history_source0-corrected]",
        "test_actual_source_change_denies_old_rebuild_and_resolves_stale_insight[trusted_history_source0-removed]",
        "test_date_correction_invalidates_both_previously_completed_periods",
        "test_rebuild_preserves_manual_category_series_override_and_dismissal[trusted_history_source0]",
        "test_late_checkpoint_failure_rolls_back_all_actual_derived_writes[trusted_history_source0]",
        "test_revocation_denies_completed_metadata_and_late_owner_work_immediately[trusted_history_source0]",
        "test_current_rebuild_serializes_before_revocation_then_cannot_be_replayed[trusted_history_source0]",
        "test_metadata_tables_are_private_and_snapshot_cannot_cross_owner_scope",
        "test_partial_backfill_invalidates_ready_rebuild_without_rewriting_existing_bank_facts[trusted_history_source0]",
        "test_clock_policy_rebinding_conflicts_and_stale_history_never_reuses_a_ready_result[trusted_history_source0]",
        "test_planning_settlement_generation_rebuild_preserves_one_canonical_occurrence",
        "test_recipient_overlap_and_revoke_invalidate_old_owner_checkpoint_and_recipient_reads",
        "test_staff_source_right_withdrawal_invalidates_checkpoint_without_granting_financial_access",
        "test_actual_restricted_event_consumer_writes_one_opaque_notice_for_repeated_delivery",
        "test_restore_cutoff_quarantines_old_event_notice_even_when_privacy_head_is_equal",
        "test_equal_head_restore_rotates_epoch_and_rejects_an_old_completed_rebuild[trusted_history_source0]",
        "test_empty_workspace_erasure_purges_completed_analytics_metadata",
        "test_export_contains_only_current_owners_minimized_completion_metadata",
    )
)
AUTHORITY_PARITY_IDENTITIES = frozenset(
    ("tests.backend.integration.test_analytics_authority", name)
    for name in (
        "test_owner_authority_matches_sealed_legacy_proofs_and_preserves_function_privileges",
        "test_owner_authority_preserves_tenant_owner_consent_and_policy_denials",
    )
)
SOURCE_PARITY_IDENTITIES = frozenset(
    ("tests.backend.integration.test_contribution_source", name)
    for name in (
        "test_private_contribution_source_matches_legacy_frames_and_preserves_privileges",
        "test_private_contribution_source_retains_scope_consent_and_historical_alias_denials",
    )
)
REFERENCE_DB_IDENTITIES = frozenset(
    {
        (
            "tests.backend.integration.test_reconciliation",
            "test_scoped_reference_constraints_and_concurrent_parent_deletion",
        )
    }
)

ANALYTICS_JOB_DB_IDENTITIES = frozenset(
    ("tests.backend.integration.test_analytics_jobs", name)
    for name in (
        "test_analytics_login_has_no_unenrolled_source_access_or_human_impersonation",
        "test_actual_service_context_is_distinct_scoped_and_expires_after_its_transaction",
        "test_actual_service_context_rejects_forged_job_coordinates[principal_id]",
        "test_actual_service_context_rejects_forged_job_coordinates[grant_id]",
        "test_actual_service_context_rejects_forged_job_coordinates[job_id]",
        "test_actual_service_context_rejects_forged_job_coordinates[claim_id]",
        "test_expired_claim_is_replaced_without_reviving_the_old_service_lifetime",
        "test_enrollment_revocation_and_reenrollment_never_resurrect_old_jobs",
        "test_completed_metadata_is_idempotent_without_reopening_financial_reads",
        "test_source_changes_supersede_only_the_attempt_and_allow_current_recomputation",
        "test_current_authority_revocation_denies_queued_service_reads_and_publication[consent]",
        "test_current_authority_revocation_denies_queued_service_reads_and_publication[principal]",
        "test_current_authority_revocation_denies_queued_service_reads_and_publication[namespace]",
        "test_current_authority_revocation_denies_queued_service_reads_and_publication[restore]",
        "test_actual_background_job_persists_ready_canonical_insights_with_service_provenance[trusted_history_source0]",
        "test_planless_job_preserves_preexisting_sibling_period_and_plan_insight_history",
        "test_service_reads_enforce_explicit_supporting_history_without_silent_expansion",
        "test_actual_job_publication_serializes_before_revocation_and_never_replays_after_it[trusted_history_source0]",
        "test_late_job_checkpoint_failure_rolls_back_real_derivations_and_retry_keeps_clock[trusted_history_source0]",
        "test_actual_service_sql_cannot_commit_derivations_without_the_same_job_checkpoint[trusted_history_source0]",
        "test_dirty_source_discovery_rebuilds_without_owner_request_and_old_delivery_cannot_publish[trusted_history_source0-corrected]",
        "test_dirty_source_discovery_rebuilds_without_owner_request_and_old_delivery_cannot_publish[trusted_history_source0-removed]",
        "test_dirty_source_discovery_rebuilds_without_owner_request_and_old_delivery_cannot_publish[trusted_history_source0-partial_history]",
        "test_service_refresh_preserves_confirmed_category_series_override_and_dismissal_history[trusted_history_source0]",
        "test_privacy_export_minimizes_own_enrollment_and_attempt_without_other_scope_or_claims",
        "test_actual_privacy_erase_removes_service_jobs_grants_and_old_claim_authority",
        "test_new_plan_specific_insight_cannot_be_inserted_for_an_allowed_support_plan[other_plan]",
        "test_new_plan_specific_insight_cannot_be_inserted_for_an_allowed_support_plan[none]",
        "test_limit_one_discovery_advances_past_unknown_policy_to_registered_grant",
        "test_pending_limit_filters_revoked_lowest_job_before_returning_valid_work",
        "test_terminal_generation_requires_exact_claim_and_new_data_becomes_eligible",
    )
)

ANALYTICS_JOB_BROKER_IDENTITIES = frozenset(
    ("tests.backend.integration.test_analytics_jobs_workers", name)
    for name in (
        "test_actual_analytics_worker_process_persistent_restart_duplicate_and_dirty_recovery[trusted_history_source0]",
    )
)

REBUILD_DIAGNOSTIC_IDENTITIES = (
    ANALYTICS_JOB_DB_IDENTITIES
    | REBUILD_IDENTITIES
    | AUTHORITY_PARITY_IDENTITIES
    | SOURCE_PARITY_IDENTITIES
    | CONTRIBUTION_BATCH_IDENTITIES
    | {
        (
            "tests.backend.integration.test_reconciliation",
            "test_scoped_reference_constraints_and_concurrent_parent_deletion",
        )
    }
)

PHASE2_PRIVACY_IDENTITIES = frozenset(
    ("tests.backend.integration.test_phase2_privacy_lifecycle", name)
    for name in (
        "test_withdrawal_after_later_source_growth_preserves_recorded_scope_and_owner_facts",
        "test_mixed_export_walks_all_staff_job_and_completion_pages_without_scope_expansion",
        "test_scoped_erase_drains_mixed_derivatives_and_jobs_preserves_other_scope_and_preferences",
    )
)

TENANT_MEMBER_IDENTITIES = frozenset(
    ("tests.backend.integration.test_tenant_member_management", name)
    for name in (
        "test_member_directory_is_bounded_minimal_and_denies_foreign_or_nonadmin",
        "test_member_changes_use_current_versions_idempotency_and_preserve_owner_facts",
        "test_last_active_administrator_cannot_demote_or_deactivate_itself",
        "test_noop_receipt_is_stable_but_lost_admin_authority_precedes_replay",
        "test_two_administrators_cannot_concurrently_remove_the_last_role[demote]",
        "test_two_administrators_cannot_concurrently_remove_the_last_role[deactivate]",
        "test_member_deactivation_serializes_with_real_owner_read_and_preserves_source",
        "test_member_sql_writers_and_audit_refuse_unbound_stale_or_direct_access",
        "test_reactivation_does_not_restore_old_staff_or_claimed_job_authority",
    )
)

PLATFORM_MANAGEMENT_IDENTITIES = frozenset(
    ("tests.backend.integration.test_platform_management", name)
    for name in (
        "test_explicit_management_grant_has_real_app_and_browser_positive_without_enrollment",
        "test_signup_tenant_portal_and_claimed_operator_roles_do_not_create_management_grants",
        "test_management_grants_match_exact_capability_and_scope_without_wildcards",
        "test_manual_management_receipts_are_versioned_and_application_cannot_self_grant",
        "test_actual_management_read_holds_revoke_fence_until_transaction_finishes",
        "test_revocation_and_restore_quarantine_require_new_manual_current_decision",
        "test_management_capability_never_grants_financial_tenant_or_source_access",
        "test_manual_management_inputs_cannot_override_identity_environment_or_scope",
        "test_restored_wrong_instance_or_canonical_subject_never_matches_current_management_actor",
    )
)

TASK_CHECK_IDENTITIES = (
    PLATFORM_MANAGEMENT_IDENTITIES
    | TENANT_MEMBER_IDENTITIES
    | PHASE2_PRIVACY_IDENTITIES
    | ANALYTICS_JOB_DB_IDENTITIES
    | REFERENCE_DB_IDENTITIES
    | TASK_CHECK_IDENTITIES
    | DOMAIN_EVENT_DB_IDENTITIES
    | REBUILD_IDENTITIES
    | AUTHORITY_PARITY_IDENTITIES
    | SOURCE_PARITY_IDENTITIES
    | PRESENTATION_IDENTITIES
    | TODAY_IDENTITIES
    | METRIC_EVIDENCE_IDENTITIES
    | RELATIONSHIP_HTTP_IDENTITIES
    | CONTRIBUTION_BATCH_IDENTITIES
)
WORKER_TASK_CHECK_IDENTITIES = (
    TASK_CHECK_IDENTITIES
    | WORKER_ANALYTICS_REGRESSIONS
    | DOMAIN_EVENT_BROKER_IDENTITIES
    | ANALYTICS_JOB_BROKER_IDENTITIES
)
ENTRY_CASES = {
    "test_tenant_configuration": (
        "test_private_preview_and_safe_versioned_publish_restore",
        "test_exact_target_and_draft_conflicts",
        "test_ceiling_restrictions_restore_and_direct_acl",
        "test_db_rejects_unsafe_snapshot_and_forged_capabilities",
        "test_revocation_fences_draft_and_retry",
        "test_http_configuration_session_and_documents",
        "test_live_agreement_drift_blocks_even_prepared_publish",
        "test_governed_restore_quarantine_does_not_revive_entitlements",
    ),
    "test_public_brand": (
        "test_publications_are_distinct_from_settings_private_drafts_and_membership",
        "test_customer_tenant_admin_and_other_management_scope_cannot_publish",
        "test_publication_cas_concurrent_replay_and_unpublish_never_resurrect",
        "test_concurrent_distinct_publication_requests_have_exactly_one_cas_winner",
        "test_private_auth_binding_rechecks_policy_lifecycle_and_available_method",
        "test_sql_private_storage_and_helpers_stay_closed_and_payload_validation_is_authoritative",
        "test_revoked_publication_capability_cannot_reuse_old_receipt",
        "test_newly_visible_first_publication_fences_unpublish_until_reader_commits[public]",
        "test_newly_visible_first_publication_fences_unpublish_until_reader_commits[register]",
    ),
    "test_customer_enrollment": (
        "test_open_explicit_join_replay_concurrency_and_no_financial_authority",
        "test_closed_or_missing_invitation_never_grants[closed]",
        "test_closed_or_missing_invitation_never_grants[invite_only]",
        "test_only_current_verified_canonical_identity_can_join[changes0]",
        "test_only_current_verified_canonical_identity_can_join[changes1]",
        "test_only_current_verified_canonical_identity_can_join[changes2]",
        "test_approval_requires_current_admin_decision_and_second_explicit_join",
        "test_rejected_or_revoked_approval_never_grants[reject]",
        "test_rejected_or_revoked_approval_never_grants[revoke]",
        "test_invitation_capture_get_prefetch_contact_replay_and_revocation",
        "test_policy_change_suspension_and_revoked_membership_cannot_resurrect",
        "test_no_partial_membership_can_commit_without_workspace_completion",
        "test_private_join_audit_restores_caller_tenant_and_nested_failure_rolls_back[unset]",
        "test_private_join_audit_restores_caller_tenant_and_nested_failure_rolls_back[other_tenant]",
        "test_private_storage_and_pre_membership_context_are_not_raw_app_writes",
        "test_old_invitation_never_survives_expiry_revocation_or_reissue[expired]",
        "test_old_invitation_never_survives_expiry_revocation_or_reissue[revoked]",
        "test_old_invitation_never_survives_expiry_revocation_or_reissue[reissued]",
        "test_capture_outage_is_truthful_and_does_not_retry_or_grant[False]",
        "test_capture_outage_is_truthful_and_does_not_retry_or_grant[True]",
        "test_expired_approval_and_foreign_admin_cannot_grant",
        "test_expired_unattempted_outbox_is_explicitly_disposed_without_grant[True]",
        "test_expired_unattempted_outbox_is_explicitly_disposed_without_grant[False]",
        "test_delivery_interruption_preserves_committed_unknown_claim_without_resend",
        "test_review_pages_cannot_hide_current_requests_behind_expired_prefix",
        "test_bff_review_get_needs_current_generation_and_admin_not_origin",
        "test_restored_pending_admission_snapshot_is_quarantined_at_equal_privacy_head[invitation]",
        "test_restored_pending_admission_snapshot_is_quarantined_at_equal_privacy_head[approval]",
        "test_enrollment_restore_quarantine_preserves_completed_receipts_and_foreign_bank_facts",
        "test_enrollment_restore_quarantine_is_private_to_protected_operator",
        "test_direct_sql_join_rejects_noncurrent_document_version_or_digest[terms_version]",
        "test_direct_sql_join_rejects_noncurrent_document_version_or_digest[privacy_version]",
        "test_direct_sql_join_rejects_noncurrent_document_version_or_digest[terms_digest]",
        "test_direct_sql_join_rejects_noncurrent_document_version_or_digest[privacy_digest]",
        "test_v2_document_upgrade_expires_old_pending_consent_and_requires_explicit_renewal[pending]",
        "test_v2_document_upgrade_expires_old_pending_consent_and_requires_explicit_renewal[approved]",
        "test_v2_document_upgrade_preserves_completed_v1_receipt_and_membership",
    ),
}
ENTRY_IDENTITIES = frozenset(
    ("tests.backend.integration." + module, name)
    for module, names in ENTRY_CASES.items()
    for name in names
)

REGISTRY_STATISTICS_IDENTITIES = frozenset(
    ("tests.backend.integration." + module, name)
    for module, name in (
        ("test_dashboard_presets", "test_tenant_only_drafts_and_synthetic_preview"),
        ("test_dashboard_presets", "test_publish_conflict_and_versioned_restore"),
        ("test_dashboard_presets", "test_acl_unknown_code_and_unreleased_widget_are_closed"),
        ("test_dashboard_presets", "test_navigation_personal_scope_and_disabled_tools"),
        (
            "test_dashboard_presets",
            "test_capability_loss_regrant_and_recovery_cannot_revive_layout",
        ),
        ("test_dashboard_presets", "test_browser_generation_selector_and_csrf"),
        ("test_staff_analysis", "test_personal_navigation_tracks_current_delegation_only"),
        (
            "test_dashboard_presets",
            "test_exact_tenant_statistics_navigation_cannot_survive_revocation",
        ),
        ("test_organization_invitations", "test_capture_scope_csrf_no_enumeration_and_single_use"),
        (
            "test_organization_invitations",
            "test_resend_cooldown_replacement_cancel_expiry_and_recovery",
        ),
        ("test_organization_invitations", "test_current_issuer_and_no_membership_reactivation"),
        ("test_organization_invitations", "test_one_concurrent_recipient_and_private_tables"),
        ("test_organization_invitations", "test_rolling_organization_budget_serializes"),
        ("test_organization_settings", "test_private_name_revision_noop_and_minimum_attribution"),
        (
            "test_organization_settings",
            "test_concurrent_edit_has_single_winner_and_rollback_keeps_journal_atomic",
        ),
        (
            "test_organization_settings",
            "test_admin_scope_rejects_member_cross_tenant_and_stale_regrant",
        ),
        (
            "test_organization_settings",
            "test_direct_writer_and_unsafe_payloads_cannot_change_brand",
        ),
        ("test_organization_settings", "test_activity_order_and_bounded_pagination"),
        ("test_organization_settings", "test_settings_http_browser_authority_and_stale_commands"),
        ("test_incidents", "test_exact_incident_scope_eligibility_and_private_acl"),
        ("test_incidents", "test_one_revision_wins_and_source_only_can_authorize_resolution"),
        ("test_incidents", "test_private_reminders_change_cancel_expire_and_grant_replacement"),
        ("test_incidents", "test_http_command_csrf_revision_and_no_data_echo"),
        ("test_incidents", "test_separate_technical_quarantine_review"),
        (
            "test_operations_grants",
            "test_technical_projection_denies_admin_claims_foreign_capabilities_and_revocation",
        ),
        ("test_operations_grants", "test_capability_scopes_cannot_be_interchanged"),
        ("test_operations_grants", "test_no_runtime_acl_or_scope_confusion"),
        (
            "test_operations_grants",
            "test_restore_quarantine_and_tenant_lifecycle_invalidate_authority",
        ),
        (
            "test_operations_grants",
            "test_operations_grant_serializes_inflight_read_with_revocation",
        ),
        ("test_operations_grants", "test_wrong_instance_and_identity_cannot_be_used_or_rebound"),
        ("test_tenant_statistics", "test_aggregate_denominators_retry_outcome_and_grant_isolation"),
        (
            "test_tenant_statistics",
            "test_full_profile_prevents_secondary_and_neighbor_disclosure[change0]",
        ),
        (
            "test_tenant_statistics",
            "test_full_profile_prevents_secondary_and_neighbor_disclosure[change1]",
        ),
        (
            "test_tenant_statistics",
            "test_full_profile_prevents_secondary_and_neighbor_disclosure[change2]",
        ),
        (
            "test_tenant_statistics",
            "test_full_profile_prevents_secondary_and_neighbor_disclosure[change3]",
        ),
        (
            "test_tenant_statistics",
            "test_full_profile_prevents_secondary_and_neighbor_disclosure[change4]",
        ),
        ("test_tenant_statistics", "test_status_never_substitutes_zero[complete-7-stale]"),
        ("test_tenant_statistics", "test_status_never_substitutes_zero[partial-0-partial]"),
        ("test_tenant_statistics", "test_status_never_substitutes_zero[unknown-0-unknown]"),
        ("test_tenant_statistics", "test_status_never_substitutes_zero[complete-0-suppressed]"),
        ("test_tenant_statistics", "test_no_raw_data_or_source_permission_bypass"),
        ("test_tenant_statistics", "test_cleanup_without_read_and_orphan_restore"),
        (
            "test_platform_tenants",
            "test_registry_exact_authority_replay_minimization_and_private_storage",
        ),
        (
            "test_platform_tenants",
            "test_invite_is_recipient_bound_revocable_and_expires_after_one_day",
        ),
        (
            "test_platform_tenants",
            "test_revoked_then_reissued_management_grant_cannot_revive_invitation",
        ),
        (
            "test_platform_tenants",
            "test_concurrent_confirmations_create_one_admin_without_financial_grants",
        ),
        (
            "test_platform_tenants",
            "test_lifecycle_preserves_membership_but_cannot_restore_session_or_publication",
        ),
        (
            "test_platform_tenants",
            "test_preferences_are_personal_and_never_restore_a_stale_pin_or_widen_a_filter",
        ),
        (
            "test_platform_tenants",
            "test_registry_http_requires_browser_authority_and_current_write_proof",
        ),
        (
            "test_platform_tenants",
            "test_suspension_preserves_real_source_amount_and_consent_without_finance_access",
        ),
        (
            "test_platform_tenants",
            "test_first_admin_http_inbox_needs_exact_identity_and_explicit_confirmation",
        ),
        (
            "test_platform_tenants",
            "test_registry_paging_stable_for_same_display_name_and_literal_search",
        ),
        (
            "test_platform_tenants",
            "test_archive_cancels_pending_bootstrap_and_cannot_reactivate_without_admin",
        ),
        (
            "test_platform_tenants",
            "test_reactivated_tenant_rejects_worker_deliveries_from_both_previous_generations",
        ),
        (
            "test_platform_tenant_migration",
            "test_lifecycle_forward_only_head_preserves_pending_bootstrap_and_audit",
        ),
    )
)

DEMO_PERSONA_IDENTITIES = frozenset(
    (
        "tests.backend.integration.test_synthetic_demo",
        f"test_phase_two_demo_scoped_analytics[{persona}]",
    )
    for persona in (
        "salaried",
        "family",
        "freelancer",
        "small_business",
        "financial_stress",
        "multiple_businesses",
    )
)

REQUIRED_INTEGRATION = (
    REQUIRED_INTEGRATION
    | DEMO_PERSONA_IDENTITIES
    | REGISTRY_STATISTICS_IDENTITIES
    | ENTRY_IDENTITIES
    | QUILTT_ORIGIN_IDENTITIES
    | PLATFORM_MANAGEMENT_IDENTITIES
    | TENANT_MEMBER_IDENTITIES
    | PHASE2_PRIVACY_IDENTITIES
    | MANUAL_IDENTITIES
    | ANALYTICS_IDENTITIES
    | ANALYTICS_RACE_IDENTITIES
    | ECONOMIC_RELATIONSHIP_IDENTITIES
    | ECONOMIC_READ_RACE_IDENTITIES
    | ANALYTICS_HISTORY_IDENTITIES
    | ANALYTICS_ADDITIONAL_IDENTITIES
    | METRIC_READINESS_IDENTITIES
    | METRIC_PENDING_IDENTITIES
    | METRIC_RECIPIENT_IDENTITIES
    | TRANSFER_MATCHING_IDENTITIES
    | ECONOMIC_CONTRIBUTION_IDENTITIES
    | SPENDING_ANALYTICS_IDENTITIES
    | SPENDING_RECIPIENT_IDENTITIES
    | INCOME_CASHFLOW_IDENTITIES
    | BALANCE_ANALYTICS_IDENTITIES
    | PERIOD_TREND_IDENTITIES
    | RECURRING_SERIES_IDENTITIES
    | PLANNING_INSIGHT_IDENTITIES
    | LIQUIDITY_IDENTITIES
    | ANALYTICS_API_IDENTITIES
    | WORKER_ANALYTICS_REGRESSIONS
    | PRESENTATION_IDENTITIES
    | TODAY_IDENTITIES
    | METRIC_EVIDENCE_IDENTITIES
    | RELATIONSHIP_HTTP_IDENTITIES
    | CONTRIBUTION_BATCH_IDENTITIES
    | DOMAIN_EVENT_DB_IDENTITIES
    | DOMAIN_EVENT_BROKER_IDENTITIES
    | REBUILD_IDENTITIES
    | AUTHORITY_PARITY_IDENTITIES
    | SOURCE_PARITY_IDENTITIES
    | ANALYTICS_JOB_DB_IDENTITIES
    | ANALYTICS_JOB_BROKER_IDENTITIES
    | REFERENCE_DB_IDENTITIES
)
MINIMUM_CASES = {
    "unit": 296,
    "backend-current": 128,
    "backend-task-checks": len(TASK_CHECK_IDENTITIES),
    "backend-contributions": len(CONTRIBUTION_BATCH_IDENTITIES),
    "backend-rebuilds": len(REBUILD_DIAGNOSTIC_IDENTITIES),
    "backend-quiltt-origin": len(QUILTT_ORIGIN_IDENTITIES),
    "backend-entry-checks": len(ENTRY_IDENTITIES),
    "workers-task-checks": len(WORKER_TASK_CHECK_IDENTITIES),
    "workers": 128,
    "backend-clean": 1,
    "backend-recovery": 1,
    "backend-golden": 1,
    "backend-privacy-restore": 1,
    **{profile: 1 for profile in LOAD_IDENTITIES},
}


def validate(report: Path, profile: str) -> tuple[int, int]:
    if profile not in MINIMUM_CASES:
        raise ValueError("Unknown evidence profile")
    if report.is_symlink() or not report.is_file() or report.stat().st_size > 16 * 1024 * 1024:
        raise ValueError("Missing or unsafe evidence report")
    raw = report.read_bytes()
    if b"<!" in raw:
        raise ValueError("Unsafe XML declaration")
    try:
        root = ET.fromstring(raw)
    except ET.ParseError:
        raise ValueError("Malformed evidence report") from None
    suites = list(root) if root.tag == "testsuites" else [root]
    if not suites or any(suite.tag != "testsuite" for suite in suites):
        raise ValueError("Unsupported evidence report")
    cases = []
    for suite in suites:
        children = list(suite)
        rows = [row for row in children if row.tag == "testcase"]
        try:
            declared = [
                int(suite.attrib[key]) for key in ("tests", "errors", "failures", "skipped")
            ]
        except (KeyError, ValueError):
            raise ValueError("Invalid evidence counters") from None
        actual = [
            len(rows),
            sum(len(row.findall("error")) for row in rows),
            sum(len(row.findall("failure")) for row in rows),
            sum(len(row.findall("skipped")) for row in rows),
        ]
        if declared != actual or any(
            child.tag not in {"testcase", "properties", "system-out", "system-err"}
            for child in children
        ):
            raise ValueError("Inconsistent evidence counters")
        cases.extend(rows)
    identities = {(row.get("classname"), row.get("name")) for row in cases}
    if len(identities) != len(cases) or any(not all(identity) for identity in identities):
        raise ValueError("Duplicate or missing testcase identity")
    if len(cases) < MINIMUM_CASES[profile]:
        raise ValueError("Incomplete testcase collection")
    required = (
        REQUIRED_INTEGRATION
        if profile in {"backend-current", "workers"}
        else (
            {MIGRATION}
            if profile == "backend-clean"
            else {RECOVERY}
            if profile == "backend-recovery"
            else {GOLDEN}
            if profile == "backend-golden"
            else {PRIVACY_RESTORE}
            if profile == "backend-privacy-restore"
            else QUILTT_ORIGIN_IDENTITIES
            if profile == "backend-quiltt-origin"
            else set()
        )
    )
    if not required <= identities:
        raise ValueError("Required invariant evidence missing")
    exact_tasks = {
        "backend-entry-checks": ENTRY_IDENTITIES,
        "backend-contributions": CONTRIBUTION_BATCH_IDENTITIES,
        "backend-rebuilds": REBUILD_DIAGNOSTIC_IDENTITIES,
        "backend-task-checks": TASK_CHECK_IDENTITIES,
        "workers-task-checks": WORKER_TASK_CHECK_IDENTITIES,
    }
    if profile in exact_tasks and identities != exact_tasks[profile]:
        raise ValueError("Unexpected task-check collection")
    if profile in LOAD_IDENTITIES and identities != {LOAD_IDENTITIES[profile]}:
        raise ValueError("Unexpected Phase1 load collection")
    if any(row.get("status") in {"xfailed", "xpassed", "skipped"} for row in cases):
        raise ValueError("Unexpected testcase status")
    if profile == "backend-golden" and identities != {GOLDEN}:
        raise ValueError("Unexpected golden profile collection")
    if profile == "backend-privacy-restore" and identities != {PRIVACY_RESTORE}:
        raise ValueError("Unexpected privacy restore profile collection")
    allowed_prefix = "tests.backend.unit." if profile == "unit" else "tests.backend.integration."
    skipped = 0
    for row in cases:
        identity = row.get("classname"), row.get("name")
        if not identity[0].startswith(allowed_prefix):
            raise ValueError("Testcase outside selected evidence profile")
        if row.find("failure") is not None or row.find("error") is not None:
            raise ValueError("Failed testcase evidence")
        omissions = row.findall("skipped")
        if omissions:
            if (
                len(omissions) != 1
                or profile != "backend-current"
                or identity not in BROKER_TESTS
                or omissions[0].get("type") != "pytest.skip"
                or omissions[0].get("message") != WORKER_REASON
            ):
                raise ValueError("Unexpected skipped or xfailed testcase")
            skipped += 1
    return len(cases), skipped


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile", required=True, choices=sorted(MINIMUM_CASES))
    parser.add_argument("--report", required=True, type=Path)
    arguments = parser.parse_args()
    try:
        total, skipped = validate(arguments.report, arguments.profile)
    except (ValueError, OSError):
        print(
            "FAIL pytest evidence: missing, unsafe, incomplete, failed or unexpected skip; diagnostics suppressed",
            file=sys.stderr,
        )
        return 1
    print(
        f"PASS pytest evidence: profile={arguments.profile}, cases={total}, permitted_broker_skips={skipped}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
