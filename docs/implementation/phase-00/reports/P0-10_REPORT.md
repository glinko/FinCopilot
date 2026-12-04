# P0-10 — Synthetic Data Engine

## Status and review

Status: `in_progress`. Explicit maintainer assignment, stop at `review`.
Independent acceptance: pending; implementing agents must not mark completed.

## Git and environment

Base:db0f89c (roadmap/FinGoal configuration checkpoint separately recorded).
Branch:codex/p0-10-synthetic, existing checkout. Archive metadata preserved.
Windows/Python3.12 local; real PostgreSQL tests must use isolated owned resources
on the authorized dev VM, not shared review/dev data. No deployment authorized.

## Pre-implementation audit / dependencies

P0-07 accepted canonical domain/current tenant writers present. P0-08 accepted
at da9e59ca7e4dcf8d6b78f15f0d9709373e1941e4, reconfirmed by maintainer. Its
runtime was absent in this checkout. Reused its exact4 provider modules, provider
contract/gateway tests, ADR-006 and ADAPTER_GUIDE (8 files), without a Git merge
or overwriting the current verification harness. Required finance namespace
interfaces are present. Baseline targeted domain/tenant/API/namespace tests80
passed; after provider reuse100 passed (exit0). No third-party/live data used.

Existing seed/reset Make targets deliberately unavailable. Existing administrator
review seed is not a safe P0-10 workflow. Current app financial access is SELECT
plus fixed writers; namespace creation and owned dataset deletion need narrow
new writers. Existing BFF tenant/generation/CSRF and environment guard are reused.
No new auth model, tenant enrollment or administrator bypass.

## Coordinated plan and ownership

- Contract-analysis agent: read-only dependency/schema/security reconciliation,
  delivered concrete constraints; no source edits.
- Generator agent: synthetic/{contracts,personas,generator,provider,__init__}.py
  and offline tests/evaluation/synthetic_truth.py only.
- Test agent: new tests/backend/unit/test_synthetic_data.py and
  tests/backend/integration/test_synthetic_demo.py only; no shared fixtures/harness.
- Main agent: source integration, service/routes, p010_0010 migration, CLI/Make,
  shared harness inclusion, typed client, docs/report/manifest/roadmap.
- Final-review agent: read-only review of pinned final source and actual evidence;
  implementing lanes must resolve findings before review submission.

Config: persona/months1–24/seed/explicit reference date/fixed generator version,
bounded income/expense minor units. Pure deterministic generator, no clock or
random UUID input. Six personas, exact posted-ledger balances, source facts vs
economic purpose, separate offline truth. Mock uses accepted provider protocols
and bounded snapshot import (<=1000 transactions/Connection), not a new adapter
abstraction or real provider simulation guarantee.

Activation/reset: authenticated verified tenant/Owner, exact synthetic instance,
one active owned dataset/config, atomic registry+namespace+financial import;
repeated activation returns same receipt without overwriting user edits. Reset
deletes only registered demo Connection descendants and namespace/registry;
workspace shells remain, preserving unrelated workspace data/allocations. No
tenant-wide/user-wide destructive reset or privileged runtime credentials.
CLI uses protected current BFF session inputs; a UUID is not authentication.

## Contracts, migration and rollback plan

New additive p010_0010 after p012_0009: RLS-protected owned demo registry/resources
and fixed SECURITY DEFINER writers with hardened paths, provenance/environment/
membership/Owner gates, row locks and bounded inputs. Existing financial writers
remain authoritative. Clean install, upgrade and protected restore validation
required. No shared migration/deploy; forward-fix/protected restore for rollback.

## Documentation impact and planning

Required updates: SYNTHETIC_DATA guide, README seed/reset instructions, scripts
index, generated API client, namespace/provider adapter guide where relevant,
task report/manifest and ROADMAP. Do not expose evaluation truth to API/frontend,
source categories or enrichment. Existing security/financial invariants apply.

Phase0 accepted10/16 (62.5%); P0-10 independent acceptance would project11/16
(68.75%), below75%. PLAN-01-001/PLAN-02-001 retain Phase1 baseline/pack and Phase2
coverage/currency/freshness reconciliation. Synthetic fixtures add evidence, not
future-phase functionality or approval. FinGoal Sandbox configured separately;
actual enrich/commercial and remaining P0-09 gaps remain; generator is offline.

## Validation and handoff

Pending implementation, full checks, source-bound independent final review and
report evidence. No acceptance or next task dispatch implied.
