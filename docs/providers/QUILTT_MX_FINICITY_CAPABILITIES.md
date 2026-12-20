# Quiltt connectivity contracts for MX and Finicity

P2-28 · 2026-12-18 · Source baseline ceb2d272. This comparison uses the
[approved scope](../implementation/phase-02/QUILTT_MX_FINICITY_SANDBOX_PLAN.md)
and the [historical Dashboard receipt](QUILTT_MULTI_AGGREGATOR_ASSESSMENT.md).
The [execution report](../implementation/phase-02/reports/P2-28_REPORT.md)
records fresh observations, including unavailable checks. No entry here
activates a provider or grants access.

## Configuration and rights by upstream

| Evidence or right | MX via Quiltt | Finicity via Quiltt |
|---|---|---|
| 2026-12-07 owned Sandbox | Enabled with Quiltt-managed credentials. Extended Transactions History selected. | Enabled with Quiltt-managed credentials. Extended Transactions History selected. |
| Connector at that observation | FinCopilot Multi-provider Sandbox, authenticated session, Account Balances & Transactions only. | Same dedicated Connector. No direct Finicity credentials or SDK. |
| Historical range described in the assessment | About 90 days by default, up to 24 months with extension. Actual first/last dates and completeness unknown. | About 180 days by default, up to 24 months with extension. Actual first/last dates and completeness unknown. |
| Processing | MX Enrichment disabled. Recheck the Environment setting independently of Connector selection. | No Finicity enrichment requested. No automatic change to the existing FinGoal selection. |
| Cost and quota | Extended history premium possible. No approved spend, refresh or guaranteed quota. | Extended history premium possible. No approved spend, refresh or guaranteed quota. |
| Data rights | Synthetic Sandbox capability checks only. No supported conclusion about real data retention, redistribution, downstream analytics or AI. | Same restrictions. Establish Finicity rights separately before extending processing. |
| Hosted evidence required later | A separately verified MX connection, account inventory, history, replay and owned cleanup. | A separately verified Finicity connection, account inventory, history, replay and owned cleanup. |

The [December 13 follow-up](../implementation/phase-02/reports/P2-25_REPORT.md)
observed both integrations and FinGoal in the Sandbox with MX Enrichment
disabled. Its metadata finding for PLAID cannot establish either new origin.
Account numbers, owner identity, statements, investments, liabilities and
Express were outside the dedicated Connector selection. No permission to
enable them, buy history, force refresh or try a real institution follows.

## P2-30 · 2026-12-18 operator recheck

The maintainer checked that the dedicated Connector and integration settings
above still match, including extended history for both, MX Enrichment off,
FinGoal on and Express off. No configuration change. Budget for additional
charges is zero. No-charge history remains unconfirmed for both routes.

