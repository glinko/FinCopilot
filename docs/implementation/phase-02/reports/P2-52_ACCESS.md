# P2-52 · Access, registration and management review

Independent source inspection on 2026-12-21 against d3504a0f758f5b5528fd95b69c12e5dc68f157cc.
This review checks the scope of existing evidence. It adds no bank call, deployment,
runtime test, acceptance decision or change to an authority contract.

## Findings for the phase reviewer

1. **Historical TAA-08 finding at d3504a0f.** See the [paired follow-up](#follow-up-on-b5fd716d). The [staff plan](../TENANT_ANALYSIS_ACCESS_PLAN.md)
   requires presentation-independent authority and exact Money.
   [Staff layout](../../../../apps/web/src/app/staff/layout.tsx) wraps one workspace
   in the presentation provider. [Staff routes](../../../../apps/api/src/fincopilot_api/staff_routes.py)
   use the same staff authority independently of owner view selection.
   [Platform registry](../../../../apps/web/tests/platform-registry.mjs) invokes
   [staff reads](../../../../apps/web/tests/staff-readiness.mjs) for administrator
   and delegated account and transaction searches, including exact displayed
   amounts, out-of-grant denials and revocation. Neither that pair nor
   [staff component checks](../../../../apps/web/tests/staff-analysis.test.tsx)
   explicitly switches Classic and Modern on the same staff grant.
   The 36 Owner selections do not close this gap. Before claiming paired staff
   coverage, check the same eligible and excluded rows, visible fields, exact
   amounts and denial after revocation in both modes. This is an evidence
   gap, with no observed authority bypass.
2. **Provider rows need a current reading.** At d3504a0f the ledger listed P2-29 as pending for all twelve
   AC1–AC3 rows in USR-05, USR-06, USR-07 and USR-18. This review updates
   their references without promoting any story result. Use [P2-29](P2-29_REPORT.md) for local contracts,
   [P2-25](P2-25_REPORT.md) for the accepted managed route and
   [P2-30](P2-30_REPORT.md) for separate hosted outcomes.
   No automatic fallback, complete extended history or direct Plaid result
   follows from replay through one provider.

## Criterion reconciliation

Read the [assignment JSON](../USER_STORY_TASK_MAP.json) and the
[ledger](P2-51_STORIES.md) with git show at the pinned revision. Python
Counter equality between accepted criterion IDs and the first column
matching USR/OPD AC rows or NAV rows passed, with 104 unique IDs.
There are 60 USR and 36 OPD criteria plus eight NAV directions. Of the
96 product rows, 57 lead with interface evidence, 35 with browser evidence
and four with provider evidence. A row can carry narrower supplemental
claims. The 139 draft criteria (64 OPD, 51 TAD, 24 TAN) stay separate.
This is an inventory check. The linked ledger retains individual AC references
and the limits of each assertion.

| Scope | Evidence checked and limits |
|---|---|
| USR-01-AC1 through USR-03-AC3, R2-LEVEL-01 | [Registration](P2-51_REGISTRATION.md) and [P2-24](P2-24_REPORT.md) distinguish public branding, explicit enrollment, credentials and consent. Ten isolated issuer modes passed at a6bc7158. The later integrated default browser run covers A/B selection, suspension, expiry and withdrawal. These are separate runs. |
| R2-GUARD-01, MR-15/17/18 | [Settings](../../../../apps/api/src/fincopilot_api/settings.py) admits development and review only. [Offline readiness tests](../../../../tests/backend/unit/test_registration_readiness.py) exercise incompatible environment and delivery configuration. Refusing production configuration gives no operational evidence of a working production adapter. |
| TAA-01–07, PRIV-01 | [Staff DB tests](../../../../tests/backend/integration/test_staff_analysis.py) cover explicit agreement, separate source right, eligible later sources, limited delegation, stale grants, tenant isolation, audit, revocation locks and restore quarantine. [Recipient routes](../../../../apps/api/src/fincopilot_api/recipient_analytics_routes.py) reselect the grant for summary, paging and evidence resolution. [Recipient tests](../../../../tests/backend/integration/test_spending_recipient.py) and the P2-24 recipient browser scenario address this distinct scope. Full entity retention review remains separate. |
| OPD-22-AC1 through OPD-25-AC4, STAT-01–04 | [Statistics tests](../../../../tests/backend/integration/test_tenant_statistics.py) cover suppression, neighboring disclosures and cleanup. Statistics-only denial of identified reads also has a dedicated staff DB test. Synthetic retention only. |
| OPW-01–03, NAV-01–08 | [Management](P2-51_MANAGEMENT.md), [incident tests](../../../../tests/backend/integration/test_incidents.py) and the ledger separate preferences, assignment, reminders, authorization and navigation. Reminder timing uses a controlled clock. Keyboard and mobile evidence does not demonstrate exhaustive assistive technology coverage across staff surfaces. |

The diff from a6bc7158 to d3504a0f in apps/api/src and apps/web/src contains
only initial sync, two Quiltt provider modules and SDK integrity changes.
Browser driver changes include the financial matrix and tenant-identity.mjs.
Retain the isolated issuer receipts at their actual revision.

## Handoff

Keep TR-04/21 and real email/SMS under MAIL-01 and SMS-L2-01, and
TR-05/06/07 under the three social L2 checks for early Phase 3.
Repeat identity continuity, explicit enrollment, recovery and failure checks
with actual approved adapters. Phase 7 retains MAIL-02 and TR-24 at L3.
No L2/L3 test, release approval or authorization to start that work follows.

## Follow-up on b5fd716d

The initial TAA-08 gap above prompted [paired browser checks](P2-52_REPORT.md#taa-08--paired-browser-evidence).
A second independent inspection found no critical defect in the driver.
The same grant covers both presentations. Modern verifies removal from
the open screen and Classic verifies denial after reload. Do not infer
live redaction in both layouts or an in-place switch with results present.
