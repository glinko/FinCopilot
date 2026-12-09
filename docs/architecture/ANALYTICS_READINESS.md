# Trusted analytics readiness and source coverage — P2-13



Status: implementation in progress. Numeric metric policy approval remains

pending. No implicit product freshness ages or new HTTP route is introduced.

Existing ready / ready_with_warnings / not_ready / unknown remain the response

states; partial, stale and blocked describe evidence/reasons.



## Typed source contract



`fincopilot_financial_domain.history_coverage.HistoryAttestation` is an immutable

server-side carrier with origin=`mock-bounded-snapshot-v1`, snapshot/manifest

SHA256 digests, date-only start/end_exclusive, actual source observed_at and

tuple of HistoryAccountCount(external_id, records). There is no complete boolean,

local write clock or caller-supplied authorization. Its interval is bounded and

its finite source manifest contains at most100 rows and100 distinct accounts.



`BankPage.history_attestation` defaults toNone. Existing two-argument readers and

normalization retain their old contract. Only present typed metadata is added to

the worker payload. Actual worker/source/lease and all page/position/checkpoint

rules remain authoritative; metadata alone cannot publish complete evidence.



`providers.mock_history.MockHistoryReader(provider, context, connection_id,

profile_id, page_limit=50)` is explicitly composed by trusted server/test code.

It accepts the exact existing MockProvider, validates actual profile connection

and account inventory against the current claim, and obtains the actual bounded

source SyncBatch, including declared interval and source clock. It hashes the

finite source records and per-account counts; every real fetched page must match

that source manifest. Unknown/inconsistent metadata yields no attestation.

It never imports the independently stored test oracle. The one-day default Mock

snapshot proves only its advertised one-day interval, not multi-month bank data.



Quiltt/Scenario subclasses, bare empty BankPage, local completion, min/max

transaction dates and ingestion timestamps cannot acquire this origin. Existing

hosted source bounds are not accepted automatically; P2-25/29 require actual

adapter capability/evidence before extending the closed origin contract.



## Atomic producer/read contract (native verification pending)



Additive0035 follows P2-04's0034. A fixed outer worker.sync_commit wrapper does

preserve the original signature/private ACL and every existing lease, source,

reconciliation, budget, normalization and checkpoint gate. A current head per

binding resets on every new relevant run before any new page completes.

Stable attestation on all pages, complete inventory, zero issues and exact

accepted/current canonical membership are prerequisites for a complete interval.

Source/reconciliation mutations invalidate the derived head. No missing source

fact is deleted to make a manifest reconcile.



`app.analytics_history_evidence(account_uuid)` is Owner/consent-only and

derives the selected source from actual current routes/bindings, never request

flags. It compares current mapping/config/profile/consent/lifecycle proofs

against captured acquisition. Missing, partial, unsupported or changed evidence

remain qualified; authorization loss denies reads. Storage and SQL are now

implemented; actual PostgreSQL proof remains pending.



Source freshness and completeness are independent. A proof will retain the

source's observed clock; local run/update times remain technical fields only.

Future timestamps are unknown at evaluation. A query outside the declared

interval cannot become comparable merely because all available pages finished.



## Metric policy decision



Audit found no adopted numeric metric ages. Existing domain Policy validates a

version and explicit positive balance/history ages<=366days. Proposed policy is a

trusted server-owned per-metric registry with explicit origins/applicability;

unconfigured metrics remain unknown/withheld, without falling back to a global

age. Named synthetic policies may test precise boundaries without becoming

product defaults or provider update SLAs. The maintainer answer is pending; this

document is a proposal for those dependent parts, not its approval.



All21 metric definitions retain their own source/decision evidence requirements.

Observed subsets can remain available with warnings. Unknown available cash and

unknown essential planning inputs withhold estimates; current cash never fills

available cash and reliable zero stays zero. P2-12 calculation/recurrence claims

are outside this task's prerequisite evaluation.



## Lifecycle and independent evidence



Proof is derived scoped metadata, not another financial store or bearer grant.

0035 includes first-consumer export/erasure/restore handling, nesting the

actual0034 privacy wrapper rather than copying applied predecessor code. Private

canonical/source proofs do not enter recipient fields or logs. Current authority

is rechecked on each use; no cache may serve a formerly ready report after loss.

Actual PG/broker/restore/races and source-specific tests remain pending until

