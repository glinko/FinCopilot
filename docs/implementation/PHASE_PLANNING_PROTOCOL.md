# Phase Planning Protocol — Rolling Wave Planning

> Current acceptance rule: [STEP_ACCEPTANCE_POLICY.md](STEP_ACCEPTANCE_POLICY.md). Phase1+ steps within the approved plan close after verified checks/documentation without independent step acceptance if no questions/deviations remain. Independent phase review/acceptance stays mandatory. This supersedes conflicting blanket step-review wording; real decision and authorization gates remain.


> Effective maintainer amendment (2026-12-05): [advisory task dependencies](MAINTAINER_CONTINUATION_DECISION.md). Dependency lists recommend sequencing; open predecessor follow-ups do not automatically block technically independent work. Accepted tasks retain completion with visible follow-ups. Concrete technical obstacles, financial/access/consent invariants and truthful test evidence still apply. This amendment supersedes conflicting dependency dispatch rules below.


Version 0.1 | Scope: all Financial Copilot phases, human and agent workflows | Effective on maintainer adoption

## 1. Purpose and authority

Maintain a continuous planning horizon without prematurely freezing the implementation of distant phases. Agents must proactively identify incomplete phase documentation, incompatible requirements and missing implementation packs. This protocol supplements root `AGENTS.md`, `EXECUTION_PROTOCOL.md` and `DOCUMENTATION_LIFECYCLE.md`. It applies even to older phase/task documents that do not explicitly reference it. It does not override accepted product requirements, financial invariants, security controls, independent acceptance, or authorization limits; ordinary Phase1+ step completion follows STEP_ACCEPTANCE_POLICY.md.

`PROJECT_VISION.md` defines product intent. `ROADMAP.md` records planning readiness and open proposals. Phase specifications define requirements; accepted ADRs resolve architecture decisions. The manifest and accepted reports are authoritative evidence for task coordination and acceptance; code, tests and migrations are evidence of actual behavior. A discrepancy must be recorded and reconciled, not silently resolved by editing a status or weakening requirements.

## 2. Planning horizon

| Horizon | Expected planning detail |
|---|---|
| Active phase N | Reconciled scope, approved task pack, dependency graph, explicit tests and acceptance gates |
| N+1 | Detailed specification review, compatibility and dependency analysis, draft pack in time for handoff |
| N+2 | Provisional specification, product outcomes, contracts, risks and open decisions |
| N+3 and beyond | Product concepts, major constraints and dependencies; review impacted items when material changes occur |

Never interpret this as a requirement to produce all future code or fully specify distant phases today. An existing detailed draft may be reused and revised; do not regenerate it just because it predates this protocol. Security, privacy, accessibility and provider/legal feasibility must be addressed when their actual risks arise, regardless of the nominal phase number.

## 3. Documentation readiness (separate from implementation status)

| Readiness | Minimum evidence |
|---|---|
| `concept` | Product outcome and rough scope exist in the vision/roadmap; no standalone specification required yet |
| `draft` | Standalone provisional specification with purpose, scope, dependencies, open assumptions and non-goals |
| `specified` | Requirements, functional/technical contracts, error and boundary behavior, tests, acceptance criteria and phase handoff sufficiently detailed to plan work; open decisions explicit |
| `reconciled` | Evidence-based comparison against actual predecessor implementations and accepted ADRs; baseline revision, gaps, reuse and material decisions recorded; blocking conflicts resolved |
| `task_pack_ready` | Complete traceable task specs, README, valid manifest and report paths; pack passes structural and content review preparation |
| `approved` | Reconciliation and pack accepted by authorized maintainer against identified revisions; explicit evidence of scope approval |

These values are readiness summaries, not an irreversible linear state machine. A draft pack can exist before reconciliation (as with the initial Phase 0 pack). Record outstanding prerequisites separately and do not infer earlier gates are satisfied from the existence of a pack. `approved` always requires current reconciliation and an accepted pack. Where an adopted initial Phase 0 bootstrap has no prior phase, reconcile against the current repository and record absence of predecessors. Approval to execute a phase is separate from documentation approval and must be explicit under the existing execution rules. Stale approval is not current approval: flag affected fields and request renewed review rather than silently downgrading or overwriting historical decisions.

Readiness evidence must identify document paths and revisions (commit SHA when available), remaining gaps, relevant review reference, and last assessment. Never invent hashes, approvals or progress. Use existing task status values unchanged. Do not add readiness fields to `implementation.yaml` without an approved schema migration.

## 4. Mandatory trigger checks

