# P2-44 — Trusted broker, linking and recovery contracts

Status: in_progress. Base a693edf05865390f4a92c76422815b46fc6f143d,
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

