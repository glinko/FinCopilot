# Phase 1 — Financial Data Foundation

Current task P1-19 Data Quality Engine is review at `dccfa6c5077028a2719ff721847cd89a685efa24`; not accepted.
639 native units,120 typed modules;17 focused real PostgreSQL/broker cases,
clean/recovery/protected0027 restore and DB-loss checks pass. Full regression
fails on the unchanged maximum24-month demo reset, reproduced on accepted main
c7b98a8 without P1-19. See [report](reports/P1-19_REPORT.md) for failed profiles
and [quality contract](../../architecture/DATA_QUALITY.md). This actual failure
is the concrete review item; no blanket independent step gate is restored.

P1-18 acceptance/history was pushed and integrated into main c7b98a8.18 steps
remain closed,26 visible; no numerical denominator/phase acceptance. P1-18 remains
completed with the reset follow-up; no dependency marked blocked. P1-20 not started.
P1-19 is local source on codex/p1-19-data-quality; no app/provider/worker activation.
Application remains8e9ca1c/schema p114_0022 review/synthetic. Progress metadata is
updated separately with checkpointP1-18 and P1-19 review, not a19th acceptance.

Actual progress publication2026-12-07T21:46:23Z from85455ba is verified:
Phase1/checkpointP1-18,18 closed/26 visible,P1-19 review,no percentage,stale=false,
HTTPS200. Runtime services/images/start times/release markers are unchanged;
the report preserves the protected receipt.

Accepted P1-14 history is on main; its originalb5fd5c6 rollout is recorded in the
[receipt](../review-environment/P1-14_PUBLICATION_RECEIPT.md). The separately accepted
Phase1 checklist runtime is now8e9ca1c/p114_0022, review/synthetic;
[current receipt](../review-environment/ROADMAP_CHECKLIST_PUBLICATION_RECEIPT.md).
All26 steps are approved for display, independently of denominator/phase approval.
P1-15/P1-16/P1-17/P1-18 remain source work. This step updates the verified checkmark while preserving
that runtime; no financial worker, upstream service or provider is activated.

Current authority: [step completion policy](../STEP_ACCEPTANCE_POLICY.md). Ordinary
Phase1+ steps close by verified implementation within the approved plan, without
independent acceptance when no questions/deviations remain. Phase completion
P1-26 requires independent review and authorized phase acceptance. P1-25 is an
ordinary testing step, not a phase approval gate. One step per invocation remains.

## Current planning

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

## Current execution and review scope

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

P1-23 manual/CSV is optional under original§1.26 and1.30.1. It remains pending and requires explicit selection; it is excluded from the proposed mandatory P1-25/26 closure path. Confirm optionality when approving the pack, before publishing any mandatory-task denominator. Direct Plaid requires a justified approved scope amendment; it is not silently added as a27th task.

## Environment and review contract

Offline deterministic tests are the default. Provider checks opt in only to a verified owned Sandbox/TEST Environment with synthetic institutions, minimal protected credentials, scoped cleanup and documented rights. P0-09's refresh403 is disabled Environment access, not an application permission workaround; optional refresh stays unavailable until provider enablement. FinGoal enablement/schema exposure does not verify actual enrichment.

Use actual non-bypass PostgreSQL/runtime role, broker/worker and browser integration where required. Reuse isolated nonce-owned harnesses and serialize heavy work on the compact4GiB/20GiB VM. Proposed Phase1 load targets may require separately approved isolated capacity; no sizing/provisioning is authorized by this pack. Do not put untrusted PR code on a live self-hosted runner or provider secrets in public logs/artifacts.

For new migrations append versions; preserve applied history, nonempty data and recovery evidence. Record compatibility, protected synthetic upgrade/restore, rollback or forward-fix and authorization generation/lock order. No runtime enablement, migration, retention period, paid call or external agreement is approved here.

Review evidence must identify the actual source/document revision, exact commands/environment/exit codes, limits and unresolved obligations. Independent maintainer acceptance is mandatory for financial/security changes. A green mock test does not close an external verification item. Sandbox Ready and Production Ready remain separate; P1-26 cannot declare full Sandbox Ready with mandatory Quiltt/FinGoal items unverified.

## Decisions and planning handoff

See [planning report](reports/PHASE_01_PLANNING_REPORT.md), [reconciliation](../../phases/PHASE_01_RECONCILIATION.md) and [traceability](TRACEABILITY.md). Proposed provider/retention/disclosure/classification decisions must use unused ADR IDs: accepted ADR-014 tenancy and ADR-015 collaboration must never be overwritten by the old phase numbering examples. ADR-013 remains reserved for provider selection.

Phase2 draft exists. Reconcile canonical currency/source revision/removal/coverage/readiness/events at Phase1 milestones and closure. Its deterministic Safe-to-Spend/recurring baseline versus Phase4 predictive scope remains a proposed product decision requiring review; this pack does not approve it or implement analytics.


## P1-05 current continuation

After accepted P1-04 publication (e6686e1/p104_0013), P1-05 was submitted for review on
codex/p1-05-connector. Independent Mock/API/UI work passed363 native units,158 PostgreSQL checks
(+20 permitted broker skips), clean/recovery and11 browser tests; see its report. ADR-018 is accepted for opt-in Quiltt browser tokens, explicit per-attempt consent
and temporary encrypted cleanup storage; the extension passed source-bound checks and was subsequently maintainer-accepted at009fec3. Current totals:368 native units,181 PG (+20 permitted broker skips),86 UI and11 browser tests. No unreviewed
P1-05 code is deployed and no acceptance is inferred from successful Mock checks.
