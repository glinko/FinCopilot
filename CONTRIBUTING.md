# Contributing

Read [AGENTS.md](AGENTS.md) and the
[execution protocol](docs/implementation/EXECUTION_PROTOCOL.md) before work.
Select one eligible task, verify its hard dependencies and preserve unrelated
changes. Reuse the deployed development VM and repository conventions.

Use a task branch such as `phase-00/p0-01`. Record the actual base revision,
existing changes and commands/results in the task report. A missing Git author
identity is not permission to invent one. No automated push, merge or repository
setting change is part of the local implementation workflow.

Run `make verify` with the pinned tools. Add task-specific real checks as code
arrives. Current repository/bootstrap checks do not establish API, UI, database,
authentication, financial correctness or provider compatibility. Unavailable
targets fail with a task-specific explanation.

Python workspace changes own the root `uv.lock`; JavaScript changes own the root
`pnpm-lock.yaml`. Coordinate edits to these files, migrations and shared API
contracts. Follow [workspace conventions](docs/development/WORKSPACE.md).
Do not create nested lockfiles or hand-edit generated clients.

Use synthetic examples. Keep local `.env`, private inventories, credentials,
recordings, exports and data dumps out of Git and logs. Never weaken server-side
authorization, monetary precision, consent or source-data provenance to pass a
test. Follow [SECURITY.md](SECURITY.md) for a suspected issue.

Before review, inspect the diff, run relevant tests, update required documentation
and the task report, and record the applicable closure route against complete evidence.
For Phase1+ steps within the approved plan and without unresolved questions or
deviations, the implementer records verified completion and may set completed
without independent step acceptance. Phases/closure carriers require independent
review and authorized phase acceptance. See
[step policy](docs/implementation/STEP_ACCEPTANCE_POLICY.md). Actual plan changes
and explicit requested reviews still need the corresponding decision. Stop after
one task; no automatic second task, merge or deployment.

P0-14 adds the [CI parity commands and security scan policy](docs/operations/CI.md).
Run the applicable `scripts/ci-check.py` stages on the pinned Linux workspace;
database, worker and hosted browser harnesses use disposable synthetic resources.
The proposed Python formatter policy freezes pre-existing debt by content hash;
new/changed files must format, and accepted migrations must remain byte-stable
after newline normalization. Do not add baseline exemptions to conceal failures.

The candidate workflow requires all four jobs through `Phase 0 required checks`.
No CI/deployment secret is available to pull-request code. CODEOWNERS requests
maintainer review for CI controls; merge enforcement is not claimed until the
documented private-repository plan/protection gap is resolved and verified.
Hosted workflow execution remains deferred by the maintainer's local-only scope.
