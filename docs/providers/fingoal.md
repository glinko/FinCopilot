# FinGoal — Quiltt Sandbox integration checkpoint

## P1-15 selected-field integration — 2026-12-07

The [runtime field/rights contract](FINGOAL_ENRICHMENT.md) defines existing-result
reads, source/canonical revision proof, explicit local routes and immutable
observations. Fresh owned Mock-only SDK verification returned actual category/tags,
absent recurring, stable repeat and denied cross-Profile access. This proves
selected coverage, not production rights. Exact SQL/contract checks and cleanup:
[P1-15 report](../implementation/phase-01/reports/P1-15_REPORT.md).

## P1-02 actual synthetic enrichment — 2026-12-05

Current owned Sandbox/FinGoal managed configuration was reverified. An isolated
Mock Bank experiment observed 168/168 transaction enrichment responses/categories
and 144 tagged transactions across seven pages. `isRecurring` was null for all
168, and the current enrichment response schema exposes no confidence field.
Only category/recurring/tags plus wrapper timestamp were queried from FinGoal;
no profile insights, addresses, identifiers or provider amount fields were needed.
B's Session could not read A's enrichment; repeated reads preserved source facts.
Both disposable Profiles were deleted, old Sessions denied and eventual 404/purge
confirmed. No raw values/IDs retained in reports; production/business coverage and
rights remain unverified. See [P1-02 evidence](../implementation/phase-01/reports/P1-02_REPORT.md)
and [capability/rights matrix](QUILTT_SANDBOX_MATRIX.md). Older configuration-only
statements below are historical and superseded by this bounded experiment.


> Current status: P0-09 existing Sandbox scope is accepted; further research remains FOLLOWUP-P009-01. Historical incomplete-status wording below does not undo that acceptance. P1-02 actual synthetic enrichment is recorded below; P1-15 runtime integration and broader rights remain separate.


## Historical configuration-only checkpoint

Evidence date:2026-12-04. Requested setup portion of P0-09; no product adapter
or commercial/provider-selection acceptance.

The [official integration guide](https://www.quiltt.dev/integrations/enrichment/fingoal)
describes Sandbox activation in Quiltt Dashboard and separate production
provisioning/BYO FinGoal credentials. Enrichment and Profile Insights are accessed
through remoteData. Its background-sync timing is documented, not measured here.

Authenticated Dashboard Environment was visibly Sandbox, with Mock Data enabled
and only the default unconnected synthetic Profile remaining after prior cleanup.
FinGoal Set up produced a disabled integration with **Managed by Quiltt** credentials.
Enable completed with **Enabled** and **FinGoal has been fully enabled**. No secret
was entered, displayed, replaced or exported; no production switch or paid terms.

Same local DPAPI Sandbox API key, requested version2026-04-01: metadata-only
GraphQL introspection passed. TransactionRemoteData fields changed from mock-only
to fingoal + mock; ProfileRemoteData exposes fingoal. No Profile/customer data or
financial payload was queried and no test resource was created in this checkpoint.

This proves integration configuration and schema availability only. Actual
transaction enrichment, categories/confidence/provenance, Profile Insights, sync
events, business coverage, costs and white-label/retention/AI rights remain
unverified. P0-09 stays incomplete. Further experiments must use owned synthetic
Profiles and cleanup under the [Quiltt runbook](../development/QUILTT_SANDBOX.md).
P0-10 generator must remain deterministic/offline and independent of this service.
