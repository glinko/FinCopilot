# P1-04 history — existing review publication receipt

Status: deployed/healthy. Runtime published2026-12-05 23:30:08 UTC
(18:30 America/New_York). Authority: maintainer «Принял. Задеплой и продолжай»
accepting ee51f48a4737eda3e4572a62b41dc9b2179a0583. Review/synthetic only;
no customer banking/provider activation or P1-05 deployment is inferred.

## Exact release

- Release: `review-20261205-p104-e6686e1`.
- Metadata-only release source: `e6686e13337c15695382e81f5bff81e86cb6d5b1`,
  clean immutable checkout `/srv/fincopilot/review-source-e6686e1`.
- API image: `sha256:a1ef3e44588413ad6d3083aeaf785d50eb9aa0edfd1db6f297bfc4b92d91fd2f`.
- Web image: `sha256:14f4a8de9a298d42f8c9bc9f5b4db4618e967fef8162006f9d49825a95a301e0`.
- Schema: `p104_0013`; accepted additive p010_0010/p011_0011/p108_0012/p104_0013
  after predecessor p012_0009. Applied predecessor fingerprints verified.
- Protected consistent recovery snapshot:
  `5bc35dcdf5d373e823a35fd2b0d11f6e367851a0627c4f3332f19cad7b122939`.

## Commands and evidence

Source-bound operator wrappers are protected under `/srv/fincopilot/deployment-records`;
they load the accepted source-owned guards and never print secret configuration.

| Operation | Actual result |
|---|---|
| `p104-prepare-release.private.py` |0; source/content/image fingerprints checked, immutable runtime images built, committed15/16 Phase0 roadmap projection staged, ~10.5GB reserve after build |
| Caddy `fincopilot-p104-ingress.py prepare/maintenance` on existing websrv |0; only FinCopilot host changed, actual normal-certificate HTTPS503 observed; no DNS/NAT/RootNode policy change |
| `p104-deploy.py` |Backup/real isolated restore, approved migrations, source-bound image startup, old financial rows, worker-empty/private metrics checks passed. Initial browser probe failed; this command exited1 and maintenance was retained rather than claiming success |
| Probe diagnosis/recheck |Old P0-13 probe expected removed onboarding fields. Updated only protected probe selectors to accepted Personal/Business wizard; no application/image/source change. Authenticated private recheck passed |
| Recovery and preservation |Real encrypted pg_dump/blob/config backup and isolated restore verified owners/ACL/RLS/fingerprints. Original application rows retained except migration version; new security policies intentionally tighten consent. No automatic consent/provider registration or seed/reset |
| Caddy `restore`; `p104-browser-probe.private.py --public` |0; normal public certificate validation over LAN/hairpin canonical hostname. Real Keycloak/BFF login,32-second poll/DOM/form/scroll preservation, roadmap tab-return state, empty-own/foreign404, no note submission |
| `p104-finish-publication.py` |0; six healthy services, exact schema/history and source, temporary probe disabled/grants revoked, no human password changed, healthy markers published |
| Existing periodic jobs |Scan/backup service source pins updated to exact new checkout; all three previously active scan/backup/signatures timers restored, schedules/scope preserved |

Public checks: `/` and `/roadmap/` return200; anonymous portal API401;
identity admin/metrics404. Public `/metrics` resolves to login HTML, not metrics;
API/private9001 metrics remain inside the private network with bounded labels.
No worker/RabbitMQ or provider authority enrolled. Existing old images/checkouts
and original paused development state remain preserved. Changed-schema failure
would require forward repair/protected recovery; no blind old-image restart.

Normal-certificate authenticated proof is LAN/hairpin, not an off-LAN authenticated
availability claim. Existing WAN access windows/policies remain unchanged. Current
source security findings accepted as follow-ups remain findings, not a new scan pass.
P1-04 real provider mutation/live Sandbox smoke was not added by deployment.
Consents for retained synthetic accounts must be explicitly granted by their owners
through the privacy UI; deployment does not manufacture their consent.

Private receipts/logs: `p104-source.private.json`, `p104-prepare-release.log`,
`p104-deploy.log`, `p104-private-smoke.log`, `p104-public-smoke.log`,
`p104-publication-final.log`; final protected publication record is also under
`/srv/fincopilot/review/p104-publication-final.private.json`.
This receipt records operation evidence, not acceptance of P1-05 or general
production readiness. Next authorized implementation task is P1-05, stopped at review.