coordinator execution. Local carrier/type/unit checks do not substitute for them.



The SQL reader returns only closed state/reason, generation/revision and source

origin/interval/observed clock. Binding/run IDs, manifests and generation proofs

remain private. `analytics_history.current` parses that fixed result. Internal

`data_quality.evaluate(..., trusted_history=True)` fetches this actual SQL proof

while retaining its original per-record evidence collector; defaultFalse keeps

accepted P1 behavior. No HTTP option or client proof injection is introduced.



Heads have one-to-one current run association and follow existing bounded run

erasure by ON DELETE CASCADE. Section0 privacy export augments existing account

rows with minimal captured metadata without changing keys/cursors; all remaining

sections delegate to the immediate0034 wrapper. Captured metadata is explicitly

not a reusable current-authority proof.



## Source mutation and acquisition lock order



The fixed outer commit first validates the registered worker, then takes the

existing tenant reconciliation mutex before work/head/source rows. Its immediate

predecessor retains every current run/lease/source/CAS check. Direct Mock import

(including explicit source correction/removal), initial/history schedule, webhook

seed, incremental poll, demo reset and verified privacy erasure use same-signature

outer wrappers to take that mutex before source/head mutations. Reconciliation

already takes it before source rows. Owner evidence keeps the current head FOR

SHARE until transaction end. This prevents a source-row -> head versus head ->

source-row inversion and makes new-run invalidation serialize with retained reads.

Private old aliases are revoked; no financial consent is added to privacy erasure

and no SQL timeout is changed. Manual CSV remains isolated provider=manual with

immutable imports and cannot acquire the Mock-only history origin.



## Concrete metric-profile proposal — decision pending



This section is a documentation proposal, not an activated policy or permission

for policy-dependent implementation. The open maintainer question is whether to

approve explicit server-owned immutable profiles with no implicit freshness age.

No production or Sandbox product age has been selected. Approval of that approach

would permit the registry/readiness implementation and named synthetic test

profiles; it would not activate a configured profile or establish provider SLAs.



A profile would have `profile_id`, immutable `version`, a canonical-content

`revision` digest and an explicit entry for each catalog metric/version. Each

entry declares each clock's applicability, allowed evidence origins and its own

`max_age_seconds`. Applicable configured ages must be positive and at most366days

(the existing domain Policy constraint, not a new wider range). A not-applicable

clock has an explicit null age; it must not be implemented by a fabricated dummy

age. An applicable null age means unconfigured/unknown. There is no inheritance,

profile-wide age, fallback24hours, or inference from a provider refresh schedule.

An absent/invalid profile or missing applicable entry cannot make a metric ready.

A changed entry requires a new immutable version/revision, never in-place mutation.

Only trusted server configuration selects the profile; client query flags,

account metadata and provider response fields cannot select or edit it.



For example, the following is an intentionally inactive entry, not a runnable

configuration or chosen age:



```json

{

  "profile_id": "sandbox-explicit-metric-policy",

  "version": "1",

  "configuration_state": "unconfigured",

  "metric_id": "gross_spending",

  "definition_version": "1",

  "balance": {"applicability": "not_applicable", "max_age_seconds": null, "origins": []},

  "history": {"applicability": "required_for_complete_period", "max_age_seconds": null, "origins": ["mock-bounded-snapshot-v1"]}

}

```



The proposed explicit entries below cover all21 current catalog metrics. `unset`

means that metric's applicable age is still unconfigured, not that another row's

age can be reused. Applicability describes qualified whole-period conclusions;

authorized source facts and explicitly labeled observed subsets remain readable.

The metric catalog's other financial/evidence requirements remain in force.



| Metric ID, definition1 | Balance age entry | History age entry | Additional critical evidence |

|---|---|---|---|

| observed_cash_current | Required, unset | Not applicable | Cash semantics; current observation per unique account |

| observed_cash_available | Required, unset | Not applicable | Reliable reported available cash; null stays unknown |

| observed_liabilities | Required, unset | Not applicable | Verified debt/sign semantics; no credit-limit substitution |

| observed_net_position | Required, unset | Not applicable | Known scoped asset/debt coverage; no full-net-worth claim |

| economic_income | Not applicable | Required for complete period, unset | Current recognized economic type and purpose evidence |

