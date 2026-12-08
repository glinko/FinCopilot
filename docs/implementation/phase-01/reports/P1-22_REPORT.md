# P1-22 — Observability and Usage Control

Status: in_progress; real integrated PostgreSQL/broker evidence is pending.
Base fc54fd83b2dd0c4229a1d6393d0d4d14a736d328; owned branch codex/p1-22-usage,
worktree p122-usage. Explicit maintainer-authorized parallel batch P1-21/22/24;
CSV P1-23 remains optional/out of scope. Root integrates shared app/manifest/API
generation and runs native checks. No infrastructure, paid calls or deployment.

## Audit, baseline and reconciliation

Read effective AGENTS0.5, task/phase §§1.23–24, execution/lifecycle/planning and
report conventions, accepted ADR-014/016 and actual P0-13/P1-12 source contracts.
Reuse closed private telemetry and existing monitoring definitions, P1-12 durable
coalescing/cooldowns/circuit guards and separate bounded queue consumers. Generic
provider usage/budget accounting is missing. Best-effort technical counters cannot
enforce durable quotas or establish financial effects/invoices.

Windows owned-source baseline: Python with apps/api/src and financial-domain/src
prepended on sys.path, pytest test_telemetry.py and test_initial_sync.py:27 pass,
one Linux-only omission/10.64s. A subsequent documentation read used a wrong0028
filename; corrected to p118_0028_demo_reset.py, no source or test changed for it.
No native test is claimed by this baseline.

## Plan and ownership

- Append p122_0029 after p118_0028; preserve all28 accepted predecessors. Private
  scoped usage reservations/outcomes, explicit policy windows and optional exact
  priced estimates. No invented rate, monetary cap or automatic activation.
- Instrument literal transport operations and retries; distinguish conservative
  pre-call reservations, actual local dispatch and completion/unknown outcomes.
  Prices, estimated amounts and invoice evidence stay distinct.
- Existing Owner/consent/source-worker proof governs financial reservations;
  revocation/deletion bypass financial quotas. No new operations role or public
  financial metrics API. Only closed low-cardinality labels and private dashboards.
- Coordinate with P1-21: usage events/policies/rates export/erase by tenant and
  workspace; no post-erasure usage receipt retention. Privacy agent owns0030,
  sensitive action proof and actual deletion/export worker capacity. Privacy
  stage/outcome metrics contain aggregates/timestamps only. P1-24 owns scenarios.
- Add exact arithmetic, network-attempt/redaction, policy concurrency/access and
  privacy bypass tests. Root performs actual PG/broker/restore/browser integration.

## Documentation and planning impact

Maintain PROVIDER_COST_MODEL, TELEMETRY privacy contract and monitoring/runbook
definitions, plus this report. Root owns shared ROADMAP/manifest/public curation.
Current phase has20 closed source steps/26 visible, no approved denominator or
phase acceptance. PLAN-02-001/PLAN-03-001 and HIST-04/07 remain planning input;
this task does not approve storage rights, retention, live prices or cadence.
