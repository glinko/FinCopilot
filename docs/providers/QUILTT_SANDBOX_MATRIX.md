# Quiltt / FinGoal Sandbox capability and rights checkpoint

P1-02, 2026-12-05. Current provider access is awaiting Dashboard sign-in.
Historical P0-09 acceptance remains valid; history is not a new provider pass.
See [current report](../implementation/phase-01/reports/P1-02_REPORT.md).

| Capability | Prior evidence | Current P1-02 status / next verification |
|---|---|---|
| Owned Sandbox Environment | Dashboard SANDBOX verified 2026-12-04 | Login required; verify current Environment and exact key association |
| Server credential access | Previous invalid 401 / valid absent-Profile 404 | Protected DPAPI descriptor exists; current live auth not run |
| API/schema version | Previous successful 2026-04-01 response check | Revalidate header/schema, retain pinned requested version unless explicitly reconciled |
| Mock transactions Connector | Prior owned synthetic flow, two accounts/168 transactions | Inspect same owned Environment/config; no real bank credentials |
| Provider Profile/session isolation | Prior two-profile denial/revocation/cleanup checks | Reuse fresh owned two-profile experiment after mode verification |
| FinGoal configuration | Enabled/managed by Quiltt, remoteData fields present in previous metadata inspection | Current configuration not checked; schema alone never proves enrichment |
| FinGoal enrichment/business fields | No demonstrated transaction result/business coverage | Required fresh synthetic observation, minimal allowlisted fields and provenance; pending |
| Optional transaction refresh | Prior 403 environment_feature_disabled | Recheck once on owned SYNCED Mock data; no retry/reconnect bypass |
| Webhook configuration/signing | Official setup documentation retrieved | Current subscription/delivery/signing-secret status unverified; do not expose new receiver or create subscription without scoped receiver plan |
| Async cleanup | Prior owned DELETE, token invalidation, eventual Profile 404 | No current resources created; journal absent. Verify cleanup/purge for new run |

## Rights register

| Use / claim | Evidence status | Owner / revisit condition |
|---|---|---|
| Current synthetic Sandbox access | Prior owner authorization; fresh mode/login pending | Maintainer/provider owner, before new Profile/data calls |
| Enrichment fields and provenance | API docs describe remoteData; actual fields/results not yet observed | P1-02/P1-15: inspect schema, then minimal synthetic result without raw payload retention |
| Real business account coverage | Unknown; Mock examples cannot establish institution/product coverage | Provider owner before claims or affected connector use |
| Commercial production, price/usage entitlements | Unknown; no agreement or paid plan accepted | Maintainer/provider before paid/live use |
| White-label redistribution, retention, exports, AI processing | Unknown; enabling FinGoal is not a rights grant | Product/privacy/provider before affected processing |
| Profile-wide insights/session disclosure | Local access model must separately authorize full provider profile scope | P1-04/P1-15, before issuing broad session tokens or reading profile-wide insights |

References: [FinGoal](https://www.quiltt.dev/integrations/enrichment/fingoal),
[remote data](https://www.quiltt.dev/api/remote-data),
[webhook setup](https://www.quiltt.dev/webhooks/setup),
[version guide](https://www.quiltt.dev/api/version-upgrade-guide).
Only needed official pages were fetched. No provider credentials, IDs or financial
payloads belong in this matrix. This document grants no new permission or provider right.