On each development start/resumption, before the selected task and before requesting review, inspect the roadmap, relevant manifests, acceptance reports, existing phase specifications and open planning proposals. Reuse previous assessment evidence when its inputs are unchanged. During implementation, repeat the impacted checks when a new contract, risk or material decision appears. At valid step completion under STEP_ACCEPTANCE_POLICY.md, confirm the actual milestone reached; at phase closure, perform the full handoff.

| Trigger | Required assessment / output |
|---|---|
| First authorized development run or recovery after a long gap | Inventory all roadmap phases; verify actual file/pack existence, readiness, active phase and evidence; reconcile stale roadmap entries or propose corrections |
| Each task start and pre-review | Check current readiness, N+1, N+2, outstanding proposals, changed dependencies and milestone crossings; record concise evidence |
| 50% of current phase mandatory tasks validly completed | Review N+1 specification for completeness, compatibility, missing decisions and risks; propose needed revisions; assess N+2 for missing/stale standalone draft |
| 75% validly completed | Propose N+1 implementation pack (or revision if already present), including remaining assumptions, dependency and acceptance coverage; propose N+2 draft/revision if needed; identify planning work that may delay handoff |
| Architecture, schema, API, event, financial semantics, data permissions, provider, infrastructure or product decision changes materially | Trace the impact to all affected phases, not merely N+1/N+2; identify reuse, migration, compatibility and documentation changes; escalate material conflicts before affected code is written |
| New reusable component or important discovery | Assess downstream reuse and whether scope/contract or roadmap amendments are useful; propose rather than silently expand scope |
| Phase closure or transition | Check final phase acceptance, consolidate unresolved planning actions, reconcile next phase against accepted implementation and prepare/refresh its pack; require explicit authorization before any next-phase coding |
| Review invalidated, accepted prerequisite regressed, or baseline materially changed | Reassess affected readiness and approvals, prevent unsafe dispatch, reopen or seek correction through established review procedure |

### 4.1 Progress and milestone semantics

Compute `accepted mandatory tasks / total mandatory tasks` from the current approved phase manifest and verified completion evidence under STEP_ACCEPTANCE_POLICY.md. Count a task only when its acceptance is current and valid for the relevant revision; `review`, `in_progress`, `blocked` and unverified `completed` do not count. Include mandatory closure tasks in the denominator. Exclude optional tasks only when optionality is explicitly approved and traceable; if no reliable distinction exists, treat all manifest tasks as mandatory pending clarification. Do not treat missing manifest or zero denominator as 100%; progress is unknown. Do not weight by hours, lines of code or agent confidence. Use exact comparisons (50% and 75% inclusive), not display rounding.

Assess a milestone once when first crossed and again if relevant evidence changes. If several milestones were missed, assess all now. Before sending a task to review, calculate a clearly labeled projected count assuming that task is completed under its applicable closure route; use it for advance proposals, never to mark a milestone actually reached. Example: with 16 mandatory Phase 0 tasks, 8 accepted triggers 50%, 12 accepted triggers 75%. If the twelfth task is only in review, 75% is projected, not reached. Record denominator revisions and recalculate if the approved task graph changes. A percentage never overrides phase acceptance criteria or safety gates.

### 4.2 Proposal lifecycle and scope

Every material planning gap must yield an actionable proposal, not just an observation. Include stable ID, trigger, evidence, target phase/documents, gap, recommended scope, prerequisites, risks, urgency, owner/decision-maker, current status and revisit condition. Link it in the task report and roadmap action register, or propose a roadmap update if edit ownership/authorization is missing. Reuse an existing proposal ID for the same gap and baseline; avoid repeated notifications. Suggested states: `proposed`, `authorized`, `in_progress`, `ready_for_review`, `accepted`, `deferred`, `rejected`, `superseded`. These are planning states only, not task statuses or execution permissions.

Routine factual documentation corrections within the current task scope are permitted. Material requirements, phase order, accepted ADRs, policy, budget, provider or access changes require maintainer approval. A proposal may contain a recommended approach or draft outline; substantive future-phase documentation work is a separately authorized planning run. Under `Continue development.` an agent may surface proposals and maintain factual roadmap evidence while implementing at most one eligible current-phase task. It must not silently add another implementation task, implement a future phase, rewrite the approved graph or accept its own work. Optional future proposals do not block unrelated current work. A missing mandatory current requirement, unresolved material interface conflict or safety issue blocks the affected work. Deferrals need reason, impact, owner, revisit trigger and approval where required. Never defer non-waivable controls.

## 5. Planning-only invocation

