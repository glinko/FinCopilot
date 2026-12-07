# Roadmap current-phase correction

Status: in_progress; bounded portal correction explicitly requested after P1-12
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

Pending actual native regression, committed projection and deployed-reader checks.
