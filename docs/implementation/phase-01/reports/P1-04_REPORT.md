# P1-04 — Explicit provider Profile lifecycle

Status: in_progress. Base f7dd34ea2c265ff30f9f7227bd50dbff5f59b412;
branch codex/p1-04-profile-lifecycle. Maintainer accepted P1-08 and continued.
One task; no subagents, deployment or Actions. Preserve two unrelated untracked
root transfer files. P1-03 and P1-08 interfaces verified; P1-08 storage is accepted.

Read root AGENTS, task/phase pack/reconciliation, vision/roadmap, shared execution,
documentation/planning/report protocols, ADR-014/015/016, CR closure and provider/
privacy/storage/tenant/gateway code. Only root AGENTS applies. Continuation selects
the next task P1-04 using accepted persistent bindings; ordering is advisory.

Baseline: Windows `.venv/Scripts/python.exe -m pytest tests/backend/unit/test_quiltt_client.py tests/backend/unit/test_provider_routing.py -q`
returned0, 39 passed. Existing applied migrations and financial/consent writers
are reused, not relabeled. Pin accepted p108_0012 bytes in the existing baseline.

## Reconciliation and plan

Existing Mock actor→Profile convention is synthetic-only and is not reused as
real identity. P1-08 profiles/config/source substrate exists; missing durable
creation intent, workspace authorization scopes and one-use session grants require
an additive migration. No canonical bank/source fact is changed.

Implement typed fixed-host Profile transport, idempotent durable intent/attempt/
reconciliation, explicit source scopes, local revocation and mediated leases
through existing gateway. See ADR-017 proposal. No new financial consent purpose,
bank Connector, account query/import, provider-wide deletion or raw browser token.
The code is opt-in server-only; current runtime registry remains unconfigured.

Real external creation is not required by the task's integration matrix and is not
retried after the earlier automatic-review refusal. Use official contracts,
offline HTTP fixtures and actual non-bypass PostgreSQL synthetic tests. No live
provider experiment is counted as run. Existing Sandbox evidence remains pinned
to P1-02/03. Current rights/capabilities are never inferred from a green fake.

## Documentation/planning checkpoint

Update profile/consent/session contract, security inventory/access/threat/retention,
task evidence/status, acceptance/public roadmap and source reconciliation. P1-05
owns Connector/browser tokens; P1-06 discovery; P1-07 connection lifecycle;
P1-21 finer purposes/external deletion. Existing Phase2/3 drafts remain provisional.
Four Phase1 tasks accepted; denominator not approved, no percentage claimed.
Checks, final acceptance mapping, migration/recovery and independent review pending.
