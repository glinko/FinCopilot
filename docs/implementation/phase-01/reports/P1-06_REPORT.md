# P1-06 — Account discovery and designation

Status: completed. Base: `810b95f`. Branch: `codex/p1-06-accounts`.
Closure mode: implementer_verified under [step policy](../../STEP_ACCEPTANCE_POLICY.md).
Required checks/documents are complete and no unresolved plan change or question
remains. Independent phase acceptance is not claimed.

## Baseline and reconciliation

P1-05 is accepted at `009fec3`; P1-08 at `f7dd34e`. CR-0001 is closed.
Reuse P1-05 server-verified, source-bound account inventories and P1-08 scoped
external references. Callback data, names and suffixes cannot establish identity.
Existing canonical writers support Mock only; append a migration for a narrow
verified-inventory importer, preserving all prior migration bytes. No new banking
or transaction/balance import is part of this step.

Baseline: Windows targeted connector, Quiltt client and namespace unit tests:
`.venv/Scripts/python.exe -m pytest -q tests/backend/unit/test_connector.py tests/backend/unit/test_quiltt_client.py tests/backend/unit/test_provider_namespace.py`:
exit 0, 45 passed. Existing unrelated root transfer files are preserved.

## Plan and documentation impact

1. Add an atomic, idempotent importer for all verified inventory pages, with
   tenant/Owner/consent/Profile/configuration-generation revalidation. Retain
   unsupported/ambiguous metadata for review without inventing canonical facts.
2. Reuse provider binding/external-ref identity; add independently versioned
   account designation (personal/household/business/mixed/unknown), authorized
   workspace selection and optimistic concurrency without changing ownership,
   source workspace, grants or transaction purpose.
3. Add BFF-protected API and setup UI, actual OpenAPI client generation, negative
   runtime PostgreSQL tests and focused UI tests. Verify clean/upgrade/recovery.
4. Maintain account identity/UI/migration contract, provider-storage/security
   handoff, README, task/manifest and roadmap evidence within this step.

No provider credentials/calls, customer data, production activation, infrastructure
change, Actions, push/merge or deployment. Existing isolated native verification
resources are reused serially, outside the published checkout.

## Planning

Phase 1 has six accepted steps at baseline; proposed mandatory denominator is not
approved, so no percentage/milestone claim is made. Phase 2 draft/reconciliation
and Phase 3 draft exist; account identity, ownership/usage separation and source
provenance are downstream contracts. No new phase implementation or scope is
authorized. Reassess documentation and evidence before completion.

## Validation and completion

Completed source: `a75df39c7c2747aaa0c91adabbf37cbff0e298de`. Product/native unit/PG
evidence is at `de9434d5951eeef28413c607b10ec563a6d525d4`; `git diff de9434d a75df39 -- apps/api/src packages/financial-domain/src apps/web/src docs/api packages/api-client`
is empty. The later commit only corrects the Playwright role locator. Earlier
candidates/failures below are retained as history, not current failures.

