# Phase 1 — Financial Data Foundation

Current: Phase1 and P1-26 are maintainer-accepted at26c49d2364cade12761fc5719c082f5e41da2830.
All26 listed steps are completed; numerical mandatory percentage stays unapproved.
P2-01 is assigned under the current52-step plan; load testing remains deferred.
Runtime publication remains b055940/0032 review/synthetic.

Current: P1-23/P1-25 maintainer-accepted at1ac0cfa on2026-12-08 with load
testing deferred;25 steps closed/26 listed, no denominator/percentage or phase
acceptance. P1-26 is in review; independent phase acceptance remains pending. Accepted0032 is published asb055940 review/synthetic; see the
[publication receipt](../review-environment/P1-23-25_PUBLICATION.md).
[Completion audit](PHASE_01_COMPLETION_AUDIT.md) and [Phase2 handoff](PHASE_01_HANDOFF.md)
are ready for independent review. Historical checkpoints below retain their original source-bound evidence.

Current accepted batch: P1-21/P1-22/P1-24, maintainer-confirmed at9812b54.
23 steps closed/26 visible, mandatory denominator/percentage unknown. The existing
review/synthetic application is published at4895818/schema0031; see the
[actual receipt](../review-environment/P1-21-24_PUBLICATION.md). Provider/worker/
privacy activation remains unchanged/default-off.

The maintainer now selected optional P1-23 and assigned P1-25 with parallel agents.
P1-23 and P1-25 are in review in codex/p1-23-25-integration, excluded from the published
accepted release. [Manual report](reports/P1-23_REPORT.md), [verification report](reports/P1-25_REPORT.md).
Final scoped actualPG8, Linux units846 and web128/build pass. Backend source
fc799d7 passed450 current cases (81 exact broker omissions), exact10k golden,
clean migration, legacy upgrade/restore and genuine privacy restore. Full531-worker
execution passes with zero omissions; final-source OIDC and12preview pass. Actual
F1-001–040 execution is verified. Retained load results:10k capacity,
25k actual writer replay,100 connections and1000 webhook events pass. The
configured-privacy50-client API burst has an overload finding, also reproduced
with50 distinct sessions. On2026-12-08 the maintainer deferred further load
testing on the limited current host, including the unexecuted1M aggregate.
Resume on a representative test environment; preserve failures, targets and
security/financial gates. No task/phase acceptance is implied.
P1-26 stays independent; ADR-024 resolves only Phase2/4 placement, not execution.

Historical accepted-batch evidence:784native units,524actualPG/RabbitMQ cases,
118web, genuineKeycloak/12preview, exact10k/two-replay golden and realclean/legacy/
privacy restore. [Combined evidence](reports/P1-21_22_24_BATCH.md) retains its
original source, failures and limits. Latest roadmap confirms Phase1/P1-24,23/26;
metadata source and actual application source are tracked separately.

Historical P1-20 source checkpoint: implementer_verified34255f3 under accepted
ADR-022;20 closed/26 visible,657units/112web,383current PG with79 exact broker
omissions, actual Owner/recipient OIDC and12 preview. [Report](reports/P1-20_REPORT.md).

Historical P1-19 evidence and publication:

P1-19 maintainer-accepted at17792b5, tested dccfa6c;19 closed steps/26 visible,
no approved denominator/phase acceptance.639 native units,17 focused real
PostgreSQL/broker quality cases and protected0027 restore remain actual evidence.
The prior full reset failures remain failures; no all-green claim.

