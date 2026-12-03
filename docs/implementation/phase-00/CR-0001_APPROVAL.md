# CR-0001 — approved scope and execution authority

Maintainer decision on2026-12-02: «Подтверждаю. Продолжай» in direct response to
the revision0.1 reconciliation handoff. Accepted plan report SHA256:
`961d134e9d111add510fef00438f12856aa5c3b8fa9c441fd436902497a69d0c`;
227-file audit manifest:
`8b4c471d8daa625750d2c2a0a10e06743448eb630dad06447667e7a03c15d621`.
Immutable original report/manifest/archive and index/worktree patches remain in
the control host's private `fincopilot-cr0001` checkpoint. The in-repo audit remains
historical; this record supplies its subsequently received approval.

The approval adopts CR-D01–08 as the foundational scope: shared-DB explicit tenants,
global issuer/subject identity, independent tenant/workspace/consent permissions,
no financial admin bypass or cross-tenant links, targeted existing-task remediation,
additive migrations and safe brand/configuration seams. See
[ADR-014](../../decisions/ADR-014-tenancy.md) and the
[reconciliation](reports/CR-0001_RECONCILIATION.md). No historical task or ADR is
silently reaccepted for new implementation merely by approving this scope.

This invocation authorizes approved documentation/graph integration and **one**
implementation task: P0-03 tenant foundation. Reopen only that task now; P0-04–06
retain original-scope historical acceptance until separately selected. Park
P0-07 as blocked with a linked recovery report. P0-08 remains pending/gated.
Preserve all prior reports, applied migrations and financial invariants.

New source/migrations can be tested on owned isolated synthetic resources. No
partial tenant stack is deployed or migrated into the shared development DB.
CR-D06 recovery/cutover conditions remain enforceable: approve the concrete protected
snapshot/restore procedure, prove recovery and obtain independent integrated
P0-07 acceptance before the shared DB cutover. The earlier ongoing-backup deferral
is not replaced with an automatic backup service. Keep4GiB/20GiB/private access.

No custom domains, external infrastructure, partner SSO, paid/live provider calls,
customer data, lending, payments, automatic phase transition or product launch.
CR gate closure requires separate recorded independent P0-07 acceptance and
maintainer/authorized reviewer closure. Plan approval is not gate closure.

Approved remediation queue: P0-03 → P0-04 → P0-05 → P0-06 → P0-07. Each task stops
for independent acceptance before the next invocation selects and authorizes the
next reopening. Historical completed flags do not waive revised CR requirements.
At the initial submission P0-03 was in review, without self-acceptance; its subsequent maintainer decision is recorded below.


P0-03 remediation independently accepted by maintainer «Все ок. Продолжай» against
239-file digest311109593d291b6eba278d25e7ddf2bd21b968b959259787ca8142b63497bfbb.
This new invocation selects/reopens P0-04 only. Full CR closure and partial-deployment
restriction remain unchanged.

P0-04 remediation is now submitted for independent review with its separate
[report](reports/P0-04_CR-0001_REMEDIATION.md) and external source receipt. It is not
self-accepted. Only a later independent decision and new invocation may select05.

P0-04 remediation accepted by maintainer «Все ок. Продолжай» against251-file
digest `c7d1cffb66f46f0640656a30b04e0e26191d2568466a6b9dfffeb1679d891b21`.
This invocation selects/reopens P0-05 only; no partial tenant deployment or CR closure.

P0-05 remediation is now submitted for independent review with its own
[report](reports/P0-05_CR-0001_REMEDIATION.md) and external256-file receipt. This is
not self-acceptance or gate closure.06 requires a later decision/new invocation.

P0-05 remediation accepted by maintainer «Все ок. Продолжай» against256-file
digest `f42c1f0c711b90af6bf39cbbf2c1abc687b894959bf1ed3f4d9e20f48c4906e9`.
This invocation selects/reopens P0-06 only;07 blocked,08 gated. No partial cutover.

P0-06 remediation is submitted for independent review with its own report and
261-file external source receipt. It is not self-accepted;07 remains blocked and
08 gated until subsequent independent decisions. No shared cutover or CR closure.

Maintainer accepted P0-06 with «Все ок. Едем дальше» against261-file digest
`f84c58ed90f2ff657c6ff7f9fb003e41c71af012b004809a7a15c364c4a3a307`.
This invocation resumes P0-07 only after verified03/06 dependencies. Source/test
remediation is authorized; shared cutover, protected snapshot/restore approval,
independent07 acceptance and explicit CR closure remain separate gates.

P0-07 tenant-aware implementation is submitted for independent critical review,
with its current report and separate269-file source receipt. All original financial
assertions run current0007; actual isolated recovery and hosted financial tests
are recorded. This is not self-acceptance, shared deployment or CR closure.08 stays
pending until independent07 acceptance plus explicit authorized gate closure.

## P0-07 acceptance and explicit CR closure — 2026-12-03

Maintainer: «Пронимаю. Закрывай p0-07 и cr0001», accepting the preceding review
handoff against the unchanged 269-file snapshot digest
`ae5f1a0b7efd10014c37079e4282d3ece1e5cf9cce8a5a6b19f4dde6d9cb849b` (branch `cr-0001/p0-07`, base `0ed9df8591a9ec47ffd9f6ebe20eb9126ce5238c`).
P0-07 is `completed`; CR-0001's foundational dispatch gate is **closed**.
See [closure evidence and scope](CR-0001_CLOSURE.md). Earlier approval/submission
entries above remain historical. Normal eligible task selection resumes on a new
invocation; P0-08 is pending, not started. Shared cutover remains separately gated.
