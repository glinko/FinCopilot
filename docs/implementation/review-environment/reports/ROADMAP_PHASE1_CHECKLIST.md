# Roadmap Phase 1 checklist and documentation upkeep

Status: in_progress. Explicit maintainer request, 2026-12-07: keep documentation
and the hosted roadmap current; display Phase1 steps like Phase0, with verified
completion checkmarks. This bounded portal correction does not execute P1-15.
Base `eef4c36d57c85735353db1ac198511c840594a7d`, branch
`codex/roadmap-phase1-checklist`, isolated worktree under the Codex worktrees root.
Original checkout/transfer artifacts and concurrent P1-15 work are preserved.

## Audit, reconciliation and plan

Read root instructions, execution/documentation/planning/step policies, vision,
Phase1 specification/README/manifest/acceptance log, P1-14 source/publication
evidence, CR closure/ADR-014 and existing portal/publisher contracts. Current
approved-history baseline has14 closed Phase1 steps and26 proposed listed steps;
the mandatory denominator is unapproved. Separate active P1-15 source is not part
of this release candidate. Phase2/3 planning proposals remain unchanged; no
numerical milestone, new phase, provider or financial contract is approved here.

Reuse the existing phase accordion, task checkmarks, curated public projection,
strict snapshot validation and accepted progress-only publication procedure.
The exporter currently conflates visibility with denominator approval, while the
reader rejects task lists when mandatory is unknown. Separate these concepts
without adding fields to the schema1 snapshot. Only explicitly curated phase
inventories may be displayed. Validate completed task reports/receipts as before;
reject invented percentages/counts and malformed graphs. Initially open the
current phase and preserve the user's selection on polling. Distinguish verified
step completion from independent acceptance in the UI.

Baseline Windows targeted command:
`C:/Users/admin/FinCopilot/.venv/Scripts/python.exe -m pytest
tests/backend/unit/test_progress_snapshot.py tests/repository/test_roadmap_publisher.py
-q -k "not failed_sync and not linux"`: exit0,13 passed,14 Linux-only skips,
1 POSIX case deselected,6 subtests. No Linux execution claimed.

## Documentation impact and validation plan

Update current ROADMAP/README/Phase1 README summaries, curated task descriptions,
publication runbook and this report. Preserve chronological historical evidence.
No migrations, OpenAPI/client changes, new dependency or financial DB access.
Run projection/model negatives and portal component tests, type/lint/format and
repository hygiene where available. The deployed reader must support listed
tasks with an unknown denominator before publishing this new projection;
an old reader must never receive incompatible metadata.

Daily documentation/roadmap check created in the current chat for09:00
America/New_York, automation `d9520651-16cd-4ef3-9108-08d9ef017e80`, ACTIVE and
verified through the automation view tool. It maintains factual documentation
and uses only an approved compatible publication path; application deployment,
infrastructure and phase/step acceptance are not delegated to the automation.

## Evidence and publication

Windows projection/publisher command above now exits0 with24 passed,14 Linux-only
skips,1 POSIX case deselected,6 subtests. New cases cover actual Phase1 manifest
visibility, unapproved percentages/counts, reopened completion, invalid visible
inventories, missing manifests and legacy-source compatibility. Ruff lint/format,
strict mypy on the changed API model and repository syntax hygiene pass
(621 text files); frontend/native Linux checks are still pending.

Initial `ssh fincopilot-dev` could not resolve the documented alias; Windows
Remote timed out. At the maintainer's request, read the neighboring chat
"Продолжить разработку FinCopilot" and recovered the established operator
connection. Strict existing host-key verification and noninteractive operator
login pass. Use a separate roadmap-checklist verification checkout; do not change
the concurrently active P1-15 checkout/tests. No runtime changes, metadata
publication or authenticated hosted-browser verification performed.
