# ADR-028 — Limited Sandbox authority for background analytics jobs

Status: **Accepted by maintainer, limited Sandbox scope.** Date: 2026-12-11.
Task: P2-21. Audited base:22a4a51; current schema p219_0044.
The maintainer authorizes implementation of the bounded delegation below.
Implementation and passing evidence remain separate from this decision; no
production, deployment, provider activation or phase acceptance is granted.

## Actual gap and alternatives

P1-18's `receipt.v1` worker deliberately receives opaque references only. It has
no financial SELECT/DML or Owner impersonation capability. Existing analytics
collectors require current Owner/source/consent and use the same canonical Python
engines. An event receipt is not a data grant. P2-21/phase2 section2.18.2 requires
background recurrence/insight reevaluation as well as invalidation.

Metadata-only dirty generations and an actual authenticated Owner request can
rebuild safely without a new service authority. That narrower mode does not
deliver autonomous background discovery. Duplicating financial/proof engines,
passing an app/migrator connection to a worker, creating a fake human transaction
or putting financial snapshots/credentials in broker messages are rejected.

## Accepted bounded decision

For explicitly enrolled **synthetic Sandbox only** jobs:

1. A currently authenticated Owner explicitly authorizes one bounded analytics
   scope: tenant, owned workspaces/accounts, date-only period, currency, purpose,
   trusted metric/rule policy identities and designated existing service principal.
   Enrollment is opt-in; default-disabled transport/settings never enroll a job.
   No administrator, tenant membership, brand or receipt substitutes for Owner
   authority. No production/user banking connectivity is enabled.
2. Store only job coordinates, versions, authorization/provenance and minimized
   lifecycle/checkpoint metadata. No new canonical store, queued bank snapshot,
   browser bearer credential or raw provider payload. Existing derived recurrence
   and insight stores/engines remain authoritative for their own interpretations.
3. Use a dedicated least-privilege analytics service role/context, separate from
   the existing receipt worker and from app/migrator. No superuser, BYPASSRLS,
   role/database administration, bank-source DML or unrestricted financial read.
   Access is only through current, job-bound source policies/closed repositories
   and the minimum permitted columns/functions required by the shared collectors.
4. A hint carries opaque job/claim references. A private guard derives the
   authorized subject/scope from the database grant and the configured service
   principal; untrusted hints or caller-set Owner/tenant GUCs never authorize it.
   A separate verified service-context lifetime is not a fabricated human
   `VerifiedTenantTransaction`. Any scoped subject resolver must verify the job
   and service role, and must preserve the human path and default denial.
5. Lock/recheck current tenant, Owner/membership, financial_data consent, canonical
   sources/routes/history, grant/principal/claim and applicable policy generations
   before reads and publication. Source scope cannot expand beyond the enrolled
   accounts/workspaces. Revocation/deactivation/deletion or restore quarantine
   makes old jobs/results inaccessible immediately; regrant cannot resurrect them.
   Metric-specific freshness remains explicit/versioned; no numeric product SLA.
6. The service may recompute current metrics and refresh inferred recurrence and
   insight evidence through the existing exact engine and protected writers only.
   It cannot confirm a relationship/category/series, change allocations/planning,
   overwrite manual overrides/dismissals or change bank facts. No payment, external
   notification, provider request, AI or staff/recipient background data access.
7. Audit records distinguish the Owner authorizer from the actual automatic
   executor/job. Automatic refresh is never falsely recorded as a human review
   or confirmation; preserve accepted manual history and explicit actor semantics.
8. Delivery is at-least-once, bounded and generation/CAS fenced. Duplicate, delayed
   or reordered hints converge to canonical current results without monetary
   deltas. A checkpoint advances only with committed, currently authorized effects.
   The original receipt worker's no-financial-access contract remains unchanged.
9. Restore replays suppression and quarantines new service authority before any
   restored read/worker resumes, including an unchanged external journal head.
   Reuse existing privacy export/erase/reset boundaries; add no production
   retention duration and make no broader deletion promise.

## Evidence required before closure

Actual restricted-role SQL/RLS and direct permission negatives; forged context,
wrong scope/principal, duplicate/out-of-order/crash/ACK replay; revocation during
rebuild; source correction/removal and two-period invalidation; ready finite Mock
coverage; exact canonical full recomputation and real recurrence/insight effects;
protected manual decisions; schema clean/upgrade/protected restore and suppression.
Source-bound actual broker/identity/browser and relevant regressions remain.
Load/1M stays explicitly deferred, not passed.

## Independent current work and future handoff

Atomic metadata invalidation and guarded human-context reconciliation are already
within P2-21 and may proceed while this decision is pending. Current tenant/settings,
membership and presentation-rollout versions provide actual configuration fences;
the principal-wide CLASSIC/MODERN choice is preserved. Full P2-49 publication,
presets/enrollment writers and L1 producer evidence are not invented by this ADR.
They must integrate with these current generation hooks when actually delivered.

## Decision record

On 2026-12-11 the maintainer answered the specific linked ADR question:
“Да, ограниченный Sandbox-контекст по ADR-028”. This explicitly authorizes the
limited service contract in this document. The metadata/Owner implementation at
3dff204 predates the service implementation; its passing subsets are not service
evidence. Continue full P2-21 with actual restricted-role, canonical-effects and
lifecycle tests. Normal verified step completion applies after the approved
contract and required checks are satisfied, without a redundant step approval.

## Read-only implementation audit for the proposed bridge

The current canonical collectors cannot safely acquire this capability from a
receipt hint. Their definer functions run under the existing migration policies,
so adding service SELECT policies or changing subject getters alone is insufficient.
A future accepted implementation must also bound service arguments at actual
quality/contribution, recurring/insight, history and applicable planning/snapshot
boundaries. Supporting evidence may include related records within the enrolled
accounts outside the selected reporting dates; it must not expand the account
grant or pretend that a simplistic date filter reproduces the canonical engine.
Any required supporting-history interval must itself be explicit and bounded in
the Owner's enrollment; a reporting period never implies unbounded history access.

The raw job/claim subject guard must verify the configured service login and
current immutable enrollment before calling any normal subject getter, avoiding
recursive authorization. A distinct verified service lifetime and a narrow shared
reader interface can reuse the engines without fabricating a human Principal.
Human-only mutation interfaces stay human-only. Existing automatic
`recurring_record` and `insight_record` use the human actor getter, so service
execution requires separate job/principal provenance and a null human actor;
manual confirmation history must remain unchanged. Direct canonical SELECT-star
and balance proof-blob paths require explicit safe projections before claiming
minimum-column service access. The maintainer approval above now covers this bounded bridge; source changes and
actual restricted-role evidence must still establish its implementation.
