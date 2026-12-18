# P2-29 — Quiltt MX and Finicity connect and canonical ingestion

Status: [completed, implementer_verified](reports/P2-29_REPORT.md) for isolated ingestion. Phase: 2. Criticality: critical.
Source of status: [manifest](implementation.yaml). Hosted proof remains with P2-30.

## Objective and functional requirements

- Extend the existing protected Sandbox reader/Connector lifecycle for approved MX and Finicity origins: connect, server verification, discovery, initial/history/incremental acquisition and authorized local reads.
- A broad enum edit is insufficient. Recheck whole inventory/source/consent before pages and commit, preserve uncertain outcomes, idempotency, provenance, local history, revision-safe reconciliation and privacy/usage controls. No automatic ingress or shared worker activation.
- Acceptance evidence: Exercise actual supported payloads, callback/substitution/replay, pagination/resume, balances/nulls, outage, reconciliation, privacy/revoke races and Mock/FinGoal regressions using real isolated PostgreSQL/broker where required.

## Context and prerequisites

Read [pack scope/gates](README.md), [provisional reconciliation](../../phases/PHASE_02_RECONCILIATION.md),
[phase specification](../../phases/PHASE_02_FINANCIAL_ANALYTICS.md),
[root instructions](../../../AGENTS.md), [execution protocol](../EXECUTION_PROTOCOL.md),
[documentation lifecycle](../DOCUMENTATION_LIFECYCLE.md) and accepted relevant ADRs.
Use the [accepted overview](../../design/mockups/README.md),
[MODERN plan](../../design/modern/IMPLEMENTATION_PLAN.md) and
[provider plan](QUILTT_MX_FINICITY_SANDBOX_PLAN.md) where relevant; illustrations/source stories do not grant scope.

Recommended dependencies: P2-28.
Start dependencies: none. Apply the advisory-dependency policy to actual interfaces;
this draft does not authorize preliminary execution or bypass phase acceptance.
Phase 1 acceptance, current reconciliation, reviewed Phase 2 pack and explicit
execution authorization remain separate. Complete one assigned task per run.

## Pre-implementation audit and implementation steps

1. Pin source/worktree and dependency reports; preserve unrelated changes. Inspect
   actual APIs, permissions, migrations, worker/event and UI seams before editing.
2. Record reuse/adapt/missing/conflict, exact baseline checks, affected decisions,
   migration/data preservation and rollback/forward-fix in the task report.
3. Implement the smallest coherent authorized slice using existing modules; resolve
   real scope/security/financial questions before affected code. Do not copy mock logic.
4. Run relevant real checks and financial/security/negative/concurrency regressions;
   record commands, environment, exit codes and missing evidence truthfully.
5. Update documentation and report/manifest together; stop at verified closure,
   a real blocker/decision or the mandatory phase-acceptance gate.

## Technical, financial and security invariants

Reuse one canonical financial store/engine and generated clients. Exact Money,
currency, revisions and source facts remain authoritative. Context, attribution,
management metadata, operations roles and presentation mode do not grant financial access.
The explicit ADR-027 tenant-staff read capability is separately authorized by current
role, customer agreement and source/purpose rights; it is not an Owner/RLS bypass. Preserve
current source/consent and actual-recipient ADR-021/022/023 boundaries, protected
manual decisions, atomic allocation conservation, idempotency and revocation races.
Unknown/stale/partial is not zero or complete. No cross-tenant totals, automatic
FX, private payload logs, credentials, money movement, live customer data or
unapproved provider/worker/paid/external-service activation. Preserve applied
migrations; test actual constraints on isolated real PostgreSQL where relevant.

## Test scenarios and acceptance criteria

