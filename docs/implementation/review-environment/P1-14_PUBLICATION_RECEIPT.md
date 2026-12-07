# P1-14 accepted history — publication receipt

Published2026-12-07T13:37:06Z to the existing fincopilot.rootnode.cv,
review/synthetic. Main fast-forwarded/pushed to
`b5fd5c6dc253d67a9440caaa32def6a12967a84f`; all fetched branch tips were already
ancestors, no force-push/deletion. Maintainer accepted checkpointd583443 and
authorized this rollout, then exactly P1-15. Tested product sourcef13a2e569 remains
unchanged by the acceptance/rollout metadata.

Immutable checkout `/srv/fincopilot/review-source-b5fd5c6`, release
`review-20261207-p114-b5fd5c6`. Exact source-fingerprinted images:

- API `sha256:8c40bc598cf3b045d6fdd9bf2ced02d192db7f831ceacf6880dab5f19c8bdf89`.
- Web `sha256:43599a7954512578cf6bdadba2fef5d2aff8e6f331f822e8501969b99430f8ad`.

Build/prepare exit0 with5737426944 bytes free, preserving4GB reserve. Actual scoped
normal-HTTPS maintenance503 preceded the encrypted consistent backup and isolated
restore proof. Recovery snapshot prefix35962e57; full identifier is in the private
receipt. Full pre-migration application/identity data and security fingerprints,
owners/ACLs/SCRAM and dynamic scoped account-identity/foreign-denial proof pass.

Append0019–0022 completed; all22 migration fingerprints match. Every preexisting
application-table value remains exact. For balance snapshots, all nine added
columns are asserted null and the original field projection/count/hash equals
the original full row; no historical provenance or balance value was fabricated.
Provider/profile/context/consent fingerprints retain their actual previous values.
Worker authority/effects remain empty; no RabbitMQ/financial worker, provider
registry, webhook receiver or subscription was activated. Human credentials,
feedback and original paused development environment were preserved.

Six services healthy. Actual private and canonical-public browser proofs exit0:
real temporary Keycloak/BFF login, form/scroll retention after32-second polling,
roadmap tab-return, foreign financial denial and no feedback submission. Public
proof uses normal certificate validation over LAN/hairpin, not off-LAN WAN.
Temporary probe disabled/revoked and its passwords removed. Metrics/log labels
remain private/bounded; public `/` and `/roadmap/`200, anonymous project API401,
identity admin/metrics404 and `/metrics` returns login HTML, not metric exposition.

Only the FinCopilot Caddy block entered/restored maintenance; unrelated hosts,
DNS/NAT/RootNode policy unchanged. Two scan/backup service source pins now point
at the immutable new checkout. Three previously active timers and the previous
scanner state were restored; schedules unchanged. Progress, release and deployment
markers now refer to the same healthy source. Protected logs/receipts stay under
deployment-records and review directories.

## Attempts and CI

First deployment attempt stopped before backup/migration: prepared progress was
in p114-candidate-progress, while the wrapper expected a suffixed directory. Fixed
only the operator path and preserved the original active timers/scanner state on
retry. No database mutation or false successful release was recorded in that attempt.

[Main workflow](https://github.com/glinko/FinCopilot/actions/runs/47830064131)
completed: Python/web quality and PostgreSQL/worker invariants pass. Security job
fails at gitleaks-history; the unchanged detector self-test passes, existing
full-history follow-up remains, downstream audits did not complete. Hosted identity
job now reports `portal repository snapshot API error Error`; it did not reach the
previous tenant-preview failure. Track FOLLOWUP-CI-SNAPSHOT-01 separately: inspect
that isolated repository-snapshot stage; do not assume its root cause. Existing
FOLLOWUP-CI-PREVIEW-01 remains. Aggregate required checks fail as designed. No
scanner/CI threshold was lowered or test disabled. Successful actual publication
and native529/339 evidence are separate from this incomplete hosted CI result.
