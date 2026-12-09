# Phase1 financial foundation handoff

Current decision: maintainer accepted P1-26 and Phase1 at26c49d2364cade12761fc5719c082f5e41da2830;
load testing remains deferred. P2-01 is explicitly assigned. Historical review
wording below is retained as evidence, not a remaining acceptance gate.

Review candidate P1-26; Phase1 acceptance remains pending. Accepted source:
b055940/schema0032, review/synthetic. See the [publication receipt](../review-environment/P1-23-25_PUBLICATION.md)
and [completion audit](PHASE_01_COMPLETION_AUDIT.md). No Phase2 execution or
Production Ready claim is made by this document.

## Canonical contracts and consumer entry points

| Surface | Authoritative contract | Consumer obligation |
|---|---|---|
| Accounts, transactions, versions, exact money | [Financial domain](../../architecture/FINANCIAL_DOMAIN.md), [API](../../api/FINANCIAL_DOMAIN.md); `finance`, `finance_contracts`, domain `models`/`entities` | Integer minor units with currency/exponent; preserve immutable source facts and scoped external references. Never sum currencies without explicit conversion. |
| Normalization and reconciliation | [Normalization](../../architecture/TRANSACTION_NORMALIZATION.md), [lifecycle](../../architecture/TRANSACTION_LIFECYCLE.md); `normalization`, `reconciliation` | Use confirmed canonical identities; pending-to-posted/correction/removal are revisions. Similar amounts/dates do not prove identity or deletion. |
| Provider/source routing | [Storage](../../architecture/PROVIDER_STORAGE.md), [Profiles](../../architecture/PROVIDER_PROFILES.md), [connection lifecycle](../../architecture/CONNECTION_LIFECYCLE.md) | Namespace includes provider/environment/configuration/source context; routes are capability-specific. Rebinding is not automatic identity reconciliation or consent transfer. |
| Balance observations | [Balance synchronization](../../architecture/BALANCE_SYNCHRONIZATION.md) | Preserve type, currency, provenance and observed freshness. Unknown available balance is not zero; credit limits are not cash. |
| Categories and purpose | [Taxonomy](../../architecture/FINANCIAL_TAXONOMY.md), [attribution](../../architecture/ATTRIBUTION_DISCLOSURE.md) | Provider suggestions do not overwrite protected confirmations. Owner explicitly resolves conflicts. Purpose and allocation do not change ownership or imply deductibility. |
| Local history and readiness | [Financial browser](../../architecture/FINANCIAL_BROWSER.md), [quality](../../architecture/DATA_QUALITY.md); `financial_history.page`, `data_quality.evaluate` | Recheck current tenant/source Owner/consent; bounded local windows are not complete history or proof of absence. Explicit period and age inputs are not adopted SLAs. |
| Events and workers | [Domain events](../../architecture/DOMAIN_EVENTS.md); `DomainEnvelope`, `EventDispatcher`, `worker.events` | Version1 hints contain references, not financial payloads. Re-read authorized current state; handle duplicates, revision ordering, retries, lease loss, consent/grant revocation and deletion. No dispatcher is activated by deployment. |
| Privacy lifecycle | [Privacy](../../security/PRIVACY_LIFECYCLE.md), [retention](../../security/DATA_RETENTION.md) | Scope export/deletion; fresh reauthentication and one-use confirmation; no presumed external/backup deletion. Apply suppression before restored financial reads. |
| Manual source | [Manual/CSV](../../development/MANUAL_CSV.md); `manual_import`, `manual_csv`, generated OpenAPI/client | Synthetic-only explicit manual provenance; never relabel uploads as bank-verified data. Raw CSV/filename/source IDs are not archived; balance and history completeness remain unknown. |

The module names above are the existing internal service seams, not authorization
tokens or a proposal for new APIs. Consume generated [OpenAPI](../../api/openapi.json)
for existing HTTP surfaces; do not expose private database helpers or build a
second authoritative financial calculation engine in the browser.

## Authorized consumer trace

For an Owner read, resolve a real authenticated tenant transaction and current
workspace/source authority before invoking the internal local history/repository
seam. RLS and service checks remain active. Carry canonical/revision identities,
currency, freshness and bounded coverage into deterministic analytics; if required
facts are stale, incomplete, ambiguous or revoked, suppress or qualify the result.
Do not fetch a provider to fill a dashboard request or to infer missing balances.

