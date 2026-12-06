# Financial Copilot risk register — P0-11

Current maintainer disposition (2026-12-05): P0-09/P0-14 accepted at checkpoint `8ada042` with follow-ups under [the effective decision](../implementation/MAINTAINER_CONTINUATION_DECISION.md). RISK-14/15/16 remain open attention items; earlier wording that the new source was unaccepted is historical. Keep scanner failures visible and revisit before expanded exposure/live use. P0-16 consolidated setup/demo/ADR/operations follow-ups are listed in its [completion assessment](../implementation/phase-00/reports/PHASE_00_COMPLETION_REPORT.md).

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
| RISK-14 | Runtime packages exceed the P0-14 scanner gate | Current Debian/C candidate:0 Critical/61 High (17 CVEs), API2981 components; web0 Critical/High and3 Medium. All six available installed security updates applied; no pending installed upgrade. Raw stage still fails; live image unchanged | P0-14/security; [fresh reconciliation](../security/P0-14_API_CVE_RECONCILIATION.md). Original conditional882 acceptance preserved, not transferred to new source/CVEs; unchanged thresholds and FOLLOWUP-P014-01 before closure/expanded use |
| RISK-15 | Bundled TLS and metadata-audit blind spot | Candidate runtime/test use C-only Psycopg3.3.9 with loaded Debian libpq17.12/OpenSSL3.5.10 and no binary/private libraries; native/libpq TLS checks pass. Default operator/host-CI binary wheel remains separately limited; zero metadata matches do not prove native safety | P0-14/security; Debian C strategy authorized separately from declined Wolfi experiment. Review candidate/source and host/dev exposure under [FOLLOWUP-P014-01](../implementation/phase-00/P0-14_CONDITIONAL_ACCEPTANCE.md); no deployed/global fix claim |
| RISK-16 | System libpq adds newly catalogued transitive advisories | Fresh scan adds2 High CVEs/6 matches. Exact-image audit: DIGEST plugin/package absent, runtime SASL exposes EXTERNAL only; GSS acceptor code is present, but only libpq initiator consumption observed across802 ELF files. This supports review candidates, not exceptions | Maintainer/P0-14 security; [17-CVE applicability audit](../security/P0-14_CVE_APPLICABILITY_AUDIT.md). Review binary/package and indirect/static paths; all matches remain visible and old conditional acceptance does not cover them |
| RISK-17 | Existing populated Sandbox Profile repair exposes a temporary Profile-wide capability | Accepted ADR-019: sole Owner/full exact inventory, pinned source/namespace/consent generations, one memory-only SDK flow and independent encrypted revocation cleanup; replaced IDs fail closed | P1-07/P1-25/operator; synthetic-only residual, vendor-hosted repair/cleanup proof before external enablement. P1-21 retains broader retention/restore work; no production rights or phase acceptance |

ROADMAP proposals PLAN-01-001/PLAN-02-001 retain provider/consent/coverage/cursor/
freshness reconciliation. At12/16 accepted Phase0 tasks, the maintainer authorized
Phase1 documentation preparation; its provisional reconciliation/pack is in review.
A twelfth task only in review is projected75%, not an actual milestone. This
register authorizes neither Phase1 implementation nor production rollout.
