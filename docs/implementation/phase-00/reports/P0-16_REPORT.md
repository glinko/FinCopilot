# P0-16 — Phase completion evidence review

## Maintainer acceptance — 2026-12-05

Accepted at `bfc08aef14960fd1fa505956334e09de218e3fed`: «P0-16 принят. Поехали дальше». Current task status: `completed`. See [acceptance and P1-01 authorization](../P0-16_ACCEPTANCE.md). Pending/review wording below is historical; failed tests and follow-ups remain unchanged.


## Status and authority

Status: `review` for this completed evidence assessment, including failed checks
and explicit follow-ups; this is not a claim that every phase DoD item passed. Independent phase closure and
P0-16 acceptance: pending. Explicit maintainer assignment on 2026-12-05 authorizes
publication/consolidation/Actions and this review after accepting P0-09/P0-14.
Dependency sequencing follows the [current decision](../../MAINTAINER_CONTINUATION_DECISION.md).
P0-15 implementation exists; its outstanding evidence is reviewed here rather
than preventing the review from starting. No P0-15 acceptance was invented.

## Git and environment

Base: `1deb6ce` on published main; hosted onboarding harness correction `fa6b8fc` published during review, branch `codex/p0-16-completion-review`.
All pre-existing local and fetched origin refs were ancestors of the consolidated
history. Main fast-forwarded from `65043aa` to `2445ab6`, then `1deb6ce` for a
formatting correction; no branch deletion or force push. Old PRs #7/#8 closed
after their source entered main. Two unrelated untracked transfer files preserved.
No infrastructure deployment, shared DB migration, provider request or new secret.

## Pre-implementation audit and scope

Inspected current phase/spec, execution/lifecycle/planning protocols, vision,
manifest and all fifteen task report paths/acceptance summaries and test ledgers;
CR approval/reconciliation/closure, WL amendments, ADR inventory, actual workflow,
README/demo instructions, risk register, Phase 1 reconciliation/draft pack and
Phase 2/3 lookahead. Reused accepted source-bound evidence without relabelling it
as fresh testing. No duplicate feature implementation or database changes.

Documentation impact: the current coordination amendment was already published
under explicit authorization. This task adds a completion matrix and handoff,
updates current risk/roadmap summaries, and records fresh tests/CI outcomes.
Rollback is source-only. Runtime or financial defects discovered by review stay
with their owning work; no unrelated code remediation in this review change set.

## Deliverables

- [PHASE_00_COMPLETION_REPORT.md](PHASE_00_COMPLETION_REPORT.md): evidence ledger,
  all 25 original DoD criteria, all 20 original tests, all 28 WL checks, ADR inventory
  and concrete follow-up owners/conditions.
- [PHASE_01_HANDOFF.md](PHASE_01_HANDOFF.md): current canonical/provider/identity/
  worker/UI contracts, reusable fixtures, sandbox boundaries and planning decisions.
- Current manifest/report/roadmap/risk summaries reconciled with maintainer acceptance.

## Fresh checks and publication receipts

