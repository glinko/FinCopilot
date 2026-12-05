# Phase 1 architecture extension map

Status: P1-01 review proposal, 2026-12-05. Runtime baseline:
`bfc08aef14960fd1fa505956334e09de218e3fed`. Acceptance/authorization:
[P0-16 record](../implementation/phase-00/P0-16_ACCEPTANCE.md).
Source identities and migration head are sealed in
[P1-01_BASELINE.json](../implementation/phase-01/reports/P1-01_BASELINE.json).
No extension below is implemented by this audit.

## P1-02 evidence update — 2026-12-05

[Actual Sandbox experiment](../implementation/phase-01/reports/P1-02_REPORT.md)
now demonstrates FinGoal transaction enrichment on owned Mock data, field/null
shape, Profile isolation and cleanup. The historical P1-01 table below still maps
missing runtime ingestion; its configuration-only evidence wording is superseded
by P1-02 for the bounded experiment. No runtime registry/namespace/consent/schema
boundary changed. Webhook delivery, business coverage and broader rights remain
unverified, and optional refresh is disabled.

## P1-03 provider switching/composition update

The maintainer explicitly requested independent bank-data/enrichment provider choice,
including combining operations and controlling cost. [ADR-016 proposal](../decisions/ADR-016-provider-composition.md)
and [client/route contracts](../providers/QUILTT_INTEGRATION.md) define the extension.
P1-03 adds a typed Sandbox client and pure routing references. Operational registry,
source-mapping/cutover, enrichment persistence and priced budgets remain separately
implemented by P1-04/08/13/15/20/22. Existing Mock-only gateway/DB guards are intact.

## Concrete extension points

| Area / disposition | Actual implementation | Smallest proposed adaptation and owner | Required check before affected use |
|---|---|---|---|
| Identity/tenancy — reuse | `tenancy.py`, `workspace_authorization.py`, browser session proof, verified tenant transaction, DB RLS/compound FKs | P1-04/06/20 reuse context; map external authorization independently of tenant membership | Cross-user/tenant/admin denial, revoked membership, stale generation and pooled context reset |
| Namespace — compatible adaptation needed | `provider_namespace.py` uses Literal mock/synthetic; `p0cr_0007` DB CHECK constraints do too | P1-03 defines adapter allowlist; P1-08 appends reviewed namespace/config migration; retain immutable tenant/config/environment identity | Old Mock data remains readable, no broadening by request string, namespace collision and cross-tenant FK negatives |
| Registry — compatible adaptation needed | `ProviderRegistry` is in `providers/gateway.py`; register rejects everything except mock/synthetic | P1-03 adds explicit sandbox registration/config validation; no parallel registry or fallback to Mock on errors | Unsupported environment remains denied; canonical handle never grants access |
| Provider DTOs — reuse/adapt | `providers/contracts.py`: typed capability support/unknown, bounded pages, sanitized errors, exact financial types | P1-03 maps actual selected Quiltt API/schema; P1-09 validates canonical normalization | Actual schema/contract tests, bounded retries/pages, unknown balance/history/confidence preserved |
| Profiles/Connector — missing | No persistent external Profile mapping, restricted Connector session issuer or Quiltt runtime adapter | P1-04/05: tenant + provider/config/environment + external profile/source mapping; expose a session only to an actor entitled to its entire scope | P1-DEC-02 before issuance; subset workspace access cannot receive a profile-wide token; callback verified server-side |
| Consent — compatible adaptation needed | `privacy.py`: financial_data/synthetic_demo, phase0-synthetic-v1; p011_0011 DB functions and worker bindings enforce ID/revision | P1-04/08/21 propose provider/account/purpose grants and external lifecycle; retain existing explicit grants and revocation locking | P1-DEC-03 before schema/policy change; no default consent, no revoked-source resurrection |
| Canonical storage — reuse | `finance.py`, financial-domain entities/Money, `app.connections/accounts/transactions/transaction_versions/classifications/allocation_sets/transaction_allocations/balance_snapshots` | P1-08 adds only missing entities or mappings, P1-09/13 reuse fixed writers/source revisions | Clean + nonempty upgrade/restore; role/ACL/RLS; exact source money, nulls, revisions and IDs preserved |
| Sync — compatible adaptation plus missing state | `ProviderGateway.import_snapshot` supports bounded snapshots and rejects non-null incremental checkpoints | P1-11/12 add durable run/checkpoint model and atomic page persistence; P1-13 handles provider identity/revisions/removal | Checkpoint advances only after durable commit, replay/concurrency/revoke tests; incomplete snapshot never implies deletion |
| Worker/events — reuse mechanics, add financial operations | `worker/app.py` task synthetic_demo.v1; store invokes worker.run_demo; worker.principals/scopes/executions/effects | P1-10/18 add verified durable webhook inbox and transactional outbox; P1-11/12 scoped financial operations | Current demo queue is not a generic financial event pipeline; signature/replay, at-least-once, atomic side effects and consent checks |
| FinGoal — missing runtime result ingestion | Only Sandbox configuration/schema evidence in P0-09; DTO enrichment seam and canonical classification are separate | P1-15 consumes verified Quiltt enrichment once; P1-16 maps taxonomy/version/provenance without overwriting user confirmation | Actual synthetic enrichment fixture, missing/pending/error/unknown confidence; profile insights require appropriate whole-profile scope and rights |
| API/UI — reuse/adapt | Generated client, active workspace selector, onboarding pair, demo catalog/current/activation/reset, accounts/transactions/cash endpoints | P1-20 extends typed contracts for connections/readiness/privacy; P1-14 extends balance semantics | Stale scope/context and consent negatives; actual OpenAPI regeneration; bank facts never recomputed from UI floats |
| Cash summary — limited reuse | `GET /api/v1/summary/cash` bounds 10,000 accounts; one latest recorded observation; groups only by ownership/currency/exponent | P1-14/19/20 add explicit workspace/business/context and freshness/readiness where needed | Current ownership group is not a per-business or Personal/Business cash result. Do not use it as spendable cash or infer chronology from missing timestamps |
| Observability/usage — reuse/add | Private telemetry/log sanitization; no generic provider usage accounting | P1-22 adds bounded provider error/latency/retry/usage evidence | No financial payloads/identifiers in metric labels; budgets/prices remain actual configured/verified inputs |
| Privacy/export/deletion — partial | Current consent revoke/audit and scoped demo reset; no complete provider erasure/export/restore suppression workflow | P1-21 adds purpose-bound export/deletion jobs and provider/cache/queue/derived-data lifecycle | Distinguish disconnect/revoke/delete; retention/backup periods require a decision; do not promise unverified deletion |