- `Review phase planning.` — inspect and report the roadmap, readiness, missing documents, risks and recommended planning actions without editing files.
- `Prepare phase documentation for Phase N.` — authorize one bounded documentation-only planning run for the requested phase; specify whether preparing a first specification, revising an existing one, reconciling or producing a draft pack based on actual evidence. No code implementation, provider calls, infrastructure provisioning, automatic phase transition or changes to accepted policy are implied.
- `Continue development.` — retain existing single-task execution authority; perform mandatory planning checks and report proposals. If the active phase is closed and the next one is not ready/authorized, report the gap and stop at the approval boundary. A new planning-only invocation or explicit planning assignment can resolve it.

Planning agents must respect Git/worktree ownership, preserve user changes, use synthetic examples, and record their baseline, inputs, changed files, decisions, validation and outstanding questions. Provide a reviewable documentation change set and a planning report (e.g. `docs/implementation/phase-NN/reports/PHASE_NN_PLANNING_REPORT.md`, or established equivalent). Do not introduce phantom implementation tasks just to log planning. If no phase directory exists yet, use an agreed planning-report location and link it from ROADMAP.md. Planning acceptance requires independent review of the specific document revisions. No self-approval.

## 6. Specification preparation and quality criteria

For a missing phase, read the vision, roadmap, relevant earlier specifications, actual current implementation and accepted decisions. Start from intended user outcomes rather than guessing tables or services. Prepare `docs/phases/PHASE_NN_<DESCRIPTIVE_NAME>.md`, preserving established filenames if they exist. Include:

1. Metadata: purpose, version, status, baseline evidence, predecessor dependencies, assumptions and mandatory reconciliation rule.
2. Product goals, target users, user journeys, scope and non-goals; distinguish minimum outcomes from optional enhancements.
3. Functional requirements, financial semantics, domain/API/event contracts, authorization and data boundaries, integration and operational assumptions.
4. Candidate technical architecture, reuse and extension points, migration/backfill and rollback implications; distinguish verified implementation from proposals.
5. Security, privacy, data quality, accessibility, reliability, observability, error handling and external dependencies as applicable.
6. Test strategy with positive, negative, isolation, failure and invariant cases; measurable acceptance criteria and Definition of Done.
7. Proposed task breakdown, dependencies, open decisions, risks, approvals, phase handoff and references. Trace back to vision and accepted earlier requirements.

Do not invent provider capabilities, production readiness, law/compliance conclusions, test outcomes or delivery dates. Verify external facts through appropriate sources when authorized; otherwise document the missing evidence. Reuse prior terminology and preserve distinctions between banking facts, economic interpretation, attribution and access. Financial calculations, data freshness, currency treatment and uncertainty must be explicit where relevant. Phase 4 predictions must not duplicate Phase 2 metrics; Phase 5 must use scoped, evidence-backed financial tools rather than inventing financial facts. Phase 7 cannot claim legal or security signoff based on documentation alone.

## 7. Mandatory phase reconciliation

An early draft is valuable but does not substitute for final reconciliation after predecessor closure. Before phase implementation, inspect accepted predecessor reports, actual code, migrations, API schemas, worker/events, UI, tests, runtime configuration, ADRs, unresolved issues and evidence of approvals. Use the exact reconciliation path specified by the phase, or `docs/phases/PHASE_NN_RECONCILIATION.md`. Record source/target revision, date, reviewers, predecessor closure evidence and applicable exceptions. Apply the gate to early phases even if their original documents omit it.

| Requirement / source | Actual behavior / evidence | Gap or conflict | Reuse / adapt / add / block | Risk, migration, compatibility, rollback | Decision owner and status |
|---|---|---|---|---|---|

Verify interfaces and run relevant tests where authorized; mark unexecuted tests honestly. For missing code, state missing rather than guessing. Map every relevant original requirement to retained, revised, deferred (with approval), superseded (with accepted decision) or blocked. Preserve product intent and safety boundaries; resolve overlaps explicitly. Update the phase document and task graph together, preserving existing IDs and report history. Review material changes before acceptance. Reconciliation done before predecessor closure must be labeled provisional; repeat the delta check at the accepted predecessor revision and rerun affected checks. Any later material baseline drift requires targeted re-reconciliation.

## 8. Implementation pack preparation

Use `TASK_TEMPLATE.md`, `IMPLEMENTATION_REPORT_TEMPLATE.md`, Phase 0 reference pack and `EXECUTION_PROTOCOL.md`. The pack belongs in `docs/implementation/phase-NN/` with README, `implementation.yaml`, task specifications and report paths. Preserve original task IDs wherever possible; explicitly document splits, merges, retired IDs and mappings. Avoid renumbering accepted history. Each task needs objective, scope/non-goals, dependencies, audit/reconciliation, requirements, constraints, deliverables, security/invariants, tests, acceptance criteria, documentation triggers and handoff. Match tests to actual acceptance obligations; include cross-cutting work early with correct `start_dependencies` and hard `dependencies`. Do not create future implementation code during pack preparation.

