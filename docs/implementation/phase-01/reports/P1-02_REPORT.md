# P1-02 — Provider Sandbox setup

## Maintainer acceptance — 2026-12-05

Accepted at `80d6be954dba9d3d7c3f20e5d36b8e6adcca8098`: «Отлично. Едем дальше». Current status: `completed`; limits and previous review wording remain historical. See [acceptance log](../ACCEPTANCE_LOG.md).


## Status, authority and source

Status: `review`; independent acceptance pending. Verified implementation source: `6072bff`; final report/status metadata follows that source. Base:
`17f4119ae61ce23bafa464bd661b32aa5c8c4ceb`. Branch:
`codex/p1-02-sandbox-setup`. P1-01 accepted by maintainer «Принял. Двигаемся дальше»;
see [acceptance log](../ACCEPTANCE_LOG.md). One task only; no other agent dispatched.
Tracked tree clean at start, unrelated transfer files preserved.

## Current verified checkpoint — 2026-12-05

After the user completed Dashboard login, the existing Environment visibly showed
Sandbox, enabled Mock Data and FinGoal (Managed by Quiltt). The existing Transactions
Connector lists only Mock Data and Account Balances & Transactions. Webhooks page
shows no subscriptions. No integration, credential, entitlement or Connector setting
was changed. Fresh owned A/B test Profiles were subsequently visible in this same
Sandbox, confirming the existing API key's Environment association. Existing default
Profile was not queried for financial data or mutated.

Live auth control: invalid credential 401, valid existing key 404 for fresh absent
Profile. Requests pin and verify returned API version `2026-04-01`. Created exactly
two fresh Profiles/Sessions using the existing nonce/UUID protected helper; its
historical P0-09 display names/journal task label were reused explicitly for this
P1-02 run. Only A was connected to Mock Bank, with a reserved `.invalid` email.
Connector callback confirmed the expected Profile. No real bank login, phone/OTP,
SSN, account numbers or new key was used; no paid activation was made.

Actual full observation: 2 accounts (DEPOSITORY/INVESTMENT), 2 balances, 4 unknown
balance fields; 168 POSTED USD transactions across 7 pages, 24 positive/144 negative,
706 observed history days. Control B remained empty and could not read A's account
or transaction enrichment (explicit null + NOT_FOUND at the expected error path).

FinGoal records/responses/categories were present on all 168 transactions. Tags
were present on 144; `isRecurring` was null on all 168 and remains unknown. Current
response type has no `confidence` field, and no score was invented. Provider response
fields observed: `remoteData.fingoal.enrichment.timestamp` and
`response { category isRecurring transactionTags }`. Raw categories, tags, amounts,
IDs and payloads are neither printed nor retained in reports. Provenance is the
actual FinGoal remoteData wrapper; timestamps were validated as timezone-aware.

A second full observation matched the fingerprint of source IDs/amount/currency/
date/sign/status/account, and the final snapshot retained stable account/transaction
IDs. This proves repeat-read stability for this run, not a general immutability or
refresh guarantee. The fingerprint lived only in the encrypted experiment journal.

Optional refresh diagnostic: invalid key 401, real key 403 with
`environment_feature_disabled`, owned Mock Connection SYNCED before/after. No retry,
feature activation or fresh-data claim. This optional feature does not prevent
normal adapter development.

Revoked B's Session: DELETE 204, old token 401, A still authorized. Scoped cleanup:
DELETE 204 and both old tokens 401; first observation A 410/B 404, later at
20:33:48Z both Profile GETs 404 and encrypted journal removed. Owned loopback server
was stopped after checking its listening PID/command; temporary flow tab closed.
Existing key storage remains unchanged. Backup/provider retention is not inferred.

## Audit, reuse and plan

Read P1-02 spec, accepted P1-01 audit/extension map, Phase 1 provider/security
requirements and pack/reconciliation, execution/lifecycle/planning/report protocols,
P0-09 evidence and existing protected probe/experiment/runbook/tests. Reuse fixed
destination/version requests, DPAPI storage, owned UUID+nonce journal and scoped
cleanup. Do not create a second client/credential store as Sandbox evidence.

Plan: verify current Dashboard Environment and matching existing key; auth/schema
probe; inspect Connector/products/FinGoal and webhook test configuration; use fresh
owned synthetic records for bounded enrichment/refresh/isolation checks; clean up;
record capabilities, allowed fields, provenance and unknown rights separately.
No application adapter, DB migration or runtime enablement in this task. Rollback
is document/source-only plus owned test-resource cleanup when resources exist.

## Historical initial checkpoint — Dashboard authentication

Fresh in-app browser navigation to `https://dashboard.quiltt.dev` redirected to
`/login`, showing Email and Log In. A current authenticated Environment is not
available; this is an actual authentication step, not a task-order dependency.
The existing ignored key descriptor exists and states SANDBOX/current-user DPAPI;
the experiment journal is absent. Only descriptor mode/protection and existence
were inspected; no ciphertext/key value was printed or decrypted for a new call.
Prior verified mode/API/enrichment settings are historical, not a current check.

