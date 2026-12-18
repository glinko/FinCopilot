# P2-51 — Registration and organization readiness

In progress on codex/p251-readiness in p225-plaid, from 455b0c7b.
The maintainer accepted P2-32, P2-33 and P2-34. Dispatch is limited
to P2-51, synthetic L0/L1. No live brokers, mail, SMS, direct Plaid,
load tests, phase acceptance or real delivery. The review publication
is a separate operation pinned before the test changes.

## Baseline and plan

CR-0001 is closed. Reuse approved ADR-014/025/026 and ADR-029 through
ADR-036, P2-22 privacy, P2-38–50 identity and management, P2-15 staff
analysis and P2-31–36 tenant authorization. Ruff on 21 changed Python
files, schema and generated client comparisons, repository syntax and
the 44-step local projection passed before changes. No new role, migration,
service or API is required. The isolated browser covered empty staff results
but lacked populated multi-customer reads with narrower profiles. Add
restricted synthetic fixtures and exercise the existing UI, verify release
refusal and repeat owned issuer tests. Revert test-only files for rollback.

[Registration evidence](P2-51_REGISTRATION.md) and [story ledger](P2-51_STORIES.md)
distinguish earlier evidence from current tests. P2-52 and independent
phase approval remain separate. PLAN-03-001 and PLAN-04-001 retain their
current preparation status.
