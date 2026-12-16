# P2-44 — Trusted broker, linking and recovery contracts

Status: completed, maintainer_accepted after implementer verification at 04aeca59. Acceptance covers only the disposable P2-44 broker. Closure under [step policy](../../STEP_ACCEPTANCE_POLICY.md). Base a693edf05865390f4a92c76422815b46fc6f143d,
codex/p2-25-plaid-integration, p225-plaid/FinCopilot. P2-43 accepted by
the maintainer. [ADR-033](../../../decisions/ADR-033-isolated-broker-linking.md)
approved for the disposable stand only. No phase, real-provider or deployment approval.

## Reconciliation

Reuse [P2-38](P2-38_REPORT.md) issuer compatibility and pinned catalog,
[P2-41](P2-41_REPORT.md) explicit membership boundary and [P2-42](P2-42_REPORT.md)
credential revocation and introspection. The prior catalog had factories
without configured social identities. Native account-console authority
is outside the fixture. A purpose-specific issuer form and one private
upstream realm exercise native OIDC without a new BFF scope, client API,
identity store, external credential or application migration. Existing schema
p241_0058. Direct Plaid and load are deferred.

Baseline Windows targeted pytest exit 0, 474 tests. Pinned network-disabled
Docker build passed on Linux amd64. An expanded artifact test initially
treated reservation release as deferred revocation (531 passed, one failed).
Check the sole permitted callback is exactly reservation release, while
keeping mutation and session invalidation in the issuer transaction.

## Implementation and evidence

- USR-02-AC1 / R2-AUTH-01. The owned 26.8.2 broker uses a fixed OIDC
  adapter on a second test realm, with BFF issuer and audience unchanged.
  The ordinary portal and customer enrollment do not advertise this method.
  [Compatibility and runbook](../../../architecture/IDENTITY_PROVIDER_COMPATIBILITY.md).
- USR-02-AC2 / TR-12 / MR-13. Native provider authorization, fresh password,
  explicit confirmation, browser/tab bound one-use form and transaction
  reservation. Existing links resolve by subject. Cancellation or error ends
  without an authenticated session. No inferred link from matching contacts.
  Native issuer ownership is the persisted source. A single JVM serializes
  mutations and rotates form generation after completion.
- USR-02-AC3 / TR-14. The existing issuer listener removes sessions on
  link and unlink. Browser checks reject the prior cookie and verify fresh
  sign-in under the same application UUID. Unlink requires a working
  password. A broker-only user retains the last sign-in method. Existing
  [email](P2-42_REPORT.md) and [phone](P2-43_REPORT.md) recovery,
  notice, offline/bearer revocation and reassigned-number evidence are
  separate. No new contact change or independent recovery channel.
- TR-15/19. New clean migration and real BFF session and membership reads.
  Reuse P2-41 CI67 real restricted RLS, staff, worker and protected upgrade
  evidence and P2-42 R28 legacy sign-in. No changes to application schema,
  permissions, exports, workers, caches or financial operations. No fresh
  whole-product or upgrade rerun claimed.
- TR-20. Fixed endpoints and keys, private inputs, closed boolean results,
  service log checks and nonce-owned disposal. No trace recording or real
  identities. See [threat model](../../../security/THREAT_MODEL.md).

R36 7886a181e3b61dc7772709d16f2dc8e8e002a995, Linux amd64,
`.venv/bin/python scripts/verify-tenant-identity.py --broker-lifecycle`,
exit 0 in 226.50 s. Native issuer and internal upstream, Chromium, gateway,
BFF, PostgreSQL and Redis. Verified both login paths and authorization hops,
same-email cancellation, missing-email link, wrong proof, conflict, saved
cookie denial, unlink and retired method, only-method protection and exactly
one successful concurrent association followed by login as its owner.
No automatic membership. Private log guard and disposable cleanup passed.
The next revision adds stale unlink and persisted state assertions.

Linux scoped regression, 460d9931, exit 0. Python 1147 passed and 170 subtests.
Node 192 passed and one platform skip. Use the checkout environment and
the user's local binary directory on PATH.

```sh
export PYTHONPATH=apps/api/src:packages/financial-domain/src
nice -n 19 .venv/bin/python -m pytest -q --tb=short $(find tests/repository tests/backend/unit -maxdepth 1 -name "test_*.py" | grep -E "(broker|identity|session|public_brand|issuer|revoc|capture|keycloak|enroll|progress|review_sync|phone|auth|settings)[^/]*.py$" | sort)
node --test --test-reporter=tap tests/browser-contracts/*.test.mjs
```

Windows targeted checks from the repository root with project virtualenv
and PYTHONPATH apps/api/src and packages/financial-domain/src.

```sh
python -m pytest -q --tb=short tests/backend/unit/test_identity_enrollment_contracts.py tests/backend/unit/test_identity_capture.py tests/backend/unit/test_identity_capture_protocol.py tests/backend/unit/test_identity_capture_lifecycle.py tests/backend/unit/test_customer_enrollment_contracts.py tests/backend/unit/test_public_brand_contracts.py tests/backend/unit/test_public_brand_routes.py tests/backend/unit/test_identity.py tests/backend/unit/test_phone_capture_contract.py tests/backend/unit/test_identity_catalog_probe.py tests/backend/unit/test_branded_auth.py tests/backend/unit/test_credential_revocation_transport.py tests/backend/unit/test_revocation_fail_closed.py tests/repository/test_keycloak_revocation.py tests/repository/test_broker_lifecycle.py tests/backend/unit/test_identity_broker_fixture.py tests/repository/test_customer_enrollment_mode.py tests/repository/test_owned_revocation_preflight.py
ruff check $(git diff --name-only a693edf0 -- '*.py')
python scripts/check_repository.py --syntax
git diff --check a693edf0
cd apps/web
prettier --check tests/broker-lifecycle.mjs tests/tenant-identity.mjs
eslint tests/broker-lifecycle.mjs tests/tenant-identity.mjs
```

Final R37 460d9931470a63e277106b394af484ffaa2e2bbe, same isolated
command, exit 0 in 234.36 s. R36 scenarios passed again. A removal form
opened before the new association failed after the change. The last-method
case now resolves the actual passwordless user. The private read-only SQL
checks found exactly the two expected final associations, distinct upstream
subjects and zero stored provider tokens in federated_identity. Application
records for these actors contained exactly three local identities, no
upstream identity and no membership. Closed log checks and cleanup passed.
Windows targeted suite exit 0, 532 passed and 129 subtests. Ruff, ESLint
and Prettier passed. Initial diff hygiene flagged a trailing blank in this
report, resolved when evidence was added.

## Closure and handoff

No new API, migration, external service, shared issuer, real provider,
load run, CI or deployment. Rollback removes the disposable run and
disables its exclusive command. One JVM only. Do not deploy this test
fixture or reuse test associations. P2-45/46/47 retain distinct protocol
verification. Phase 3 retains hosted evidence, Phase 4 has no financial
change. Independent Phase 2 acceptance remains with P2-52.
