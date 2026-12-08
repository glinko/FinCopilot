# P1-20 — Financial API and Frontend

Status: in_progress. Continuation after maintainer acceptance of the main
review/synthetic publication. Base8aa5c965bb30a335d2cf25aa57c24abf14c154c2;
branch codex/p1-20-financial-ui in the owned history-integration worktree.
Exactly one task; original root checkout/design changes preserved. No app
deployment, push, live provider activation or independent phase approval.

## Audit and baseline

Read AGENTS0.5 and effective dependency/step policies, execution/lifecycle/planning
protocols, vision/roadmap, Phase1 financial UI/API requirements, P1-20/21 specs,
accepted predecessor reports and current finance/connection/privacy/category/
attribution/quality services. Closed CR-0001 and source/tenant/consent boundaries
remain. P1-21 is pending; its export/erasure/retention implementation is separate,
and must not be simulated by this UI task.

Windows baseline, actual owned-worktree API/domain on sys.path:
`C:/Users/admin/FinCopilot/.venv/Scripts/python.exe -c "import sys;
sys.path[:0]=['apps/api/src','packages/financial-domain/src'];import pytest;
raise SystemExit(pytest.main(['-q','tests/backend/unit/test_financial_domain.py',
'tests/backend/unit/test_taxonomy.py','tests/backend/unit/test_attribution.py',
'tests/backend/unit/test_data_quality.py']))"`: exit0,99 pass,0.68s.
Previous full regression evidence is historical, not this task's test execution.

Reuse current BFF/CSRF/session-generation/workspace invalidation, exact Money,
canonical source RLS, connect/import/repair/disconnect/consent components and
restricted category/purpose/allocation writers. Adapt bounded financial reads
and browser presentation; no competing provider integration or source rewrite.
ADR-021 currently authorizes internal service only: permission for its limited
HTTP/UI projection was requested separately; dependent implementation waits.

## Plan and documentation impact

1. Canonical database-only, bounded server filters and stable UUID continuation;
   qualified empty windows/coverage, no hidden totals or whole-history browser scan.
2. Source detail/history, protected stable category/purpose decisions and atomic
   allocation editing with explicit save/cancel and conflict handling.
3. Accounts, transactions and review navigation reusing current shell/scoped
   components. Preserve unknown balances and acquisition versus local-read distinction.
4. Relevant unit/web contracts and real restricted PostgreSQL/HTTP/browser tests;
   unchanged accepted migrations and SQL timeouts. Update actual OpenAPI/client.
5. Maintain financial API, security, taxonomy/attribution, roadmap and source report
   with current evidence. No completion before mandatory results/decisions.

## Rolling-wave assessment

Current baseline has19 closed steps/26 visible; mandatory denominator remains
unknown, no percentage/milestone fabricated. Phase2/3 PLAN-02-001/PLAN-03-001
remain proposed, no new phase authorized. PLAN-P1-HISTORY-001/HIST-03 informs
local canonical history; acquisition/rights/cadence, retention/export/erasure and
usage costs retain separate owners P1-12/21/22. Existing hosted security-history
and later preview failures remain follow-ups; no scanner change inferred.

## Checkpoint

Inspection and baseline complete. Implementation, generated contract, relevant
integration/browser checks, documentation impact and final evidence remain.
