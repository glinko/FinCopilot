# CR-0001 — White-label readiness and tenant isolation

**Status:** Proposed architecture change; audit authorized by maintainer invocation, implementation subject to approved reconciliation.  
**Reported development position:** Phase 0, P0-07 (Financial Domain Model). Verify against the actual checkout.  
**Scope:** Financial Copilot; read-only financial intelligence; synthetic/sandbox environments only.  
**Revision:** 0.1 | 2026-12-02

## Purpose and decision requested

Support the first-party product and future partner-operated, co-branded, white-label and embedded offerings using one maintained product core. Introduce an enforceable organization/tenant security boundary before accepting the canonical financial model. Avoid a later retrofit of authorization, provider identity, cache keys, migrations and financial records. A tenant is not a financial workspace or an entitlement to customer data.

Approve or refine the architecture proposal after repository audit. This request does not authorize bulk reimplementation, production data access, lending, external infrastructure changes, provider purchases, or the launch of a partner product. The complete commercial white-label offering is deferred. Existing financial correctness, consent and user privacy requirements remain mandatory.

## Package contents (additive; no baseline replacements)

| Path | Responsibility |
|---|---|
| `docs/product/WHITE_LABEL_STRATEGY.md` | Product models, partner capabilities, commercial assumptions and limits |
| `docs/architecture/MULTI_TENANT_ARCHITECTURE.md` | Domain, authorization, isolation, integration and migration requirements |
| `docs/decisions/ADR-PROPOSAL-CR0001.md` | Proposed decision; assign a free ADR number after audit |
| `docs/implementation/phase-00/WHITE_LABEL_RECONCILIATION_PROTOCOL.md` | Mandatory audit, approved remediation, migration and review workflow |
| `docs/implementation/phase-00/WHITE_LABEL_TASK_AMENDMENTS.md` | Impact matrix P0-01–16; detailed acceptance additions and test catalog |
| `docs/implementation/phase-00/WHITE_LABEL_RECONCILIATION_TEMPLATE.md` | Evidence and decision record template |
| `docs/implementation/WHITE_LABEL_ROADMAP_IMPACT.md` | Phase 0–8 downstream changes and documentation update instructions |
| `CODEX_WHITE_LABEL_START.md` | Single invocation and instructions to install a persistent gate in AGENTS.md |

## Existing sources and authority

Read the live `AGENTS.md`, `PROJECT_VISION.md` (baseline v0.2, especially §§13–16), `ROADMAP.md`, Phase 0 §§0.3–0.4, 0.7–0.11, 0.13–0.18, Phase 1–3 specifications, task manifest and current reports; also read the shared Execution, Documentation Lifecycle and Phase Planning protocols. The prepared baseline is AGENTS v0.4 and the Phase 0 pack with 16 tasks and schema_version 1. The actual repository may differ. This package is a change proposal, not evidence that work is complete or that an existing design was wrong.

After approval, merge the accepted changes into the authoritative phase/task specs, ADRs and roadmap; do not leave competing requirements scattered across this packet. Keep original test IDs and historical acceptance evidence. Changes to scope, data access or financial semantics need explicit maintainer approval. A proposed ADR cannot silently supersede an accepted ADR.

## Hard gate at the current checkpoint

Do not advance P0-07 to review or acceptance, or dispatch work that depends on its unverified contract, while tenant-boundary reconciliation is unresolved. If P0-07 is already in review or completed, flag stale evidence and propose targeted reopening; do not silently accept or reset it. Preserve in-progress changes, inspect live claims and report blockers. Unrelated work remains governed by the existing one-task execution policy.

The gate closes only when the maintainer approves the reconciled scope, relevant prerequisite remediation has been independently accepted, P0-07 tenant-aware implementation and regression checks pass, and updated docs/manifest reflect the reviewed state. Audit itself is documentation-only, not a coding task. The normal `Continue development.` command resumes only after the active gate permits a specific eligible task.

## Installation

Extract the package into a separate directory, review and copy new paths into the repository. If a path already exists, merge rather than replace. Do not copy a stale manifest or reset any status. Run the prompt in `CODEX_WHITE_LABEL_START.md` against the current working tree. Record approved scope and future decisions in Git; this packet contains no executable deployment actions or credentials.

## CR-0001 approved amendment — 2026-12-02

The [maintainer-approved reconciliation0.1](docs/implementation/phase-00/CR-0001_APPROVAL.md) adopts foundational scope and integrates it into authoritative vision/Phase0–3/task specs and ADR-014. Original proposal text is retained as history. Commercial rights/features remain unapproved unless separately recorded; implementation/CR closure remain independently gated.
