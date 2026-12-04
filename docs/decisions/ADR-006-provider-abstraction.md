# ADR-006 — Capability-aware provider boundary

Status: Proposed implementation record, 2026-12-03; independent P0-08 review pending.
Implements existing Phase 0 section 0.8, P0-08 and accepted ADR-014. Does not select
a real provider, approve new financial semantics or supersede an accepted decision.

Use typed internal financial and separate enrichment protocols, immutable normalized
DTOs, explicit capabilities and sanitized typed errors. Registry resolution is
explicit and fails closed; Phase 0 permits only mock/synthetic adapters. Gateway
calls bind a verified tenant transaction, current source Owner, actor and active
operator-reviewed configuration namespace. Profile handles never authorize a call;
profile/connection/workspace identities stay independent. Mock profile derivation
is a synthetic fixture, not an inferred external-provider contract.

Reuse canonical exact Money, account/balance/source models and existing SQL writers.
The bounded mock snapshot bridge preserves canonical identities/nulls/source history
and user interpretations. It does not implement future durable synchronization or
provider ordering; page continuation and incremental checkpoints are distinct.
Ingestion never depends on enrichment or issues duplicate intermediary enrichment.

Mock lifecycle is process-local and network-free. Real profile/consent persistence,
scoped connector sessions, webhooks, ordering, refresh, retention/deletion and vendor
rights require P0-09/Phase 1 verification and approval. No public endpoint, new
database privilege, schema change, live key or external financial processing.

See the [adapter guide](../providers/ADAPTER_GUIDE.md) for exact implemented behavior,
limits, test commands and dependent-task handoff. Acceptance evidence belongs to
the [P0-08 report](../implementation/phase-00/reports/P0-08_REPORT.md).
