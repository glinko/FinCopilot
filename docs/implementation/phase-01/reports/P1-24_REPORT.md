# P1-24 — Extended Mock Provider

Status: in_progress; native combined PostgreSQL/broker verification pending.
Base fc54fd83b2dd0c4229a1d6393d0d4d14a736d328; branch
codex/p1-24-mock-scenarios, owned p124-mock worktree. Explicitly assigned P1-24
inside the maintainer-authorized parallel P1-21/22/24 batch. CSV remains out of scope.

## Audit, baseline and plan

Read AGENTS0.5, vision, closed CR-0001 snapshot, execution/lifecycle/planning
protocols, Phase1 §1.28.2/F1-036, task/pack/manifest, accepted P1-09/10 evidence,
ADR-014/015/016 and existing Mock/synthetic/gateway/sync/reconciliation/events/
enrichment and integration fixtures. Reuse immutable source/tenant/consent and
worker contracts. Current source has20 closed steps/26 visible, mandatory
denominator unknown; Phase2/3 planning proposals remain, no new phase execution.

Windows baseline actual owned API/domain on sys.path: initial command referenced
nonexistent test_provider_gateway.py and exited4/no tests; corrected command
`C:/Users/admin/FinCopilot/.venv/Scripts/python.exe -c "import sys;
sys.path[:0]=['apps/api/src','packages/financial-domain/src'];import pytest;
raise SystemExit(pytest.main(['-q','tests/backend/unit/test_synthetic_data.py',
'tests/backend/unit/test_provider_contract.py','tests/backend/unit/test_initial_sync.py']))"`
exits0:71 pass/4.04s. No result is inferred from the invalid-path invocation.

Plan: add finite scenario-v1 source timelines through accepted Mock provider;
15 seeded fault/recovery cases with independent canonical/event/quality oracle
under tests/evaluation; dedicated actual restricted PostgreSQL cases using
existing sync/reconcile/event seams; exact10000 source/replay golden regression
in its own module. No new broker skip cases. Root coordinates real native
resources, common harness/client/manifest/progress, migration chain and final
combined evidence. No registry activation, migration, dependency upgrade, API,
infrastructure, provider call, push/main/deploy or financial timeout change.

## Documentation and rollback

Create scenario catalog/reproduction runbook, new fixture/oracle, task evidence
and task-spec links; preserve synthetic-v1 golden and existing Mock defaults.
Scenario controls do not repair authorization, map account identities, grant
consent or choose canonical records. Expected results never enter runtime input.
Rollback removes opt-in source caller/modules and tests together; canonical
schema/history is unchanged. Phase2/P1-25 consumes qualified source facts and
independent oracle, not fabricated complete/fresh data or live-provider evidence.

## Verification / handoff

Implementation and local targeted checks in progress. Native PG/broker, full
combined regression and closure belong to root; no completion claim yet.