A recipient uses the separate granted business-projection service, never the
Owner repository with a substituted workspace. The current ADR-022 list/read
surface exposes only id, business_id, amount_minor, currency, currency_exponent,
date, merchant and purpose=business. It excludes the source account, original
amount, personal remainder, categories and balances. ADR-025 permits a future
separate derived total over currently verified visible contributions, by business
and currency; it does not add totals/fields to the existing ADR-022 endpoint or
permit complete-business-finance claims. Recheck authority and source/grant
revisions at calculation and delivery, and on every cache/export/worker path.

Phase2 analytics uses only internal canonical data and authorized events.
Separately planned provider integration tasks may use the established gateway
under their own Sandbox scope; analytics itself must not bypass it.

## Provider substitution and composition

Keep acquisition, balance retrieval and enrichment capabilities independent.
Plaid/Quiltt acquisition and FinGoal enrichment are not interchangeable merely
because they are called providers. An adapter must actually support the selected
capability and current rights; unsupported is explicit. Quiltt may broker several
aggregators; toggling an integration does not migrate a FinCopilot connection.

Use existing capability routes and scoped bindings to choose sources; retain
immutable namespace/configuration/schema/rule provenance. A new acquisition
source needs current consent, verified ownership/account identity and explicit
canonical reconciliation before cutover. Preserve prior facts and support rollback;
do not merge uncertain duplicate histories. Enrichment routes may change without
rewriting bank amounts/dates/ownership or protected user decisions. Failures,
partial fields and unknown rights remain visible instead of fabricated fallback.

## Scenario oracles and verification

- [F1 matrix](../../../tests/evaluation/p1_25_matrix_v1.json):40 requirements,
  49 distinct selectors; [executed matrix](P1-25_TEST_MATRIX.md) preserves sources.
- [Golden fixture](../../../tests/evaluation/golden_synthetic_v1.json),
  [synthetic truth](../../../tests/evaluation/synthetic_truth.py) and
  [failure scenarios](../../../tests/evaluation/mock_scenarios_v1.json): exact
  currency/sign/reference outcomes, stable identity and version/event replay.
- Real PG/RabbitMQ tests cover RLS/roles, consent races, crash/retry/reorder,
  reconciliation, source mutation and deletion. The exact10k writer replay is
  ingestion evidence; direct canonical load seeding is not ingestion evidence.
- Actual OIDC/browser and privacy restore are separate from mock UI contracts.
  Prior results keep their original revisions; see accepted P1-23/P1-25 reports.

## Open follow-ups and readiness boundaries

| Item | Current fact | Next owner / revisit condition |
|---|---|---|
| Load and API overload | Maintainer deferred further testing on this host; both1-session and50-session bursts retain2/50 successes;1M not run | Performance owner; representative selected environment and explicit resumed measurement. More RAM alone is not a proven fix. |
| Hosted provider chain | Minimal owned Sandbox/FinGoal field and negative controls verified; vendor-hosted connector-to-webhook-to-ingestion E2E remains unverified | Provider owner; P2-25/P2-28–30 evidence tasks, scoped synthetic credentials and explicit controls. |
| Commercial/retention/AI rights and real business coverage | Unknown/unapproved beyond recorded synthetic scope | Maintainer/provider/privacy before affected use; never infer from enabled products. |
| Privacy activation and repeated restore | Review lifecycle control unset; genuine original restore proof exists, repeated-erasure replay retains40001/quarantine boundary | Privacy owner before enabling review lifecycle or claiming repeated-history recovery; external/backup completion remains verified/manual. |
| Security and hosted CI | Accepted P0-14 follow-ups remain; builder companion pin is not a complete vulnerability remediation or green Actions claim | Security/CI owner, targeted follow-up; keep scanner thresholds and financial/security tests. |
| HIST-01–07 | Local reads, immutable enrichment, usage accounting and protected lifecycle reused; changed-range contracts, broader storage/retention/cadence/cost rights remain qualified/proposed | Existing [history plan](HISTORY_STORAGE_SYNC_IMPROVEMENT_PLAN.md); reconcile only adopted work, no new automatic task graph. |
| Account picker/window limits | First100 account picker and bounded history/readiness remain explicit | Consumer/API owner before larger inventories or complete-reporting claims. |
| Phase2/3 plans | Latest52-step draft pack and ADR-025/026 decisions exist; Phase3 broader authoring remains deferred | P2-01 current-source reconciliation after independent Phase1 review and separate authorization. |

The current result is an accepted synthetic development foundation with visible
external/operational limits. Do not declare full end-to-end Sandbox Ready or
Production Ready. These follow-ups do not erase accepted steps or prevent a
separately authorized synthetic next-phase task. Phase acceptance and next-phase
execution still require their own explicit decision.
