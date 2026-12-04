# Data inventory and classification — P0-11

All current financial records are fictional synthetic fixtures. Treat the same
fields as sensitive by design; synthetic-only does not make secrets or authenticated
metadata safe to disclose. Never collect bank passwords, full account/card numbers,
CVV, SSN, unnecessary EIN or customer financial records for development.

| Class / examples | Current locations | Permitted handling |
|---|---|---|
| Authentication secrets: OIDC tokens, CSRF/session proofs, provider/service/encryption/SSH keys | Protected process/local configuration; encrypted server sessions in authenticated Redis | No source/examples/chat/log/audit/metrics or browser token store |
| Identity/access metadata: UUID, issuer+subject, optional verified email, tenant/member/workspace/version | Scoped PostgreSQL; minimal BFF/client metadata | Purpose-limited; no email identity merge or implicit membership; no ID metric labels |
| Synthetic bank facts: amount/date/currency/status, account/balance/merchant/provenance/history | Canonical PostgreSQL and authorized Mock delivery | Exact source/tenant/consent scope; no external AI or telemetry payload |
| Decisions versus expected truth | Authorized classifications/allocations versus tests/evaluation | Separate source/enrichment; evaluation labels never runtime/API/frontend data |
| Consent/audit: grantor/purpose/version/revocation, actor role/action/target/time | RLS PostgreSQL; own-user API and separate maintenance access | Sensitive pseudonymous history, no financial payload or admin bypass |
| Broker references/execution | Private RabbitMQ and worker schema | Typed IDs only; service generation/consent scope; no financial payload/result backend |
| Technical telemetry | Private process output/collector and tmpfs metrics | Closed enums and technical linkage only; no tenant/user/source IDs or bodies |
| Collaboration uploads/notes | Separate project ACL, quarantine and portal storage | Untrusted input; no financial permission or credential store |
| Backups/test artifacts | Authorized encrypted review backup; nonce-owned tmpfs test DB and ignored output | Operators only; no production-to-dev copies or public attachments |

Current flows are browser↔BFF, BFF↔OIDC/Redis/PostgreSQL, synthetic provider↔gateway↔
canonical data, typed broker↔worker↔scoped DB and operator↔backup/telemetry. Authorized
P0-09 Sandbox experiments use separately protected test credentials and disposable
fictional Profiles. FinGoal configuration does not activate runtime authority or
external financial AI.

TLS protects the authorized review/browser route. Private HTTP/loopback is a
specific development trust assumption. Session encryption, local secret protection
and encrypted backup are scoped controls; root/Docker operators remain trusted.
Production database/storage encryption and managed-key lifecycle need independent
design and acceptance.

Minimize every flow. Do not create a second financial cache or log raw provider
responses. Private responses must be no-store and bound to current consent.
UUIDs/correlation hashes/audit references may be linkable; they are not anonymous.
Schema, provider or destination changes must update this inventory, retention
contract and threat model. No legal basis or production retention policy is
established by this classification.