| Environment / source | Command | Actual result |
|---|---|---|
| Windows baseline | Targeted connector/Quiltt/namespace units listed above | exit 0, 45 passed |
| Native `00ee1db` | `python3 scripts/verify-backend.py --isolated-only` | exit 1: 8 passed, then a test fixture tried to mutate an immutable completed Connector attempt. Corrected to use actual open-attempt cancellation; expiry fixture uses the existing isolated maintenance clock-shift pattern. Runtime immutability was preserved. |
| Windows first web run | `pnpm --filter @fincopilot/web run test -- tests/account-setup.test.tsx tests/connector-panel.test.tsx` | 88 passed, 2 failed: old DemoPanel mock omitted actual context `items`. Updated the fixture; existing assertions remain. |
| Windows corrected targeted UI | `pnpm --filter @fincopilot/web exec vitest run tests/account-setup.test.tsx tests/connector-panel.test.tsx tests/demo-panel.test.tsx` | exit 0, 11 passed |
| Windows all UI | `pnpm --filter @fincopilot/web run test` | exit 0, 90 passed |
| Windows | `pnpm --filter @fincopilot/web run build` | exit 0, production compilation/type/static generation passed; generated next-env changes removed |
| Windows | `pnpm --filter @fincopilot/web run typecheck`; `pnpm --filter @fincopilot/api-client run typecheck` | both exit 0 |
| Windows | `.venv/Scripts/python.exe scripts/export-openapi.py --check`; `pnpm --filter @fincopilot/api-client run check:generated` | both exit 0, backend/OpenAPI/typed client agree |
| Windows | `.venv/Scripts/python.exe -m ruff check apps/api/src packages/financial-domain/src tests/backend` | exit 0 |
| Windows | `.venv/Scripts/python.exe -m mypy` | exit 1: 13 pre-existing Linux-only OS/fcntl/resource attributes in three unchanged modules. No skips/typing suppression added; full native check required. |
| Windows new API modules | `.venv/Scripts/python.exe -m mypy apps/api/src/fincopilot_api/account_setup.py apps/api/src/fincopilot_api/account_setup_routes.py` | exit 0 |
| Windows API/finance units | `.venv/Scripts/python.exe -m pytest -q tests/backend/unit/test_api.py tests/backend/unit/test_finance_api.py` | exit 0, 18 passed |
| Windows | `.venv/Scripts/python.exe -m unittest discover -s tests/repository -p 'test_*.py' -q` | exit 0, 120 tests, 21 platform/tool skips; skips are not integration passes |
| Native `07739e6` | `python3 scripts/verify-backend.py --isolated-only` | exit 0: current 205 passed, 20 permitted broker skips; strict 225-case evidence accepted. Clean 1/recovery 1 passed, protected historical0006 dump/restore to0016 preserved IDs/history/nulls/exact totals/ACL/RLS. Isolated DB-loss readiness503/liveness200 passed; owned resources removed. |
| Native `15c9339` | `uv run --frozen --no-sync python scripts/ci-check.py python` | exit 0: lint/format/locks, mypy over 85 modules, repository/infra suites and 368 unskipped native units passed. |
| Native `15c9339` | `python3 scripts/verify-backend.py --isolated-only` | exit 1, 15 passed: added target-member fixture lacked mandatory membership UUID. Corrected fixture identity in de9434d without changing assertions/product behavior. |
| Native `de9434d` | `uv run --frozen --no-sync python scripts/ci-check.py python` | exit 0: lint/format/locks, mypy over 85 modules, repository/infra suites and 368 native units passed; strict unit evidence has no skips. |
| Native `de9434d` | `python3 scripts/verify-backend.py --isolated-only` | exit 0: 205 passed, 20 permitted broker skips; clean 1/recovery 1 passed. Protected upgrade/restore, exact preserved source facts/IDs/history/nulls/currencies, owner/ACL/RLS and bounded DB-loss readiness passed. Owned test resources removed. |

## Implemented scope and compatibility

Append `p106_0016`: narrow source-verified inventory writer; scoped existing
bindings/account refs; separate designation history, lineage FK/RLS and fixed
optimistic writer. Source access, generations/consent, nonce/browser/expiry and
complete bounded receipts revalidate in the database transaction. Unknown currency
stays unresolved; no amount, ownership or account identity is guessed. Temporary
Sandbox token cleanup retains its original boundary. Generic account/balance
writers stay Mock-only; canonical account responses now report the true adapter.

New BFF API, generated OpenAPI/client and UI expose explicit metadata setup and
versioned personal/household/business/mixed/unknown designation. Source ownership,
source workspace/usage, grants, transaction purpose and source facts are untouched.
Actual target-member denial and all five usage choices are included in the final
native candidate. Existing finance repository formatting was normalized as required
by the changed-file formatter gate; the only repository behavior change there is
passing the actual provider into the canonical account entity.
An inline AST comparison against `810b95f` confirms the rest of the finance
repository is unchanged. Web source is unchanged from the successful Windows
90-test/build candidate; final native browser validation is recorded below.

## Documentation and handoff

Created [account contract](../../../architecture/ACCOUNT_DISCOVERY.md); updated
provider storage, access control, consent, threat model, data classification and
retention handoff, README and task source. No accepted ADR is superseded and no
new provider behavior/entitlement or data purpose is assumed. Phase 2 consumes
canonical refs and independently versioned designation; other future packs are
unchanged. Protected native receipts stay in `/tmp/fincopilot-p106-*.log` on the
existing dev VM; source is outside the published checkout.

