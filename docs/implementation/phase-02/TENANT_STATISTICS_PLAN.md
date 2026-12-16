# Protected tenant statistics — Phase2 delivery plan

Date: 2026-12-09. Product authority: accepted [OPD-22–25](../../design/OPERATOR_STORIES_17_25_ACCEPTANCE.md), including all 16 criteria. Source fingerprints: [inputs](USER_STORY_SOURCE_INPUTS.json). See [P2-35](reports/P2-35_REPORT.md) for current synthetic implementation evidence. Historical Phase1 placement is replaced by existing P2 tasks; no new manifest tasks or automatic data collector activation.

## Metric contracts

| Metric family | Required definition / quality |
|---|---|
| Clients and growth | Unique eligible customers per tenant; separate staff/admins, unaccepted invitations and tests; snapshot time and consistent comparison cohort; a dual-role person's customer eligibility follows explicit customer lifecycle, not staff-role counting |
| Account designation shares | Current explicit personal/business/mixed/unknown designation of unique eligible canonical accounts; no merchant/bank/type inference; unknown remains in denominator; explain rounding and coverage; account shares are not client shares |
| Onboarding, activity, connected clients | Agreed cohort, event, period, denominator and dedup/retry rules; missing event is not proven abandonment; bounded necessary metadata only |
| Connect outcomes and freshness | Provider/source provenance, freshness versus history coverage and actual environment; mock/test/Sandbox/production separate; unknown/unavailable/partial is not zero |

Every metric has a stable definition/version, tenant scope, processing purpose, permitted input fields/source rights, effective authorization, retention/deletion/restore rules, snapshot/as-of and quality. Do not collect amounts, merchants, page contents, bank credentials or account identifiers into product event telemetry. A protected collector may need canonical references for dedup inside its isolated authority; those are not exported to the operator, metrics labels or external analytics. Default is synthetic fixtures; real collection needs actual applicable source/purpose rights and release authorization.

## Privacy and authority

Pseudonymous rows remain protected. Removing names does not prove anonymity. Evaluate minimum group size, secondary suppression, totals/percentages, adjacent periods, repeated filters and differencing together. Pin the concrete cohort/threshold/query/release controls in P2-35 before exposing a metric. Do not invent a universally safe threshold or ship hidden values to the browser. Suppressed, unknown and unavailable states need distinct API/UI representation, including exports/tooltips/filter previews. A missing approved privacy/rights contract blocks the affected metric, not independent pins or issue workflow.

Platform operators and Statistics Analysts receive separately authorized aggregate projections only. The platform registry TA-02 remains minimized; statistics use a separate purpose-authorized endpoint. Charts never link to identified customer finances. Tenant Administrator identified reads and scoped Account Reviewer/Transaction Analyst reads use the separate [analysis contract](TENANT_ANALYSIS_ACCESS_PLAN.md), with effective customer agreement and source rights. That approved access does not weaken aggregate disclosure controls or give platform operators raw access.

## Existing task ownership

| Step | Deliverable / completion evidence |
|---|---|
| P2-35 | Protected aggregate authority, metric/denominator/cohort contract, isolated minimized collector/projection, dedup and all disclosure controls for OPD-22–25; keep existing technical-operations readers separately authorized |
| P2-48 | Operator statistics cards/charts, periods/definitions/quality/suppression, accessible layout, consistent scope and no raw drill-down; integrates P2-48 tenant registry without widening it |
| P2-34/50 | Own-tenant admin/statistics analyst destination and approved widgets consuming the same protected contract; no second analytics engine |
| P2-21/22 | Updates/revocation/deletion/restore and bounded minimized audit; consumers already enforce current authority from first use |
| P2-23/24/51 | Disclosure/differencing, role/environment separation, real DB/worker/browser integration and quality evidence; P2-52 checks open follow-ups at phase closure |

## Additional evidence cases

| Case | Observable acceptance | Owner |
|---|---|---|
| STAT-01 | One customer/account counted once after retry/reconnect; customer/staff/test lifecycle and denominator documented; unknown designation included | P2-35; P2-24/51 |
| STAT-02 | Small groups cannot be recovered by totals, percentages, filters, neighboring periods or repeated releases; suppressed values absent from all response/UI/export fields | P2-35/37; P2-24/51 |
| STAT-03 | Aggregate-only principals cannot obtain raw/pseudonymous customer rows; platform registry remains minimized; separate staff reads do not bypass projection controls | P2-35/15/34/37; P2-51 |
| STAT-04 | Purpose/source rights, retention, revocation/deletion/restore enforced by isolated collector; environments separate, telemetry minimized, no external analytics auto-enable | P2-35/21/22; P2-24/51 |

These cases supplement the unchanged accepted OPD text; they are test obligations, not observed passes. Customer accounts, financial amounts, income/expense distributions or new metrics beyond the accepted scope are not silently added to operator telemetry.

## Fixed synthetic-v1 release, authorized 2026-12-16

Only the protected, explicitly permitted mock cohort can contribute. This release supports understanding organization growth, account designation coverage and onboarding or connection quality. No real collection, inference of customer status from staff roles, product tracking or provider access is enabled. The [runbook](../../operations/PLATFORM_REGISTRY.md) defines release, retirement, revocation and recovery.

- Count distinct eligible customer keys at the UTC observation boundary and 30 and 60 days before it. Compare membership at adjacent boundaries for arrivals and departures. A person with both roles needs an explicit customer observation. Staff-only records, administrators without customer eligibility, unaccepted invitations and test identities are excluded.
- Active means a recorded synthetic sign-in within seven or thirty days, inclusive of the seven-day group in the longer window. Onboarding completion and connected status use the current customer denominator. No completion event does not establish abandonment.
- Connection outcomes use the last observed attempt per current customer over 30 days, counting success, error or cancellation once. Fresh means a recorded sync within 24 hours among connected customers. Sync recency says nothing about complete history.
- Personal, business, mixed and unknown are explicit current designations per unique eligible canonical account. Include unknown in the denominator. No percentages for empty denominators. Round shown shares independently to one decimal place.
- Exact repeated observations deduplicate. Conflicting snapshots for the same client, contradictory or shared canonical references and nonempty groups smaller than ten suppress the entire release. Check combined profiles across all boundaries, activity, onboarding, connection outcomes, freshness and per-designation account counts. This intentionally conservative test policy is not a general anonymity guarantee.
- No values are returned for partial, suppressed, unknown, stale or unavailable releases. No hidden total, alternate query, second snapshot or separate export is offered. Only the aggregate and a permanent one-release marker within this temporary database survive collection. No source keys are persisted in the projection.
