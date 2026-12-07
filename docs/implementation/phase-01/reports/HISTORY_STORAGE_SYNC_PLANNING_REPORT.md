# PLAN-P1-HISTORY-001 — roadmap and development-plan integration

Status: completed for the requested documentation/roadmap integration; local
merge authorized and hosted metadata published. HIST-01–07 remain proposed
follow-ups, with material policies and implementation approval separate.
Authority: maintainer requested reading HISTORY_STORAGE_SYNC_IMPROVEMENT_PLAN.md
and updating the roadmap/development plans in this chat. Direct requests are the
primary upkeep trigger; the existing daily09:00 America/New_York check remains
additional control. The automation prompt was updated with that distinction;
schedule/status remain ACTIVE and unchanged.

## Baseline, reconciliation and scope

Source plan read in full and copied unchanged from the original checkout.
Its original baselineb106f1b is retained. During discovery, P1-15 closure was
uncommitted; no uncommitted evidence was adopted. Subsequently the other chat
committed verified closure atea2603533c51e90f4b283b061d28b200316beb33.
This isolated worktree starts there oncodex/history-storage-roadmap, preserving
the source plan, unrelated transfer files and the other chat's checkout.

P1-15 report/acceptance/receipt now identifyb106f1b,557 native units and357 actual
PG/broker cases. These are recorded step evidence, not tests rerun for this plan.
The manifest has15 completed steps;26 total listed tasks, no approved numerical
denominator. Actual deployed runtime remains8e9ca1c/schema0022 with the approved
checklist; P1-15 code/schema0023 is source-only and is not deployed by this run.

Reuse exactly the already accepted846b2fb exporter/model/UI/tests and committed
6837ec9 publication documentation in this planning source. This carries the
approved checklist into the newer source without merging/pushing main, inventing
new product code or changing the runtime. Preserve the newer P1-15 acceptance
metadata when adding visible phases/descriptions; no rollback to14 completions.

Inspected lifecycle, planning, continuation/step rules, current phase/manifest,
P1-15 report/log, source plan and relevant existing specs/contracts/traceability.
Code inspection confirms PostgreSQL transaction reads, bank-only first:25 paging
and per-page inventory checks. Provider ranges/deletions/rights, encryption,
retention, costs and cadences remain unknown or proposed; no new vendor/legal,
financial, security or infrastructure decision is accepted by this integration.

## Plan and documentation impact

Add one planning-register entry and seven HIST-01–07 sections mapped to existing
P1-03/10/12/15/19/20/21/22/25/26 specs; maintain traceability, phase reconciliation
and Phase1 planning notes. Completed steps retain their original criteria,
reports and evidence; additional work is a proposed follow-up. Pending steps
receive proposed planning input, not silently expanded mandatory acceptance.
Do not add tasks/dependency edges or modify the manifest/phase denominator.

Expose the seven proposed directions in the phase outcome and corresponding
task details/changelog of the curated public projection. Keep proposals out of
the UI's "Approved changes" cards. Publish only validated committed progress
metadata through existing locks/atomic recovery, parsed by the actual deployed
reader; retain runtime images, release markers, data and schedules.

Phase2/3 consume qualified local history/enrichment; existing PLAN-02-001/03-001
remain proposed. No numerical milestone or future-phase approval is inferred.
Privacy/rights decisions constrain only affected uses, not independent synthetic
work. The next development candidate remains P1-16 on a fresh continuation.

## Checks and publication evidence

Product implementation, provider calls, infrastructure changes and app deployment
are outside this planning run. At the initial verification checkpoint, no live
metadata had been replaced; the actual publication receipt below supersedes that
checkpoint without rewriting the original test/failure evidence.

Windows working-tree projection/publisher checks:24 passed,14 Linux-only skips,
1 POSIX case deselected,6 subtests. Repository syntax hygiene passes632 text
files; source plan is byte-identical to the supplied file (SHA256
c9f6b080d9d8b4012f3f5268ab246c421e17b43ef2b70f887703521cbf397dec).
Local links and unchanged26-task/15-completed manifest, acceptance/test receipts,
counting inventory and exact accepted checklist-file reuse checks pass.

Initial committed native check at96583a5 reports4 failed/35 passed/12 subtests:
the curated progress JSON was modified and tested locally but omitted from that
commit's explicit staging list. The checks correctly caught absent visible-phase
metadata. No live publication occurred. Stage that exact validated JSON and repeat
the native check; no assertion or product contract is weakened.

Read-only merge-tree inspection shows the newer P1-15/planning branch and the
published checklist branch share the earlier base but not each other's ancestry.
The live snapshot source8e9ca1c is not an ancestor of this planning branch. A
local merge with6837ec9 would resolve only README, ROADMAP, Phase1 README and
curated JSON conflicts using this newer checked state; accepted product files
already match. No merge was performed. AGENTS section12 requires explicit merge
authorization, and the publisher's ancestry check must not be disabled.

