# Roadmap Phase 1 checklist and documentation upkeep

Status: completed within the bounded requested correction; maintainer-accepted
and published. Decision: «принял. подтверждаю» against846b2fb. See the
[actual publication receipt](../ROADMAP_CHECKLIST_PUBLICATION_RECEIPT.md).
Explicit maintainer request, 2026-12-07: keep documentation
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

## Final implementation evidence

Verified product/source revision: `c365b749003c334201497faff5899a0abd5eaae2`.
Later report/runbook changes do not change the tested API/exporter/frontend/tests.
Task/phase states and approval inventories are preserved: public_pack_phases=[0],
public_task_phases=[0,1]. Candidate source has26 listed Phase1 steps,14 verified
closed steps, mandatory=null, progress=null, checkpointP1-14. P1-15 code from the
other chat is excluded; source acceptance and deployment are not claimed here.

| Check | Command / environment | Exit | Result |
|---|---|---|---|
| Native snapshot/publisher | In isolated `/srv/fincopilot/roadmap-checklist-verification`, `PYTHONPATH=apps/api/src:packages/financial-domain/src /srv/fincopilot/p015-verification/.venv/bin/python -m pytest tests/backend/unit/test_progress_snapshot.py tests/repository/test_roadmap_publisher.py -q` |0|39 passed,12 subtests, zero omissions |
| Frontend regression | Windows Node24.22.3/pnpm10.34.9, `pnpm --filter @fincopilot/web test -- tests/project-portal.test.tsx` |0|Vitest actually ran all17 files/97 tests; all passed |
| Frontend types | Same pins, `pnpm --filter @fincopilot/web typecheck` |0|TypeScript passes |
| Frontend lint | Same pins, `pnpm --filter @fincopilot/web exec eslint src/components/project-portal.tsx src/lib/portal.ts tests/project-portal.test.tsx` |0|Pass |
| Production build | Same pins, `pnpm --filter @fincopilot/web build` |0|Next production compilation, TypeScript,17 pages and trace collection pass; no app start/deployment |
| Python quality | Existing Python3.12 environment, `python -m ruff check` / `python -m ruff format --check` on changed three Python files; `python -m mypy apps/api/src/fincopilot_api/progress.py` |0|Pass |
| Scanner | Native unchanged `verify_secret_scanner` and Gitleaks task commit delta eef4c36..c365b74 |0|Synthetic canary/default detector pass; zero new findings; no full-history security-green claim |
| Runtime compatibility | Read-only helper invokes the actual deployed API ProgressSnapshot parser against candidate bytes via stdin |0|Old reader rejects the unapproved-denominator list, as expected; publication must wait for compatible runtime |
| Hosted baseline | Actual deployed `read_snapshot('/progress')` and normal TLS HTTPS `/roadmap/` |0|Sourceb5fd5c6, checkpointP1-14, stale=false; HTTP200. No authenticated browser journey claimed |

The first incremental verification bundle used eef4c36 as its prerequisite, but
the accepted runtime checkout had only b5fd5c6. Fetch refused without live changes.
Rebuilding the bundle from the actual available b5fd5c6 prerequisite succeeded.
An initial local commit lacked configured author identity; it failed without a
commit. Retried with the existing repository's Codex author identity as per-command
settings, without altering global Git configuration. Build-generated next-env
changes are removed from the review diff; no lockfile/dependency/source upgrade.

## Publication handoff and remaining gate

Historical pre-publication handoff follows. The maintainer subsequently accepted
the exact revision and authorized publication; the receipt above supersedes the
pending gate for this correction only. Original implementation/failure evidence
is preserved; overall INFRA-REVIEW-01 and phase acceptance are not inferred.

The existing [deployment runbook](../../../operations/REVIEW_DEPLOYMENT_RUNBOOK.md)
requires an independently accepted, source-bound release before promotion. This
bounded correction remains under INFRA-REVIEW-01's source/publication gate;
ordinary Phase1 financial step closure policy is not a portal release approval.
Request maintainer approval of this concrete checked revision for publication.
Then use the normal guarded existing review release path: stage source-bound
API/web images and compatible projection, check capacity/health, take/prove the
consistent encrypted recovery snapshot under the operation lock, retain all22
applied migration fingerprints (no new migration), release exact images, validate
the deployed reader/list and real authenticated browser, record actual receipt.
Preserve financial/provider/worker state, identities, notes/uploads and schedules.
Rollback restores the compatible old progress/sync-state pair before an old
reader; preserve the recovery set and never reset data.

No main merge, push, Actions run, app/image restart, provider call, financial DB
read/write, schedule change on the VM or metadata promotion occurred. Existing
hosted CI/security follow-ups, F16-01/02, PLAN-02-001/03-001 and independent phase
acceptance remain visible and unchanged. Daily Codex documentation upkeep is
active; systemd publisher installation remains separate and unperformed.