[Connector availability](https://www.quiltt.dev/connector#plan-availability)
allows testing products without upgrading the plan. It does not specify a
price per test connection. The [MX](https://www.quiltt.dev/integrations/connectivity/mx)
and [Finicity](https://www.quiltt.dev/integrations/connectivity/finicity)
pages each warn of a possible one-time charge for extended history. Check
the [applicable terms](https://www.quiltt.dev/get-started/billing) for each
route before issuing a session. Do not assume fast cleanup cancels a fee.
Do not force a refresh, provision a paid option or change shared settings.

Both provider pages also document bundled upstream provisioning of investments
and liabilities with balances and transactions, even when the dedicated UI
selects only balances and transactions. Do not request holdings, liabilities
or extra permissions. Limit the test to synthetic institutions and the approved
bank queries. Stop if the actual grant requires broader access or charges.

## Verification before use

1. Match the protected configuration to its expected Environment. The existing
   [metadata check](../../scripts/quiltt-hosted-fixture.py) in
   `ProfileCleanupPort.verify_environment` requires an exact Environment,
   SANDBOX and API version 2026-04-01. Use only that check for key evidence.
   It does not attest to the Connector. Verify the selected Connector and
   products separately in the same Environment. A name alone is insufficient.
2. Verify the provider field types on Connection, Account and Transaction and
   exact enum membership in the pinned GraphQL schema. Record only minimized
   structural evidence. Never infer a wire value from a display label or use
   another integration’s success. A schema member does not prove entitlement.
3. Keep runtime selection closed. The [reader](../../apps/api/src/fincopilot_api/providers/quiltt.py)
   and [database origin contract](../../apps/api/src/fincopilot_api/migrations/versions/p225_0054_quiltt_origin.py)
   at baseline pin one expected origin per configuration, MOCK or PLAID.
   P2-29 must enforce matching protected configuration, attempt, receipt,
   binding and whole inventory before accepting a source. A two-provider
   Connector does not authorize mixed-origin accounts or an automatic switch.
4. Recheck on configuration, rights or schema change. Reject unknown, expired,
   PROD, unselected, stale or mismatched evidence before financial reads.
   A new connection requires a fresh empty exclusive Profile under ADR-018.
   ADR-019 repair requires the existing whole-Profile ownership and consent
   proof. Stop on an unexpected source. Never repair by silently rebinding it.

## Field contract and test matrix

Apply each row separately to MX and Finicity. The files indicate existing
regression targets under `tests/backend`. For observed results use the
execution report. Hosted coverage is a P2-30 obligation for each source.

| Case | Required fields and behavior | Regression targets and remaining proof |
|---|---|---|
| QMF-01 | Exact Environment, Connector, provider and configuration generation. Profile ID, connection ID, provider, status, observation time and account-to-connection link must agree. Reject unknown origin, mixed inventory and stale callbacks. | `unit/test_quiltt_origin_runtime.py`, `integration/test_quiltt_origin.py`. Check each actual provider status and inventory independently. |
| QMF-04 accounts | Account ID, provider, kind, currencyCode. A coarse or missing kind cannot establish a checking account or credit card. Missing currency cannot authorize conversion or aggregation. Keep legal ownership separate. | `unit/test_quiltt_client.py`, `integration/test_quiltt_origin_pipeline.py`. Verify actual account kinds and currency coverage per upstream. |
| QMF-04 balances | Preserve observation ID, source and time when present. Separate current, available and limit. A missing balance, timestamp or amount remains unknown. A limit is never cash. | Validate null, partial and stale observations against each upstream. No freshness promise or balance-refresh request. |
| QMF-04 transactions | Require transaction ID, account reference, provider, signed exact decimal amount, currency and exponent, date-only value, entryType and status. A positive amount must agree with CREDIT, a negative amount with DEBIT. Preserve source revisions, including pending and posted changes. | `unit/test_quiltt_client.py`, `integration/test_incremental_sync.py`. Check actual signs and precision. Keep FinGoal outputs separate from facts and confirmed decisions. |
| QMF-05 | Use bounded date-ascending pages, hasNextPage and endCursor. Revalidate authority on resume. Checkpoint only committed work. Track observed date range, volume and partial state. Missing rows do not prove deletion. | `unit/test_initial_sync.py`, `integration/test_initial_sync.py`. Require repeat, interruption and resume evidence per source. No 24-month claim from settings. |
| QMF-08 | Verify acting owner, tenant, browser nonce, whole Profile and selected account subset. Recheck rights and consent before each page and commit. Deny admin inference, revoked grants, stale generations and cross-tenant references. | `integration/test_quiltt_origin.py`, `integration/test_sandbox_connector.py`, `integration/test_privacy_lifecycle_workers.py`. Run with restricted roles and real row security. |
| QMF-15 | Preserve only source revision, sanitized case status, field names and aggregate coverage. Exclude keys, tokens, private payloads, contact details and remote IDs from evidence, including screenshots and traces. | Inspect changes and diagnostic output. Require owned cleanup receipts independently of disconnect or local deletion. |

No new persistence, migration, endpoint, worker, UI or retention period is
required for this comparison. P2-23 and P2-24 should consume only measured
coverage. No additional Phase 3 rights result from this Sandbox evidence.

## PROV-01 · Readiness by route on 2026-12-18

| Route | Evidence | Remaining authority |
|---|---|---|
| Direct Plaid | [P2-25](../implementation/phase-02/reports/P2-25_REPORT.md) retains unresolved Item and credential follow-up. No direct call for P2-28. | Deferred by maintainer. No new products, profiles or spend. |
| Plaid through Quiltt | P2-25 R17 used the earlier dedicated protected route with two accounts and 33 synthetic transactions. Replay added none. | No new permission, reuse of Profile, full history claim or cost approval. |
| MX through Quiltt | Owned environment introspection and schema confirm MX in ConnectionProvider. | Require a separate MX configuration pin. No new reads or entitlement inferred. |
| Finicity through Quiltt | Same environment, independently checked FINICITY enum value. | Require a separate Finicity configuration pin. No new reads or entitlement inferred. |

Run `python scripts/verify-quiltt-capabilities.py --private-directory <protected-directory>`
on the Windows operator account with the API and domain source roots on PYTHONPATH.
The existing DPAPI file and expected Environment stay local. The utility checks
the Environment before schema lookup. Only the reviewed structural fingerprint
and a fixed result may be printed. The digest covers selected field types,
nullability, list structure and required enum members. It excludes unrelated
schema changes. Investigate a mismatch before updating the pin. Never substitute
a browser or provider payload for independent protected configuration.

The offline verifier requires one selected route, a fresh empty Profile and
a matching complete post-connect inventory for the same attempt. It does not
measure elapsed time or validate external grants. Only a trusted caller can
establish freshness, current quota, cost, consent and exclusive ownership.
No execution grant is issued. The application still denies both new routes.

## P2-29 · isolated reader configuration

The denial above describes the P2-28 baseline. Both new routes remain off
by default. Before connecting any test institution, repeat the Dashboard
check for the dedicated FinCopilot Multi-provider Sandbox Connector. Confirm
only MX and Finicity, only Account Balances & Transactions, extended history
settings for both and MX Enrichment off. Do not enable Express, ownership,
numbers, investments, liabilities or statements. Recheck the schema above.
Stop on drift, unknown rights or possible charges. An unchanged Dashboard
reported by an operator does not establish any of these facts.

For a single authorized attempt, trusted configuration must set
`expected_connectivity_origin` to MX or FINICITY and include an immutable
`reviewed_sandbox` matching tenant_id, configuration_id, reference,
environment_id, connector_id, origin and schema_sha256. Set dashboard_rechecked,
rights_confirmed and no_charge_confirmed true only after independent checks.
Keep mx_enrichment false. These fields record operator attestations. They
cannot query the Dashboard or approve a paid integration. Do not reuse the
attestation following any configuration change or restore.

Use a new owned empty Profile. Show the selected origin before consent,
verify the complete inventory server-side and stop on a mismatch. Never
switch the route in repair. Reconnect separately if the origin changes.
Keep existing FinGoal permissions independent. Remove the opt-in and stop
the isolated reader to disable new activity. Preserve verified local
history under current rights and track remote cleanup separately. The P2-25
browser launcher remains restricted to its original route. P2-30 must
verify each new hosted route independently before reporting readiness.

## Checking the published Connector without a bank link

Pass --connector-file followed by a private JSON path containing connector_id
to the metadata check above. Only the ID is used from that file. The probe
uses a separate credential-free GET to the validated Quiltt app host, refuses
redirects and compares the observed HTML against the known configuration.
Do not treat the published HTML as a stable provider API. Investigate a
mismatch before changing the check. The check grants no runtime permission,
executes no JavaScript and cannot establish fees or extended history status.

## Extended history in Sandbox · 2026-12-19

The maintainer confirmed that Sandbox connections, reads and extended
history are free on both routes. They confirmed both history switches
enabled and MX Enrichment switched off for this run. FinGoal remains
separate. Before each new intake check both history switches together.
When both are enabled require the independent operator field
`extended_history_no_charge_confirmed` set to true alongside the existing
cost, scope, configuration and permission checks. Mixed settings and
non-boolean values fail. This additional field is intake-only. It is
never sent to the vendor and cannot block cleanup. It does not establish
actual history depth, rights for other uses or production pricing.

## Historical basic-only test scope

The maintainer authorized switching off Extended Transactions History for
both Sandbox integrations. This supersedes the earlier instruction to leave
those two settings unchanged. Reopen both integration pages to verify that
each switch stayed off. Keep the integrations, Connector, FinGoal and MX
Enrichment settings otherwise unchanged. The private P2-30 launch intake
requires an extended_history object with exactly MX and FINICITY both false.
The operator records that observation separately from no_charge_confirmed.
The public HTML depth field does not establish either fact. Record restoration
separately and do not run a basic-only attempt after restoring premium history.

2026-12-18 follow-up. The maintainer confirmed both extended history
switches off. The published Connector metadata check passed again.
MX and Finicity each reached unchecked consent on isolated synthetic
configuration. Neither run exercised a vendor bank. The temporary settings
stay off pending the hosted tests.

## P2-30 observed history depth · 2026-12-19

Both history switches were confirmed on for the hosted checks. The
[owned replay results](../implementation/phase-02/reports/P2-30_REPORT.md)
supersede the earlier request for hosted evidence for these reads only.

| Route | Typical window documented by Quiltt | Observed inclusive span | Transactions on both reads | Pages per read |
|---|---|---|---|---|
| [MX](https://www.quiltt.dev/integrations/connectivity/mx) | About 90 days | 90 days | 900 | 36 |
| [Finicity](https://www.quiltt.dev/integrations/connectivity/finicity) | About 180 days | 180 days | 107 | 5 |

The span counts calendar days between the oldest and newest observed
dates, including both endpoints. It does not count active days or prove
continuous coverage. Neither span exceeds the typical window. The
[Quiltt product contract](https://www.quiltt.dev/api-reference/graphql#connectionproduct)
describes an attempt to obtain up to 24 months. Neither the
[MX test bank](https://docs.mx.com/resources/test-platform/mxbank/index.md)
nor the [FinBank profiles](https://developer.mastercard.com/open-finance-us/documentation/integration-and-testing/test-the-apis/)
document a guaranteed 24-month reference set for the runs observed here.

Before claiming extended coverage, obtain a supported test institution
and profile with known older activity, expected age bands and a reliable
signal that historical aggregation has finished. Compare the same scoped
accounts at that point and again on replay. Retain aggregate date spans,
counts older than the default window relative to the agreed reference
date, distinct source counts and issue totals only. An older row shows
reach beyond the default window. Completeness additionally requires
reconciliation against the expected set for each account. A quiet
account, a stable replay or an exhausted cursor alone cannot establish it.
