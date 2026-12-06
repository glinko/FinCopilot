# Connection lifecycle and error runbook

Contract: [source lifecycle](../architecture/CONNECTION_LIFECYCLE.md),
[Connector cleanup](CONNECTOR_RUNBOOK.md), accepted ADR-019. Synthetic-only
defaults; configuring a service is not authorization to activate it externally.

| Result | User/operator response |
|---|---|
| unknown / no observation | Keep uncertainty visible; do not display healthy or replace missing balances with zero |
| syncing / initializing | Wait for actual subsequent source evidence; history and enrichment may remain unknown |
| needs_repair | Explicit Owner-confirmed repair; check whole Profile scope, configured Sandbox service and cleanup heartbeat |
| degraded | Institution/provider/service trouble; no optimistic success or automatic token mint retry |
| local disconnected | Preserve history; new gateway acquisition and protected source writes are denied |
| refresh unsupported | No new bank data was requested; retain previous provider timestamp and honor next_action_at |
| 401/403/404 | Re-establish current authenticated scope; no cross-tenant fallback, admin bypass or private existence detail |
| 409 | Reload current revision; for a lost response retry the original intent/proof, never create repeated token requests |
| 422 | Correct explicit consent/body; unknown or replaced remote IDs remain unconfirmed |
| 429 | Wait until returned cooldown; local disconnect stays available |
| 503 / unhealthy cleanup | Do not launch new Sandbox capabilities; restore the existing authenticated cleanup path |

On repair timeout/cancel/logout/scope switch, clear the SDK token and cancel the
known attempt when possible. Server generations, attempt expiry and independent
cleanup remain authoritative if the browser crashes. Cancellation of a populated
repair Profile does not revoke its entire local context or erase historical data.
Follow the original Connector uncertainty/crash procedure for a captured session;
never log token values, external IDs or raw payloads while investigating.

If the remote connection or account IDs change, stop that repair and retain the
current canonical links. Explicit provider identity reconciliation is future work;
do not deduplicate by merchant, amount, suffix, display name or date. Extra accounts,
multiple scopes/bindings or changed Owner/consent/configuration fail closed.

Verify four independent dimensions after recovery. A successful SDK callback or
SYNCED response cannot complete history/enrichment or prove upstream authorization.
Disconnect locally to stop further acquisition immediately; upstream revocation,
financial consent withdrawal and data deletion are separate actions. See
[retention](../security/DATA_RETENTION.md); no new retention period is approved.

Before rollout, require actual vendor-hosted repair/cleanup verification for the
configured synthetic Sandbox, including replaced IDs and remote entitlement errors.
The P1-07 regression port is synthetic; it does not demonstrate those live results.
No production key, real institution, customer record or provider refresh mutation
is needed for the local test suite.
