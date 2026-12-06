# P1-05 — Connector integration

## Status and review

Status: in_progress; verified independent Mock candidate, pending material Quiltt
contract decision. No full task acceptance, live Connector verification or P1-05
publication is claimed. Reviewer: maintainer, pending. One task; no subagents.

Invocation: maintainer «Принял. Задеплой и продолжай». P1-04 accepted at
`ee51f48a4737eda3e4572a62b41dc9b2179a0583`; rollout is complete and independently
recorded in [publication receipt](../../review-environment/P1-04_PUBLICATION_RECEIPT.md).
Accepted runtime `e6686e1/p104_0013` remains healthy review/synthetic. The new
P1-05 source has not been deployed, merged into main or sent to Actions.

## Git and environment

Base: `82b82ce` (P1-04 verified publication receipt); branch
`codex/p1-05-connector`, Windows checkout C:/Users/admin/FinCopilot. Backend
verification source: `af6a13ce2c4a6e45036c1f0010418de9795b6a69`. Current candidate
`de8699530f5181e66d091067fea02212f62f1b85` adds documentation, the additive OpenAPI
route expectation and clearer permission copy; backend implementation/integration
tests/migration are byte-identical to af6a13c. Final report revision is external
Git metadata, not a self-referential hash. Protected synthetic verification uses
existing /srv/fincopilot/p015-verification on the same dev VM, outside the immutable
published checkout. Existing two unrelated untracked transfer files are untouched.

Pinned repository Python3.12/Psycopg3/SQLAlchemy/PostgreSQL17.12/Redis, Node24,
pnpm10.34.9, Next16.4.6/React19.3.1 and existing test dependencies are reused.
No dependency, lockfile, credential, infrastructure, platform or scanner threshold
change. Native source was transferred as a revision-pinned Git bundle, not a pull
from the clone's stale local-bundle origin. Heavy isolated suites are serialized.

## Pre-implementation audit and reconciliation

Read root instructions, vision, Phase1/task/README/manifest/reconciliation,
execution/planning/documentation protocols and report template, accepted
ADR-014/016/017, dependency reports, actual BFF/workspace/consent, gateway/Profile,
storage/financial, frontend and OpenAPI contracts. Accepted P1-01/02/03/08/04
interfaces and source-bound limits were verified; no task-order stop was inferred.
P1-04 source review and the successful accepted deployment are the inherited
baseline; no fresh pre-edit full regression is invented. First changed-source
PostgreSQL execution at69ce4ba is recorded below, including its real failure.

Reuse: existing current BFF/Origin/CSRF/tenant generation and transaction,
actual source Owner/consent, independent Profile intents and immutable consent
snapshots, SQL privilege/RLS/audit, financial demo shell and generated client.
Compatible adaptation: closed Mock verification port, narrow fixed source lookup,
synthetic configuration consumer and separate attempt/staged-ID schema/UI.
Missing: actual browser Connector/token contract, its cleanup/coverage/SDK proof.
Conflict: metadata lease is not a browser Session bearer capability. P1-DEC-02/03
and accepted ADR-017 require review before broadening browser token/consent scope.

Official React/SDK interface and storage-related source were inspected. Existing
SDK examples alone do not demonstrate safe in-memory-only storage or sufficiently
scoped browser tokens; its `nonce` script option is not our attempt nonce. No SDK
was installed and no remote mutation or existing protected key was used. Prior
fresh-Profile execution-review restriction was not retried through another tool.

## Implemented scope and files

- `connectors.py`, `connector_routes.py`, app router: start/status/complete/cancel
  through actual BFF, strict explicit confirmation and existing synthetic policy.
  Errors closed; extra callback fields, browser-selected Profile/provider/account
  data and token inputs are rejected. Proofs are body-only, never URLs/logs.
- `providers/connector.py`: typed server verification seam and closed Mock source
  receipt. Expected independent remote UUID/Profile/connection must agree. SQL
  verifies the same closed catalogue; callback account data is never persisted.
