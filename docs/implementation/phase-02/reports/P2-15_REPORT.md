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

## Integration checkpoint af839c8 (native verification in progress)

Integrated Owner/recipient/lifecycle transport, generated OpenAPI/TypeScript and
staff kernel/routes at `af839c87abba33175ebffe970c7189500f2df576`. Parallel author
commits are imported by disjoint files; no unrelated branch merge, main mutation,
push or deployment was performed. Contract94dec96, recipient36622df, staffroute
86eb8be, staffkernel3f2e397 and test40d895e/32e0a2a/bd5e8e1 retain their source
history. Source0042 is new; all41 accepted predecessor migrations remain unchanged.

Actual local working-copy checks (Windows, pinned existing Python dependencies,
explicit current-worktree PYTHONPATH) passed152 HTTP/transport/API units /31.44s,
Mypy --platform linux187 sourcefiles, Ruff, OpenAPI generation/client generation
and TypeScript tsc. The precision contract rejects JS Number Money and caller
policy claims; refresh requires explicit confirmation. Repository hygiene syntax
passes1033 textfiles. Exact evidence inventory now adds46 actual collected API/staff
case identities to the existing203 task /315 worker inventories, requiring249 /
361 cases respectively. Collection is not a PostgreSQL execution result.

Repository unittest initially ran167 with2 errors and21 Windows omissions because
two format-control tests require this worktree's .venv executable. After linking
the existing pinned local virtualenv, its12 format-control cases pass /4.025s.
The native full repository gate remains required; Windows omissions are not passes.

Operational attempts preserve their actual outcome: first detached launcher had
a string-escaping SyntaxError before any test; sourceef56790 next attempt found
standard backend-lock busy and did not execute SQL. Sourceaf839c8 first diagnostic
acquired the lock but runner source validation hit PermissionError on a newly
checked-out test file: the operator had used private umask077 during Git checkout.
No pytest case or migration was executed by those attempts. The owned verification
checkout's tracked modes were restored from Git100644/100755 (no byte/hash change);
private logs stay077. Source-identical retry is queued/running under the standard
lock, with isolated nonce-owned resources and exact46-case validation. Nothing is
reported passed from these preflight failures. SQL timeouts/assertions unchanged.

The next source also adapts exactly three predecessor owned-DDL guards to0042:
staff authority/private privacy wrappers own none of0033/0036/0037's selected
functions/indexes. All unrelated function/ACL and nonempty data fingerprints remain
mandatory. Actual roundtrips still must execute in the full native gate.

## Staff scope and remaining phase work

Current Sandbox staff session assurance reuses actual validated browser identity,
selected tenant/generation and current role; it introduces no production assurance
claim. Source rights are explicit Mock/synthetic only, separate from agreement and
processing consent. Current generation roots prevent revoke/reactivation revival;
switched/merged source families are conservatively ineligible. Search cannot probe
ungranted merchant/label fields; balances require actual current source observation
inside the UTC selected period. Missing balances stay null.

P2-38/P2-31/P2-41 remain partial in_progress with separate reports. Their full
management/enrollment/UI work, specialist statistics producer(P2-34), external
app auth(API-EXT-01), production/provider human-review entitlement, load/1M and
broader Phase3 authoring are not implemented or claimed. The protected restore
quarantines staff authority unconditionally even at a matching external head;
new agreement state quarantined is a technical operator action, never a fabricated
customer withdrawal. Original customer recorded_at is preserved. Actual dump/
restore now captures real customer-owned agreement/source-right facts and tests
that restored rights cannot survive that required offline recovery procedure.

## First actual native SQL checkpoint

Exact clean source `af839c87abba33175ebffe970c7189500f2df576`, isolated native
PostgreSQL/unprivileged runner: **46 passed /82.31s**, exit0. The focused operator
used the unchanged nonce/ownership/cleanup backend harness, selected all46 new
registered API/staff identities and checked exact successful JUnit identities
with no skips. Source manifest hashes were checked inside the real runner. This
is an actual diagnostic subset, not a full-profile evidence receipt. Its private
status/log are `p215-focused-af839c8-r2-status.json` / `.log` in the existing
operator deployment-records directory; total elapsed324.9s includes isolated setup.

Those actual cases cover current BFF auth/CSRF/tenant/generation, Owner personal/
businessA/B, >2^53 Money/date/evidence, correction/revoke, all five analytics read
DTOs, plan prepare/write/replay/CAS, calendar absence and trusted clock, liquidity
74200 exact, explicit recurring/insight refresh, nonempty recurring/insight review/
feedback/current invalidation, recipient120+30=150 with exact eight fields and
immediate revoke, admin two customers/no self-grants, later-source coverage,
versioned own agreement, source rights, specialist ceilings, denied audit, actual
row-lock revocation races, namespace/member/consent reactivation and private ACLs.
No hosted provider, full external OIDC/browser or new deployment result is inferred.

Final source additionally includes unchanged-invariant owned DDL head0042 guards,
expanded real protected restore (including same-head fresh authority quarantine)
and current documentation. Full migration/recovery, native quality and361-case
worker regression are next; task remains in_progress until they pass.

## Full-gate attempt b784537 and corrective evidence

Sourceb784537 clean migration passes1/2.91s; protected real0006dump/restore upgrade
passes1/1.61s with exact IDs/history/nulls/currency/RLS/ACL fidelity. Privacy prepare
passes1/21.13s and actual suppress succeeds. Final verify fails with a genuine
FinancialConflict: the new same-head fixture assumed CAS0 after erasing only the
first workspace, but scoped cleanup correctly retains the second workspace's
quarantined agreement/source-right rows and increments their versions. The full
pipeline stops before quality/worker/scanner; those stages are not claimed run.

Correction preserves scoped records and strictCAS: expose self/currenttenant-only
GET/authority through the fixed staff_state function, assert quarantined retained
workspace state, then submit its actual revisions through the real customer writer.
No SQL backfill/reset/timeout increase is used. This also makes post-recovery own
agreement renewal usable by a real frontend. The allowed per-customer read audit
now persists the actual already-locked agreement revision, satisfying version
provenance; denied reads retain no invented authorized-object revision.

Local frontend regression passes134cases/22files,107.47s. Existing web TypeScript
passes with explicit current-worktree api-client path mapping, in addition to the
actual generated client tsc check. These tests do not replace native recovery.

## Final static review correction and freeze

Independent subagent review of747389e found comparison-only bounds still accepted
midnight datetime/epoch coercion although the declared API contract is date-only.
Reuse the same explicit date-only validator for TrendsRequest previous bounds
and optional InsightRefresh comparison bounds; None still means no comparison.
Actual HTTP negative tests deny both forms before any financial port is called.
Related local route/lifecycle units pass76/5.46s; Mypy187 and Ruff pass. OpenAPI
stays identical because its format already correctly declared date. This change
introduces no financial calculation, permission, source or retention policy.

The final native source also strengthens the existing admin-positive case with
actual >2^53 available-balance Money/freshness and a newer unknown observation
that must not fall back to an older known balance. Registered PG identities/counts
stay249 task /361 worker. These new assertions still require native execution.
Source747389e migration/protected restore now passes, native quality passes1557
units/100.06s, and361-case worker regression is running. Its receipts will retain
747389e; they will not be relabeled as the final date-validation revision. Final
source-bound checks remain pending; current task remains in_progress.
