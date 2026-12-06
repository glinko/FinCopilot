# Provider adapters — P0-08

Internal Python contracts live in `apps/api/src/fincopilot_api/providers`:
`contracts.py` owns immutable normalized values/protocols, `gateway.py` owns scoped
resolution/import, and `mock.py` is a functional, network-free synthetic adapter.
There is no public connection/import/enrichment endpoint or live SDK.
[ADR-006](../decisions/ADR-006-provider-abstraction.md) records this implementation
proposal; accepted [ADR-014](../decisions/ADR-014-tenancy.md) remains authoritative.

## Authorization and identity

Create a registry and explicitly register a long-lived `MockProvider` under
`("mock", "synthetic")`, optionally registering that object separately for
enrichment. No adapter is registered by importing the package. Missing, duplicate
and non-synthetic registrations fail explicitly. No fallback, endpoint, API key,
token or environment override can activate a real adapter.

Call `ProviderGateway` with a current `VerifiedTenantTransaction`, independently
resolved `WorkspaceScope`, and canonical connection UUID, or an explicit workspace
and reviewed namespace UUID for connection/discovery. Every adapter call resolves
the current tenant/actor/source and active DB namespace. A fabricated scope still
fails the current workspace permission query. Connection lookup binds tenant,
source projection, actor namespace and canonical UUID; client profile handles are
never accepted as authorization. Tenant admins receive no financial bypass.

The mock profile is a deterministic function of tenant UUID, namespace UUID,
provider/environment/configuration and actor UUID. It is independent of workspace
identity. A profile may own multiple simulated links, but gateway discovery filters
connection handles by the independently authorized source projection. Mock account
and transaction external IDs deliberately repeat between links; canonical database
identity remains tenant/configuration/actor/connection/account scoped.

`ProviderContext` is a trusted internal adapter input, not a web DTO or substitute
for gateway authorization. Direct mock calls are useful for contract tests only.
Real upstream profile mappings, consent rights and account-scoped session tokens
must be verified in P0-09/Phase 1; the mock mapping proves no vendor capability.

## Lifecycle and capabilities

Create profile, create simulated session, discover links, fetch accounts/balances,
sync, disconnect and delete synthetic profile are functional. Repeated creation of
the same link is idempotent. Disconnected/revoked links cannot fetch or sync;
disconnection is scoped to that connection. Deletion denies further profile calls
and does not claim deletion of retained canonical financial records.

On-demand refresh and incremental checkpoints are unsupported. Capabilities use
`supported`, `unsupported` and `unknown`. Transient failure is separately reported
as `temporarily_unavailable`, never as a false capability or successful empty set.
Errors contain only a fixed code; adapters must not attach raw upstream messages,
credentials or financial payloads. `MockScenario` can omit balances or enrichment
and simulate transient unavailability. Freshness is explicit and independent of
link status. Fixed fixture date 2026-11-25 is synthetic observation metadata, not
the date/time of the current invocation or a fresh bank read.

Mock lifecycle state is process-local, with a deterministic data fixture. Keep the
adapter instance alive across calls. A fresh process does not reconstruct or
reactivate existing canonical connections; unknown handles are denied. No durable
provider profile, consent, revocation or upstream deletion service is claimed.
Those require Phase 1 reconciliation before enabling actual connectivity.

## Financial results, paging and import

Account, exact Money, SourceFacts and BalanceInput reuse the accepted canonical
domain. USD/EUR and sign conventions are preserved. Missing values are `None`, not
zero; available credit never becomes cash. No automatic economic/tax/user purpose
classification follows from a merchant or source sign.

Sync results distinguish bounded snapshots from incremental batches. The mock
declares a one-day history interval, a stable snapshot reference, optional scoped
page continuation, and no incremental checkpoint. A page token is not a committed
sync cursor. Replaying a page returns the same normalized records. Foreign or
unknown tokens fail. A completed snapshot covers only its declared interval;
absence is never inferred deletion. Explicit removals use `SourceFacts.status`
`removed`, preserving source identity and history.

