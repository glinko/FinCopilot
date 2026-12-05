# Phase 0 — Implementation Pack

Version 0.1 | English | Proposed task specifications, not completed implementation.

## Installation and source of truth

Extract the archive at the existing Financial Copilot repository root, preserving `docs/implementation/`. Do not overwrite existing implementation documents without reviewing differences. Existing PROJECT_VISION.md and docs/phases/PHASE_00_FOUNDATION.md are intentionally not duplicated in this pack.

Prepared against Phase 0 version 0.1 (source file SHA-256 `f7f6d0739851b68cb7892672894353dec55d1721ef1d36ee77eaddb67976207d`). The actual GitHub repository and runtime were not inspected or tested during document creation. Reconcile each task with the current code and accepted ADRs before implementation. This pack refines the phase plan; it does not supersede financial or security requirements.

## How to execute a task

Read [Execution Protocol](../EXECUTION_PROTOCOL.md), [Task Template](../TASK_TEMPLATE.md), [Report Template](../IMPLEMENTATION_REPORT_TEMPLATE.md) and [implementation.yaml](implementation.yaml). Start with P0-01 unless prior work is verified and accepted. Keep one task per reviewable change set. Store reports under `reports/` (created when first needed). All manifest tasks are initially pending because no repository implementation evidence has been verified.

Default invocation to Codex:

```text
Continue development.
```

Root `AGENTS.md` and Section 7 of the shared execution protocol define automatic phase/task discovery, safe continuation and the single-task review boundary. For a specific assignment use `Implement <TASK-ID>.` The first eligible task in a fresh approved Phase 0 pack is P0-01; this is a selection result, not a hardcoded starting instruction. Reports and accepted prerequisites determine subsequent selection.

## Task map

| ID | Specification | Acceptance dependencies | Start dependencies |
|---|---|---|---|
| P0-01 | [Repository Initialization](P0-01_REPOSITORY.md) | None | None |
| P0-02 | [Development Infrastructure](P0-02_INFRASTRUCTURE.md) | P0-01 | P0-01 |
| P0-03 | [Backend Foundation](P0-03_BACKEND.md) | P0-01, P0-02 | P0-01, P0-02 |
| P0-04 | [Frontend Foundation](P0-04_FRONTEND.md) | P0-01 | P0-01 |
| P0-05 | [Identity & Authentication](P0-05_IDENTITY.md) | P0-02, P0-03, P0-04 | P0-02, P0-03, P0-04 |
| P0-06 | [Workspace Management](P0-06_WORKSPACES.md) | P0-05 | P0-05 |
| P0-07 | [Financial Domain Model](P0-07_FINANCIAL_DOMAIN.md) | P0-03, P0-06 | P0-03, P0-06 |
| P0-08 | [Provider Abstraction](P0-08_PROVIDER_ABSTRACTION.md) | P0-07 | P0-07 |
| P0-09 | [Provider Feasibility](P0-09_PROVIDER_FEASIBILITY.md) | P0-01, P0-08 | P0-01 |
| P0-10 | [Synthetic Data Engine](P0-10_SYNTHETIC_DATA.md) | P0-07, P0-08 | P0-07, P0-08 |
| P0-11 | [Security Foundation](P0-11_SECURITY.md) | P0-01, P0-02, P0-05, P0-06, P0-07, P0-08, P0-12, P0-13 | P0-01 |
| P0-12 | [Background Workers](P0-12_BACKGROUND_WORKERS.md) | P0-02, P0-03 | P0-02, P0-03 |
| P0-13 | [Observability](P0-13_OBSERVABILITY.md) | P0-03, P0-12 | P0-03, P0-12 |
| P0-14 | [CI/CD Pipeline](P0-14_CI_CD.md) | P0-01, P0-02, P0-03, P0-04, P0-05, P0-06, P0-07, P0-08, P0-10, P0-11, P0-12, P0-13 | P0-01 |
| P0-15 | [Integration & Demo](P0-15_INTEGRATION_DEMO.md) | P0-02, P0-03, P0-04, P0-05, P0-06, P0-07, P0-08, P0-09, P0-10, P0-11, P0-12, P0-13, P0-14 | P0-02, P0-03, P0-04 |
| P0-16 | [Phase Completion Review](P0-16_COMPLETION_REVIEW.md) | P0-15 | P0-15 |

## Execution sequence

```mermaid
flowchart TD
    A[P0-01 Repository] --> B[P0-02 Infrastructure]
    A --> C[P0-04 Frontend]
    A -. early research .-> I[P0-09 Feasibility]
    A -. early threat model .-> K[P0-11 Security]
    A -. initial pipeline .-> N[P0-14 CI]
    B --> D[P0-03 Backend]
    B --> E[P0-05 Identity]
    C --> E
    D --> E
    E --> F[P0-06 Workspaces]
    D --> G[P0-07 Domain]
    F --> G
    G --> H[P0-08 Provider]
    H --> I
    G --> J[P0-10 Synthetic Data]
    H --> J
    B --> L[P0-12 Workers]
    D --> L
    D --> M[P0-13 Observability]
    L --> M
    E --> K
    G --> K
    H --> K
    L --> K
    M --> K
    K --> N
    I --> O[P0-15 Integration Demo]
    J --> O
    N --> O
    O --> P[P0-16 Review]
```

The diagram is a simplified view. The manifest defines exact acceptance dependencies; start dependencies explicitly allow early research, security and CI work. P0-09 research begins after P0-01 but contract verification follows P0-08. P0-11 and P0-14 begin early and have late acceptance dependencies. P0-15 adds integration smoke tests to the pipeline, and P0-16 verifies final CI evidence. Coordinate shared migrations, API contracts, generated clients and lockfiles before parallel work.

## Phase gate

