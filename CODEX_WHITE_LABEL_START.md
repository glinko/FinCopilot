# Codex entry point — CR-0001 at P0-07

Copy the following prompt into Codex after adding the new documents to the current repository. Use the current checkout, not a fresh reconstruction from old archives.

## Initial prompt

> Reconcile CR-0001 (White-label readiness and tenant isolation) with the current repository. Read AGENTS.md, WHITE_LABEL_CHANGE_REQUEST.md, all documents linked by that change request, and the current Phase 0 manifest, specifications, ADRs, reports and applicable execution/planning/security instructions. We are reportedly at P0-07; verify the actual state. Do not assume previous tasks are complete or overwrite existing work. Install the durable change gate described below in AGENTS.md if the working tree can be safely edited, then perform a documentation-only, evidence-based audit of P0-01 through P0-16. Identify which completed tasks need targeted reopening, which only need regression validation, and which should be reused unchanged. Inspect current migrations, tenant/workspace/identity contracts, permissions, frontend, test evidence and worker context. Produce the CR-0001 reconciliation report, migration and recovery plan, exact proposed task/manifest changes, updated requirement proposal, and ordered reviewable implementation sequence. Preserve all prior evidence. Do not implement code, change live data, modify infrastructure, or reset task statuses in this run. Stop with the plan and request maintainer approval. Do not advance P0-07 or its affected dependents while this gate is open.

## Persistent integration into the live AGENTS.md

Merge the following rule near the universal entry point and add a link in the documentation map. Do not replace the live AGENTS.md with an earlier snapshot; preserve later edits and existing instructions. Keep the root instructions within the agent's applicable instruction-loading budget; link the detailed protocol rather than embedding it. If an applicable local AGENTS instruction conflicts, report and reconcile before changes. If write access is unavailable, provide the exact patch for maintainer application and stop affected implementation.

```markdown
### Active architecture change gate — CR-0001
Before selecting or resuming any task affected by tenant isolation, read
`WHITE_LABEL_CHANGE_REQUEST.md` and
`docs/implementation/phase-00/WHITE_LABEL_RECONCILIATION_PROTOCOL.md`.
Verify the current CR decision, scope and acceptance evidence in
`docs/implementation/phase-00/reports/CR-0001_RECONCILIATION.md`.
Until the reconciliation plan is explicitly approved, audit and report only;
do not advance P0-07 or dispatch affected dependent work. After approval,
select only authorized eligible remediation or P0-07 under the existing
single-task and independent-review protocol. Preserve prior reports and live
manifest states; reopen only evidence-invalidated tasks with authorization.
Tenant membership is not financial access; tenant boundaries, workspace
permissions and consent are independent. No cross-tenant financial links or
implicit administrator access. All future implementation must preserve the
approved tenant contract and the read-only baseline. Close the gate only on
recorded independent P0-07 acceptance and maintainer/authorized reviewer
closure; retain the accepted architectural invariants after closure.
```

The gate is a durable project rule; a generic `Continue development.` must not bypass it. Integrate the approved ADR/architecture link after reconciliation, and keep the ongoing tenant invariants in AGENTS after gate closure. The report path above may be adapted to the live repository convention; keep references synchronized.

## Subsequent runs

Once the maintainer approves the specific plan revision, a separate invocation can authorize integration of the approved specification/manifest changes and individual remediation. Suggested prompt:

> Apply the approved CR-0001 reconciliation plan at the recorded revision. Integrate approved documentation and manifest changes without resetting existing evidence. Follow AGENTS.md and the active change gate. Execute only the next authorized eligible remediation task (or P0-07 if prerequisites are accepted). Run applicable regression, financial integrity and tenant isolation tests, update reports and stop at independent review. Do not advance dependent tasks or change external infrastructure.

If no approved plan exists or its evidence is stale, stop and report. If prerequisites are approved and current, normal `Continue development.` may select the next eligible task under the gate. A later independent review and explicit recorded closure is required before regular dependent dispatch resumes. Never treat a generated report as approval.