## Physical mapping of proposed logical entities

- Reuse `app.connections` for the existing connection identity. A proposed
  `provider_connections` name does not justify duplicating it.
- Reuse `app.accounts`, `app.transactions`, `app.transaction_versions` and
  `app.balance_snapshots`. External reference expansion must preserve scoped
  namespace keys; never merge by amount/date/merchant alone.
- Reuse `app.classifications` for current versioned classifications and
  `app.allocation_sets`/`app.transaction_allocations` for exact attribution.
  Provider enrichment has separate provenance/history; it is not a bank-fact write.
- Existing Owner/workspace source authorization is not a complete fine-grained
  `account_access_grants` model. P1-06/08 must reconcile its new scope explicitly.
- Add profile mappings, enrichment histories, taxonomy/mappings, sync runs/checkpoints,
  verified webhook inbox, event outbox, quality/transfer/deletion/usage records only
  when their owning task establishes semantics and a migration is reviewed.
  No empty modules/tables are generated here.

## Decisions carried to their consumers

P1-DEC-01: proposed Quiltt-first, FinGoal-through-Quiltt synthetic Sandbox path;
actual product entitlements, schema behavior and rights remain P1-02/03/15 work.
Optional refresh is not required for basic adapter development when unavailable.

P1-DEC-02/03: decide profile/token scope, namespace/config mapping and finer consent,
retention/external deletion before implementing those boundaries. Existing Mock
actor-derived profile IDs do not establish a real provider's ownership semantics.

P1-DEC-04: resolve taxonomy/manual-confirmation precedence and business disclosure;
an allocation never creates a permission grant or an assertion of deductibility.

P1-DEC-05: task graph is recommended order. P1-23 CSV remains optional/unselected;
the full pack and denominator are still review proposals, not self-approved by P1-01.

P1-DEC-06: ADR-013 remains reserved for provider selection; accepted ADR-014/015
must remain intact. The original Phase 1 ADR-014/015 examples conflict with them.
Use an unused ID (016+) when drafting an actual new decision; no speculative ADR
set or retroactive acceptance of Proposed ADR-001–012 is created by this audit.

P1-DEC-07: proposed load targets need measured isolated capacity/budget before a
load run; no provisioning or paid usage is part of P1-01.
P1-DEC-08: Phase 2 deterministic planning versus Phase 4 prediction remains a
product decision. Phase 1 supplies authorized source/quality contracts only.

## Migration and rollback conditions

Current migration chain has one head `p011_0011`. Append a new revision when its
owning task is approved; preserve every existing revision and immutable namespace.
Use actual non-bypass runtime roles and separate migration identity. Test fresh
install, nonempty upgrade with source totals/IDs/history/ACL and protected restore;
use forward repair where destructive downgrade is unavailable. Never seed/reset a
shared or non-demo database. This audit changes no schema or runtime configuration.

## Known attention items

P1-04 adds [explicit Profile intents/scopes/leases](PROVIDER_PROFILES.md), appended
migration p104_0013, typed fixed-host metadata transport and server-only gateway
integration. The old Mock actor→Profile identity remains a historical synthetic
adapter detail, not the new mapping contract. Context/remote IDs are independently
generated; tokens stay server-side. Account/Connector/financial purposes remain
the owning tasks and the ADR-017 design is submitted for independent review.

P1-08 adds [persistent provider substrate](PROVIDER_STORAGE.md), revision
`p108_0012` after `p011_0011`; the previous head statement above is the historical
P1-01 baseline. New compound source keys preserve existing canonical facts and
namespaces. Consumers must supply reviewed fixed writers/authorization; storage
does not activate Sandbox ingestion or a provider dispatcher.

P0-16 follow-ups F16-01/02/03/04/05 and accepted P0-09/P0-14 research/security
work remain attached to owners. Hosted tenant-switch TypeError is unresolved;
the historical browser success is not substituted for a current pass. Future
affected UI work must reproduce it. Current image scan failure remains visible.
Neither prevents this independent source audit or technically independent work.