No provider API call or Profile/session creation has been made in this checkpoint.
The user must sign in to the preserved Dashboard tab before selecting/verifying
the current owned Sandbox. No new key, bank login or secret in chat is needed.

## Historical pre-login baseline evidence

| Check / command | Actual result |
|---|---|
| Windows `.venv/Scripts/python.exe -m unittest discover -s tests/repository -p 'test_quiltt*.py' -v` | Exit 0, 22 tests passed, including DPAPI round-trip/preservation, scope-before-network, safe errors, Decimal/null/pagination, ownership/cleanup and refresh reasons |
| Descriptor/journal existence check without decrypting the key | Exit 0; protected key file exists, mode SANDBOX, current-user DPAPI; no active experiment journal |
| Current Dashboard browser | Login required; current Environment/products/Connector/webhooks not verified |
| Official documentation lookup | FinGoal, remote data, webhook setup and API version guide retrieved; llms.txt unavailable; no broad crawl |

## Historical pre-login capability status and rights

Current status is captured in [Sandbox matrix](../../../providers/QUILTT_SANDBOX_MATRIX.md).
No successful FinGoal enrichment, refresh, webhook delivery or business coverage is
claimed. P1-02-TEST-001 and live portions of TEST-002/003 remain not run pending
Dashboard login/mode verification. The 22 offline tests are helper regressions,
not a substitute for provider entitlement/isolation evidence.

