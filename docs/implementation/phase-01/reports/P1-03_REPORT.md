# P1-03 — Typed Quiltt client and provider composition boundary

Subsequent independent outcome: maintainer accepted P1-03 at
`f480e5fdecb85bd97f4eb5a729d59c8abe5132ef` on 2026-12-05, including ADR-016
design, with the limitations below. See [acceptance log](../ACCEPTANCE_LOG.md).
The review checkpoint below is preserved as the original submitted evidence.

Status: `review`; independent acceptance pending. Final verified implementation source: `b7d5f87`; final report/status metadata follows that source. Base:
`80d6be954dba9d3d7c3f20e5d36b8e6adcca8098`, branch
`codex/p1-03-quiltt-client`. Maintainer replied «Отлично. Едем дальше» to P1-02
and explicitly requested easy switching/combination of data and enrichment providers.
P1-02 acceptance covers its demonstrated synthetic scope, not unknown rights.

## Pre-implementation audit / plan

Tracked tree clean; two unrelated transfer files preserved. Read current task,
pack/reconciliation/extension map, accepted P1-01/02 and source contracts, registry,
gateway/import, namespace, API/client/dependencies and existing provider tests.
Execution/lifecycle/planning rules and accepted ADR-014/015 remain in force.

Existing FinancialDataProvider and TransactionEnrichmentProvider ports, exact
canonical domain and scoped namespaces are reusable. Registry enrichment still
uses the same provider/environment key as data; no independent route plan,
verified cross-provider identity mapping, persistent cutover or generic enrichment
history exists. These are real gaps, not a fully implemented provider switch.

This one task adds: typed pinned-version Sandbox REST/GraphQL read client with
bounded transport/pagination/errors/capabilities; pure server-side operation route
contracts separating bank facts and enrichment; design/consumer amendments for
source migration, rights, idempotence and cost-aware configuration. No live routing
dispatcher, direct Plaid/FinGoal adapter, mutation endpoint, DB migration, automatic
cheapest-provider switching or external banking activation is implemented here.

Proposed architecture decision goes to review, preserving accepted namespaces,
consent and classifications. Client/profile transport is not local authorization;
P1-04 must establish mapping before product use. Existing gateway remains Mock-only
until its real namespace/profile/consent migration is reviewed in owning tasks.

Validation plan: provider baseline; adversarial transport/page/routing fixtures,
fixed-host/no-redirect/secret-log checks, actual owned Sandbox schema/profile reads,
cleanup and relevant native Python regression. No provider secrets in CI. No
dependency upgrades. Rollback: source-only; no canonical/retention migration.

## Documentation / planning impact

Record P1-02 acceptance, update current task state, add provider-composition ADR
proposal and current client/portability guide. Extend P1-08/13/15/20/22 handoff
requirements for binding history, safe cutover, versioned enrichment, route exposure
and usage budgets. Those implementations remain future tasks. Phase 2 consumes
canonical IDs/source revisions/quality, never vendor SDK responses. No new Phase 2/3
scope or production readiness is inferred.

## Implemented scope and findings

- `providers/quiltt.py`: typed read-only Sandbox REST/Profile and GraphQL client,
  selected schema/type verification, exact Decimal/null DTOs, bounded body/attempts/
  total deadline, fixed hosts/queries, no redirects/environment proxies, separate
  API-key/Profile-token use and sanitized errors/data reprs. No mutations exposed.
- `providers/routing.py`: immutable tenant/configuration references and independently
  selected accounts/balances/transactions/enrichment, explicit policy revision,
  capability snapshot checks, mapping reference for mixed bank sources and embedded
  versus approved external enrichment intent. No dispatcher/DB grants are created.
- [ADR-016 proposal](../../../decisions/ADR-016-provider-composition.md) and
  [client/portability guide](../../../providers/QUILTT_INTEGRATION.md): source versus
  delivery/enrichment roles, canonical migration/overlap/reconciliation/rollback,
  Environment-wide automatic processing and versioned price/rights/budget controls.
- P1-08/13/14/15/20/22 specs receive explicit future implementation handoffs. These
  tasks, direct Plaid adapters and a production routing engine are not implemented
  or accepted by P1-03. Existing Mock-only registry/namespace checks remain intact.

Current capabilities describe implemented selected reads, not permission or data
completeness. Enrichment starts unknown until selected schema verification, then
supported; record response can still be pending/null. Refresh, mutations and
incremental checkpoints remain unsupported. Unknown enum/type/count/page drift
fails explicitly instead of becoming a successful empty snapshot.

## Actual verification

| Check / command / environment | Exit / actual result | Limit |
|---|---|---|
| Windows baseline `pytest -q tests/backend/unit/test_provider_contract.py tests/backend/unit/test_provider_namespace.py` with repository PYTHONPATH | 0; 31 passed | Existing source/provider behavior |
| Windows `pytest -q tests/backend/unit/test_quiltt_client.py tests/backend/unit/test_provider_routing.py` | 0; initial 36 new cases passed; final combined run includes 39 new cases | HTTP/financial/error/page/routing fixtures; no provider secret/network |
| Same plus original provider/namespace tests | 0; final 70 passed (39 new + 31 existing) | Existing contracts remain compatible |
| `ruff check`/`ruff format` for new client/routing/tests | 0 after explicit E731 lambda-to-def correction | Assertions not weakened |
| Windows `mypy --platform linux --no-incremental` | 0; 71 source files | Initial version default inferred str failed once; annotated exact Literal fixed the type error |
| Actual existing Sandbox key, new client `verify_schema()` via read-only opt-in inline Python | 0; API 2026-04-01, selected type metadata verified; enrichment unknown -> supported | No Profile created, financial record read, product enabled or API key printed |
| `scripts/check_repository.py`; `git diff --check` | 0 | Source/link/heuristic hygiene, not a CVE scan |

