# Synthetic data and owned demos — P0-10

`synthetic-v1` is an offline fictional source generator. No provider credential,
external request, customer record or forecasting/tax algorithm is involved.

## Reproducible contract

DatasetConfig requires persona, months1–24, integer seed0–2147483647 and explicit
reference_date (year2000–2100); income/expense are integer minor units1000–10000000,
default400000/200000. Version is fixed and participates in UUID-derived source IDs.
There is no implicit today(), randomUUID4, host-time or float calculation.
Calendar months end on the reference date; days clamp for short/final months.
Canonical output has sorted JSON keys, stable ordering and explicit UTC bounds.

| Persona | Modeled distinctions |
|---|---|
| salaried | Salary, rent, subscription price change, reserve transfer, card repayment |
| family | Household joint source, private sources, two incomes and family costs |
| freelancer | Irregular receipts, mixed purchase, wrong-source business expense |
| small_business | Separate LLC/owner sources, owner flows, borrowing/repayment |
| financial_stress | Low reserve, signed debt, shocks and irregular flow |
| multiple_businesses | Independent entities, common merchants, intercompany/owner flows |

Each account/currency reconciles opening balance + final posted movements.
Pending/removed rows do not count as posted. Liability balances are signed;
available cash is absent, nonnegative credit_limit and available_credit are
distinct. Unknown observations remain null; USD/EUR are never summed together.
Observation timestamps represent fictional scenario time, not real freshness.
Ownership, usage, purpose, permission and tax treatment remain independent.
Family joint ownership grants no sharing bypass; current source access is Owner-only.

ConnectionSpec.transactions is the final effective source projection. Separate
deliveries contain pending→posted, correction, removal and exact-retry histories;
activation does not claim to replay those histories. Uncertain duplicate-looking
rows have different opaque IDs. Namespace/dual-membership fixtures do not enroll
runtime identities or grant access.

## Truth and provider isolation

Expected purposes/types/allocation splits live only in
tests/evaluation/synthetic_truth.py; golden JSON stores versioned fingerprints.
Runtime/provider/service never import this sidecar; runtime Docker packaging does
not include it. Public fixtures/receipts contain no expected classifications,
confidence or tax labels. Business-purpose truth does not assert deductibility.

DatasetProvider reuses accepted P0-08 context/namespace/page contracts and supports
normal/delayed/error scenarios. Accepted import bound is10×100 rows/Connection;
current24-month maximum is369. Page cursor is not an incremental checkpoint.
Coincident raw account IDs in distinct namespaces remain separate canonical IDs.

## Commands

Offline export (new explicit output only; existing files/symlinks refused):

```powershell
.venv/Scripts/python.exe scripts/seed-demo.py generate --profile freelancer --months 24 --seed 42 --reference-date 2026-12-04 --output artifacts/freelancer-v1.json
```

Activation/reset use POST /api/v1/demo/activate and /api/v1/demo/reset through the
existing BFF session, Origin/CSRF, selected active tenant and current generation.
User/tenant UUIDs are not authentication. Prepare an ignored owner-protected local
`*.private.json` file with exactly these fields (never put actual values in chat,
source or command arguments):

```json
{"origin":"http://localhost:13000","session_cookie":"<64-hex current fc_session>","csrf_token":"<64-hex current CSRF>","session_generation":"<64-hex current generation>","tenant_id":"<selected tenant UUID>"}
```

Use owner-only permissions on Linux and a restricted user ACL on Windows. CLI
enforces POSIX privacy where supported; Windows file ACL protection is an operator
prerequisite. Only established local/review origins are allowed, with no proxy/
redirect, host override or database credentials. Server synthetic/instance and
Owner/tenant authorization remain mandatory; CLI does not replace these checks.

```sh
make seed PROFILE=freelancer MONTHS=24 SEED=42 REFERENCE_DATE=2026-12-04 SESSION_FILE=/private/current-session.private.json CONSENT_VERSION=phase0-synthetic-v1
make reset-demo DATASET_ID=<receipt-dataset-uuid> SESSION_FILE=/private/current-session.private.json
```

One active dataset per actor+tenant: same config returns the same receipt without
reimporting or overwriting edits; different config conflicts until explicit reset.
P0-11 additionally requires explicit `consent_version=phase0-synthetic-v1` on
activation (`--consent-version` in the CLI). Previous requests without that choice
fail validation. New demo workspaces receive the acknowledged financial_data
purpose; cached activation rechecks authority and never regrants revoked consent.
Reset remains an independently authorized cleanup operation after revocation.
See the [privacy contract and transition](PRIVACY.md); offline bytes are unchanged.
Commands serialize and failures roll back. Reset deletes only registered demo
Connection descendants and dedicated registry/namespace. It removes only exact
registered empty workspace shells, never searches an owner's other workspaces.
Shells with manual sources, incoming allocations, other members or other subsystem
references remain with their metadata; unrelated records remain. This avoids
unbounded empty-shell growth across repeated reset/reseed cycles. An unregistered Connection in the dedicated namespace
blocks reset atomically. No tenant-wide/user-wide deletion or administrator bypass.
Direct legacy dev-stack seed/reset continues to refuse privileged seeding; use
the authenticated client workflow. New local code is not a review deployment.

## Migration and checks

Additive p010_0010 follows p012_0009: RLS registry/resources and fixed hardened
writers enforce exact synthetic environment/project/instance, active membership,
Owner and namespace provenance. App has no general financial/demo DELETE grant.
Migration rollout is separately gated; rollback is reviewed forward repair or
protected restore, never a shared reset/downgrade.

Verify six-persona1/24-month golden/invariant tests, accepted provider serving,
real PostgreSQL concurrent/idempotent activation, actor/tenant reset isolation,
environment/membership/CSRF negatives, ground-truth nonexposure, clean migration/
upgrade/restore and actual API-client consistency. Exact evidence and limits:
[P0-10 report](../implementation/phase-00/reports/P0-10_REPORT.md).

## Fixed-budget reset follow-up (0028)

The authenticated service now drains registered demo transactions in fixed
128-row SQL batches, then invokes the unchanged registry/source finalizer. Every
batch and finalization share one savepoint and outer transaction; no batch is
committed or retried independently. Each statement retains1500ms, lock1000ms and
idle5000ms. Original24-month fixtures and aggregate test budgets are unchanged.

The batch function repeats the existing instance/tenant/actor/Owner/registered
Mock-source checks and locks sources/accounts through transaction completion.
Other tenants, other owners and unregistered namespace sources remain denied.
No general DELETE grant is introduced. A private deferred completion marker
rejects COMMIT unless the original finalizer removes the dataset. Direct SQL
batch callers therefore cannot commit partial reset; markers never survive a
committed transaction. A final-stage error rolls back all prior batches and
their domain tombstones/revisions. Call the service rather than using the legacy
finalizer as a standalone large deletion operation.

Additive0028 preserves all27 accepted migrations and existing event/finalizer
functions. App code requires0028 before activation; deployment remains separate.
Use reviewed forward repair or protected restore for rollback. Actual evidence:
[reset repair report](../implementation/phase-01/reports/P1-18_DEMO_RESET_REPAIR.md).
