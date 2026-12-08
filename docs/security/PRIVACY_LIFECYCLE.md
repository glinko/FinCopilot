# Scoped privacy lifecycle — P1-21 implementation inventory

Status: implementation in progress, synthetic-only. This inventory records actual
source descendants and boundaries; it is not a deletion receipt or new retention
policy. Existing accepted consent, Owner and ADR-021/022 grant contracts remain.
The coordinator's proposed ADR-023 needs its actual decision before dependent
reauthentication, artifact and erasure behavior is implemented.

## Authority and inventory

| Data class / existing source | Scope and protected descendants | Lifecycle treatment to verify |
|---|---|---|
| Canonical bank facts | connections.workspace_id; accounts/transactions/transaction_versions.source_workspace_id | Exact source workspace, bank revisions and external-reference lineage; never a tenant/user-wide sweep |
| Source decisions and money | classifications, allocation_sets, transaction_allocations, balance_snapshots | Keep exact currency/minor units in authorized export; scoped ordered erasure without altering surviving sources |
| Canonical reconciliation | reconciliation roots, observations, account/source/transaction links and decisions; balance_source_choices | Preserve independently authorized other sources; explicit conflict if a scoped delete would destroy their evidence |
| Provider storage | source_bindings, account/transaction refs, route revisions, profiles/configurations | Bindings/refs are source-scoped; shared Profile/configuration is not deleted by a subset request; no tokens/upstream IDs in export |
| Connection/Connector control | local lifecycle/actions/repair; profile contexts/scopes/leases; connector attempts/staging/sessions/events | Stop current scoped authority, expire protected sessions; do not confuse local revoke/disconnect with upstream erasure |
| Synchronization | runs/checkpoints/work/pages/observations/issues, polling policies/refresh requests/cooldowns, source_readiness | Old consent/binding/config/principal generations never revive after regrant or restore |
| Enrichment and category | transaction_enrichments, route requests, category_decisions | Preserve provenance/manual confirmation in authorized export; include derivatives and their source parents in erasure |
| Attribution/disclosure | attribution_source_versions, purpose_reviews, transfer_reviews, business_projections/projection_revocations, disclosure generations | Recipient export contains exactly eight current permitted fields; source Owner erasure invalidates grants; no personal source/remainder leak |
| Durable notifications/events | webhook metadata/subscriptions/deliveries, outbox/streams/subscriptions/deliveries/receipts | No raw provider payload; suppress old captured work before serving restored state; broker envelope carries only opaque references |
| Usage P1-22 | provider_usage_events/policies/rates by tenant/workspace | Include source-owned usage in inventory; erase scoped private rows, no invented post-erasure retention right |
| Artifacts and authority | future protected export artifacts; independent monotonic suppression journal | Encrypt/expire artifacts, authorize every download; journal must be authoritative outside restored financial DB before unblocking service |
| Minimal security audit / collaboration | existing security audit and separately authorized portal documents | Existing distinct lifecycle applies; financial erasure grants no unrelated project/identity/audit purge |

The privacy worker must not obtain general financial table reads or impersonate
an Owner. New fixed restricted functions must validate the actual configured
principal, captured requester/tenant/source generations and current authority.
Source erasure is a separate explicit Owner action after processing withdrawal;
recipient membership and attribution are never source deletion rights.

## Partial outcomes and restore

Local, external and backup outcomes are independent. Local completion cannot turn
unsupported remote deletion, a shared Profile, unexpired backup or missing journal
confirmation into completed erasure. Failed/pending/manual_action states must be
visible. No new destructive external call, customer deletion SLA or retention
duration is activated by this implementation inventory.

An older financial backup can contain old grants and worker scopes. A tombstone
stored only in that same snapshot is insufficient. Verify and replay the newer
independent suppression authority before restored records, exports or workers
can become accessible. Existing schema/ACL/history restore checks alone do not
prove this. Test only with disposable synthetic stores under the existing lock.
