# P2-21 — Event consumers, invalidation and rebuild

## Status, scope and ownership

Status: in_progress. Explicit maintainer assignment after accepting P2-19.
Branch:codex/p2-21-event-rebuild; worktree:
C:/Users/admin/.codex/worktrees/p221-events/FinCopilot. Base22a4a51a36e7eb0e54b033233166198ce0165bc3; clean initial status. Parent P2-19 source/history,
main and original dirty checkout are preserved. No push/merge/deployment/phase
acceptance or infrastructure change. Load/1M remains maintainer-deferred.

Root coordinates contracts, migrations, shared source/schema/harness files,
reports/manifest and source-bound validation. Contracts, tests and authority
agents first performed disjoint read-only audits. Implementation ownership is
assigned explicitly before shared changes; heavy native checks stay serialized.

## Audit, reconciliation and baseline

Read effective agent/advisory/step/execution/documentation/planning policies,
mission, roadmap, current phase/reconciliation/task/matrix/story scope, dependency
reports and actual event/analytics/recurrence/insight/privacy code. Foundation
CR-0001 remains closed; tenant/source/consent independence remains mandatory.

Reuse: existing transactional reference-only outbox, fenced claims/leases and
receipt worker; current canonical Python calculators, protected recurring/insight
stores, query-first Owner/recipient cache validation, actual staff authority,
privacy suppression and recovery. No active financial cache currently exists.

Gaps: receipt completion does not calculate metrics; missing dirty generations,
derived-input event hooks, bounded maintenance/reconciliation and actual background
recurrence/insight integration. Revocation/deletion events can be suppressed by the
old proof contract, so immediate invalidation must be atomic in their mutations.
Date corrections require both old/new periods; conservative workspace-wide
invalidation avoids putting financial dates in broker payloads. Output refreshes
must not endlessly dirty their own input generation.

P2-49's full brand/policy/preset publication is absent, not an automatic sequencing
block. Actual tenant/settings/member/presentation-rollout versions can be wired
now; future publication emitter integration remains explicit, never fake L1 proof.
An independently authorized service-context delegation needs the bounded decision
in [ADR-028](../../../decisions/ADR-028-sandbox-analytics-job-authority.md), currently
proposed. Independent metadata/human-context work remains authorized.

Actual Windows baseline, current API/domain PYTHONPATH and existing Python3.12:
`python -m pytest -q tests/backend/unit/test_domain_events.py tests/backend/unit/test_worker.py tests/backend/unit/test_analytics_scope_contracts.py tests/backend/unit/test_recurring_series_invariants.py tests/backend/unit/test_insight_rules.py`:
exit0,94 passed in6.72s. This is not database/broker, future implementation or load
evidence. Existing worker-task390 profile omits `test_domain_events.py`; final
inventory must explicitly include event/transport and new rebuild cases.

## Implementation plan

1. Record actual P2-19 maintainer acceptance without rewriting its verified source.
2. Add atomic metadata generations/dirty scopes for current source, decisions,
   coverage/planning, grant/staff and configuration/lifecycle changes. Preserve
   global user presentation choice. Use additive migrations after p219_0044;
   all46 existing sealed bodies remain immutable. Root serializes numbering.
3. Integrate durable current-state notices, bounded reconciliation and actual
   protected recurrence/insight refresh, using existing exact engines. Add no
   raw/financial broker payload, generic callback or Owner impersonation.
4. Implement the separate limited service authority only after ADR-028's real
   decision; retain original receipt-role financial denial. No staff/recipient
   background expansion or provider/paid/runtime activation.
5. Test observable dirty/rebuild/publication effects plus independent current
   exact money/full-recompute agreement, duplicate/order/restart, old/new dates,
   source correction/removal, protected choices, ready coverage and revocation
   races. Include clean/upgrade/protected restore with quarantine before serving.
6. Run relevant full scoped regressions and source/secret/contract checks, update
   documentation/manifest/progress and close only with actual current evidence.

## Contracts, privacy and rollback assessment

No financial formula, source fact, automatic confirmation, external provider or
numeric freshness default changes. New metadata/authority must join existing
export/erase/reset/restore lifecycle. Restore quarantine runs even if external
journal head matches. Full rollback/forward-fix depends on final additive objects;
never reset a non-demo database or rewrite applied history. No schema is claimed
implemented or verified yet.

## Documentation impact assessment

