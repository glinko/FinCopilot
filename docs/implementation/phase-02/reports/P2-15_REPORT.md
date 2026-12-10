# P2-15 — Analytics API and typed frontend contracts

Status: **in_progress**. Selected by the maintainer's continuation with parallel
development. Branch `codex/p2-15-analytics-api`, worktree `p215-integration/FinCopilot`,
base `c7acfbe8803e706dfaaa00d450dc7b3e14ed4b25`; initial status clean. Original
`C:/Users/admin/FinCopilot` dirty checkout is preserved. No publication is authorized
by this task invocation.

## Audit and implementation plan

Reuse current Owner selection, producer, readiness and evidence functions, and the
separate ADR-021/022 recipient projection. Adapt them through closed HTTP DTOs and
the existing cookie BFF tenant/session-generation/CSRF transaction. The unapproved
API-EXT-01 external-app/Bearer/CORS proposal remains separate. Exact string Money,
currency groups, source dates, current authorization and revision checks persist.
The HTTP caller cannot establish freshness policy, readiness, evaluation time or
trusted reporting calendar. Read POST operations do not persist producer refreshes.

Parallel ownership: contracts agent owns explicit DTOs and serialization tests;
recipient agent owns recipient routes/tests; API test agent owns Owner HTTP tests;
integrator owns Owner routes, app wiring, generated contracts and documentation.
Separate task worktrees share base c7acfbe; file integration is serialized.

**Actual missing interface:** ADR-027's amended staff slice requires persisted
customer-owned agreement/version/digest, source human-review rights, specialist
delegation/current generations, session assurance and minimized audit. Current
financial processing consent and tenant_admin metadata privileges do not provide
these rights. P2-38/P2-31/P2-41 own the missing authority/writer interfaces. No Owner
impersonation, broadened Owner RLS or deny-only placeholder will claim TAA completion.
A bounded prerequisite coordination question is pending; independent transport work
continues. This is a technical gap, not a prerequisite-status dispatch restriction.

No producer semantics, existing migrations or source data need changing for the
Owner/recipient transport. Rollback removes the new routes/client contracts; there
is no persisted transport state to erase. Any later authorized authority schema
requires its own versioned migration and actual database recovery evidence.

## Baseline and verification

Actual Windows baseline using the existing Python virtualenv, with PYTHONPATH set
to this worktree's `apps/api/src` and `packages/financial-domain/src`:

`python -m pytest tests/backend/unit/test_analytics_scope_contracts.py tests/backend/unit/test_contracts.py tests/backend/unit/test_balance_analytics_invariants.py tests/backend/unit/test_spending_analytics_invariants.py -q`

Exit 0: **99 passed / 9.13s** at clean c7acfbe. This is unit evidence only.
Earlier native producer results are preserved in P2-12/P2-14 reports and are not
relabeled as current HTTP/DB evidence. New implementation verification is pending.

## Documentation and downstream assessment

Root instructions, protocols, current phase pack, task specification, matrix,
ADR-027 and staff access plan inspected. Phase 2 has 14/52 listed closed steps;
approved mandatory percentage remains unset. No 50/75% planning milestone or phase
closure occurs. Broader Phase3 and load/1M work remain deferred by the maintainer.
P2-16/17/18/19/20 consumers must use these typed contracts and current scope proofs;
they cannot infer full staff support from Owner transport completion. Required
architecture/OpenAPI/client/progress updates and final criterion evidence follow
the implemented source. Task is not yet completed or accepted.

## Maintainer-authorized prerequisite coordination

The maintainer answered “Да, реализовать необходимые части параллельно” to the
bounded prerequisite question. Minimal P2-38 authority, P2-31 delegation and P2-41
customer-owned agreement writers are now included, with separate partial reports;
none of those complete steps is accepted or closed here. The initial interface
gap above is preserved as audit history, not an unresolved request for repeated
product authorization. Actual implementation/verification still must satisfy it.

Owner transport now also includes explicit planning proof preparation/writes,
occurrence settlement, calendar and liquidity reads, recurring refresh/review,
and insight refresh/dismiss/feedback. No read silently refreshes durable content.
All mutations require explicit true confirmation plus underlying CAS/request-ID/
current evidence checks. Server-only calendar/policy wiring stays explicit; absent
calendar yields unavailable calendar or qualified liquidity, never invented cash.
