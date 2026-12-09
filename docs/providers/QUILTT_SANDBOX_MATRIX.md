# Quiltt / FinGoal Sandbox capabilities and rights

## MX / Finicity readiness planning — 2026-12-08

See [FOLLOWUP-QUILTT-MULTI-01 implementation plan](../implementation/phase-01/QUILTT_MX_FINICITY_SANDBOX_PLAN.md)
for the proposed adapter/allowlist, hosted connect, canonical import, API/UI and
lifecycle work. Both rows below remain open until source-bound actual evidence;
the 2026-12-07 Dashboard receipt is not refreshed by this planning edit.

| Upstream | Dashboard configuration | Full app link/import | API/UI, incremental/lifecycle and cleanup |
|---|---|---|---|
| MX | Enabled in Sandbox, recorded 2026-12-07 | Not verified; current connector DTOs accept MOCK only | Not verified for this upstream |
| Finicity | Enabled in Sandbox, recorded 2026-12-07 | Not verified; current connector DTOs accept MOCK only | Not verified for this upstream |

Fallback is a separate proof. MX Enrichment remains off and outside the current
bank-connectivity plan. No production rights, task acceptance or runtime activation
are inferred. The P1-02 observations below remain historical Mock evidence.

Later configuration receipt2026-12-07 UTC: Finicity/MX and their extended history
are enabled, with a separate FinCopilot Multi-provider Sandbox Connector. MX
enrichment remains off, FinGoal remains enabled. [Actual receipt and remaining
contract checks](QUILTT_MULTI_AGGREGATOR_ASSESSMENT.md). No new bank/Profile was
linked and no fallback/history import result is inferred. The P1-02 evidence
below retains its original date, owned Mock scope and cleanup results.

P1-02 evidence date: 2026-12-05. Current owned Sandbox and enabled Mock/FinGoal
configuration were verified after user login. See [actual commands and results](../implementation/phase-01/reports/P1-02_REPORT.md).
No production rights or real-business coverage are inferred from these results.

| Capability | Verified P1-02 result | Limitation / consumer |
|---|---|---|
| Owned Sandbox/key association | Current Dashboard Sandbox; fresh A/B Profiles visible there; invalid credential 401 / valid absent-Profile 404 | Existing default Profile untouched; original key unchanged |
| API/schema | Requested/response header 2026-04-01; actual selected remoteData field types inspected | P1-03 pins version and schema-aware queries; no automatic upgrade |
| Transactions Connector | Existing Mock-only Account Balances & Transactions product; actual success callback matched A | No Account Numbers, real bank login, phone or paid product |
| Mock financial records | 2 accounts, 2 balances, 168 POSTED USD transactions/7 pages; 4 balance fields unknown; DEPOSITORY/INVESTMENT | 706 observed history days are fixture coverage, not a general history guarantee or business entitlement |
| FinGoal configuration | Enabled, credentials Managed by Quiltt | Existing setting unchanged; no production provisioning |
| FinGoal transaction results | 168/168 enrichment records/responses/categories, 144 tagged | Minimal selected fields only; no raw payload/category/tag output |
| Recurring/confidence | isRecurring null for all 168; confidence absent from checked response type | Preserve unknown; no fabricated score/recurrence classification |
| Provenance | Actual remoteData.fingoal.enrichment wrapper and timezone-aware timestamp | No source-fact replacement or freshness guarantee |
| Isolation / repeat reads | B empty; B denied A account and transaction enrichment; stable account/transaction/source-fact fingerprints | Provider Profile test is not a replacement for FinCopilot tenant/source/consent checks |
| Optional Transactions Refresh | Invalid 401; real key 403 environment_feature_disabled, SYNCED before/after | Disabled; no retry/reconnect bypass or fresh-data claim; not needed for baseline client implementation |
| Webhook configuration | Current Dashboard has no subscriptions | Delivery/signature/replay unverified; P1-10 owns scoped receiver/security configuration and tests |
| Revocation / disposal | B revoke 204/old token 401 while A authorized; both Profiles deleted, old tokens 401; eventual 404/404, journal removed | Initial 410 was not called complete purge; backup retention remains unknown |

## Observed field allowlist

Normalized source validation reads transaction ID, amount (Decimal), currency/date,
entry sign/status/provider and account ID in transient memory; only a repeat-source
fingerprint enters the encrypted journal. It is removed with completed cleanup.
FinGoal observation selects only wrapper timestamp and response category,
isRecurring and transactionTags. Profile insights, raw merchant/address/identity,
provider monetary fields and confidence are not requested. Output is fixed
provenance plus counters/statuses, not raw values, IDs or tokens.

## Rights register

| Use / claim | Evidence status | Owner / revisit condition |
|---|---|---|
| Existing synthetic Sandbox | Owner-authorized, current mode/key/products and disposable Mock flow verified | P1-02 synthetic scope only |
| Actual enrichment shape/provenance | Current minimal transaction result observed | P1-03/15: typed mapping, version fixtures, pending/null/precedence and licensing review before affected broader use |
| Profile insights / broad sessions | Schema presence only; no Profile insight data queried | P1-04/15: whole-profile authorization and minimal disclosure before access |
| Real business accounts/institutions | Unknown; Mock account kinds do not establish coverage | Provider/product owner before real-coverage claims or live pilots |
| Production/commercial/pricing/usage rights | Unknown; no paid plan or agreement accepted | Maintainer/provider before live or paid use |
| White-label/redistribution/retention/exports/AI | Unknown; enabled integration is not a rights grant | Product/privacy/provider before affected processing |
| Webhook delivery/signing | No subscription exists and no delivery tested | P1-10: scoped receiver, protected signing secret, signature/timestamp/replay verification |

Official references checked 2026-12-05: [FinGoal](https://www.quiltt.dev/integrations/enrichment/fingoal),
[remote data](https://www.quiltt.dev/api/remote-data),
[webhook setup](https://www.quiltt.dev/webhooks/setup),
[API versions](https://www.quiltt.dev/api/version-upgrade-guide).
Documentation and configured products are distinguished from the actual experiment;
no raw values or protected configuration belong in this matrix.