Transport tests cover exact large decimal amounts, distinct zero/null, unknown
additive fields, session/configuration separation, no credential/UUID INFO output,
HTTP401/403/404/410/redirect without forwarding, HTTP200 partial GraphQL errors,
bounded 429/Retry-After and network retries, whole-operation timeout, pagination
completion/count changes/duplicate IDs/cycles/limits, JSON/nonfinite/duplicate-key/
body-size/version/type errors, unsupported operations and arbitrary query/mutation
rejection. Pure route tests show enrichment replacement keeps data bindings,
cross-provider bank routes require a mapping reference, implicit duplicate external
processing is denied, and tenant/revision/capability/configuration constraints hold.

The live schema probe uses only the existing current-user DPAPI Sandbox key and
metadata introspection. Source/account/session financial reads are fixture-tested
here; P1-02's actual 168-row Profile isolation/enrichment/cleanup remains separate
source-bound evidence, not a fresh P1-03 financial-data pass.

### Automatic approval review refusal

A combined shell call containing optional transport hardening edits, a test rerun
and fresh disposable Profile creation was rejected before execution by automatic
approval review. The tool stated only `blocked by policy`, without a detailed
reason. No part of that command ran and no journal/Profile was created. It was not
retried through another execution mechanism. The task used the safer read-only
schema probe instead; fresh REST/Profile/financial Sandbox smoke was not run.
Native/offline regressions are recorded at the final checkpoint.

## Criterion and security review

P1-03-TEST-001: fixture suite covers pages/errors/429/unknown fields with exact
money and fail-closed result handling. TEST-002: current Sandbox schema/header
verified without production/data writes or CI credentials; live data path limits
above remain explicit. TEST-003: no application API/gateway/DB authorization
interface changed; configuration/Profile binding negatives and tenant policy
contracts tested. Existing RLS/consent/source writers are not bypassed by a route.

No migrations, persisted financial facts, accepted source namespaces, classifications,
allocations or consent grants changed. New route metadata references have no secrets
and are not authorization evidence. Future dispatcher must recheck mapping ownership,
tenant/source access, consent, entitlement/rights/budget and current revision. It
must not import an enrichment copy as a second bank transaction or pass a broad
Profile token to a subset-authorized user. No new live/paid integration or customer
record was accessed. Read requests only are retryable; mutations remain absent.

## Planning, limitations and handoff

P1-02 accepted at 80d6be9; Phase 1 has two accepted tasks. Full-pack optionality/
denominator remains a proposal and no new 50%/75% threshold is claimed. ADR-016
is submitted for independent review, not self-accepted; accepted ADR-014/015 and
reserved ADR-013 remain intact. Existing Phase 2/3 provisional source/currency/
readiness/disclosure requirements remain; canonical consumers stay vendor-neutral.

P1-04 owns real Profile/session mappings; P1-08 persistent routing/external bindings;
P1-11/12/13 source-specific checkpoints and cutover; P1-15/16 independent enrichment
history/precedence; P1-20 controls; P1-21 rights/deletion; P1-22 quotas/actual-priced
budgets. These are concrete handoffs for the user's portability requirement, not
new automatic task blockers. Existing P0-09/P0-14/F16 follow-ups remain visible.
Actual costs/rights, live source cutover, selective Quiltt Environment processing
and direct Plaid-to-Quiltt enrichment import are unverified. No cheapest-provider
automation, customer-data experiment or migration is claimed to work.


## Native checkpoint and final route correction

First full native `scripts/ci-check.py python` at `475c0b3` passed (335 backend
units and repository/infrastructure suites). Review then identified that unknown
upstream-enrichment state must not default to disabled. RoutePlan now defaults to
None, denies external processing until a known-disabled state and explicit approval
are provided, and suppresses tenant/configuration reprs. Added a focused negative
case; final selected suite is 70 passed (39 new + 31 baseline). Native verification
is repeated for this concrete policy correction before review.


## Final review checkpoint

Full native Linux profile at `b7d5f87`:
`uv run --frozen --no-sync python scripts/ci-check.py python` returned 0;
336 backend tests, repository/Proxmox/infrastructure suites, Ruff/format,
strict typing of 71 source files and frozen lock/source invariants passed.
Sanitized receipt: `/tmp/fincopilot-p103-final-python.log` in the isolated verification
worktree. Only synthetic unit fixtures were used there; no provider credentials
were transferred or used by CI/native tests. No hosted Actions run was launched.
OpenAPI matches actual registered endpoints, and all 137 baseline existing API/
domain/migration/client/integration files remain unchanged. New client/routing
modules do not register themselves or grant access. No experiment journal exists.

Documentation impact gate: client guide, ADR-016 proposal, task report/spec/status,
source reconciliation/extension map, P1-02 acceptance, roadmap/public metadata and
P1-08/13/14/15/20/22 consumer amendments are complete for this review. No speculative
migration/store, competing framework or new paid integration was introduced.
Native checks are green; actual Sandbox verification is limited to the read-only
schema probe. The declined fresh-Profile smoke is explicitly not counted as run.

P1-03 stops at review. Maintainer review is needed for this source and ADR proposal;
operational cross-provider migration, persistent dispatch and budget enforcement
remain future tasks. No acceptance, merge, deployment or next implementation task
is performed by the implementing agent.