| Trigger | Action / paths | State |
|---|---|---|
| Explicit preceding acceptance | P2-19 report/public source metadata | Recorded actual maintainer acceptance at base22a4a51 |
| Durable event/rebuild contract | DOMAIN_EVENTS, ANALYTICS_SCOPE_AND_EVIDENCE, new focused rebuild contract | Required in this task |
| Service authority | ADR-028, access/consent/threat/privacy and worker docs | Proposed decision; no affected implementation yet |
| Metadata stores/recovery | Schema/lifecycle/restore docs and actual migration evidence | Required with implementation |
| Closure and developer commands | This report/evidence, manifest, README/ROADMAP/phase README/progress | Pending current verification |

## Rolling-wave planning assessment

Current approved Phase2 has22closed/27pending/3partial out of52 listed steps.
Projected after this one completed step:23closed/26pending/3partial; not current
completion. Mandatory denominator/percentage remains unapproved/null. No mandatory
50/75% milestone is inferred from listed counts. Broad Phase3 authoring and load/1M
remain deferred; existing PLAN-04-001 records the missing downstream specification
proposal. No next-phase execution or new task graph is authorized. Assess new
generation/service interfaces for later P2-22/24/49/51 without implementing them.

## Required evidence / current checkpoint

F2-018/019/021/035/044/045/046/053, HIST-02, RECIP-02, OCC-01 and scoped TA-18 L1;
USR-07/09/12 and OPD-25 lifecycle criteria. No requirement is marked passed by an
agent summary or by comparing two no-op fresh reads. Current state: audit/baseline
and concrete bounded delegation proposal; implementation/native proof pending.

## Current independent implementation checkpoint

Migration45 and current-Owner wrappers/coordinator are implemented, pending native
verification. Private FORCE-RLS workspace/configuration generations invalidate
actual input mutations atomically; old/new scope union, binding-only readiness,
run/connection scope resolution and explicit manual command receipts participate.
Automatic recurring/insight outputs do not dirty their own input generation.
The original fixed event consumer remains unchanged; a closed wrapper records
opaque current notices after its delivery checks. The transport role gets no
financial table access. All46 previously sealed migration bodies are unchanged.

Owner rebuilds use the existing insight/recurring producers under one savepoint.
Exact query/policy/clock-bound checkpoints are current-authorized, generation-CAS
fenced and metadata-only; duplicates do not deliver a captured financial response.
The final fresh completion locks selected metadata epochs, rechecks the digest
and publishes only after current derived effects. Root reviewed the coordinator;
its author does not supply independent-review evidence for their own code.

Restore rotates the private epoch and clears completions/notices even with an
unchanged external suppression head. A restored timestamp cutoff refuses old
event notice repinning. Existing suppression replay and staff quarantine remain.
Bounded erase removes scoped completions/notices even for a workspace with no
transactions; export includes only the requester's completion ID/time and selected
workspace, not private hashes, other workspaces or worker metadata. Real lifecycle
evidence is still pending; source inspection alone does not mark these checks passed.

Three agents coordinated disjoint authority, coordinator and test files. The
contracts agent independently reviewed migration45/invalidation/restore code and
reported no blocking defect after scope/CAS fixes; their coordinator read-through
is explicitly self-review. Root additionally found the empty-workspace privacy
erasure gap and required the bounded wrapper before native verification.

Actual local current checks (Windows Python3.12, explicit current API/domain path):

- `python -m pytest -q tests/backend/unit/test_analytics_rebuild.py`: exit0,
  35passed/2.68s.
- `python -m pytest --collect-only -q tests/backend/integration/test_analytics_rebuild.py`:
  exit0,17collected/1.53s at that checkpoint; this is collection, not PG execution.
- `python -m pytest -q tests/repository/test_ci_pytest_evidence.py tests/repository/test_pytest_evidence_export.py`:
  exit0,31passed/105subtests/2.68s before the new rebuild diagnostic profile.
- Authority-owned Python files: source-resolved MyPy and Ruff/check/format passed;
  root-owned harness Ruff passed; one formatting finding was corrected. These
  checks are not the final integrated Python/native evidence.

The strict scoped harness now retains the formerly omitted12 DB/7 broker domain
event cases. New rebuild cases and their exact inventory are being added; a
`backend-rebuilds` diagnostic receipt cannot replace the complete task profile.

ADR-028 remains proposed and the actual asynchronous maintainer question remains
pending. Read-only bridge audit identified why this is a real new authority:
canonical definer collectors need job-bound argument guards in addition to RLS;
raw subject resolution must never trust Owner/tenant hint fields; automatic
history needs separate executor provenance. None of that service role/context
is implemented or implicitly approved. No autonomous background discovery or full
P2-21 completion is claimed by this independent metadata/Owner checkpoint.

