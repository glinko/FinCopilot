# Roadmap current-phase correction

Status: completed; verified bounded portal correction explicitly requested after P1-12
acceptance. Base `aec8f28bd4e6ae501fbd75dcd82f4ecb9370c07e`, branch
`codex/roadmap-phase1-status`. Preserve both unrelated untracked transfer files.
This work does not implement P1-13 or change phase approval/denominator policy.

## Audit, baseline and plan

Inspected root AGENTS, execution/documentation/step/planning protocols, Phase1
acceptance/manifest, P1-12 report, CR-0001 closure, progress generator/model/UI,
existing publisher and operational/publication receipts. No nested instructions.
The live snapshot reads source23ea159, generated2026-12-06T20:58:26Z,
current_phase0/checkpointP0-16, Phase0 fifteen of sixteen, Phase1 not_started.
Runtime markers are healthy review-20261206-p110-23ea159; development/source and
runtime remain separate. Local source already has twelve closed Phase1 steps.

Two causes: newer acceptance metadata is local, and the exporter determines its
current phase/checkpoint only from public_pack_phases=[0]. That list deliberately
excludes the unapproved Phase1 counting denominator; the current phase should
not be derived from it. The existing roadmap timer/service is not installed;
only the three existing scan/signature/backup timers are present. Source-only
publisher tests do not prove automatic activation. Do not install infrastructure
or change schedules as part of this bounded metadata publication.

Baseline Windows targeted checks:7 passed,14 Linux-specific omissions,1 POSIX
case deselected,6 subtests. Native Linux execution of all cases is required.

Reuse schema1 and existing progress-only atomic publication. Add a curated
current phase/checkpoint, verify it against actual started manifest and completed
checkpoint/report/acceptance evidence, retain legacy-source compatibility. Keep
Phase1 percentage unknown. Test invalid/unstarted/future/unaccepted positions.
Publish a committed validated snapshot under operation then sync locks; preserve
previous files, validate with actual deployed reader, verify runtime marker/image
identities unchanged, restore snapshot on failure. No migration/DB/financial access.

## Documentation impact and planning

Update this receipt, ROADMAP_AUTOMATION current-position contract, current roadmap
notice and P1-12 maintainer confirmation. No financial/consent/provider/API/client
contract change, new dependency or infrastructure. Phase1 twelve accepted steps;
mandatory denominator still unknown. Existing Phase2/3 provisional planning and
PLAN-02-001/03-001 remain unchanged; no numerical milestone/phase acceptance.
The existing P0/security/hosted-CI follow-ups remain; this work does not mark them
passing or reopen accepted steps. Next development candidate remains P1-13.

## Verification and publication

Verified implementation `9003bd319340d230bedc93a2618a9ce3d9ae0585`.
Windows targeted checks:13 passed/14 Linux-only omissions/1 POSIX deselection,
6 subtests; the complete native Linux command
`.venv/bin/python -m pytest tests/backend/unit/test_progress_snapshot.py
 tests/repository/test_roadmap_publisher.py -q` exited0:28 passed,12 subtests,
zero omissions. This covers actual filesystem locks/ancestry, failed publication
preserving valid state, active Phase1 outside public counting inventory, rejected
unstarted phases and uncompleted/unaccepted checkpoints, legacy metadata behavior
and existing publisher trust boundaries.

Native `ci-check.py::check_format`: exit0,90 checked files/110 unchanged legacy
debt;20 immutable migrations unchanged. Ruff on changed Python files passes;
repository syntax hygiene passes608 text files. Unchanged detector/canary check
passes; Gitleaks8.30.1 new rangeaec8f28..9003bd3 exits0,zero findings. No scanner
rule, financial gate, runtime model or API/client contract changed.

Committed projection was generated/staged, then parsed using the actual deployed
API's ProgressSnapshot before promotion. First publication attempt met the live
scan operation lock and stopped without writes. A bounded retry acquired the
existing operation lock, then sync lock, preserved the previous valid pair and
atomically published only progress.json/sync-state.json.

Published2026-12-07T01:38:23.845313Z from9003bd319340d230bedc93a2618a9ce3d9ae0585.
The actual deployed API reader confirms current_phase1,checkpointP1-12,stale=false,
Phase0 sixteen scoped acceptances and Phase1 in_progress with no percentage.
Canonical HTTPS /roadmap/ returns200 with ordinary TLS verification. Six services
remain healthy; exact container IDs/images/start times and release/deployment
marker hashes are unchanged. No application restart/deployment, source-pin or
schedule change, migration, database query or provider activation occurred.

Protected previous pair and minimal receipt:
`deployment-records/roadmap-phase1-9003bd3-publication/`. Existing previous source
23ea159 is an ancestor of the published source. Publication rolls back both files
on validation failure. The correction updates the live development metadata while
the runtime remains review-20261206-p110-23ea159/p110_0018. No main merge/push or
Actions run. This does not close the original independent INFRA review item.

## Handoff

Refresh /roadmap/: Current phase01, accepted checkpointP1-12. The Phase1 narrative
records twelve verified closed steps. The numerical Phase1 percentage stays
undefined until its denominator is approved. Existing frontend maps this validated
current_phase directly to the header; no frontend application change required.
Its phase accordion still initially opens Phase0; selecting Phase1 shows the new
current-phase narrative. No claim of an authenticated browser journey is made.

Automatic main polling remains an uninstalled candidate, as already documented;
this one-off refresh does not activate it. Later acceptance updates need actual
progress publication after source integration, not only edited local documents.
The installed automation handoff must include this tested exporter revision;
using the old exporter would again conflate public task counting with active work.
Phase1 development can resume P1-13 on a fresh instruction.
