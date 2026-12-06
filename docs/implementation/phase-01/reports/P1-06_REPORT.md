# P1-06 — Account discovery and designation

Status: in_progress. Base: `810b95f`. Branch: `codex/p1-06-accounts`.
Closure route: implementer_verified under [step policy](../../STEP_ACCEPTANCE_POLICY.md),
provided mandatory evidence is complete and no unresolved plan change remains.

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

Pending actual implementation and task evidence. No completion is claimed.