Reset repair is maintainer-accepted at8008b4a;0028 pinned. Original reset
and OIDC failures remain historical evidence. The previous single assignment was the
[OIDC/tenant repair](reports/OIDC_TENANT_E2E_REPAIR.md), branch
codex/fix-oidc-tenant-e2e, candidate798e3b8. A real-cache baseline reproduces503;
the bounded correction keeps three connections and existing SQL/resource limits.
Five cache cases,640 units,97 web/8 Node contracts, full current366/79 and all445
real-worker cases pass. Clean/recovery/protected0028 restore, two fresh full OIDC
flows with zero browser API5xx and12 preview cases pass. Final source/metadata
checks pass; maintainer accepted18a9402 and main91255b1 is deployed. Original failures and reset440-case evidence stay
historical. No GitHub CI/security-job or phase acceptance inferred.
The original ADR-021 recipient decision is resolved by accepted ADR-022; its
verified read-only implementation is recorded in the current P1-20 checkpoint above.
Main91255b1 pushed and deployed review/synthetic, schema0028;
health/ready200, six healthy services and private/public browser checks pass.
Automatic main CI passes quality/PG-worker; security-history/hosted preview remain
failed follow-ups. No provider/worker activation. [Receipt](../review-environment/P1-19_PUBLICATION.md).

Historical progress-only publication2026-12-07T23:04:27Z fromddc7da0 remains
verified:Phase1/P1-19,19 closed/26 visible,no percentage,stale=false,HTTPS200,
unchanged runtime markers/images/start times. That receipt reflected reset review
and failed OIDC before this assignment. New progress-only publication froma7bc3e94
at2026-12-08T01:18:41Z succeeds with the same Phase1/P1-19 counts, stale=false and
HTTPS200; actual API parsing and unchanged runtime markers/images/start times
verified. [Receipt](reports/OIDC_TENANT_E2E_REPAIR.md). No app rollout.

Accepted P1-14 history is on main; its originalb5fd5c6 rollout is recorded in the
[receipt](../review-environment/P1-14_PUBLICATION_RECEIPT.md). The separately accepted
Phase1 runtime is now91255b1/p118_0028, review/synthetic;
[current receipt](../review-environment/P1-19_PUBLICATION.md).
All26 steps are approved for display, independently of denominator/phase approval.
Accepted code/schema through P1-19 is published; internal-only services retain
that contract, and no financial worker, upstream service or provider is activated.

Current authority: [step completion policy](../STEP_ACCEPTANCE_POLICY.md). Ordinary
Phase1+ steps close by verified implementation within the approved plan, without
independent acceptance when no questions/deviations remain. Phase completion
P1-26 requires independent review and authorized phase acceptance. P1-25 is an
ordinary testing step, not a phase approval gate. One step per invocation remains.

## Current planning

The [Phase02 draft37-step pack](../phase-02/README.md) and public checklist are now
prepared. MODERN and Quiltt MX/Finicity are planned there, not added to an already
accepted P1 scope or current separate P1-23/25 assignment. Final P1-26 closure,
updated reconciliation, pack review and explicit Phase02 execution remain gates.
Further Phase03 documentation is deferred until Phase02 development.