`import_snapshot` is a bounded synthetic bridge, not the future synchronization
engine: up to 100 accounts/balances, ten pages of at most 100 transactions. It
checks consistent snapshot metadata, duplicate/foreign account identities, paging
cycles and bounds, then uses a savepoint plus existing fixed writers to atomically
persist accounts, balance observations and source facts. Repeated imports preserve
canonical UUIDs, revisions, balance snapshots, nulls and user classifications.
Namespace/tenant/source are rechecked before persistence; fixed writers serialize
authorization/revocation and concurrent writes. Any failed import rolls back its
own partial financial writes even if its caller catches the error.

No raw provider object enters finance/domain or frontend. No new migration,
privilege, provider secret, public API or financial arithmetic is introduced.
P0-10 owns configurable personas/history. Phase 1 owns durable sync_state,
provider event ordering, tombstone reconciliation, pending/posted matching, retry,
webhook verification and cursor commit. Current expected local revisions are not
evidence of upstream sequencing; do not register a real adapter against this mock
snapshot importer without that reconciliation.

## Enrichment

Connectivity does not depend on enrichment. `TransactionEnrichmentProvider` has
separate typed methods/results, provenance, optional exact confidence and honest
pending/unavailable/unsupported states. The mock preserves intermediary enrichment
and returns pending/unavailable for remaining records. The gateway sends only
records without existing enrichment and checks returned identities. Ingestion
never calls enrichment, changes user decisions or treats a suggestion as source
fact. Profile insights are explicitly unsupported. External enrichment/data rights
remain gated; DTOs contain no raw payload or credential fields.

## Validation and extension checklist

```sh
uv run --frozen --no-sync pytest -q tests/backend/unit/test_provider_contract.py
uv run --frozen --no-sync mypy
uv run --frozen --no-sync ruff check apps/api/src packages/financial-domain/src tests/backend
python3 scripts/verify-backend.py --isolated-only
```

The final command runs the existing disposable PostgreSQL/Redis integration,
clean-install and protected synthetic recovery profiles. Its new isolated-only
mode generates fresh test-only secrets without reading `.env` or depending on a
running shared dev stack. It preserves the same nonce labels, internal network,
tmpfs databases, resource caps, serialization lock and owned cleanup checks. No
host ports or persistent volumes are published. Existing default mode still
verifies the development target. Run on an authorized Linux Docker VM; Windows
portal `fcntl`/`O_NOFOLLOW` checks need Linux and must not be weakened.

Future adapters should share `TestFinancialProviderContract` using authorized
adapter/context fixtures, with capability-specific expectations and provider
observations added under P0-09/Phase 1. First verify official schemas, pagination vs
checkpoints, history/freshness, profile/account consent scopes, sign/currency,
deletion rights and error mappings. Add actual sandbox and negative authorization
tests; synthetic contract results never establish provider approval or coverage.

## Required access

P0-10 specializes this boundary with an offline generated DatasetProvider and
authenticated demo-only activate/reset routes; it does not add a general provider
ingestion endpoint. See the [synthetic contract and commands](../development/SYNTHETIC_DATA.md).
Evaluation truth remains in test-only files, outside runtime/provider payloads.

P0-08 needs no banking/API keys. Isolated integration uses existing Linux SSH key
access and `sudo -n docker`; its DB/service passwords are generated per test run.
GitHub account authentication is needed only for a separately authorized fetch,
push or PR. Later P0-09 research needs explicitly authorized Quiltt/Plaid sandbox
project credentials, entitlements and documentation access; enrichment access only
if investigated. Store those in ignored private configuration or approved secret
storage, never a report or chat. Bank passwords, card numbers, CVV/SSN and
production-provider secrets are neither required nor permitted for Phase 0.
## P1-07 lifecycle gate

Existing gateway acquisitions now require the current source lifecycle gate in
addition to namespace/Owner/consent checks. Protected source writers repeat that
gate and serialize with local disconnect, even before a lifecycle row exists.
New adapters/workers must preserve this check before calls and persistence; a
callback or external SYNCED enum does not grant authority or complete history.
Repair is bound to the original verified source, not a provider-routing cutover.
See [contract](../architecture/CONNECTION_LIFECYCLE.md).
