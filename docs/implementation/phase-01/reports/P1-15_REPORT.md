# P1-15 — FinGoal enrichment

Status: in_progress. Explicit continuation after accepted P1-14 main integration
and successful existing review/synthetic deployment. Baseeef4c36, branch
codex/p1-15-fingoal-enrichment; one implementation task, no subagents. User transfer
artifacts and historical branches/worktrees preserved.

## Audit, baseline and plan

P1-11 and P1-13 are implemented/accepted; current bank/source/version and canonical
identity guards are verified atf13a2e569 with529 units/339 real PG/broker cases.
Current task baseline: Windows selected client/sync/provider tests exit0,68 pass.
Reuse fixed Quiltt version/selected FinGoal DTOs, exact bank facts, actual Owner/
consent/Profile inventory proof, append-only route/enrichment storage and outbox.
Bank-only acquisition stays independent of enrichment availability.

Implement a bounded prepare/read/commit service, explicit local embedded-enrichment
route choice, immutable result revisions and scoped history. Recheck current
source, route, canonical/local bank revisions and normalized bank identity before
adopting results. Confirmed transaction aliases may carry original source results
to a canonical transaction only with both source authorities and equal bank facts.
No new direct FinGoal submission, background consumer, public write API or upstream
setting change. Append0023; all22 predecessor migrations remain immutable.

Use only selected category, recurring, tags and provider wrapper time. Confidence,
merchant/model version and unselected fields stay unknown. State completeness is
coverage of selected fields, not proof of the provider's whole processing status.
Profile insights are not requested: their field/rights contract is unverified;
subset-authorized scopes must never obtain Profile-wide behavioral attributes.
P1-16 owns internal taxonomy; this task preserves raw provider evidence and never
overwrites bank facts, allocations or user-confirmed classifications.

Official Quiltt FinGoal guide and GraphQL reference checked2026-12-07. Existing
P1-02 actual owned synthetic experiment verified168 FinGoal records/categories,
144 tagged records and no supplied confidence; recurring remained null. Add opt-in
current selected-schema/contract verification using existing protected Sandbox
configuration; never treat historical/live-unavailable evidence as a fresh pass.

## Documentation/planning

Maintain FINGOAL_ENRICHMENT field/rights and lifecycle contract, provider note,
source/API handoff and task report/manifest. Fourteen steps are closed, no approved
mandatory denominator or phase acceptance inferred. PLAN-02-001/PLAN-03-001 retain
future reconciliation: Phase2 consumes qualified enrichment and P1-16 taxonomy;
no raw tags imply business purpose/deductibility or advertising rights. Current
main Actions quality/PG jobs pass; security history and hosted repository-snapshot
follow-ups remain explicit in the P1-14 publication receipt, outside this step.

## Evidence, closure and handoff

Windows baseline selected provider/client/sync tests:68 passed, exit0. Candidate
0b91e4f initial native Python check stopped at an evidence-fixture expectation
still counting68 broker cases; the new alias scenario makes69. Fixed the expected
count and retained fail-closed full-worker requirements in6ecb81b. Native Python
quality/format/mypy/repository/infra checks then pass,549 units without omissions.
Native actual PG/broker/migration profiles are still running; no pass assumed.

Fresh Windows Sandbox SDK/normalizer experiment2026-12-07:

- Verified current key's Environment/mode/version and Dashboard Sandbox FinGoal
  Enabled. Existing verified Connector permits Mock Data and balances/transactions
  only, no Account Numbers. No upstream setting/key/production change.
- Created exactly two fresh owned empty Profiles, journaled encrypted before POST;
  connected only A through Mock-only Connector. Actual new selected schema and
  transaction read returned category/tags, recurringNULL, hence partial. Wrapper
  time preserved; repeated results and normalized bank identity identical.
- First probe's negative branch accepted any ProviderError; this was insufficient
  to prove denial. Both Profiles' Sessions revoked/401, deletion completed and
  eventual404/404 confirmed; encrypted journal removed. The first negative result
  is not retained as conclusive authorization evidence.
- Tightened the probe to accept only explicit denial or successful null result.
  A second owned pair exposed actual GraphQL HTTP200 NOT_FOUND/pathtransaction,
  null transaction. Arbitrary errors stay invalid; exact scoped response now maps
  to denied. Seven regression modes cover outage/path/missing-key/foreign-Profile/
  mixed-error/partial-data controls. Windows selected unit regression59 passed;
  ruff and Linux-platform mypy108 modules pass, exit0.
- Strict repeat experiment after the client fix exits0: schemaverified, partial,
  categorypresent, tagssupplied, recurringabsent, repeatstable, bankidentityequal,
  crossprofiledenied. No Profile Insights, confidence, direct submissions or
  refresh. Live SDK observation and offline actual DB persistence are separate
  evidence, not a claimed live provider-to-database E2E.
- Second pair deletion/revocation succeeded;410/410 and410/404 were recorded as
  pending, not complete. Final purge check exits0 with404/404; encrypted journal
  removed only then. All four owned Profiles are purged, both pairs' old Sessions
  denied, both loopback harnesses stopped. No other Profile/resource was changed.

Documentation assessed at planning and implementation: new selected field/rights
contract, provider note, storage/acquisition handoff and security/access/consent/
classification/retention/threat additions. No new purpose, right, retention period,
public API/OpenAPI surface, dependency, architecture or deployment policy. No ADR
change required. Phase2/3 planning proposals remain; no denominator/phase approval.

Candidate6ecb81b native backend exits0: current283 pass/69 exact broker-only
omissions (including the new confirmed-alias scenario), clean1/recovery1; protected
0006→0023 dump/restore/upgrade/idempotence/owner/ACL/data/RLS and stopped-DB503/live200
pass. Owned test containers/network removed; application untouched. Full worker
profile is running. Final candidatebd34791 adds the strict observed NOT_FOUND
normalization, seven negative wire modes, four direct-writer/consent-race cases,
removed/no-network coverage, current alias account-proof equality and docs; these
changes require final current-source validation before closure.

Final SQL/security/migration/worker and revision checks remain pending. No step
completion or phase acceptance claimed yet.
