# Production and contractual review checklist — P0-11

This checklist establishes no legal basis/advice, certification, regulatory status
or production authorization. Fictional data and provider Sandbox responses are not
production rights or proof of live account/business coverage.

| Gate | Current evidence / limit | Required owner/action |
|---|---|---|
| Product scope | Read-only decision support; no banking/payments/filing/execution | Maintainer approval for material change |
| Data authorization | Explicit tenant/source permission and purpose/version consent | Independent engineering acceptance; Phase1 account/provider-scope reconciliation |
| Provider terms | Partial Plaid/Quiltt Sandbox evidence; FinGoal Sandbox configuration only | Qualified review of storage/enrichment/deletion/white-label/business/AI rights |
| Privacy information/choices | Basic scoped grant/display/revoke, no full export/deletion center | Product/legal/security review of notices, scope, withdrawal and subject workflows |
| Retention/deletion | Current synthetic lifecycle; no production period/hold/erasure SLA | Justified periods and verified derived/cache/export/backup propagation |
| Identity/support | OIDC/BFF and Owner scope, no admin financial bypass | Production MFA/session policy and separately reviewed support/emergency access |
| Transport/storage/keys | Review TLS, protected secrets/session encryption, protected backup | Production managed keys, storage encryption, rotation and recovery evidence |
| External AI/analytics | No external financial AI or activating consent purpose | Independent rights/security/minimization/consent and deterministic scoped-tool approval |
| Live synchronization/webhooks | No production adapter | Provider-specific signature/replay/idempotence and revocation/deletion failure tests |
| Security assurance | Internal negative/race/RLS/redaction checks and threat/risk documentation | Independent source review, dependency findings and required external assessment |
| Incident operations | Private maintainer channel, no invented SLA | Accountable coverage, escalation/notification review and rehearsed recovery |
| Production rollout | No authority from Phase0 task completion | Dedicated readiness/controlled-beta evidence and explicit deployment approval |

No gate passes because a document, build, demo or synthetic response exists.
Record source-bound evidence, open questions and actual approvals in task reports.
Do not buy services, contact providers, alter visibility or process customer data
silently to fill the checklist. Missing qualified production reviews remain gates.