- Candidate migration `p105_0014`: empty FORCE-RLS attempts and staged identities,
  fixed definer writers, immutable source snapshots and sanitized audit. Source
  metadata lookup reuses P1-04 guards without granting provider_profiles SELECT.
- Accounts Connector panel: explicit workspace/permissions/Mock environment,
  checked authorization, loading, native keyboard modal, cancel, expiry, status
  recovery, replay-safe retry of the same uncertain intent and verified outcome.
  Tenant/session/workspace selection changes discard memory/abort late responses;
  no durable browser state, bank credentials, provider token or raw account ID.
- Additive OpenAPI/generated TypeScript client, focused backend/UI/browser tests,
  current source/schema README, Connector runbook and security/architecture/
  reconciliation/roadmap/task documentation.

Minimal staged local account identities/kind/currency are not canonical financial
accounts, balances, transaction facts, enrichment or ownership. Existing financial
writers/domain calculations/demo remain intact. Shared app AST outside new router
import/registration was compared with base and is identical.

## Contracts, migrations and recovery

New migration appends after accepted p104_0013; all13 accepted migration bytes and
immutable fingerprints are unchanged. Mock provisioning is fixed to mock/synthetic
connector_mock_v1 and cannot activate external credentials, another provider or a
revoked configuration. Profile intent is independent of workspace/user identity.
Current Owner/consent and exact actor/tenant/session/context/config/Profile/
consent snapshots plus5-minute deadline are checked before atomic completion.
Runtime direct writes are denied. Finish/cancel serialize context before attempt;
staging, final state and audit commit together. Replay cannot append another copy.

Cancel withdraws local context after same-actor proof validation, even following
consent loss/expiry; it does not imply consent revocation, data deletion or remote
cleanup. Mock has no external bearer capability. Five-minute expiry is not record
retention. No new financial rights or remote writer is introduced. No destructive
downgrade; use reviewed forward repair or protected synthetic restore. Isolated
legacy0006 pg_dump/restore→p105 upgrade/idempotence and clean creation passed.
See [runbook](../../../operations/CONNECTOR_RUNBOOK.md) for lock/order/export/
restore rules and P1-21 FK descendant handoff.

## Test evidence

