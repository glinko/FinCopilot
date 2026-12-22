# P2-30 — MX and Finicity hosted Sandbox evidence and handoff

Status: [completed by maintainer acceptance of observed MX and Finicity flows](reports/P2-30_REPORT.md). Unconfirmed external capabilities move to the [Phase 3 handoff](QUILTT_MX_FINICITY_SANDBOX_PLAN.md#phase-3-handoff). Phase: 2. Criticality: high.
Source of status: [manifest](implementation.yaml); this static specification is not completion evidence.

## Objective and functional requirements

- Prove browser-to-Quiltt-to-backend-to-PostgreSQL-to-API/UI separately for MX and Finicity. Record per-upstream connect, canonical import, history, lifecycle, cleanup and unsupported scenarios.
- Apply QMF-01 through QMF-18 in the dedicated plan. Fixtures do not prove hosted events; two successful links do not prove fallback. Preserve selected embedded FinGoal and disabled MX Enrichment. Configuration or a successful SDK callback is not completion.
- Acceptance evidence: Run real owned synthetic-bank flows and scope negatives, available incremental/repair actions and cleanup. Record fallback separately, preserve exact IDs/Money and migrations, and retain actual unavailable-provider limitations without simulated passes.

## Context and prerequisites

Read [pack scope/gates](README.md), [provisional reconciliation](../../phases/PHASE_02_RECONCILIATION.md),
[phase specification](../../phases/PHASE_02_FINANCIAL_ANALYTICS.md),
[root instructions](../../../AGENTS.md), [execution protocol](../EXECUTION_PROTOCOL.md),
[documentation lifecycle](../DOCUMENTATION_LIFECYCLE.md) and accepted relevant ADRs.
Use the [accepted overview](../../design/mockups/README.md),
[MODERN plan](../../design/modern/IMPLEMENTATION_PLAN.md) and
[provider plan](QUILTT_MX_FINICITY_SANDBOX_PLAN.md) where relevant; illustrations/source stories do not grant scope.

Recommended dependencies: P2-29, P2-15.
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

[Authoritative assignment and evidence policy](TEST_ACCEPTANCE_MATRIX.md#p2-30). All listed IDs are mandatory within their defined scope; this is a test plan, not passing evidence.

| Case | Scenario | Required result / evidence |
|---|---|---|
| QMF-01 | QMF-01 source requirement | Actual key/Environment/Connector is owned SANDBOX; PROD/unknown/wrong origin refused |
| QMF-02 | QMF-02 source requirement | Real hosted SDK exit plus backend-verified expected origin/Profile/inventory, MX and Finicity separately |
| QMF-03 | QMF-03 source requirement | Discovery/selection -> source binding -> initial import -> canonical authorized API |
| QMF-04 | QMF-04 source requirement | Exact amount/currency/date/provenance and current/available/credit/null balance semantics |
| QMF-05 | QMF-05 source requirement | Pagination/backfill/resume with honest fixture volume/date coverage; no invented 24-month result |
| QMF-06 | QMF-06 source requirement | Callback/job/page/webhook replay, crash and uncertain mutation do not duplicate effects |
| QMF-07 | QMF-07 source requirement | Available pending/posted/correction/removal cases preserve identity and decisions; distinguish fixture-only coverage |
| QMF-08 | QMF-08 source requirement | Actor/tenant/Profile/subset/source/admin/stale callback and consent-loss negatives, including real non-bypass RLS |
| QMF-09 | QMF-09 source requirement | Supported expiry/cancel/repair/disconnect/revoke, preserved history and no silent origin substitution |
| QMF-10 | QMF-10 source requirement | Provider/enrichment outage preserves permitted local history with qualified freshness |
| QMF-11 | QMF-11 source requirement | ADR-020 confirmation protected; independent FinGoal path, no MX Enrichment activation |
| QMF-12 | QMF-12 source requirement | Same-account/origin overlap deduplicated only with verified continuity evidence |
| QMF-13 | QMF-13 source requirement | Actual login -> Connector -> selection -> import -> our API/UI history/balance/status -> repeat login, each upstream |
| QMF-14 | QMF-14 source requirement | Supported actual Sandbox notification + signature/replay/inbox/worker; revoked queued work cannot persist |
| QMF-15 | QMF-15 source requirement | No tokens/private payload or unnecessary identifiers in logs/traces/reports/screenshots; source scan |
| QMF-16 | QMF-16 source requirement | Mock/old-client and real nonempty migration/RLS/protected-restore regressions retain IDs/Money/history |
| QMF-17 | QMF-17 source requirement | Separate actual fallback proof within one new connect attempt; not relinking or two independent successful tests |
| QMF-18 | QMF-18 source requirement | Journaled owned session/Profile/Connection cleanup, explicit unknown outcomes; no foreign records touched |
| PROV-01 | Per-origin capability and outcome matrix | Keep actual owned Sandbox origin/config/products/rights/budgets and supported operations separate for direct Plaid, Quiltt-Plaid, MX and Finicity; unknown/PROD/paid-unapproved fails closed. |

Acceptance requires source-bound actual results, existing financial/access/consent invariants, appropriate real PostgreSQL/broker/identity/browser evidence, migration/recovery when state changes, and updated API/client/report/manifest. Test fixtures never establish hosted provider support. Missing evidence remains not_run/blocked; exceptions require their actual authorized disposition.

## Deliverables, exclusions and documentation

Deliver reviewed source/tests and required contracts/runbooks in existing paths,
plus `reports/P2-30_REPORT.md` when work starts. The report may be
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

Traceability: USR-05, USR-07, USR-18.

Record per-upstream actual hosted evidence for USR-05/06/07/18 and explicit unsupported/blocked actions; consumer story acceptance cannot substitute for missing Sandbox proof. No real banking or credentials in reports.

Record applicable `STORY-xx-ACn` IDs and actual source-bound evidence in the task report. This planning amendment does not mark a test passed, change task status/dependencies, reopen closed tasks or change P2-11/P2-14.