Current planning addition: [PLAN-P1-HISTORY-001](HISTORY_STORAGE_SYNC_IMPROVEMENT_PLAN.md)
is incorporated as seven proposed sections in the
[roadmap register](../../../ROADMAP.md#6-proposed-history-and-synchronization-work--plan-p1-history-001),
existing task addenda and [traceability](TRACEABILITY.md). P1-12/15 remain completed;
their optimizations are visible future follow-ups. P1-19/20 plan zero-call local
history/freshness, P1-21 storage/retention/export/erasure, P1-22 measured usage/cost,
and P1-25/26 verification/handoff. Section IDs add no tasks or denominator and
grant no implementation, infrastructure, retention, provider or paid/live authority.
See the [integration report](reports/HISTORY_STORAGE_SYNC_PLANNING_REPORT.md).

Documentation/roadmap updates follow direct maintainer requests in the current
upkeep chat; daily09:00 America/New_York checking remains additional control.

## Historical checkpoints

The following source-bound records preserve earlier checkpoints and publication
states; the current status above and manifest govern continuation.

P1-05 is maintainer-accepted at009fec3 with its stated pre-enablement/live-E2E
limits. Phase1 closed steps:14; no mandatory denominator is inferred. Original
review checkpoints below are historical. Runtime is now23ea159/p110_0018,
review/synthetic; [actual publication receipt](../review-environment/P1-10_PUBLICATION_RECEIPT.md).
Maintainer accepted P1-10, authorized its publication and exactly P1-11. That
step was verified and confirmed; a subsequent continuation verified P1-12. No
phase acceptance or implementation batch is inferred.

Current continuation: P1-08 accepted at `f7dd34e`, supplying persistent provider
storage. P1-04 is accepted at ee51f48: explicit Profile contexts and mediated one-use synthetic
sessions; see [current report](reports/P1-04_REPORT.md),
[Profile contract](../../architecture/PROVIDER_PROFILES.md) and
[acceptance log](ACCEPTANCE_LOG.md). No provider runtime activation is implied.
Earlier P1-01/P1-02 checkpoints below remain source-bound history.


Current continuation: P1-01 accepted at `17f4119`; P1-02 Sandbox verification is at review under the [acceptance log](ACCEPTANCE_LOG.md). Current owned Sandbox/FinGoal enrichment, isolation and cleanup are verified; optional refresh is disabled and webhook delivery/real-data rights remain unverified. See [current checkpoint](reports/P1-02_REPORT.md). Earlier P1-01-only authorization wording below describes the prior audit run.


Version 0.2 | P1-01 reconciliation for review | 2026-12-05 | Runtime baseline `bfc08ae`

The maintainer accepted P0-16 at `bfc08aef14960fd1fa505956334e09de218e3fed`
and authorized the proposed next P1-01 audit: [decision](../phase-00/P0-16_ACCEPTANCE.md).
P0-09/P0-14/P0-16 are accepted with explicit follow-ups. P0-15 remains implemented
with separate acceptance/evidence follow-ups; that historical Phase0 count was15/16.
The2026-12-06 [P0-15 confirmation](../phase-00/P0-15_ACCEPTANCE.md) now makes16/16
scoped task acceptances, retaining F16-01/02 and all failed/missing evidence.
This is not an automatic task-order block to the authorized P1-01 audit.

## Historical initial-pack execution and review scope

P1-01 refreshes the source reconciliation and extension map, validates unchanged
interfaces and records material decisions for review. No provider integration,
credential read, migration, infrastructure or deployment is performed in this task.
The rest of the 26-task pack retains proposed scope; no blanket acceptance of the
pack, optional CSV, retention policy, financial semantics or provider rights is inferred.
Task dependencies recommend ordering under the [effective policy](../MAINTAINER_CONTINUATION_DECISION.md);
verify actual interfaces and continue independent work where feasible. Explicit
phase/task scope and truthful test evidence still apply.

Use [current reconciliation](../../phases/PHASE_01_RECONCILIATION.md),
[extension map](../../architecture/PHASE_01_EXTENSION_MAP.md) and
[P1-01 report](reports/P1-01_REPORT.md). At review, approve material proposals
against actual revisions before their affected implementation. The original planning
baseline was `65043aa`; its [report](reports/PHASE_01_PLANNING_REPORT.md) remains
historical. No production/provider rights are granted by the source audit.

## Scope and task order

Quiltt-first sandbox connectivity and FinGoal through Quiltt remain the proposed required path, with canonical bank facts, initial/history/incremental synchronization, reconciliation, versioned enrichment/classification, exact attribution, privacy/export/deletion, readiness, UI and operational evidence. Direct Plaid and production connectivity are not inferred from prior experiments. P0-08 Mock/DTO/gateway, existing finance/consent/worker/session/client/telemetry components are reused and extended after review.

[Manifest](implementation.yaml) is schema1, P1-01 at review and the other25 tasks pending; reports are created only when execution begins. All original IDs are preserved; no implementation reports have been fabricated. [Traceability](TRACEABILITY.md) maps the original requirements and F1-001–040 obligations. Every task reads root AGENTS and shared execution/lifecycle/planning protocols. One assigned task per reviewable change set; stop at review/blocker.

| Dependency amendment proposed | Reason / scope |
|---|---|
| P1-11 adds P1-10 | Initial/history sync needs verified durable provider notifications; verify inbox recovery before relying on notification delivery |
| P1-20 adds P1-07,14,15,19,21 | Full account/connection/balance/enrichment/readiness/privacy UI must verify each implemented contract before relying on its behavior |
| P1-25 lists P1-01–22 and24 explicitly | Resolve “all mandatory implementation tasks” to an acyclic local graph and keep optional CSV outside closure |
| P1-25 start dependency P1-01 | Explicit preliminary test/security planning may start early when separately assigned; recommended dependencies identify interfaces to verify |

These are draft graph amendments for maintainer review, not changes to the accepted Phase0 graph. P1-25 does not delay security testing: each task must add negative, financial, migration and worker tests with its implementation. Use explicitly authorized task scope; dependencies do not automatically block independent work.

P1-23 manual/CSV is optional under original§1.26 and1.30.1. It was explicitly selected on2026-12-08 and is now in_progress; it remains excluded from the proposed mandatory P1-25/26 closure path. Confirm optionality when approving the pack, before publishing any mandatory-task denominator. Direct Plaid requires a justified approved scope amendment; it is not silently added as a27th task.

## Environment and review contract

Offline deterministic tests are the default. Provider checks opt in only to a verified owned Sandbox/TEST Environment with synthetic institutions, minimal protected credentials, scoped cleanup and documented rights. P0-09's refresh403 is disabled Environment access, not an application permission workaround; optional refresh stays unavailable until provider enablement. FinGoal enablement/schema exposure does not verify actual enrichment.

Use actual non-bypass PostgreSQL/runtime role, broker/worker and browser integration where required. Reuse isolated nonce-owned harnesses and serialize heavy work on the compact4GiB/20GiB VM. Proposed Phase1 load targets may require separately approved isolated capacity; no sizing/provisioning is authorized by this pack. Do not put untrusted PR code on a live self-hosted runner or provider secrets in public logs/artifacts.

For new migrations append versions; preserve applied history, nonempty data and recovery evidence. Record compatibility, protected synthetic upgrade/restore, rollback or forward-fix and authorization generation/lock order. No runtime enablement, migration, retention period, paid call or external agreement is approved here.

Review evidence must identify the actual source/document revision, exact commands/environment/exit codes, limits and unresolved obligations. Normal Phase1+ steps follow STEP_ACCEPTANCE_POLICY without a redundant independent step gate when the approved plan and current mandatory evidence are satisfied; unresolved material decisions and independent phase acceptance still apply. A green mock test does not close an external verification item. Sandbox Ready and Production Ready remain separate; P1-26 cannot declare full Sandbox Ready with mandatory Quiltt/FinGoal items unverified.

## Decisions and planning handoff

See [planning report](reports/PHASE_01_PLANNING_REPORT.md), [reconciliation](../../phases/PHASE_01_RECONCILIATION.md) and [traceability](TRACEABILITY.md). Proposed provider/retention/disclosure/classification decisions must use unused ADR IDs: accepted ADR-014 tenancy and ADR-015 collaboration must never be overwritten by the old phase numbering examples. ADR-013 remains reserved for provider selection.

Phase2 draft exists. Reconcile canonical currency/source revision/removal/coverage/readiness/events at Phase1 milestones and closure. Its deterministic Safe-to-Spend/recurring baseline versus Phase4 predictive scope remains a proposed product decision requiring review; this pack does not approve it or implement analytics.


## P1-05 current continuation

After accepted P1-04 publication (e6686e1/p104_0013), P1-05 was submitted for review on
codex/p1-05-connector. Independent Mock/API/UI work passed363 native units,158 PostgreSQL checks
(+20 permitted broker skips), clean/recovery and11 browser tests; see its report. ADR-018 is accepted for opt-in Quiltt browser tokens, explicit per-attempt consent
and temporary encrypted cleanup storage; the extension passed source-bound checks and was subsequently maintainer-accepted at009fec3. Current totals:368 native units,181 PG (+20 permitted broker skips),86 UI and11 browser tests. No unreviewed
P1-05 code is deployed and no acceptance is inferred from successful Mock checks.
