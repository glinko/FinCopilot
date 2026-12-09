# Trusted analytics readiness and source coverage — P2-13

Status: implementation in progress. Numeric metric policy approval remains
pending. No implicit product freshness ages or new HTTP route is introduced.
Existing ready / ready_with_warnings / not_ready / unknown remain the response
states; partial, stale and blocked describe evidence/reasons.

## Typed source contract

`fincopilot_financial_domain.history_coverage.HistoryAttestation` is an immutable
server-side carrier with origin=`mock-bounded-snapshot-v1`, snapshot/manifest
SHA256 digests, date-only start/end_exclusive, actual source observed_at and
tuple of HistoryAccountCount(external_id, records). There is no complete boolean,
local write clock or caller-supplied authorization. Its interval is bounded and
its finite source manifest contains at most100 rows and100 distinct accounts.

`BankPage.history_attestation` defaults toNone. Existing two-argument readers and
normalization retain their old contract. Only present typed metadata is added to
the worker payload. Actual worker/source/lease and all page/position/checkpoint
rules remain authoritative; metadata alone cannot publish complete evidence.

`providers.mock_history.MockHistoryReader(provider, context, connection_id,
profile_id, page_limit=50)` is explicitly composed by trusted server/test code.
It accepts the exact existing MockProvider, validates actual profile connection
and account inventory against the current claim, and obtains the actual bounded
source SyncBatch, including declared interval and source clock. It hashes the
finite source records and per-account counts; every real fetched page must match
that source manifest. Unknown/inconsistent metadata yields no attestation.
It never imports the independently stored test oracle. The one-day default Mock
snapshot proves only its advertised one-day interval, not multi-month bank data.

Quiltt/Scenario subclasses, bare empty BankPage, local completion, min/max
transaction dates and ingestion timestamps cannot acquire this origin. Existing
hosted source bounds are not accepted automatically; P2-25/29 require actual
adapter capability/evidence before extending the closed origin contract.

## Planned atomic producer/read contract

Reserved0035 follows P2-04's0034. A fixed outer worker.sync_commit wrapper will
preserve the original signature/private ACL and every existing lease, source,
reconciliation, budget, normalization and checkpoint gate. A current head per
binding will reset on every new relevant run before any new page completes.
Stable attestation on all pages, complete inventory, zero issues and exact
accepted/current canonical membership are prerequisites for a complete interval.
Source/reconciliation mutations invalidate the derived head. No missing source
fact is deleted to make a manifest reconcile.

`app.analytics_history_evidence(account_uuid)` will be Owner/consent-only and
derive the selected source from actual current routes/bindings, never request
flags. It will compare current mapping/config/profile/consent/lifecycle proofs
against captured acquisition. Missing, partial, unsupported or changed evidence
will remain qualified; authorization loss denies reads. This planned function
and storage are not claimed implemented by the initial carrier commit.

Source freshness and completeness are independent. A proof will retain the
source's observed clock; local run/update times remain technical fields only.
Future timestamps are unknown at evaluation. A query outside the declared
interval cannot become comparable merely because all available pages finished.

## Metric policy decision

Audit found no adopted numeric metric ages. Existing domain Policy validates a
version and explicit positive balance/history ages<=366days. Proposed policy is a
trusted server-owned per-metric registry with explicit origins/applicability;
unconfigured metrics remain unknown/withheld, without falling back to a global
age. Named synthetic policies may test precise boundaries without becoming
product defaults or provider update SLAs. The maintainer answer is pending; this
document is a proposal for those dependent parts, not its approval.

All21 metric definitions retain their own source/decision evidence requirements.
Observed subsets can remain available with warnings. Unknown available cash and
unknown essential planning inputs withhold estimates; current cash never fills
available cash and reliable zero stays zero. P2-12 calculation/recurrence claims
are outside this task's prerequisite evaluation.

## Lifecycle and independent evidence

Proof is derived scoped metadata, not another financial store or bearer grant.
Final0035 must include first-consumer export/erasure/restore handling, nesting the
actual0034 privacy wrapper rather than copying applied predecessor code. Private
canonical/source proofs do not enter recipient fields or logs. Current authority
is rechecked on each use; no cache may serve a formerly ready report after loss.
Actual PG/broker/restore/races and source-specific tests remain pending until
coordinator execution. Local carrier/type/unit checks do not substitute for them.
