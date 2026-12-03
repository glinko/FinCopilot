# CR-0001 — foundational gate closure

Status: **closed**. Decision date: 2026-12-03.

## Maintainer decision and accepted revision

The maintainer explicitly accepted the P0-07 review handoff and instructed:
«Пронимаю. Закрывай p0-07 и cr0001». This record transcribes that decision;
it is not acceptance by the implementing agent. The decision accepts P0-07's
CR-remediated financial domain and explicitly closes the foundational CR gate.

Accepted source: branch `cr-0001/p0-07`, base commit
`0ed9df8591a9ec47ffd9f6ebe20eb9126ce5238c` plus the sealed 269-file implementation
snapshot, manifest digest SHA-256
`ae5f1a0b7efd10014c37079e4282d3ece1e5cf9cce8a5a6b19f4dde6d9cb849b`.
The implementation was uncommitted at submission; the base commit alone does not
identify it. Immutable source manifest/archive, receipt, Git patches, test logs and
runtime audit are preserved on the control host in `fincopilot-cr0001-p007` and on
the VM in `deployment-records/cr0001-p007-review`. Acceptance metadata is appended
separately; those historical review artifacts are not rewritten.

## Closure evidence

| Required condition | Evidence / disposition |
|---|---|
| Approved scope, tenant architecture and requirements | [Plan approval and decision history](CR-0001_APPROVAL.md), [reconciliation](reports/CR-0001_RECONCILIATION.md), accepted [ADR-014](../../decisions/ADR-014-tenancy.md) |
| Independently accepted prerequisite remediation | P0-03/04/05/06 decisions and exact snapshot digests in the approval record |
| Tenant-aware financial schema, API, writers and source permissions | [P0-07 implementation report](reports/P0-07_CR-0001_REMEDIATION.md), sealed source above; immutable predecessor migrations/domain retained |
| Original financial invariants and applicable tenant regression | 231 aggregate checks (150 backend units, 41 safety, 40 web); 57 current DB + 1 clean-install + 1 recovery execution; all passed in isolated resources |
| Migration, recovery and nonempty historical ledger | Protected synthetic dump/restore at0006, restored0007 upgrade and rerun; IDs/history/nulls/exact USD/EUR totals and RLS preserved; original source DB unchanged |
| Browser and hosted identity/financial integration | 6 Chromium scenarios plus actual isolated Keycloak/BFF financial reads, exact large Money, user classification, cross-tenant/admin denial, revocation and session lifecycle passed |
| Documentation and downstream scope | Updated domain/API/security/migration/client docs and original/WL evidence table in P0-07 report; future task requirements remain assigned to their existing IDs |
| Independent P0-07 acceptance and explicit closure | Maintainer decision quoted above against this preserved review submission; no unresolved critical foundational gap recorded |

These are the checks from the accepted implementation run, not newly executed tests
or a claim of hosted CI, provider certification or full Phase 0 completion.

## Durable state and handoff

P0-07 transitions `review` → `completed`; P0-01–07 are accepted (7/16, 43.75%).
No 50%/75% planning milestone or Phase 0 closure is reached. Phase 1 remains
specified but unreconciled, without an approved pack; Phases 2/3 are provisional,
4–8 conceptual. Existing downstream planning proposals remain proposals.

The temporary CR dispatch freeze is lifted. Normal single-task selection and
independent review rules resume. P0-08 remains `pending`, eligible for prerequisite
and interface verification on a new implementation/continuation invocation; it is
not started by this closure. WL-21 and later task-owned checks are not retroactively
claimed as implemented. P0-11/14 security/CI and P0-16 final acceptance retain their
own gates.

Shared development cutover is separate: no live migration, backfill, deployment,
image replacement, snapshot or new GitHub push is performed by this decision.
The [cutover proposal](../../infrastructure/CR0001_CUTOVER_PLAN.md) still needs
specific approval and execution-time safety/capacity checks. The shared DB remains
at original `p007_0004`; 4 GiB RAM / 20 GiB disk and private access are unchanged;
ongoing backups remain owner-deferred. Synthetic recovery evidence is not a backup
of the shared database or permission to cut it over.

Tenant membership, workspace/source permissions and consent remain independent;
no implicit financial administrator access or cross-tenant financial links.
Preserve explicit tenant/provider namespaces, fail-closed authorization, exact
Money/history and read-only banking scope. Root AGENTS retains these invariants.

## Documentation lifecycle

Updated AGENTS, README, ROADMAP, phase README/manifest, current P0-07 report,
approval history and reconciliation linkage for this authorized acceptance.
Implementation code, migrations, original reports and immutable receipts are
unchanged. This document records both decisions and the scope limits; it does not
approve optional product proposals, future phases or the shared cutover plan.
