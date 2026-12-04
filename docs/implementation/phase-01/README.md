# Phase1 — Financial Data Foundation (draft implementation pack)

Version0.1 | Planning review | 2026-12-04 | Baseline `65043aa87804d7a9e775bf255a5e557f29fd82f5`

Prepared under the maintainer's explicit request to prepare Phase1 alongside P0-14. This is a documentation-only proposal, preserving the26 IDs from [specification1.30.1](../../phases/PHASE_01_FINANCIAL_DATA_FOUNDATION.md). No Phase1 task has started or been accepted. The manifest is a draft coordination contract, not an approved dispatch graph. Its presence cannot authorize execution or establish mandatory progress denominators.

## Gates and current evidence

At the planning baseline Phase0 had12/16 independently accepted tasks; P0-09/14/15/16 were unfinished. The maintainer subsequently accepted the existing Phase0 Sandbox scope for P0-09 at535422e, taking current acceptance to13/16; FOLLOWUP-P009-01 requires research to resume before affected Phase1 provider approvals/expanded use. This does not verify missing capabilities/rights or approve this pack. CR-0001 foundational closure is accepted, while full Phase0 closure is absent. Source acceptance and deployment are separate: the review runtime is not assumed to contain all accepted source. This planning run made no provider call or runtime change.

Before any Phase1 implementation:

1. Independently accept P0-16 against the completed Phase0 source, including mandatory P0-09 provider evidence or only exceptions the phase genuinely permits; no fictional external pass.
2. Refresh [provisional reconciliation](../../phases/PHASE_01_RECONCILIATION.md) against that closure revision, inspect changed code/contracts and rerun affected prerequisite checks.
3. Resolve blocking decisions in that reconciliation; independently approve the Phase1 specification amendments and this pack at identified document revisions.
4. Obtain explicit maintainer Phase1 execution authorization. Individual tasks then require accepted hard dependencies, verified interfaces, scoped environments and independent acceptance.

P1-01 has no internal task dependency because its external Phase0 closure gate is here and in its specification. Cross-phase IDs are not inserted into the schema1 local task graph as unknown references. A deterministic dispatcher must also verify phase approval/closure evidence and fail closed; reading a pending task with an empty dependency list is insufficient.

## Scope and task order

Quiltt-first sandbox connectivity and FinGoal through Quiltt remain the proposed required path, with canonical bank facts, initial/history/incremental synchronization, reconciliation, versioned enrichment/classification, exact attribution, privacy/export/deletion, readiness, UI and operational evidence. Direct Plaid and production connectivity are not inferred from prior experiments. P0-08 Mock/DTO/gateway, existing finance/consent/worker/session/client/telemetry components are reused and extended after review.

[Manifest](implementation.yaml) is schema1, all26 task statuses pending; reports are created only when execution begins. All original IDs are preserved; no implementation reports have been fabricated. [Traceability](TRACEABILITY.md) maps the original requirements and F1-001–040 obligations. Every task reads root AGENTS and shared execution/lifecycle/planning protocols. One assigned task per reviewable change set; stop at review/blocker.

| Dependency amendment proposed | Reason / scope |
|---|---|
| P1-11 adds P1-10 | Initial/history sync needs verified durable provider notifications; no early final acceptance before inbox recovery |
| P1-20 adds P1-07,14,15,19,21 | Full account/connection/balance/enrichment/readiness/privacy UI cannot be finally accepted before its implemented contracts |
| P1-25 lists P1-01–22 and24 explicitly | Resolve “all mandatory implementation tasks” to an acyclic local graph and keep optional CSV outside closure |
| P1-25 start dependency P1-01 | Explicit preliminary test/security planning may start early when separately assigned; hard dependencies still gate full review/acceptance |

These are draft graph amendments for maintainer review, not changes to the accepted Phase0 graph. P1-25 does not delay security testing: each task must add negative, financial, migration and worker tests with its implementation. Start dependencies authorize no automatic preliminary dispatch.

P1-23 manual/CSV is optional under original§1.26 and1.30.1. It remains pending and requires explicit selection; it is excluded from the proposed mandatory P1-25/26 closure path. Confirm optionality when approving the pack, before publishing any mandatory-task denominator. Direct Plaid requires a justified approved scope amendment; it is not silently added as a27th task.

## Environment and review contract

Offline deterministic tests are the default. Provider checks opt in only to a verified owned Sandbox/TEST Environment with synthetic institutions, minimal protected credentials, scoped cleanup and documented rights. P0-09's refresh403 is disabled Environment access, not an application permission workaround; optional refresh stays unavailable until provider enablement. FinGoal enablement/schema exposure does not verify actual enrichment.

Use actual non-bypass PostgreSQL/runtime role, broker/worker and browser integration where required. Reuse isolated nonce-owned harnesses and serialize heavy work on the compact4GiB/20GiB VM. Proposed Phase1 load targets may require separately approved isolated capacity; no sizing/provisioning is authorized by this pack. Do not put untrusted PR code on a live self-hosted runner or provider secrets in public logs/artifacts.

For new migrations append versions; preserve applied history, nonempty data and recovery evidence. Record compatibility, protected synthetic upgrade/restore, rollback or forward-fix and authorization generation/lock order. No runtime enablement, migration, retention period, paid call or external agreement is approved here.

Review evidence must identify the actual source/document revision, exact commands/environment/exit codes, limits and unresolved obligations. Independent maintainer acceptance is mandatory for financial/security changes. A green mock test does not close an external verification item. Sandbox Ready and Production Ready remain separate; P1-26 cannot declare full Sandbox Ready with mandatory Quiltt/FinGoal items unverified.

## Decisions and planning handoff

See [planning report](reports/PHASE_01_PLANNING_REPORT.md), [reconciliation](../../phases/PHASE_01_RECONCILIATION.md) and [traceability](TRACEABILITY.md). Proposed provider/retention/disclosure/classification decisions must use unused ADR IDs: accepted ADR-014 tenancy and ADR-015 collaboration must never be overwritten by the old phase numbering examples. ADR-013 remains reserved for provider selection.

Phase2 draft exists. Reconcile canonical currency/source revision/removal/coverage/readiness/events at Phase1 milestones and closure. Its deterministic Safe-to-Spend/recurring baseline versus Phase4 predictive scope remains a proposed product decision requiring review; this pack does not approve it or implement analytics.