Read-only official sources accessed 2026-12-05:
[FinGoal](https://www.quiltt.dev/integrations/enrichment/fingoal),
[remote data](https://www.quiltt.dev/api/remote-data),
[webhook setup](https://www.quiltt.dev/webhooks/setup),
[API versions](https://www.quiltt.dev/api/version-upgrade-guide).
They document interfaces; actual Environment rights/products still need inspection.
No subscription/receiver was created and no agreement was accepted.

## Documentation impact / rolling-wave planning

Acceptance log, manifest and prior report record P1-01 acceptance. This report and
matrix preserve the current authentication checkpoint; roadmap/README identify the
actual current task. Runbook distinguishes previous evidence from revalidation.
No ADR/schema/API/lock/runtime change. Existing provider/consent decisions remain
assigned to affected tasks, not inferred from dashboard configuration.
Phase 1 has one accepted task; the full-pack denominator is still a proposal.
Phase 2/3 provisional planning and P0-09/P0-14/F16 attention items remain unchanged.
No infrastructure or new downstream contract is introduced by this checkpoint.

## Historical recovery plan while sign-in was pending

Finish Dashboard sign-in, verify the owned Sandbox and matching existing key,
then resume the authorized bounded experiment from this report. Do not repeat
creation blindly if a journal appears. Preserve source isolation/consent invariants,
keep minimal fields, never print IDs/payloads/tokens and always clean owned resources.
Stop at P1-02 review after actual evidence is recorded; do not start P1-03 here.

## New reproducible helper and tests

`scripts/verify-quiltt-enrichment.py` reuses the existing fixed-host, no-redirect,
version-checked Client and protected owned journal. It adds opt-in `schema` and
bounded `observe` commands; no product adapter or general query/host override.
The probe checks Mock-only data, exact Decimal source facts, pagination/count/cursor
bounds, timezone provenance, null/type handling, exact cross-Profile denial, source
fingerprint stability and safe counts-only output. Profile-level insights and
FinGoal monetary/identity/address fields are not requested. Cleanup remains the
existing independently guarded helper.

New tests cover prerequisite flags before secret/network, output canaries,
changed source facts, pending/null enrichment, float/provider/sign/duplicate
rejection, page bounds/repeated cursor, control/ownership isolation, precise denial,
nullable recurring/category/tags and schema/CLI error handling. Offline tests are
not represented as live provider capability.

## Live and local verification evidence

Commands run on Windows from this checkout; each live command includes
`--verified-sandbox --synthetic-disposable` (probe uses `--verified-sandbox --use-local`).

| Command / UI evidence | Exit / actual result |
|---|---|
| Dashboard Home/Connector/FinGoal/Webhooks and fresh owned Profile list | Current Sandbox, Mock-only Transactions product, FinGoal enabled/managed, no webhook subscriptions; matching A/B in the same Environment |
| `scripts/probe-quiltt-sandbox.py --verified-sandbox --use-local` | 0; invalid 401 / valid absent-Profile 404 |
| Metadata-only GraphQL introspection through existing Client | 0; actual remoteData types/selected fields observed; API header version checked |
| `scripts/experiment-quiltt-sandbox.py start` | 0; 2 owned Profiles, 2 Sessions, identity checks |
| `scripts/experiment-quiltt-sandbox.py serve --connector-id <verified-transactions-connector>` plus actual Mock Bank flow | Callback connection-created / expected-profile true; loopback process stopped deliberately after use |
| First `scripts/experiment-quiltt-sandbox.py snapshot` | 0; 168 transactions/7 pages, exact money/sign/null/ownership controls; Connection initially SYNCING, not called ready |
| `scripts/verify-quiltt-enrichment.py schema` | 0; actual selected response fields present, confidence field absent |
| `scripts/verify-quiltt-enrichment.py observe` at 20:31:24Z | 0; all 168 enrichment responses/categories, 144 tagged, 168 recurring unknown; B denied |
| Same observe at 20:31:56Z | 0; same counts and source_facts_match_previous true |
| `scripts/experiment-quiltt-sandbox.py diagnose-refresh` | 0 diagnostic; refresh HTTP 403 environment_feature_disabled, not refresh success |
| Final `scripts/experiment-quiltt-sandbox.py snapshot` | 0; SYNCED, stable identities, same exact 168-row snapshot |
| `scripts/experiment-quiltt-sandbox.py revoke-control` | 0; revoked 204, old Session 401, other Profile still authorized |
| `scripts/experiment-quiltt-sandbox.py cleanup`; `purge-status` twice | 0 each; initial 410/404 then 404/404 and journal removed; both old Sessions 401 |
| `ruff check scripts/verify-quiltt-enrichment.py tests/repository/test_quiltt_enrichment.py`; `ruff format` | 0; formatted new files, lint clean |
| `python -m unittest discover -s tests/repository -p 'test_quiltt*.py' -q` | 0; 33 tests (22 reused + 11 new), actual Windows DPAPI test included |

## Task acceptance mapping and remaining attention

| Requirement / test | Evidence and limitation |
|---|---|
| P1-02-TEST-001, F1-019/020 | Real synthetic FinGoal result observed on 168 transactions; fields/nulls/provenance and unknown rights documented. Mock fixture does not verify real business institution coverage |
| Owned Sandbox/API/Connector/products | Current UI and auth/version evidence plus owned same-Environment Profile creation; no production/default-profile data accessed |
| P1-02-TEST-002, F1-039 | Actual invalid 401 control, fixed environment/host scope, disposable lifecycle, token denial, eventual 404/purge and no raw report output; production-negative control uses offline rejection, no production request |
| P1-02-TEST-003, F1-004 | Actual B cannot read A account/enrichment, revoked Session denied while A authorized; app tenant/source interfaces unchanged, prior local DB/authorization evidence remains source-bound |
| Optional refresh | Current disabled Environment entitlement demonstrated; retain unsupported capability and revisit only after owner/provider enablement |
| Webhook test configuration | Current no-subscription state verified. Delivery/signing/replay are not tested; P1-10 needs a scoped receiver/security plan and secret storage before subscription creation |
| Rights/production/real-business claims | Unknown commercial, white-label, retention/export/AI rights remain in matrix; no contract/paid activation inferred from enabled FinGoal |

This checkpoint demonstrates Sandbox feasibility, not a runtime FinGoal adapter or
complete Phase 1. All provider-native insights must retain source/provenance and
must not overwrite bank facts/user-confirmed classifications. No schema, migration,
OpenAPI/client or application authorization change. No real financial records,
account numbers or credentials entered into source/logs/reports.

## Documentation / downstream handoff

Current report, Sandbox matrix, FinGoal provider note, runbook, P1-02 status and
roadmap are updated with verified versus unavailable/unknown results. The rights
register is not a legal approval. P1-03 can implement a typed Quiltt client using
pinned-version/schema fixtures and the actual capability limits above; P1-15 has
real transaction enrichment evidence, but still needs runtime mapping/rights,
profile insight scope and null/precedence tests. P1-10 owns actual webhook delivery
verification. P0-09 research follow-up is advanced by this evidence, not erased.
No unrelated phase/security fix, extra task, infrastructure or deployment started.


## Final verification and review checkpoint

At source `6072bff`, isolated Linux `/srv/fincopilot/p015-verification` ran
`uv run --frozen --no-sync python scripts/ci-check.py python` with pinned operator
tools on PATH: exit 0. Full repository/Proxmox/infrastructure suites, Ruff/format,
strict mypy, locked workspace and 297 backend units passed. The new probe tests
run without credentials/network in CI; actual DPAPI round-trip also passed in the
33-test Windows suite. Sanitized native receipt: `/tmp/fincopilot-p102-python.log`.
No hosted workflow was launched by this task.

Source fingerprint check: all 137 P1-01 runtime/API/client/migration/integration
files unchanged; migration head remains `p011_0011`. Owned experiment journal
absent, existing key remains Git-ignored, and owned loopback port no longer listens.
Repository hygiene/link and diff checks passed. External source inputs were treated
as data, not implementation instructions; no new terms or access privileges accepted.

P1-02 is submitted for review of the verified synthetic Sandbox scope, with explicit
unsupported/unknown cases above. It does not claim webhook delivery, real-business
coverage, production licensing or a completed runtime adapter. Next proposed task:
P1-03 typed Quiltt API client, using this verified schema/capability boundary.
No P1-03 work, merge or deployment is performed by this report.