| Command / environment / source | Exit / result | Limits |
|---|---|---|
| Windows `ruff check apps/api/src tests/backend`, `pytest -q tests/backend/unit/test_api.py tests/backend/unit/test_progress_snapshot.py -k 'not failed_sync'` | 0 each; 9 passed / 1 deselected | POSIX sync test deferred to native run, not a passed Windows test |
| Linux `/srv/fincopilot/p015-verification`, `1deb6ce`: `uv run --frozen --no-sync python scripts/ci-check.py python` with pinned tools on PATH | 0; 297 backend units, 109 repository, 22 Proxmox and 22 infrastructure tests, Ruff/format/mypy (69 files)/lock/hygiene passed | Isolated existing verification worktree, no shared services changed |
| Windows `scripts/check_repository.py` and safe-YAML structural manifest traversal | 0; 16 unique task IDs, acyclic references, specifications/accepted reports exist | Heuristic source scan is not a security certification |
| `git push -u origin codex/p0-15-demo-integration`; `gh workflow run ci.yml --ref codex/p0-15-demo-integration` | 0; [47556712493](https://github.com/glinko/FinCopilot/actions/runs/47556712493) | Completed failure: PostgreSQL/worker passed; quality formatting, old onboarding selector and API-image scan failed. Formatting and selector corrected in later main |
| `git push origin main` at `2445ab6` | 0; [47556734156](https://github.com/glinko/FinCopilot/actions/runs/47556734156) | Quality failed because nine P0-15 Python files required formatting; superseded/cancelled when corrected main pushed |
| `git push origin main` at `1deb6ce` | 0; [47556884841](https://github.com/glinko/FinCopilot/actions/runs/47556884841) | Quality passed; security API-image scan failed; cancelled/superseded by hosted onboarding correction while other jobs were running |

Hosted branch run additionally found a stale onboarding selector: it searched for removed `Workspace type`/`Workspace name` fields and expected immediate navigation. `fa6b8fc` updates the existing test to Financial context, type-specific names and the explicit Continue without demo step, preserving workspace counts, ownership and all access assertions. `node --check apps/web/tests/tenant-identity.mjs` passed (exit 0); current main is rerun for actual hosted evidence.

Current main workflow at `fa6b8fc`:
[47557515071](https://github.com/glinko/FinCopilot/actions/runs/47557515071).
Quality passed: 109 repository + 22 Proxmox + 22 infrastructure tests, 297 backend
units, strict typing of 69 source files, 73 web tests/12 files, generated contracts
and production build. Security job failed at `api-image` (scanner exit 2, job exit 1).
Hosted browser job failed at `workspace tenant switch clears draft` with TypeError
after passing the corrected onboarding stage. This is F16-05; the current run does
not establish that later tenant/privacy scenarios pass. PostgreSQL/worker result
passed: 108 current PostgreSQL tests / 20 enumerated broker-only skips; clean and
recovery profiles 1 passed each; 128 worker tests passed without skips. Nonce-owned
resources were removed. Required aggregate failed because browser/security failed.
No new scan count is inferred from the sanitized hosted failure message.

The first Windows full progress/portal selection returned 5 failures/14 passes:
three stale progress expectations were adapted to 14 accepted tasks and advisory
sequencing; `fcntl` and `O_NOFOLLOW` are POSIX cases. Targeted rerun passed and
native full Python profile passed without those platform gaps. P0-15 formatting
was corrected in a separate publication commit, without changing scanner policy.

## Acceptance evidence / review recommendation

All original criteria/tests and WL items have an explicit evidence or gap row.
Provider scope/accepted residual risk, proposed ADR statuses, fresh-setup and full
new-demo browser gaps remain visible. No known isolation/money test failure is
concealed; no successful scanner or fresh clone is claimed without evidence.
This task produces a review recommendation, not unilateral phase acceptance.
Review the F16-01–05 follow-ups, P0-15 acceptance and the closure recommendation
against this branch. Phase 1 remains a planning draft pending explicit authorization.

## Documentation impact and rolling-wave planning

| Trigger | Document / action | Status |
|---|---|---|
| Closure task | Completion matrix, P0-16 report and Phase 1 handoff | Created |
| Accepted P0-14 with attention items | Risk register, current roadmap, phase manifest/public summaries | Updated without erasing old failed evidence |
| Current phase accepted count | 14/16 (87.5%); if P0-16 alone is accepted, 15/16 (93.75%); P0-15 acceptance remains separate | Verified from actual manifest plus acceptance ledger |
| 50%/75% planning thresholds | Existing Phase 1 26-task draft/reconciliation and Phase 2/3 provisional specs inspected | No speculative pack regenerated |
| New current API/UI and coordination rule | Phase 1 handoff requires refresh from old `65043aa` baseline to current main | Follow-up for planning review |

Security/financial/data invariants remain unchanged. Review does not authorize
Phase 1 code, new platform, real customer data or deployment. There is no schema
or runtime rollback associated with this documentation change.

## Final checkpoint and reviewer handoff

All requested publication/consolidation operations are complete. Final tested main:
`fa6b8fc`; workflow 47557515071 completed **failure**: quality and integration
success, browser/security/required aggregate failure. No threshold reduction,
ignored exit code or artificial success. P0-14 acceptance remains intact.
The assessment and handoff are submitted on the P0-16 branch for independent
review; no Phase 1 implementation or deployment follows automatically.
