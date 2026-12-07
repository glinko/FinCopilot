# Main integration — verified P1-15, checklist and history planning

Status: in_progress. Maintainer requested merging the updated documentation and
plans into main so the neighboring development chat uses the current roadmap.
The scope clarification explicitly selected the whole verified branch: P1-15,
checklist and documentation, keeping code and roadmap consistent in main.

## Source and preservation

Fetched origin/main at`eef4c36d57c85735353db1ac198511c840594a7d`; the new plan was
absent. Main still had P1-15 pending and did not contain its verified source or
the accepted checklist implementation. A docs-only copy would leave inconsistent
code/task state, so full integration was performed only after the scope answer.

Isolated branch/worktree: codex/main-history-integration under the Codex worktrees
root. Inputs: planning/checklist tip`2f5ac220eebd4703cd66fa8ee2fcca0b7525f578`
and the neighboring chat's latest P1-15 receipt tip
`1774b743acc7ed0122501e47a50ed06b9ad173c8`.
The latter adds source-bound publication evidence; executable inputs match the
already verified planning branch. One ROADMAP conflict retains the newer history
plan/current15-step text; the P1-15 acceptance log and receipt additions are kept.
Original checkout, branch and unrelated untracked source-plan/transfer artifacts
remain untouched. No branch deletion, force-push, reset or code refactor.

## Scope and evidence

P1-15 financial/provider/migration/integration-test/harness inputs equal verified
`b106f1b0d8d99bf42826cf3d995189bcbd2e58d8`; its report retains557 native units,
357 actual PG/broker cases, current288/69 exact broker omissions, clean/protected
0023 restore and DB-loss evidence. These historical checks are not claimed as
new executions here. Checklist implementation/tests equal maintainer-accepted
846b2fb; the neighboring combined87107e2 record has568 units/97 web tests and
39 native projection/publisher tests. No financial or UI code changes in this
integration invalidate that source-bound evidence.

Keep26 tasks/15 verified completions, public_task_phases=[0,1] and approved counting
inventory=[0]. HIST-01–07 remain proposed follow-ups in10 existing task specs;
the original source plan, register, traceability and phase reconciliation remain.
No denominator, phase, retention, provider right or HIST implementation is approved
by the source merge. P1-16 is the next candidate on a fresh continuation; consult
its existing classification decision and other actual prerequisites.

Main publication changes source only. The deployed application remains the
accepted8e9ca1c/schema0022 review/synthetic release; P1-15/schema0023 is not applied
to that runtime. Existing CI/security/browser follow-ups and default detectors
remain; no full security-green claim, infrastructure change, provider/worker
activation, new development task or application rollout is authorized here.

## Checks and main handoff

Pending checks of the exact combined source, main update and remote verification.
Push only a normal fast-forward of the latest fetched main after verification;
stop/reconcile if another writer advances it. Preserve the original development
chat's checkout. Record actual commands/results and final published revision
without a self-referential commit hash in this same commit.
