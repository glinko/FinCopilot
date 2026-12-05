# P1-02 — Provider Sandbox setup

## Status, authority and source

Status: `in_progress`; independent review/acceptance pending. Base:
`17f4119ae61ce23bafa464bd661b32aa5c8c4ceb`. Branch:
`codex/p1-02-sandbox-setup`. P1-01 accepted by maintainer «Принял. Двигаемся дальше»;
see [acceptance log](../ACCEPTANCE_LOG.md). One task only; no other agent dispatched.
Tracked tree clean at start, unrelated transfer files preserved.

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

## Current checkpoint — Dashboard authentication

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

## Baseline evidence

| Check / command | Actual result |
|---|---|
| Windows `.venv/Scripts/python.exe -m unittest discover -s tests/repository -p 'test_quiltt*.py' -v` | Exit 0, 22 tests passed, including DPAPI round-trip/preservation, scope-before-network, safe errors, Decimal/null/pagination, ownership/cleanup and refresh reasons |
| Descriptor/journal existence check without decrypting the key | Exit 0; protected key file exists, mode SANDBOX, current-user DPAPI; no active experiment journal |
| Current Dashboard browser | Login required; current Environment/products/Connector/webhooks not verified |
| Official documentation lookup | FinGoal, remote data, webhook setup and API version guide retrieved; llms.txt unavailable; no broad crawl |

## Capability/test status and rights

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

## Next recovery action

Finish Dashboard sign-in, verify the owned Sandbox and matching existing key,
then resume the authorized bounded experiment from this report. Do not repeat
creation blindly if a journal appears. Preserve source isolation/consent invariants,
keep minimal fields, never print IDs/payloads/tokens and always clean owned resources.
Stop at P1-02 review after actual evidence is recorded; do not start P1-03 here.
