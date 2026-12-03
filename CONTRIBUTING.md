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
and the task report, and set the task to `review` only when evidence is complete.
The implementer does not accept its own work or automatically begin another task.
An independent reviewer records acceptance against the actual reviewed revision.
