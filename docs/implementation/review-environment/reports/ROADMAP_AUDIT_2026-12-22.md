# Roadmap and phase-review reconciliation — 2026-12-22

Daily documentation upkeep only. Base main
`b3e3d500a565a2204908a1f1f8d9365521b62d61`, clean isolated documentation branch
`codex/roadmap-audit-20261222`. Preserve the original checkout and the active
review branch. No development dispatch, code integration, phase acceptance,
metadata publication, app rollout or environment change by this audit.

## Establish the actual published source first

The actual deployed `read_snapshot` already returns fresh committed source
`17874afccdc18c5affae957d8b47e2073acc7070`, checkpoint P2-30, 51 completed
of 52 listed Phase 2 steps. Only P2-52 remains open, in review with no acceptance.
Generated 2026-12-22T00:44:37.230501Z; successful sync at
2026-12-22T00:44:37.614044Z. Phase 0 remains completed at 16/16; Phase 1
remains completed with 26 listed closures. Phase 1/2 mandatory denominators
and percentages remain null. This is newer than the
[previous daily projection](ROADMAP_AUDIT_2026-12-21.md).

Both healthy release markers retain `review-p225-progress-3da163c`, source
`3da163c8cd47eefe63a73f7ff9f11f9b556c669b`, released
2026-12-20T06:34:26.292308Z. Recorded schema remains p229_0070. All six
services are healthy. The original protected deployment state still records
private smoke/metrics, preserved data/security and empty worker flags; these
are historical deployment results, not tests rerun against the new review
branch. The application release contains 48 closures. Main still contains 50.

The existing metadata receipt at
`/srv/fincopilot/deployment-records/p252-17874afc-stage/receipt.json` records
source 17874afc, previous source e0c0ddb1, accepted 51 and runtime_unchanged true.
The stage retains before-progress.json and before-sync-state.json. This
identifies the preceding metadata-only publication; do not confuse it with
application deployment or another phase acceptance.

## Scoped acceptance and phase-review boundary

The inspected clean branch `codex/p2-52-completion-review` is at 17874afc,
a descendant of the previous public e0c0ddb1. The P2-30 report records explicit
maintainer acceptance against d91bb9ea on 2026-12-21, limited to observed
read-only synthetic MX/Finicity configuration, selection, canonical acquisition,
replay and managed cleanup. It retains restricted test UI and direct-worker
execution boundaries, historical failures and qualified history observations.
The decision adds no new hosted run or provider capability proof.

Original documents at commit 17874afc:

- `docs/implementation/phase-02/reports/P2-30_REPORT.md`.
- `docs/implementation/phase-02/reports/P2-52_REPORT.md`.
- `docs/implementation/phase-02/QUILTT_MX_FINICITY_SANDBOX_PLAN.md`, Phase 3 handoff.
- `docs/phases/PHASE_02_RECONCILIATION.md`, Phase 2 exit scope.

No fetched remote ref contains this local review revision. Use its recorded
Git revision/paths and this committed audit as the durable main entry point;
do not present unverified GitHub commit URLs as available publication evidence.

The accepted branch transfers remaining external evidence to Phase 3, with
original case IDs/outcomes retained: complete expected history, Finicity
interruption/resume, broader customer journeys, lifecycle, correction/removal,
event/notification, privacy, supported enrichment/overlap and same-attempt
fallback evidence. PLD-DIRECT-01 and PERF-01, including outstanding Phase 1
capacity evidence, are also receiving Phase 3 work under the exit-scope decision.
Transfers are not successful tests, new provider authority or authorization
to start Phase 3. Main's reports/specifications are not silently rewritten
to pretend that its implementation baseline already includes that integration.

P2-52 is explicitly review, review_required true and unaccepted. Its report
requires independent phase acceptance against the intended candidate and current
CI evidence. The separate CI candidate changes workflow/security-review handling
and tests, not product runtime. Its scoped synthetic exception is not image
remediation or production clearance; fresh hosted candidate proof remains
required by that report. This upkeep neither merges those controls nor
changes main's CI policy. Existing failed/missing results remain recorded.

