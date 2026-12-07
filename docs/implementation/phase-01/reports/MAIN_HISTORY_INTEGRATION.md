# Main integration — verified P1-15, checklist and history planning

Status: implementer_verified source integration; authorized main handoff.
Maintainer requested merging the updated documentation and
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

Verified combined implementation revision:
`958bc2499df5abd0ab0224a29ff5cc898d987bd5`. Later report-only changes preserve
all executable inputs and curated progress bytes. The main handoff commit carries
this report; its actual SHA/local-main/remote-main equality is recorded externally
in Git and the publishing chat, avoiding a self-referential revision in the file.

Native isolated checkout: `/srv/fincopilot/main-history-verification`, Python3.12.3.
Final command `PATH=/home/fincopilot/.local/bin:$PATH
PYTHONPATH=apps/api/src:packages/financial-domain/src .venv/bin/python
scripts/ci-check.py python`: exit0. Results: repository hygiene633 text files,
frozen/offline lock validation, Ruff,102-file format gate/108 unchanged legacy
debt,108-module strict mypy;120 repository cases with one expected Windows-DPAPI
omission,22 Proxmox safety cases,25 infrastructure/release safety cases;568 backend
units with zero omissions and passing unit evidence validator.

Initial tool-environment attempts stopped at the forbidden root .venv symlink,
then two formatter tests requiring a local .venv interpreter. No source assertion
was weakened: removed only the owned symlink and installed a normal isolated
environment with `uv sync --frozen --all-packages --offline --python
/srv/fincopilot/p015-verification/.venv/bin/python` (65 locked packages, exit0).
The final complete stage above passes with that local environment.

Unchanged scanner/canary and Gitleaks new rangeeef4c36..958bc24 exit0 with zero
findings. The actual deployed reader accepts the committed projection:26 listed
tasks,15 verified completions,7 proposed HIST sections, null percentage. Source
ancestry includes the liveeb9d257 snapshot; no live file was written by these
checks. Executable files equal2f5ac22; financial/provider/migration/integration
inputs equalb106f1b, and UI/exporter/model inputs equal accepted846b2fb. Their
source-bound DB/broker/browser/web evidence is retained, not reported as rerun.

The fetched main is unprotected according to the actual GitHub branch metadata;
normal fast-forward/push remains subject to the server's controls. No force or
protection/settings change is used. The only workflow is CI on main push; no
deployment job or workflow dispatch is invoked. Existing main CI run47833010129
failed security/hosted-identity follow-ups as previously recorded; successful
local checks do not relabel those failures or guarantee a future hosted result.

Publish only a normal fast-forward of the latest fetched main; stop/reconcile
if another writer advances it. Preserve the development chat's checkout. Main
then contains both source inputs, accepted receipts, source plan, ten task
addenda and HIST register/traceability. P1-16 remains a separately invoked next
candidate, with the existing classification decision and phase/HIST policy gates.