Final verified planning/projection revision:
`935f122699961d6d5dff2967762e2cea3e33043a`. Native Linux command in isolated
`/srv/fincopilot/history-plan-verification`:
`PYTHONPATH=apps/api/src:packages/financial-domain/src /srv/fincopilot/p015-verification/.venv/bin/python -m pytest tests/backend/unit/test_progress_snapshot.py tests/repository/test_roadmap_publisher.py -q`
exits0:39 passed,12 subtests,zero omissions. The actual deployed API model parses
the committed candidate via stdin:26 tasks,15 completed steps,7 proposed HIST
sections, null denominator/percentage. Gitleaks deltaea26035..935f122 exits0,
zero findings; unchanged canary/default detector passes. No full security-green,
provider, legal or storage-encryption verification is inferred.

The remaining publication gate is narrowly scoped: authorize a local merge of
6837ec9 (the accepted/published checklist lineage) into this isolated planning
branch, resolving the four documentation/JSON conflicts with the newer checked
planning state. No main merge/push, application rollout, provider activation or
phase/retention/denominator approval is needed or requested. Once authorized,
verify the merged source/digest and actual deployed reader, then publish only
progress.json/sync-state.json under operation→snapshot locks with protected
previous-pair recovery. Runtime images/start times and release/deployment marker
hashes must stay equal. Report actual publication evidence after that action.

Documentation impact checks pass: source plan preserved, one planning proposal,
seven proposed sections, ten existing task addenda, traceability and Phase1
specification/reconciliation/current summaries updated together. No manifest
status, task graph, hard dependency, completed report or acceptance criterion was
changed. PLAN-02-001/03-001 and source-only P1-15 limitations are retained.

## Maintainer authorization and current-source reconciliation

Maintainer replied «все подтверждаю и разрешаю» to the specific local-merge and
metadata-publication question. This authorizes the bounded integration/publication;
it does not authorize main changes, app rollout or the material HIST policies.
On resumption, the neighboring workflow had already integrated6837ec9 and
published P1-15 metadata from87107e29397b4c58d70c097f75f3b1c2ab78425d.
Use that latest published descendant as the local merge input, preserving the
live15-step checkpoint rather than reverting to the older14-step snapshot.

The authorized local merge brings in87107e2. Three README/ROADMAP/Phase1 README
conflicts retain the newer checked planning text; curated JSON merges without a
text conflict, retaining the proposed plan and prior checklist changelog. Executable inputs remain
identical to the previously verified planning revision. The newer P1-15 report's
integration/publication narrative is preserved automatically. The ancestry check
remains enforced; no main merge/push or application/provider activation occurs.

Post-merge inspection caught a duplicated public_task_phases key produced by the
automatic JSON merge. Normalized the curated JSON and verified unique keys before
publication; no live data was changed by that intermediate commit. The15-step
receipt,26-task visibility,7 proposed HIST sections and null counting denominator
are preserved. Native merged-source checks pass39 tests/12 subtests; actual
deployed reader and ancestry validation both pass. The final normalized committed
source is checked again below before publication.

## Actual metadata publication receipt

Published2026-12-07T15:45:04.072927Z from committed normalized source
`eb9d25718439be36d0e481534b7ba9a05463ecc5`, previous published source
`87107e29397b4c58d70c097f75f3b1c2ab78425d`. The authorized mergef116258 preserves
that ancestry; the publisher's ancestry check was retained and passed.

Final native checks at the exact published source exit0:39 passed/12 subtests,
zero omissions. The unchanged default scanner/canary and task delta scan exit0,
zero new findings. Actual deployed API parser accepted the staged committed
projection before any replacement. Under operation→snapshot locks the publisher
saved the previous pair in a protected0700 directory with0600 recovery files,
atomically replaced only progress.json/sync-state.json, and read the live files
back using the actual deployed reader. Failure would restore both previous files.

Verified live projection: Phase1/checkpointP1-15,26 listed steps,15 verified
completions,7 proposed HIST sections in the phase outcome and10 corresponding
task-detail addenda. Mandatory/progress remain null; stale=false. Canonical
normal-TLS `/roadmap/` returns200. No new authenticated browser journey is
claimed for this metadata-only update; the existing tested UI renders these
validated fields. P1-12/15 completion receipts and all original acceptance/test
evidence are preserved; proposed improvements are not marked implemented.

Exact steady-service container IDs/images/start times and release/deployment
marker hashes compare equal before/after. Runtime remains the accepted checklist
release8e9ca1c/schema0022; P1-15/schema0023 is source-only. No application restart,
maintenance, migration, financial DB access, provider/worker activation, schedule
change, main merge/push or Actions run occurred. Protected previous pair and
minimal receipt: `/srv/fincopilot/deployment-records/history-plan-eb9d257-publication/`.

Direct-request upkeep is recorded in ROADMAP/README/ROADMAP_AUTOMATION and the
existing heartbeat prompt. Daily09:00 America/New_York remains ACTIVE as
additional drift control; no second automation or systemd publisher was created.
Next implementation remains a separately invoked P1-16; HIST follow-up execution,
provider semantics/rights, storage/retention/budget decisions and independent
phase acceptance keep their explicit gates.