The main manifest retains P2-30 in_progress and P2-52 pending, with 50 closures.
The public projection truthfully reflects the newer branch's 51 closures and
phase review. No new acceptance is made by this audit. Broader Phase 3 authoring
and implementation remain behind their reconciliation/approval gates.

## Verify and preserve the existing projection

Use the trusted current main exporter/model, unchanged on the inspected source,
with `python -X utf8`. Generate from a clean detached commit in the owned
worktree and call `validate_consistency()`. After excluding only generated_at,
every regenerated semantic field exactly matches the installed projection.
No text patch, timestamp refresh or metadata replacement is needed.

Verify all 88 Git-based completed-task acceptance revisions as source ancestors.
The five historical sealed Phase 0 digests retain their accepted meaning.
Validate unique task IDs, task specification paths, normal/start dependency
references and an acyclic 94-task Phase 0–2 graph. Phase 2 retains 52 tasks,
with P2-52 last and unaccepted. Public visibility [0,1,2], counting [0] and
null Phase 1/2 mandatory denominators/percentages match committed source.

- Source content digest: `08040b6d5e7a69ca731ee331f7d7a662009806b7eb9303ece62b2134cfb66755`.
- Existing live snapshot SHA256: `39d18248fb64640a6e7ab7563404fc5f1abc231bfc60b008f298ca14a8e8d977`.
- Public state: P2-30 checkpoint, 51 completed, P2-52 review, Phase 2 in_progress.
- Main state: 50 completed, P2-30 in_progress, P2-52 pending.
- Runtime source: 3da163c8, 48 closures at application release.

Preserve progress.json, sync-state.json, their retained previous valid pair,
timestamps and both runtime markers. Do not export older main over the valid
newer source. Normal TLS `/roadmap/` and `/observer` return HTTP 200 from the
existing LAN/hairpin path; this is not fresh off-LAN or authenticated-browser
evidence. No publication lock or writer is needed for read-only verification.

## Documentation impact and validation

Update README, ROADMAP, Phase 2 README and operations summaries to separate the
51-step public projection, 50-step main baseline and 48-step runtime release.
Reference immutable branch report revisions/paths and accepted exit-scope/provider handoffs without
merging implementation or replacing main manifests/acceptance records. Preserve
historical reports, receipts and the original failed/unverified evidence.

PLAN-03-001 must reconcile the newly transferred direct, performance/capacity
and Quiltt evidence before a Phase 3 pack can be approved. This records an
existing maintainer decision, not a new pack or phase authorization.
PLAN-04-001 remains proposed, broader Phase 3 authoring remains deferred, and
PLAN-P1-HISTORY-001/HIST-01–07 remain proposed. No repeated unchanged external
follow-up, schedule change or new development task is introduced.

Actual checks with project Python on Windows:

| Check | Result |
|---|---|
| Trusted UTF-8 `generate(...).validate_consistency()` and semantic equality | Exit 0; exact committed source and all live semantic fields, excluding generated_at only |
| Completed-task Git ancestry and specification/dependency graph | Exit 0; 88 Git-based closure references, 94 unique tasks and acyclic normal/start dependencies |
| Actual deployed reader, protected receipt/state and normal-TLS routes | Fresh 17874afc/P2-30/51; unaccepted P2-52 review; both markers and six services healthy; both routes 200 |
| Final deployed-reader and preservation check | Exit 0; progress/sync/release/deployment hashes and all six container IDs/images/start times unchanged |
| `git diff --check` | Exit 0 |
| `python -X utf8 scripts/check_repository.py` | Exit 0; 1606 text files, no hygiene/link/heuristic secret-pattern errors |

No application suites or external provider experiments are rerun for documentation
upkeep. Upstream tests, skips, failures and scoped transfers retain their meaning.