[Authoritative assignment and evidence policy](TEST_ACCEPTANCE_MATRIX.md#p2-29). All listed IDs are mandatory within their defined scope; this is a test plan, not passing evidence.

| Case | Scenario | Required result / evidence |
|---|---|---|
| QMF-03 | QMF-03 source requirement | Discovery/selection -> source binding -> initial import -> canonical authorized API |
| QMF-04 | QMF-04 source requirement | Exact amount/currency/date/provenance and current/available/credit/null balance semantics |
| QMF-05 | QMF-05 source requirement | Pagination/backfill/resume with honest fixture volume/date coverage; no invented24-month result |
| QMF-06 | QMF-06 source requirement | Callback/job/page/webhook replay, crash and uncertain mutation do not duplicate effects |
| QMF-07 | QMF-07 source requirement | Available pending/posted/correction/removal cases preserve identity and decisions; distinguish fixture-only coverage |
| QMF-08 | QMF-08 source requirement | Actor/tenant/Profile/subset/source/admin/stale callback and consent-loss negatives, including real non-bypass RLS |
| QMF-09 | QMF-09 source requirement | Supported expiry/cancel/repair/disconnect/revoke, preserved history and no silent origin substitution |
| QMF-10 | QMF-10 source requirement | Provider/enrichment outage preserves permitted local history with qualified freshness |
| QMF-11 | QMF-11 source requirement | ADR-020 confirmation protected; independent FinGoal path, no MX Enrichment activation |
| QMF-12 | QMF-12 source requirement | Same-account/origin overlap deduplicated only with verified continuity evidence |
| QMF-14 | QMF-14 source requirement | Supported actual Sandbox notification + signature/replay/inbox/worker; revoked queued work cannot persist |
| QMF-15 | QMF-15 source requirement | No tokens/private payload or unnecessary identifiers in logs/traces/reports/screenshots; source scan |
| QMF-16 | QMF-16 source requirement | Mock/old-client and real nonempty migration/RLS/protected-restore regressions retain IDs/Money/history |
| QMF-18 | QMF-18 source requirement | Journaled owned session/Profile/Connection cleanup, explicit unknown outcomes; no foreign records touched |
| HIST-01 | Generation-bound coverage producer | Publish a trusted per-source/account interval/completeness proof tied to successful bounded acquisition and current selected-source generation; client claims, local write time or empty pages cannot fabricate coverage. |
| HIST-02 | Coverage loss and freshness | Partial backfill, source switch, revocation, gaps, stale/unknown/future timestamps invalidate the relevant coverage/comparison; no unsupported definitive trend. Pin versioned metric-specific ages before coding. |
| PRIV-01 | New entity lifecycle | Planning/relationships/recurrence/insights, global preference, recipient-derived reads and admin records follow explicit export/erasure/retention/restore rules; permission loss denies reads before asynchronous cleanup. |

Acceptance requires source-bound actual results, existing financial/access/consent invariants, appropriate real PostgreSQL/broker/identity/browser evidence, migration/recovery when state changes, and updated API/client/report/manifest. Test fixtures never establish hosted provider support. Missing evidence remains not_run/blocked; exceptions require their actual authorized disposition.

## Deliverables, exclusions and documentation

Deliver reviewed source/tests and required contracts/runbooks in existing paths,
plus `reports/P2-29_REPORT.md` when work starts. The report may be
absent before execution. No new orchestration framework, duplicated domain store,
speculative provider entitlement or unrelated future-phase feature belongs here.
Update relevant API/OpenAPI/client, metric/scope, privacy/retention, migration/
recovery, UI and readiness documents with implementation. Assess downstream impact;
Phase 3 documentation is deferred until Phase 2 development under the maintainer's
current sequencing instruction. Preserve its existing provisional draft.

## Acceptance route and handoff

review_required: false.
Normal step completion follows STEP_ACCEPTANCE_POLICY: implementer_verified only with authorized-plan conformance, current required checks and no unresolved question/deviation.
No self-approval of the pack, phase transition, deployment or next task is implied.
Record actual implemented/tested source and hand off verified interfaces; future
tasks must revalidate authority rather than trusting a manifest flag alone.

## User-story handoff — 2026-12-09

[Current criterion-level map](USER_STORY_TASK_MAP.md) / [machine-readable assignments](USER_STORY_TASK_MAP.json). Accepted USR/OPD criteria retain their approved text; draft details keep their recorded approval status. The task owns only its listed interface and integration scope; partial coverage must stay visible.

Traceability: USR-05, USR-06, USR-07, USR-18.

Cover USR-05/06/07/18 for each enabled Quiltt/MX/Finicity Sandbox path using actual supported source-selection/repair/disconnect semantics. Never promise a transferable Plaid authorization or simulate upstream success. Canonical history/dedup and consent fences remain shared.

Record applicable `STORY-xx-ACn` IDs and actual source-bound evidence in the task report. This planning amendment does not mark a test passed, change task status/dependencies, reopen closed tasks or change P2-11/P2-14.