| gross_spending | Not applicable | Required for complete period, unset | Current expense recognition and canonical identity |

| spending_refunds | Not applicable | Required for complete period, unset | Current supported refund relationship/recognition |

| net_spending | Not applicable | Required for complete period, unset | Same-scope/version gross and refund inputs |

| economic_surplus | Not applicable | Required for complete period, unset | Same-scope/version income and net spending |

| cash_inflows | Not applicable | Required for complete period, unset | Current verified cash-asset account semantics |

| cash_outflows | Not applicable | Required for complete period, unset | Current verified cash-asset account semantics |

| net_cash_movement | Not applicable | Required for complete period, unset | Same-scope/version inflow and outflow evidence |

| financing_inflows | Not applicable | Required for complete period, unset | Supported financing recognition; no income relabeling |

| financing_outflows | Not applicable | Required for complete period, unset | Supported principal treatment; no inferred interest split |

| cross_context_transfers | Not applicable | Required for complete period, unset | Current verified relationship; no inferred hidden leg |

| unresolved_activity | Not applicable | Required for complete period, unset | Explicit unresolved direction/category, never forced income/expense |

| pending_activity | Not applicable | Required for complete period, unset | Active canonical pending revision; posted replacement excluded |

| recurring_commitments | Not applicable | Required for relevant pattern interval, unset | P2-11 occurrence/settlement methodology and sufficient observations |

| safe_to_spend_estimate | Required, unset | Explicitly noncritical for a confirmed short-horizon plan | Eligible context, known available cash, confirmed required outflows, reserve/date/overlap proof |

| business_unallocated_cash | Required, unset | Explicitly noncritical for a confirmed short-horizon plan | Eligible operating context and same strict planning proof; no distributable-cash claim |

| granted_business_expenses | Not applicable | Not applicable | Actual current eight-field recipient grants and private contribution deduplication; selected contributions only |



For history clocks, the only implemented completeness origin is the bounded

actual Mock origin above; its one-day default interval cannot qualify a longer

period. Future hosted origins need their actual P2-25/29 acquisition proof and a

separately explicit allowed-origin entry. Balance-clock origins would reuse the

existing trusted P1 provenance (`provider_record` with `instant` precision, or an

existing explicit synthetic Mock balance observation). Local ingestion, last

transaction date, unbound source_readiness and run completion remain excluded.

A clock-origin entry does not grant access, invent a timestamp or establish

complete account/source coverage. Recurrence/planning prerequisite entries do

not implement their future algorithms or make unknown obligations zero.



Raw completeness is the bounded acquisition's current-generation interval and

membership proof. Freshness is a separate comparison of its actual source clock

against trusted server evaluation time and that metric's configured maximum age. A

complete but stale interval cannot support a definitive current comparison;

unknown/future/untrusted clocks remain unknown. Unknown available cash withholds

planning even when current cash is known. Known available0 remains a real zero.



The existing statuses remain `ready`, `ready_with_warnings`, `not_ready` and

`unknown`. Proven critical missing/stale evidence is not_ready; unconfigured or

unproven critical evidence is unknown. Both withhold an unsupported estimate or

comparison with value=null. Ready_with_warnings may describe an explicitly

qualified observed subset, and must not downgrade a critical planning blocker.

Partial, stale and blocked are dimensions/reasons, not extra top-level statuses.

Stored facts remain accessible under current rights regardless of profile

configuration; no profile retroactively revokes an already authorized fact read.



Any future cache key must bind exact profile ID/version/content revision,

metric-definition version, basis/period/currency and current scope/authority and

source-generation evidence revisions. Evaluation time and the first applicable

age-expiry boundary must also be honored; a cache hit never extends freshness.

Each use revalidates current authority and evidence. Replacing/removing the active

profile makes older ready entries unusable. This proposal adds no cache now.



The unresolved choice is approval/rejection of this explicit-profile/no-default

approach. Actual numeric per-metric ages remain unset until separately configured

and justified for the intended environment and proven origins. Only clearly named

synthetic test profiles may supply test ages, with exact boundary/future/expiry

oracles; those values are never copied into product defaults or provider claims.


The proposed evaluation clock comes from trusted backend composition, not an HTTP
claim that can backdate a current estimate. Explicit historical as-of analysis
must remain labeled separately from current readiness; deterministic fixture
clocks and ages establish tests only.