Use Phase 0 sections 0.17 and 0.18 as the final regression and acceptance baseline. Map all original 20 tests and 25 criteria to evidence. The task documents add more detailed checks; they do not replace the phase gate. An approved external sandbox exception may allow the synthetic demo but not live bank connectivity. No production data, credentials, or customer onboarding in Phase 0.

## Decisions introduced in this pack

- Hard dependencies distinguish final acceptance from early work; no requirement for all tasks to run sequentially.
- Reviewer approval is required for completion. Agents may mark review or blocked based on actual evidence.
- All tasks start pending; no claims about existing implementation status.
- Additional negative/concurrency tests and privacy guard requirements make the original financial/security invariants verifiable. Exact code paths and library choices remain subject to repository reconciliation.

## CR-0001 current decision — 2026-12-03

P0-03/04/05/06 remediation and P0-07 financial tenant implementation are accepted.
The maintainer explicitly closed the foundational CR gate against the preserved
269-file P0-07 snapshot. See [closure evidence](CR-0001_CLOSURE.md) and
[historical decisions](CR-0001_APPROVAL.md). P0-01–07 are completed (7/16, 43.75%);
P0-08 source `da9e59c` was maintainer-accepted on2026-12-04; this branch preserves
its report as a cross-branch handoff, not a claim of integrated/deployed runtime.
P0-12 source7f7dd24 is maintainer-accepted; see the [worker report](reports/P0-12_REPORT.md).
P0-13 source422ed73 is maintainer-accepted on2026-12-04; deployment is separate.
Accepted progress is12/16 (75%); Phase1/N+2 lookahead is recorded in the
[P0-13 report](reports/P0-13_REPORT.md); Phase1 reconciliation/pack approval and
execution are still pending. The separately authorized existing review rollout
is recorded in the [publication receipt](../review-environment/P0-13_PUBLICATION_RECEIPT.md);
worker/RabbitMQ remain disabled. Future deployments retain separate approval gates.

P0-10 source53932d7 / handoff835894f was explicitly accepted by the maintainer. Its deterministic
six-persona generator, test-only truth and authenticated scoped activation/reset
passed Linux unit, real PostgreSQL current/clean/restore and pinned web checks;
see [source-bound evidence and limitations](reports/P0-10_REPORT.md). Required
P0-08 provider runtime/tests were reused locally from accepted source da9e59c.
Accepted progress is12/16; next-phase authorization is unchanged.

P0-11 was explicitly maintainer-accepted at handoff4ea4c48, application/test sourcee22ea15 and worker validation
harnessad5ee42. Actual Linux296 units, PG108+clean/recovery/restore, real broker128
and pinned web70/build passed; see [P0-11 evidence/limits](reports/P0-11_REPORT.md).
Its independent maintainer acceptance is recorded in that report. RISK-13 requires a shared broker
startup review/fix before opt-in RabbitMQ/worker enablement. Phase1 pack planning
is proposed at the actual75% milestone; no next-phase or next-task execution is authorized.

The original dependency table/diagram above is historical: P0-04 additionally
requires P0-03, and P0-12 additionally requires P0-07. The current schema1 manifest
is authoritative. IDs, prior reports and evidence remain preserved.

## P0-14 and next-phase preparation — 2026-12-04

The maintainer explicitly assigned P0-14 with coordinated CI/test/review subagents
and authorized a separate Phase1 documentation run. See the [P0-14 report](reports/P0-14_REPORT.md)
for source-bound local checks, safe metadata-publisher candidate and operational
gates. Historical Critical/High matches in both runtime images triggered a
[bounded base remediation](../../security/P0-14_CONTAINER_TRIAGE.md), subsequently
approved by the maintainer. Fresh builds/regressions passed; web scan now has
0 Critical/High, API0 Critical/82 High, so P0-14 remains blocked under the unchanged
security threshold. Partial changes/evidence are ready for review; old evidence is preserved. This assignment does not add
task acceptance or deployment authority. Hosted Actions was explicitly
deferred by the maintainer, and main protection is a verified private-plan gap.

The subsequent remaining-API run applied exact signed stable OpenSSL updates
and passed native/TLS, PG/restore, real worker and browser/build regressions.
Fresh raw API findings remain82 High with unknown version constraints, and a
distinct psycopg3.5.9 TLS copy is measured separately. See the report and
[DEC-P014-01 proposal](../../security/P0-14_ALTERNATIVE_RUNTIME_ASSESSMENT.md).
No material runtime experiment or vulnerability exception is approved; P0-14
remains blocked. Its partial source improvements are not task acceptance.

The [Phase1 draft pack](../phase-01/README.md) and
[provisional reconciliation](../../phases/PHASE_01_RECONCILIATION.md) are prepared
for planning review. All26 tasks remain pending; no approved mandatory denominator
or implementation authorization follows. Repeat the delta at accepted Phase0
closure. RISK-13 has a verified isolated cold-start source fix; shared rollout and
RabbitMQ/worker enablement remain separately gated. Actual accepted progress is
now13/16 (81.25%) after the maintainer's scoped P0-09 acceptance below.

## P0-09 scoped acceptance — 2026-12-04

The maintainer accepted the existing committed Sandbox evidence at535422e as
sufficient for Phase0 and explicitly deferred further research. See
[FOLLOWUP-P009-01 and acceptance](reports/P0-09_REPORT.md). Return to comparison,
FinGoal enrichment/business/lifecycle/webhook/refresh and costs/data-use-rights
research before affected Phase1 approval or expanded/live/paid/customer-data use.
Unverified capabilities are not passes or rights grants. P0-14 remains an
independent security blocker; Phase0 closure, Phase1 approval and deployment
retain their gates. Older counts/status paragraphs are historical checkpoints.
