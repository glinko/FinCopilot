# Synthetic consent and security verification — P0-11

Authentication, tenant membership, source permission and consent are independent.
Phase0 supports fictional data only. No migration infers consent for old sources.
Existing financial facts remain stored and fail closed until their current Owner
explicitly grants the applicable purpose under `phase0-synthetic-v1`.

## API and UI

The existing browser BFF session, selected active tenant, exact session generation
and current membership apply to every operation. Unsafe operations additionally
require Origin and current CSRF proof. No tenant/user UUID or admin role substitutes
for these checks. Consent does not authorize a source the caller does not own.

| Operation | Contract |
|---|---|
| GET `/api/v1/consents?limit=50&offset=0` | Own current-tenant history, at most100/page, offset at most10000; minimal opaque references and timestamps |
| POST `/api/v1/consents` | Explicit `{workspace_id,purpose,policy_version}`; purposes only `financial_data` or `synthetic_demo`, policy exactly `phase0-synthetic-v1` |
| POST `/api/v1/consents/{consent_id}/revoke` | Own grant, no request body;204; repeat is idempotent |

`financial_data` permits the synthetic source's application ingestion, reads and
local financial decisions; it never moves bank money or authorizes external AI.
`synthetic_demo` authorizes only the existing scoped background marker task, not
financial reads. These are whole-source-workspace scopes for the current Owner
Phase0 model. Future account sharing/provider scopes require reconciliation.

Privacy settings display actual own grants and allow revocation. Requests are
no-store and tenant/session-generation bound. Stale responses cannot repopulate a
new scope. Revocation/uncertain responses invalidate local and cross-tab views;
fresh server verification is required. AI controls stay disabled. There is no
new financial response cache; future derived caches must include authorization
version and obey the same revocation gate.

Regrant creates a fresh consent ID; it never reactivates history or old queued jobs.
An Owner change requires the new Owner's separate grant. Losing active tenant or
workspace authority denies financial access even when an old grant remains active.
Own minimal consent history/revocation remains separate from source visibility.

## Explicit demo activation transition

P0-11 deliberately requires a new positive `consent_version` acknowledgment on
POST `/api/v1/demo/activate`. Previous requests without it fail validation. The
generator's canonical bytes/config and offline export do not change. New demo
workspaces receive `financial_data` consent only because this explicit action
acknowledges the exact synthetic processing policy. Existing/revoked datasets
are never automatically regranted by repeat activation.

```sh
make seed PROFILE=family MONTHS=24 SEED=42 REFERENCE_DATE=2026-12-04 SESSION_FILE=/private/session.private.json CONSENT_VERSION=phase0-synthetic-v1
```

The CLI equivalent adds `--consent-version phase0-synthetic-v1` to activation.
Review the purpose above before acknowledging. Session files remain ignored,
owner-protected and origin-allowlisted; credentials never belong in command arguments.
Offline `generate` needs no consent. Owned demo reset is data cleanup and stays
available after revocation, subject to all existing instance/provenance/Owner gates.

## Workers, races and audit

An explicitly enrolled worker scope must bind `consent_id` and `consent_revision`
from the Owner's active `synthetic_demo` grant. Both binding fields are immutable;
replace a reviewed scope to use a new grant. Existing NULL bindings fail closed.
No role/configuration script silently grants consent or starts a worker.

Financial writes and worker effect/completion hold matching consent SHARE locks
until transaction end; revoke updates that row and advances its revision. Revoke
does not lock/update worker scopes. If a legitimate write wins, it commits before
revocation can report success; if revoke wins, the old writer/job is denied. This
is transaction ordering, not cancellation or erasure of previously authorized work.

Security audit is separate from technical telemetry: tenant-scoped opaque actor/
target references, derived user/operator identity, closed action/outcome and time.
No source names, amounts, descriptions, tokens or request bodies. Runtime has no
direct audit mutation or broad operator-history read. Failed transactions cannot
promise durable database denial events; technical failures remain sanitized.

Local revocation does not disconnect a provider or erase financial records,
derived data, remote records or backups. See [consent model](../security/CONSENT_MODEL.md),
[retention](../security/DATA_RETENTION.md) and [incident response](../security/INCIDENT_RESPONSE.md).
No legal approval, formal audit or production certification is implied.

## Verification

Run local unit/lint/type/generated-client and privacy web cases, then on the
authorized existing Linux VM, using its nonce-owned disposable resources only:

```sh
sudo -n python3 scripts/verify-backend.py --isolated-only
sudo -n python3 scripts/verify-workers.py
```

Both harnesses are required: the first skips dedicated broker/worker cases.
`make test-security` runs the full unit suite followed by these same two isolated
harnesses, sequentially on the authorized Linux Docker operator environment.
It is no longer an unavailable placeholder. Run the operator commands above when
Docker access requires `sudo -n`; no shared `.env` or database reset is needed.
Test explicit/no consent, raw RLS/object/list/aggregate isolation, fixed writers,
provider-call denial, stale UI responses, scoped audit, tenant/Owner changes,
both revocation orderings, old jobs after regrant and pooled-context cleanup.
Clean migration and protected synthetic restore must preserve source facts while
creating zero inferred consents. Actual source-bound results and limitations are
recorded in the [P0-11 report](../implementation/phase-00/reports/P0-11_REPORT.md).