Validate safe YAML parsing, current schema, unique IDs, known statuses, relative paths, existing task/spec links, graph acyclicity, report paths, cross-phase prerequisites and traceability to all mandatory requirements and tests. Initial statuses for new tasks reflect evidence, normally `pending`; never reset accepted tasks or manufacture completion. Keep optionality and any exclusions explicit and reviewed without incompatible schema changes. Check the task graph has a closure task, independent acceptance, environment requirements and a reproducible review handoff. A draft pack may be prepared early, but cannot be dispatched as approved until reconciliation and authorization are current.

## 9. Phase transition gate

Before implementation of Phase N+1, all of the following must be satisfied:

- Predecessor closure and relevant prerequisite evidence accepted, including phase-level Definition of Done, reviewed exceptions and security/financial invariants.
- Next-phase specification current, reconciliation completed against the accepted baseline, blocking gaps resolved or explicitly handled through permitted approvals.
- Task pack complete, validated and independently reviewed; material decisions accepted and traceable.
- Explicit maintainer authorization for next-phase execution, covering the approved specification/pack revision and any additional constraints.
- Roadmap updated with truthful evidence; open non-blocking planning items carried forward with owner and revisit condition.

A completed phase, green CI, a draft pack, or a `Continue development.` invocation alone does not authorize the next phase. Phase approval is not production deployment permission. Do not initiate external provisioning, data processing or commercial actions from planning authorization. On missing evidence, report blockers and next safe action; do not create empty manifests to make selection succeed.

## 10. Future orchestration contract (proposed, not implemented)

A future n8n or custom coordinator should run a deterministic planning-readiness assessment alongside the task selector. Its inputs are pinned roadmap/spec/manifest/report revisions, verified acceptance evidence, active phase, milestone records, impacted decisions, and explicit planning/execution policy. Outputs should include phase/readiness, actual/projected progress, trigger IDs, affected documents, proposed action IDs, blockers, authorization required and expected review artifacts. Keep status and execution decisions structured; never execute free text from a report. A missing input fails closed for affected dispatches, not for unrelated safe planning analysis.

Deduplicate triggers by target, action and relevant evidence revision. Persist planning claims and run metadata; use bounded retries, time/token/cost limits, isolation and independent reviewers, as in the execution protocol. Distinguish planning-only jobs from implementation jobs. No automatic approval, schema changes, pushes/merges, phase promotion or infrastructure access. Structural validation cannot establish correctness of requirements; reviewer and maintainer gates remain. Do not build this coordinator unless separately authorized. Prefer validated manual workflow first.

## 11. Reference scenarios (expected decisions, not executed tests)

| Evidence / situation | Expected decision |
|---|---|
| First run finds only Phase 0 pack; Phase 1 detailed, 2–3 provisional, 4–8 concept | Reconcile roadmap, propose Phase 1 pack at the relevant milestone; do not create all remaining specs immediately |
| 8 of 16 mandatory tasks accepted | Assess next phase detail and N+2 readiness; report proposals |
| 11 accepted, twelfth in review | Record 75% projected if accepted; do not claim actual crossing |
| 12 accepted with no Phase 1 pack | Propose pack preparation with scope, owner and remaining dependencies |
| Already prepared next-phase pack, predecessor changed schema | Reconcile impacted contracts and propose targeted revisions; do not regenerate blindly |
| Phase 2 underway and Phase 4 has no standalone specification | Propose first Phase 4 specification, with predictive scope and open assumptions |
| Phase 3 requirement conflicts with new authorization model in Phase 0 | Assess cross-phase impact immediately; escalate material conflict, preserve security |
| Missing optional later draft during otherwise valid current task | Record non-blocking proposal; continue authorized task |
| Earlier approval exists but reviewed revision no longer matches material contracts | Flag stale approval and block affected dispatch pending re-review |
| Phase 0 closes, Phase 1 pack approved but execution authorization missing | Stop and request explicit authorization; no Phase 1 code |
| Explicit planning-only command for Phase 4 | Prepare reviewable documentation only, not forecasting implementation |
| Repeated invocation with unchanged milestone evidence and open proposal | Reference existing proposal; do not create duplicate task or notification |
| Read-only status request discovers incorrect roadmap | Report discrepancy without edits |

## 12. Maintenance

Use the task report's rolling-wave planning section at each gate. The roadmap summarizes evidence and unresolved actions, not duplicative task-level state. Keep changes reviewable and avoid storing secrets or customer data. Update this protocol only through approved repository-wide policy changes. Thresholds are initial defaults (50% and 75%) and may be revised by reviewed decision, not by an agent trying to bypass a gate.
