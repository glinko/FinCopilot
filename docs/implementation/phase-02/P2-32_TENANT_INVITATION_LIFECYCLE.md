# P2-32 — Tenant invitation lifecycle

Status: [completed, implementer_verified](reports/P2-32_REPORT.md). Phase: 2. Criticality: critical.
Source of status: [manifest](implementation.yaml); this static specification is not completion evidence.

## Objective and functional requirements

- Create/list/resend/cancel scoped invitations and explicit verified-recipient acceptance without global user search or implicit email/domain enrollment.
- Settle expiry, quotas, delivery and identity-binding contracts first. Protect single-use capabilities; resend invalidates old tokens and acceptance rechecks issuer/current tenant authority. Synthetic delivery capture is the default; external email/paid services need their own authorization.
- Acceptance evidence: Verify wrong recipient/tenant, replay, cancellation/expiry, issuer demotion, existing/inactive membership and concurrent acceptance, token redaction and absence of automatic financial permissions.

- Use isolated captured delivery only; implement the full verified-recipient token lifecycle without external mail sending. MAIL-01 in early Phase03 configures rootnode.cv; Phase07 MAIL-02 migrates to the approved production domain.

- This is the authenticated tenant-admin membership invitation path. Public customer enrollment is P2-41; first-admin bootstrap is P2-48 with separate protected authority. Reuse primitives without exposing private admin writers to visitors.

## Context and prerequisites

Read [pack scope/gates](README.md), [provisional reconciliation](../../phases/PHASE_02_RECONCILIATION.md),
[phase specification](../../phases/PHASE_02_FINANCIAL_ANALYTICS.md),
[root instructions](../../../AGENTS.md), [execution protocol](../EXECUTION_PROTOCOL.md),
[documentation lifecycle](../DOCUMENTATION_LIFECYCLE.md) and accepted relevant ADRs.
Use the [accepted overview](../../design/mockups/README.md),
[MODERN plan](../../design/modern/IMPLEMENTATION_PLAN.md) and
[provider plan](QUILTT_MX_FINICITY_SANDBOX_PLAN.md) where relevant; illustrations/source stories do not grant scope.

Recommended dependencies: P2-31.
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

[Authoritative assignment and evidence policy](TEST_ACCEPTANCE_MATRIX.md#p2-32). All listed IDs are mandatory within their defined scope; this is a test plan, not passing evidence.

| Case | Scenario | Required result / evidence |
|---|---|---|
| TADM-TEST-04 | TADM-TEST-04 source requirement | Invitation substitution, replay, wrong recipient/tenant, expiry, canceled/replaced token, lost issuer authority and concurrent acceptance fail safely; no identity or membership enumeration |
| TADM-TEST-05 | TADM-TEST-05 source requirement | Membership/role loss serializes with in-flight requests; current session/worker/source authorization and late-response/cache invalidation hold; no automatic finance transfer/deletion |
| TADM-TEST-07 | TADM-TEST-07 source requirement | RLS and direct-writer privilege negatives run on real PostgreSQL; administration audit has actual attribution and tenant scope without tokens, financial data or broad user-security/operator events |
| TADM-TEST-08 | TADM-TEST-08 source requirement | Clean installation, supported nonempty upgrade and recovery preserve financial facts, exact currencies, IDs, consent and ownership; rollback/forward-fix is documented and verified |
| INV-01 | Captured delivery only | Create/resend/cancel/expire/accept is verified through isolated captured delivery; resend invalidates prior capability. No external email service or domain configuration is activated; MAIL-01 is later. |

Acceptance requires source-bound actual results, existing financial/access/consent invariants, appropriate real PostgreSQL/broker/identity/browser evidence, migration/recovery when state changes, and updated API/client/report/manifest. Test fixtures never establish hosted provider support. Missing evidence remains not_run/blocked; exceptions require their actual authorized disposition.

## Deliverables, exclusions and documentation

Deliver reviewed source/tests and required contracts/runbooks in existing paths,
plus `reports/P2-32_REPORT.md` when work starts. The report may be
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

Traceability: OPD-06 (draft), TAD-10 (draft).

Preserve purpose-bound, single-use scoped invitations and last-admin/current-issuer checks; customer invitations do not confer staff rights. Staff delegation uses P2-31/38 authority and cannot exceed grantor scope. No financial/consent authority follows from invitation acceptance alone.

Record applicable `STORY-xx-ACn` IDs and actual source-bound evidence in the task report. This planning amendment does not mark a test passed, change task status/dependencies, reopen closed tasks or change P2-11/P2-14.