Limits: current verified receipt is bounded to 100; source currency remains USD/EUR
or explicit needs_review. This is metadata, not live business coverage, a new
provider pagination experiment, browser-vendor E2E, financial history readiness,
account sharing, tax treatment or a deletion guarantee. P1-07/11/14/17/20/21 retain
their documented lifecycle/import/balance/attribution/UI/privacy work. Previous
unverified vendor E2E remains a pre-enablement obligation, not a failed local step.


## Final browser and documentation evidence

Native `de9434d`: `python3 scripts/verify-tenant-frontend.py` returned1, 10 passed
and one locator timeout: the DOM exposed a visible Usage combobox, but exact
label-text lookup did not match. Updated the test to the actual accessibility
role/name, preserving the save and isolation assertions. A browser-only replay
without the operator toolchain PATH failed before tests; owned preview resources
were removed. No application or scanner/test policy change was made.

Native `a75df39`: `export PATH="$HOME/.local/bin:$PATH"; python3 scripts/verify-tenant-frontend.py`
returned0, 11 passed. Production web source fingerprint matched; verified metadata
setup, usage save, keyboard modal/cancel, organization switches, responsive shell,
late responses, tab return and empty browser storage. Only the owned loopback
preview was removed; shared services/database were untouched. This fake-API UI
proof is separate from actual PostgreSQL/BFF proof and from unverified live vendor E2E.
Final receipt: `/tmp/fincopilot-p106-browser-checked.log`. Backend/Python receipts:
`/tmp/fincopilot-p106-checked-postgres.log` and `...-checked-python.log`.

### Acceptance mapping

| Obligation | Actual evidence / limit |
|---|---|
| P1-06-TEST-001 / F1-003–005 | All 62 synthetic inventory entries import without list-page truncation; Mock and typed Quiltt fixture paths exercised; five designations and owned household/business targets verified. Missing/JPY currency stays needs_review. No claim of real business bank coverage. |
| P1-06-TEST-002 / F1-017 | Repeat/concurrent verified refs preserve canonical IDs; no matching by suffix/name. Missing/wrong/foreign targets are denied without modifying prior state; revision race permits one write. Broader reconnection proof is P1-07. |
| P1-06-TEST-003 / F1-032 | Forged issuer/nonce/browser/actor/tenant, cancelled/expired attempt, revoked consent/config, runtime DML/private receipt reader, stale BFF generation and missing Origin/CSRF denied. Actual target Accountant membership still reveals no personal source/account/designation. |
| Financial and storage integrity | Original ownership/source usage/workspace and facts unchanged; no balance/transaction import. Actual non-bypass PostgreSQL RLS, append-only history, nonempty upgrade, protected restore, exact totals/currencies/nulls/history and old migration hashes preserved. |
| API/UI/documentation | Actual OpenAPI/client agree; unit/type/lint/build/UI/browser checks pass. Account/storage/access/consent/threat/classification/retention docs and source roadmap/manifest updated. |
| Closure | Approved-plan conformance; no new financial semantics, rights, retention period or provider call. Implementer_verified under the maintainer-delegated policy; phase P1-26 independent review remains. |

Migration0016 is now pinned to completed source, with all 15 predecessor hashes
unchanged. Source Phase 1 progress is seven closed steps; no denominator/phase
acceptance or runtime publication is inferred. No GitHub push/merge/Actions, deployment,
infrastructure change or second implementation task occurred. P1-07 is the next
candidate after a fresh continuation. No customer/provider secrets or real records
were needed or accessed. The two unrelated root transfer artifacts remain untouched.

Final local documentation checks: repository hygiene/syntax scanned556 text files
with no findings; safe-YAML manifest schema/IDs/paths/status/DAG checks passed for
both packs. Only P1-06 status changes; ordinary-step/phase review flags stay as
approved. All16 immutable hashes match completed bytes and all15 prior pins are
unchanged. Public acceptance uses implementer-verified evidence and retains the
approved public phase denominator selection. Repository unittest rerun:120 cases,
21 platform/tool skips, exit0. Product/test/infra diff after a75df39 is empty.
`git diff --check` passes. No further product rerun is needed for documentation-only
closure changes.

The customer-safe roadmap generator was also validated in memory from a clean
temporary worktree at6c29666, including the seven-step Phase 1 outcome. The primary
workspace intentionally contains two unrelated untracked transfer artifacts; its
release guard refused to label that dirty source as a committed export. Those
artifacts were preserved. The clean committed-source projection passed; no snapshot
was published and the verified temporary worktree was removed.