| Source / environment | Actual command | Exit | Result / limits |
|---|---|---|---|
| 69ce4ba, isolated Linux PostgreSQL | `python3 scripts/verify-backend.py --isolated-only` |1|1 failed,7 passed: runtime direct read of provider_profiles denied. Fixed through guarded definer source lookup; no privilege widening. |
| af6a13c, existing dev VM, disposable nonce-owned PostgreSQL/Redis | `python3 scripts/verify-backend.py --isolated-only` |0|Current158 passed +20 permitted broker skips; evidence validator178 cases passed. Clean1 passed, recovery1 passed; protected dump/restore from0006, upgrade/idempotence, owner/ACL/RLS/history/exact totals passed. DB-loss readiness503/liveness200 bounded; only owned test resources removed. |
| Windows candidate before additive API expectation update | `.venv/Scripts/python.exe -m pytest -q tests/backend/unit` |1|359 passed,3 failed,1 skipped. One outdated exact route allow-list fixed; two existing Linux-only cases need O_NOFOLLOW/fcntl. No assertions/skip policy weakened. |
| Windows after expectation fix | `.venv/Scripts/python.exe -m pytest -q tests/backend/unit/test_api.py tests/backend/unit/test_connector.py` |0|7 passed. |
| de86995 Linux initial operator command | `python3 scripts/ci-check.py python` |1|Wrong outer system interpreter lacked project imports; rerun below through pinned project uv environment. Not reported as application regression or success. |
| de86995 Linux project interpreter | `uv run --frozen --no-sync python scripts/ci-check.py python` |0|363 unit tests passed, strict evidence validator363/no skips; repository120 (one pre-existing permitted unittest skip), Proxmox22 and infrastructure22 passed; lint/mypy/format/lock/hygiene passed. Accepted migration fingerprints unchanged. |
| Windows af6/de869 candidate | `pnpm --filter @fincopilot/web run lint`, `run typecheck`, `run test` |0 each|78 UI tests passed; lint0 errors, one pre-existing unused error warning in review-profile.mjs. |
| Windows generated contracts | `.venv/Scripts/python.exe scripts/export-openapi.py --check`; `pnpm --filter @fincopilot/api-client run check:generated`; `run typecheck` |0 each|Actual offline schema and generated client agree. |
| Windows af6 candidate | `pnpm --filter @fincopilot/web run build` |0|Production web compilation/type generation/static routes passed. Last change is clearer permission copy; native browser build verifies final copy. Auto-generated next-env additions were restored to the tracked baseline. |
| Windows | `.venv/Scripts/python.exe -m ruff check apps/api/src packages/financial-domain/src tests/backend`; `-m mypy --platform linux apps/api/src/fincopilot_api packages/financial-domain/src/fincopilot_financial_domain` |0 each|79 source files typechecked; lint clean. |
| Windows | `.venv/Scripts/python.exe scripts/check_repository.py --syntax`; `git diff --check` |0 each|Repository hygiene passed,536 text files at checkpoint; no secrets/unsafe links found by heuristic. This is not security certification. |
| Windows | `.venv/Scripts/python.exe -m unittest discover -s tests/repository -p 'test_*.py' -q` |0|120 cases,21 unavailable-tool/platform skips; native unskipped applicable checks are separate. |
| Native browser synthetic preview | `uv run --frozen --no-sync python scripts/verify-tenant-frontend.py` |0|11/11 Playwright tests passed after rebuilding the separate test image at de86995;2 new Connector cases +9 shell/tenant/poll/roadmap regressions. Preview-only nonce-owned loopback container/network removed; live services unchanged. Fake backend, not real Quiltt/identity proof. |

Native logs are protected operator files in /srv/fincopilot/deployment-records/
p105-backend-{69ce4ba,af6a13c}.log, p105-python-de86995{,-venv}.log and
p105-browser-de86995.log. No raw
credentials/provider payloads were copied into this report. No Actions was run.

## Acceptance evidence and security review

| Requirement | Evidence / state |
|---|---|
| F1-002 successful synthetic flow, permissions/current shell | Mock UI78 tests; real BFF/PG positive path and explicit strict consent; actual browser11/11 including2 new Connector cases on fake backend. Not live Quiltt. |
| Callback substitution, replay, stale generation, no subset token exposure | Real PG nonce/issuer/connection mismatch, stale BFF generation, wrong actor/tenant, expected-source verification failure, replay/idempotency; browser late-response discard. No real client token path exists or is claimed verified. |
| Authorization, revocation, expiry, immutable/direct-DML isolation | Actual runtime non-bypass SQL and Redis-backed ASGI/BFF tests, revoked consent/config, expiry, unauth/CSRF/Origin/strict fields, finish/cancel race and audit; no canonical import. |
| Actual Quiltt bank Connector, finer consent and token cleanup | Not implemented/verified; pending explicit ADR-018 decision and pinned SDK scope/storage/cleanup proof. Full task is not silently satisfied by Mock. |
| Independent review/acceptance | Pending against identified source. No self-acceptance or next task. |

No money calculation or source amount/date/currency mutation. Existing source
accounts/transactions remain unchanged. Browser receives only local attempt/result
IDs and a closed Mock hint, never Profile-wide tokens/raw server Profile identity.
Nonce digests and scope metadata are restricted, audit is transactional and minimal.
No live data, new paid API, LLM, worker activation, public endpoint provisioning,
proxy policy, platform change or scanner severity/threshold adjustment.

## Known limits and pending decision

