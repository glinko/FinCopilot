# P2-52 · Provider evidence review

2026-12-21 · Reviewed d3504a0f758f5b5528fd95b69c12e5dc68f157cc. Static review of source, tests and prior run records. No new provider call, load exercise or test execution. The [phase review](../P2-52_COMPLETION_REVIEW_AND_PHASE_3_4_HANDOFF.md) can proceed. Provider evidence does **not** support an unconditional Phase 2 pass.

## PROV-01 · Evidence by origin

| Route | Observed in isolated synthetic runs | Limit |
|---|---|---|
| Direct Plaid | [Earlier diagnostic and custody work](P2-25_REPORT.md) | Deferred. One earlier Item has no confirmed removal. No new direct Item. |
| Quiltt with Plaid | [R17 at cc96d895](P2-25_MEDIATED_R17_EVIDENCE.json), two balances, 33 transactions over two pages, zero new on repeat after login, owned cleanup confirmed | Managed access only. Specific bank unverified. |
| Quiltt with MX | [87376725](P2-30_REPORT.md), eight balances, 900 transactions across five accounts over 36 pages, both reads resumed at page 21, zero new on repeat | 90 calendar days inclusive. Ten owned profiles reconciled across the investigation. |
| Quiltt with Finicity | [c7daf637](P2-30_REPORT.md), four balances, 107 transactions across two accounts over five pages, zero new on repeat, one owned profile reconciled | 180 calendar days inclusive. No interruption on this route. |

The latter two runs used maintainer-confirmed free Sandbox rights with extended history enabled and MX Enrichment off. Do not transfer that cost or capability assumption to another configuration. The [capability tests](../../../../tests/backend/unit/test_quiltt_capabilities.py) cover unknown, unowned and unapproved charge conditions. Metadata alone cannot activate a reader. All three mediated imports used restricted direct worker execution. Local RabbitMQ tests do not verify hosted delivery.

## Plaid decisions

* PLD-01 transferred to Phase 3 under [PLD-DIRECT-01](../PLD-DIRECT-01.md). Preserve the hold until separately authorized, the exact earlier Item is reconciled and disclosed credentials are replaced under [ADR-030](../../../decisions/ADR-030-sandbox-plaid-item-custody.md).
* PLD-02 accepted only for the managed R17 acquisition and replay. The maintainer accepted that scope on 2026-12-20. Preserve the six failed original checklist entries in [P2-25](P2-25_REPORT.md).
* PLD-03 and PLD-09 **unverified**. Managed success proves neither use of the supplied key through Quiltt nor verified unsupported status. Require actual matching configuration and use or evidence of unsupported configuration. Neither outcome would replace direct acquisition and cleanup proof.
* PLD-04 hosted managed pagination and stable replay only. PLD-05 classification and continuity, PLD-06 access and custody, PLD-07 repair, delivery and privacy, and PLD-08 migration, regression and cleanup have partial or local evidence in the [coverage index](P2-24_COVERAGE.md). No complete direct and managed parity claim.

## MX and Finicity criteria

Use [P2-29](P2-29_REPORT.md) for local contracts and [P2-30](P2-30_REPORT.md) for hosted outcomes. On 2026-12-21 the maintainer accepted P2-30 for observed synthetic acquisition, replay and cleanup. The [Phase 3 handoff](../QUILTT_MX_FINICITY_SANDBOX_PLAN.md#phase-3-handoff) carries all unconfirmed external capabilities. This scope decision preserves the technical dispositions below.

| Criteria | Disposition |
|---|---|
| QMF-01, QMF-02 | Owned Sandbox metadata and verified returned inventory for each route. The [reader](../../../../apps/api/src/fincopilot_api/providers/sync_pages.py) checks origin, configuration, tenant, single connection and exact inventory. |
| QMF-03, QMF-04 | Verified scoped imports and balance observations. Aggregate receipts checked workspace, dates, amounts, currency and exponent. Detailed credit, null and available balance branches rely on local tests where the hosted data lacked those cases. |
| QMF-05 | Partial. The [query](../../../../apps/api/src/fincopilot_api/providers/quiltt.py) requests 25 records ordered by date. The reader admits SYNCING. MX grew from 318 to 900 in an earlier attempt. Exhaustion does not attest completeness. Require known per-account history and corresponding job completion, plus Finicity interruption proof. See [date preservation test](../../../../tests/backend/unit/test_quiltt_origin_runtime.py). |
| QMF-06, QMF-07 | Hosted repeat reads and duplicate delivery guards passed. Crash, uncertain mutation, corrections, removals and pending transitions retain local evidence only where unobserved. |
| QMF-08 | Local real database access and consent negatives, including [foreign configuration and pre-commit withdrawal](../../../../tests/backend/integration/test_quiltt_hosted_import_pipeline.py). Do not infer hosted privacy completion. |
| QMF-09, QMF-10 | Local lifecycle and qualified outage reads. Hosted repair, withdrawal, expiry and outage coverage remains incomplete. |
| QMF-11, QMF-12 | Preserve [manual confirmations](../../../decisions/ADR-020-category-confirmation-precedence.md), separate FinGoal rights and verified-only continuity. No hosted enrichment or cross-origin migration proof from independent reads. |
| QMF-13 | Restricted test browser and API proof. MX includes subsequent sign-in. Finicity repeat import alone does not prove another login. Full customer-facing history and status journey remains open. |
| QMF-14, QMF-15 | Local signed notification, worker and disclosure checks. Actual hosted notification delivery not run. No complete external telemetry assurance. |
| QMF-16 | Local upgrade, isolation and protected recovery evidence in [P2-24](P2-24_REPORT.md). No hosted restoration claim. |
| QMF-17 | Not run. Await a controlled dual-route institution and origin evidence within one new connection attempt. Two independent successes do not establish fallback. |
| QMF-18 | Documented managed cleanup reconciled. Pending outcomes were resolved without blindly retrying deletion. The separate direct Item remains outstanding. |

Independent acceptance must record these residual obligations explicitly. Scoped step acceptance does not waive phase evidence or authorize real bank connectivity, additional spend or production release.