Integrated local pre-native checkpoint: exact rebuild collection is19, backend
scoped inventory309 and worker scoped inventory428; the19 actual collected names
equal the closed evidence inventory. All46 sealed predecessor bodies retain
their normalized SHA256. Current harness/export negative checks pass33tests and
109subtests/3.90s; new lifecycle diagnostics cannot substitute for full task proof.
Current coordinator/invalidation MyPy passes2source files; relevant changed files
pass Ruff and formatting. Repository syntax/hygiene scan exits0 with no errors.

`python -m pytest -q tests/backend/unit` on Windows exits1:1669passed,
11skipped,2failed/173.28s. The two actual failures require Linux `os.O_NOFOLLOW`
and `fcntl` (`test_portal_content`/`test_progress_snapshot`), outside this step's
implementation. No assertion/platform guard was weakened; run the complete
current suite on the established Linux test host. These results are not a green
full unit receipt and the platform skips are not passing evidence.

Native diagnostic r1 at13b95c1 exited1/268.79s before implementation checks:
root's new `rebuilds` profile was passed literally as the test-schema selector,
whose actual fixture accepts only current/clean/recovery. Fixed the harness to
map this diagnostic to current while retaining distinct exact backend-rebuilds
evidence. Both optional restricted-role startup branches include it. The contracts
agent independently reviewed the remaining plumbing without finding another
defect. Original failed source/log/status remain private; no passing receipt was
exported. SQL deadlines, assertions and evidence inventories were not weakened.

## Current native evidence — independent authorized slice

Frozen Linux source:b78bfd8d1fffe20db1818c188473b04f92555edf.
Source digest:10d6268f8f373e0ad758eaffddd20d9d8efffd8230a4de0cd5813498ba979b46.
Existing dev host only; fresh nonce-owned synthetic PostgreSQL/Redis resources,
restricted app/worker logins, pinned Docker/Python3.12 source and locks. No live
environment file, hosted bank data, deployment or infrastructure resize. Tests
stay serialized by the established backend verification lock.

| Actual command | Exit / observed result |
|---|---|
| `python scripts/verify-backend.py --isolated-only --rebuild-checks --evidence-dir <private-dir>` | 0; exact19cases,0skips,142.54s pytest /192.87s harness; fresh strict source-bound receipt verified |
| `python scripts/ci-check.py python` | 0/144.89s;1682units passed/107.23s,0skips; MyPy197files; Ruff;300formatted files checked with93 unchanged debt files;46 sealed bodies unchanged; repository172/proxmox22/infrastructure26 unittest cases passed |

The Linux run resolves the actual Windows-only O_NOFOLLOW/fcntl failures without
changing assertions or treating skips as success. Private r2 status and strict
`backend-rebuilds` XML/receipt retain the actual source binding and counters;
private raw diagnostics are not copied into the repository. Strict receipt XML
SHA256:b613baa5f8b7a32ffbf39c0998816bcd942dc8a7ed83e0cee2795317f730d5bd.
Inventory SHA256:73fc0c8f73e5072c2c5167ba4173c84817f410159ee0e3705c24f45db2f3a00d.

The19 actual scenarios verify persisted ready recurring-price insights against
independent6000/7500/1500USD minor-unit expectations and canonical recomputation;
correction/removal and both affected date windows; protected category/series
override/dismissal; actual late-write rollback and observed database revocation
blocking; partial/stale history and clock-policy conflict; one pending-to-posted
settlement; recipient15000-minor deduplication/eight-field minimization/revoke;
staff source-right withdrawal; restricted-role duplicate notices; equal-head
restore/cutoff; actual empty-workspace erase and minimized encrypted export.

Full scoped worker/regression, clean/upgrade/protected restore and actual OIDC
are now running on this same frozen source; they are not yet marked passed.
ADR-028 remains pending, so even passing these independent checks does not prove
an autonomous financial worker or establish complete P2-21/phase acceptance.

R3 test-only extension: review found that the19-case proof did not directly toggle
current tenant settings/operator availability and assert the new hook linkage.
The existing metadata case now exercises actual guarded tenant_settings
INSERT/UPDATE and the existing presentation availability writer, rejects prior
completed requests and preserves separate principal CLASSIC/MODERN choices and
their revisions/timestamps across disable/reenable. It restores the test's
global rollout state in finally. The closed19identities are unchanged. No runtime,
migration, financial engine, schema or test-harness code changed from b78bfd8;
new assertions require a fresh r3 diagnostic rather than being attributed to r2.
This verifies current controls only, not future P2-49 publication producers.
