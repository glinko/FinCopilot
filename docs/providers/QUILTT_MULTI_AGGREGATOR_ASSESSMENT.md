# Quiltt multi-aggregator Sandbox proposal — 2026-12-06

## Planning update — 2026-12-08

The maintainer requested full application support planning. Existing
FOLLOWUP-QUILTT-MULTI-01 is expanded in the [MX / Finicity Sandbox plan](../implementation/phase-01/QUILTT_MX_FINICITY_SANDBOX_PLAN.md),
with scoped adapter/config work, both hosted link/import paths, real PostgreSQL/API/UI
evidence and separate fallback readiness. [Planning evidence](../implementation/phase-01/reports/QUILTT_MX_FINICITY_SANDBOX_PLANNING_REPORT.md)
does not claim a new Dashboard check or external experiment. Configuration
evidence below remains dated 2026-12-07; application/E2E remains unverified.

## Authorized configuration receipt — 2026-12-07 UTC

Maintainer: «Подключай то что стоит добавить и едем дальше», then completed the
requested Dashboard sign-in. Actual existing Environment visibly marked Sandbox.
Finicity and MX were initially unconfigured; both were provisioned with credentials
managed by Quiltt, activated, and independently observed as Enabled afterward.
Extended Transactions History persisted enabled on both detail pages. MX
Enrichment remained off; the integrations list confirms MX enrichment Disabled
and existing FinGoal Enabled. No credential values were exposed/replaced.

Created/published a separate Connector named FinCopilot Multi-provider Sandbox:
Finicity + MX only, Account Balances & Transactions as the sole required product;
numbers/owners/statements/investments/liabilities and express mode stayed off.
The detail page confirms both providers and the product after publication. Existing
Transactions with Email Auth remains Mock-only. The new Connector requires a
server-supplied authenticated session; anonymous Dashboard preview is disabled.
No Profile/session was created, no existing bank disconnected, no institution
linked, no webhook/subscription, production/billing or deployed app setting changed.

This verifies configuration, not a successful fallback or 24-month data import.
FOLLOWUP-QUILTT-MULTI-01 remains for actual isolated synthetic-bank contracts,
identity/isolation/history/revocation and cleanup before app use. The approved
Mock-only app boundary is preserved while one P1-12 task proceeds independently.
The earlier proposal below is the historical assessment, not today's status.

Requested assessment of the maintainer-supplied Quiltt onboarding email. Proposal
only: no Dashboard integration/toggle, Connector product, Profile, subscription,
credential, paid service or runtime setting was changed. The existing Dashboard
tab currently shows login; current integration switches could not be verified.
The last source-bound Sandbox receipt is P1-02's Mock/FinGoal configuration,
not proof of today's Finicity/MX settings.

## What the switches change

Finicity and MX are upstream connectivity sources behind the existing Quiltt
adapter; FinGoal/MX enrichment are independent processors. Adding upstreams does
not require replacing FinCopilot's canonical API or writing two direct bank SDKs.

The [fallback guide](https://www.quiltt.dev/connector/provider-fallback) says a
multi-provider Connector can try another eligible provider during the same link
attempt, automatically before login loads or after user confirmation in the flow.
Eligibility depends on the institution, required products and enabled Environment
providers. Enabling enrichment/history is not itself the fallback algorithm.
Verify the relevant Connector also permits the new connectivity providers.

[Routing guidance](https://support.quiltt.io/articles/6379768564-how-quiltt-routes-connections-across-data-providers)
distinguishes this from changing an existing connection: repair retains its
provider; a fresh connection reruns routing. Do not disconnect/relink existing
test records simply to configure fallback. New upstream identities need explicit
canonical continuity/reconciliation, never amount/date/name matching.

| Proposed setting | Documented effect | FinCopilot consequence |
|---|---|---|
| Finicity Extended Transactions History | About180 days by default, up to24 months when enabled | More pages/backfill and coverage checks |
| MX Extended Transactions History | About90 days by default,24 months when enabled | Same bounded resumable ingestion; actual completeness stays evidence-based |
| MX Enrichment | Automatic transaction processing and historical backfill; results in remoteData | Additional independent provenance/selection, not replacement bank facts |

Sources: [Finicity](https://www.quiltt.dev/integrations/connectivity/finicity),
[MX connectivity](https://www.quiltt.dev/integrations/connectivity/mx),
[MX enrichment](https://www.quiltt.dev/integrations/enrichment/mx).
Documented history ranges are capabilities, not guaranteed fixture coverage.

## Current implementation impact

P1-11 already has bounded pages, durable progress, sealed checkpoints, current
source/consent proof and independent bank persistence. Longer history fits this
execution model; it does not prove that new upstream contracts were tested.

The actual `ConnectorConnection.provider` and `ConnectorAccount.provider` DTOs
currently permit only MOCK; P1-06 also creates connectivity_origin=mock. Existing
Sandbox linking/repair/inventory verification therefore cannot be represented as
Finicity/MX-ready by toggling Dashboard alone. Before app use, perform a bounded
Sandbox extension: inspect actual schemas/identities/statuses/currencies, adapt
only the approved source boundaries and prove mapping, inventory, ownership,
consent/revocation and duplicate/relink behavior. Preserve tenant/profile scope,
read-only access, production rejection and immutable predecessor migrations.

The selected enrichment client currently reads remoteData.fingoal. MX results
will not automatically appear in canonical classifications/UI. The
[enrichment guide](https://www.quiltt.dev/integrations/enrichment) says enabled
processors operate across new and existing Profiles in the Environment. Choosing
FinGoal locally does not prevent additional upstream MX processing. Keep outputs
separate and user-confirmed decisions authoritative; P1-15/16 own the consumer.

## Recommendation and verification boundary

Recommend enabling both connectivity sources and extended history in Sandbox
for synthetic test banks, then separately comparing MX enrichment with FinGoal
using a small isolated test scope/Environment. Do not enable parallel enrichment
on the shared Environment merely to obtain fallback; it is a different change.
The email's approximately3x connection-success statement is a vendor claim, not
a measured FinCopilot result, guarantee or SLA.

Both history guides warn of a possible one-time premium per-connection charge.
Non-sandbox enrichment can add cost; [billing](https://www.quiltt.dev/get-started/billing)
also counts relevant subscriptions per connected aggregator. The actual Order
Form determines prices. No production budget, fee, contract, right or live-bank
activation is inferred from Sandbox availability.

Follow-up FOLLOWUP-QUILTT-MULTI-01: provider/integration owner; revisit on explicit
Sandbox configuration/extension assignment, before app use of either upstream.
Record verified Environment/Connector eligibility, each enabled setting, actual
synthetic fallback/history/result behavior and cleanup. Keep capability expansion
separate from accepted Mock-only P1-11 and do not start P1-12 in this assessment.