ADR-018 concretely proposes Mock + Quiltt SANDBOX: explicit sandbox-connect-v1,
new remotely verified empty exclusive Profile, memory-only client token and
short-lived encrypted backend reference solely for verified revocation/recovery.
Five-minute local attempt is not provider token TTL. Alternate maintainer choice:
Mock-only now with Quiltt explicitly deferred. Async question is pending; silence
is not approval. No affected policy/token persistence/real SDK code was written.
AGENTS §12 and P1-DEC-03/ADR-017 require review of this material consent/browser
capability change. This is not a dependency-order block or refusal of Sandbox work.

Mock metadata history has no automatic purge; expiry is authorization only.
P1-06 owns account/source attribution, P1-07 repair, P1-21 scoped retention/deletion
and restoration suppression, P1-22 priced quotas. Real-provider verification and
financial source readiness remain open. Prior P0-09/14/15 follow-ups remain intact.

## Documentation impact assessment

| Trigger | Action / artifact | State |
|---|---|---|
| New API/attempt/source contract | OpenAPI/client, Connector runbook, PROVIDER_PROFILES and task spec/report | Updated; actual scope/limits stated |
| New data/privileges/consent/history/trust edge | DATA_CLASSIFICATION, ACCESS_CONTROL, CONSENT_MODEL, DATA_RETENTION, THREAT_MODEL | Updated; no invented retention/external rights |
| Material client token/purpose/cleanup | ADR-018 | Proposed concrete alternatives, maintainer decision pending |
| Runtime vs accepted vs local work | README, ROADMAP, Phase1 README/reconciliation | Updated; deployed P1-04 receipt remains authoritative |
| Environment/deps/worker/incident/compliance/design | Existing documents assessed | No new credential/SDK/incident/jurisdiction/service/product identity; no change needed yet. Reassess before real Quilt implementation. |

Required Mock documentation updated; full external-contract documentation remains
subject to decision and actual implementation. No scheduler/publisher/infrastructure
was added. Existing /roadmap is the accepted deployed snapshot, not this local branch.

## Rolling-wave planning and next safe action

Current verified Phase1 acceptances:5 (P1-01/02/03/08/04). If full P1-05 is later
accepted this becomes6; it is not current progress. Mandatory denominator and CSV
optionality still unapproved, so no50%/75% percentage or milestone is invented.
Phase2/3 drafts and PLAN-01-001/P1-DEC-02/03 were assessed: no analytics/financial
semantics change. New source staging/deletion descendants are the concrete
P1-06/P1-21 handoff. Phase0 remains15/16 accepted with accepted09/14 follow-ups.

All independent Mock/native checks are complete. This run stops at the real
ADR-018 approval boundary; the verified Mock candidate and concrete policy
alternatives are ready for maintainer review. Whole P1-05 remains in_progress,
not completed or full-scope review. No active background coding run is left. On resume stay on P1-05; do not silently pick P1-06, infer consent,
accept this task or deploy this branch. The approved P1-04 deployment request is
fulfilled independently of this pending new contract.

## Review outcome

Pending independent maintainer decision/review. No whole-task acceptance inferred. Both manifests were safely parsed and checked
for schema1, unique IDs, allowed states, existing specs/active reports and acyclic
dependency graphs; all13 accepted migration hashes match the baseline. Final
documentation/hygiene checks and candidate-versus-tested API/integration source
comparison passed. Only report/README/status prose follows the tested revision.


## Resume after ADR-018 approval

Maintainer selected option1 (Mock + Quiltt Sandbox) against169071b. This resolves
the material consent/browser-token/temporary encrypted cleanup policy decision.
Continue only P1-05, base169071b, same branch; stop at review. No task acceptance
or deployment is inferred. Plan: pin/audit low-level browser SDK (avoid SDK session
storage manager); reusable restricted attempt/session vault with durable issuance
claim and cleanup/restart recovery; fixed minimal provider connection/account
queries; current consent/Profile coverage guards; opt-in runtime/UI wiring; actual
unit/PG/browser/negative recovery evidence and contract/runbook updates.
