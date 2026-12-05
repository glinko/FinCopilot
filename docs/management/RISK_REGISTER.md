# Financial Copilot risk register — P0-11

Baseline: synthetic Phase0 with explicit tenant/source/consent boundaries. Residual
risks and future gates are separate from actual task defects; critical isolation
defects must be fixed before acceptance. A proposal is not approval; a skipped
test is not successful security evidence.

| ID | Risk / impact | Mitigation | Owner / next action |
|---|---|---|---|
| RISK-01 | Compact shared host trusts root/Docker and has no HA | Private services, environment/ownership guards, protected backup | Infrastructure/maintainer; separately approve availability/isolation before beta |
| RISK-02 | Live provider account/profile scopes and business coverage differ from Mock | No live adapter/customer data; scoped namespaces/Owner/consent; partial Sandbox evidence only | P0-09/Phase1 comparison, rights and account-level scope reconciliation |
| RISK-03 | Explicit-consent migration leaves old sources/unbound workers unusable | No silent backfill; fail closed; explicit grants and newly bound service scopes | P0-11 handoff/operator; reviewed controlled rollout before shared migration |
| RISK-04 | Old backup can restore withdrawn grant state | Isolated protected recovery; no automatic live cutover | Recovery/security; reconcile authoritative revocations before customer service |
| RISK-05 | Clients may retain information already delivered before revoke | New reads denied; UI clears/refetches; no backend financial cache | Product/security; honest UX and every future cache/export/derived path |
| RISK-06 | Customer retention/deletion/provider/backup rights unapproved | Synthetic lifecycle only; no invented erasure promise | Maintainer/qualified review; justified periods and tested propagation before customer data |
| RISK-07 | Future AI/enrichment exceeds data rights or invents facts | Financial AI disabled; separate facts/enrichment/truth; deterministic Money | Phase1/5; independent rights/security and scoped-tool evidence |
| RISK-08 | Audit/telemetry references remain linkable and operator access may be misused | Private operator boundary, closed fields, own-user audit RLS, no financial payload | Security/operations; retention/export/support review before broader use |
| RISK-09 | Cookie compromise/upstream SSO revocation/MFA exceeds current guarantees | Short encrypted BFF session, TLS cookie, CSRF/JWT, issuer limits documented | Identity/security; production MFA/logout/compromise policy |
| RISK-10 | Queue/redrive outlives processing consent | Exact immutable consent binding, execution checks, bounded retry, no financial worker access | P0-15/Phase1; real broker/crash/revoke regressions and scoped redrive/deletion procedure |
| RISK-11 | Rolled-back control changes have no durable denial audit | Successful changes atomic with audit; closed failure telemetry; no false denial receipt | Security/operations; separately assess durable denial requirements before customer use |
| RISK-12 | Dependency/advisory evidence becomes stale | Locked dependencies, hygiene and source-bound checks; no automatic upgrades | P0-14/security; inspect findings, fix material issues and retain unresolved gates |
| RISK-13 | Opt-in shared RabbitMQ root health CLI can create an unreadable cookie before server startup on a fresh volume | Disposable overlay fixed; P0-14 candidate shared probe uses broker UID/cookie guards; source1b4d1ca passed absent-cookie and actual cold-start/all-three-diagnostics proof | Maintainer/P0-12 infrastructure owner; source review and scoped rollout before shared RabbitMQ/worker enablement; runtime risk not declared resolved |
| RISK-14 | Runtime base packages exceed the P0-14 scanner gate | Approved local remediation: API0 Critical/82 High (24 CVEs), web0 Critical/High plus3 Medium; inventories2939/164 verified; full stage still fails. Live API retains previously observed vulnerable versions because no deployment occurred; no exploitation or harmlessness claim | P0-14/security; [fresh triage and bounded next remedy](../security/P0-14_CONTAINER_TRIAGE.md), conditional maintainer acceptance at882249e on2026-12-05; retain failed raw scan and current platform. [FOLLOWUP-P014-01](../implementation/phase-00/P0-14_CONDITIONAL_ACCEPTANCE.md) before P0-16/Phase1/expanded use; no suppression or deployment authorized |
| RISK-15 | System-library updates leave a distinct bundled TLS copy and metadata-audit blind spot | Actual native receipt measures system OpenSSL3.5.10, cryptography4.1.1, psycopg-binary3.5.9; no verified fixed compatible wheel or backport provenance; no image-wide fixed or exploitability claim | P0-14/security; DEC-P014-01 declined; conditional Phase0 risk acceptance preserves this open concern. [FOLLOWUP-P014-01](../implementation/phase-00/P0-14_CONDITIONAL_ACCEPTANCE.md) requires reassessing copies/paths and host/dev/CI exposure before closure/expanded use; unchanged scanner gates |

ROADMAP proposals PLAN-01-001/PLAN-02-001 retain provider/consent/coverage/cursor/
freshness reconciliation. At12/16 accepted Phase0 tasks, the maintainer authorized
Phase1 documentation preparation; its provisional reconciliation/pack is in review.
A twelfth task only in review is projected75%, not an actual milestone. This
register authorizes neither Phase1 implementation nor production rollout.
