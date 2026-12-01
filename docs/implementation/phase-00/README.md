# Phase 0 — Implementation Pack

Version 0.1 | English | Proposed task specifications, not completed implementation.

## Installation and source of truth

Extract the archive at the existing Financial Copilot repository root, preserving `docs/implementation/`. Do not overwrite existing implementation documents without reviewing differences. Existing PROJECT_VISION.md and docs/phases/PHASE_00_FOUNDATION.md are intentionally not duplicated in this pack.

Prepared against Phase 0 version 0.1 (source file SHA-256 `f7f6d0739851b68cb7892672894353dec55d1721ef1d36ee77eaddb67976207d`). The actual GitHub repository and runtime were not inspected or tested during document creation. Reconcile each task with the current code and accepted ADRs before implementation. This pack refines the phase plan; it does not supersede financial or security requirements.

## How to execute a task

Read [Execution Protocol](../EXECUTION_PROTOCOL.md), [Task Template](../TASK_TEMPLATE.md), [Report Template](../IMPLEMENTATION_REPORT_TEMPLATE.md) and [implementation.yaml](implementation.yaml). Start with P0-01 unless prior work is verified and accepted. Keep one task per reviewable change set. Store reports under `reports/` (created when first needed). All manifest tasks are initially pending because no repository implementation evidence has been verified.

Example instruction to Codex:

```text
Implement P0-01 according to docs/implementation/phase-00/P0-01_REPOSITORY.md.
Follow docs/implementation/EXECUTION_PROTOCOL.md.
Read AGENTS.md where present, PROJECT_VISION.md, the Phase 0 specification and relevant ADRs.
Inspect the current repository, reconcile requirements and verify dependencies.
Implement only the assigned task. Run required tests, record actual results and create its report.
Document deviations and blockers. Do not mark completed without review or start the next task.
```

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
