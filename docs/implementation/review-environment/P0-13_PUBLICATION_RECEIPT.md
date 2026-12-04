# P0-13 — review publication receipt

Status: deployed, healthy. Date:2026-12-04. Maintainer accepted implementation
422ed73d87dbe3c37b455966dd2263bb6b9903d1 and explicitly authorized updating
fincopilot.rootnode.cv while preserving review/synthetic. See the
[operating plan](P0-13_ROLLOUT.md). This is operational evidence of the requested
rollout, not production-data authorization, Phase0 closure, P0-08 acceptance or
final acceptance of the separate INFRA-REVIEW-01 work item.

## Exact published source and images

- Release: `review-20261204-p013-ccf448c`.
- Release source: `ccf448c3dd2ff5171d8ab0aa034f039bafc19a58`, immutable checkout
  `/srv/fincopilot/review-source-ccf448c`. It adds acceptance metadata/tests/plan
  to accepted runtime422ed73; no runtime code changed after acceptance.
- Full source digest: `003ba27c6fe797b55ba79f313b35d22565571aa65b8ff3dd867372924c07136e`.
- API image: `sha256:9d50846a88e670b2c31ad0182b8c82090e81395b90fb3d7a7d9ded4e6f8f9a93`;
  source fingerprint `4a450fb5d790a539fb254c714d4405d02894155af9d8febcc4809db26bef5a9d`.
- Web image: `sha256:7f6398ed086c7bf0db8f33928fde1dab81f220828bca93e2fc680ef564f67a44`;
  source fingerprint `b645459eb38299ea93eab649534fb14018b8e60deb4433850bdf5f36f54ebf2e`.
- Healthy release metadata published at13:31:56 UTC (08:31:56 America/New_York).
  Public progress reads9/16 accepted,56.25%; future phases remain unstarted.

## Procedure and actual evidence

All successful command groups below exited0. Operator wrappers live in protected
deployment-records outside source and load the exact source-owned deployment,
backup, image-fingerprint and approval guards. No human password, private key,
bank credential or payload is included in source, stdout or this receipt.

| Command / check | Actual result |
|---|---|
| `python3 /srv/fincopilot/deployment-records/p013-prepare-release.private.py` from exact release checkout | Full-source/installed image-input hashes checked, immutable API/web images built, staged committed9/16 projection generated; free disk4519956480 bytes after build exceeds existing4,000,000,000-byte reserve; no global prune/resizing |
| Release-checkout Python pytest of tests/backend/unit/test_progress_snapshot.py |4 passed,2.69s; no relaxed acceptance/dependency checks |
| Caddy `p013-ingress.py prepare`, then `maintenance` | Full config validation passed; only this virtual host temporarily returned actual normal-certificate HTTPS503. Surrounding hosts/policies/DNS/NAT unchanged |
| `python3 /srv/fincopilot/deployment-records/p013-deploy.py` under existing operation/resource locks | Timers/scanner paused; owned writes quiesced; fresh consistent encrypted backup and real isolated restore completed before additive migration |
| Consistent recovery proof | Snapshot `39ef4a9ecc0118052bc3857a0c14d1d3690cb108da787d67efc93520eddaa5fc`, captured13:26:34 UTC; database fingerprints, owners/ACL/RLS, runtime access and synthetic-finance isolation passed; no in-place restore/reset |
| Guarded deploy and ledger | Applied accepted additive p012_0009 after review_0008; applied predecessor hashes verified; all original app/infra data hashes except the version row and all corresponding security metadata unchanged |
| Worker isolation | New principals/scopes/executions/effects tables empty. No worker/RabbitMQ service or service authority enrolled; original dev resources/dirty checkout and previous immutable images/source preserved |
| API private metric/log probe | Real9001 scrape inside API succeeded with closed label set/no identifiers/default PID metrics; server-generated request ID found in9-field structured health event; API8000 /metrics and queried9001 path returned404; no raw canary in logs |
| `python3 /srv/fincopilot/deployment-records/p013-browser-probe.private.py` behind maintenance | Real Keycloak/BFF login;32-second form/DOM/scroll preservation, roadmap tab-return state, anonymous401, own-empty/foreign-workspace404; no note submitted/human credential changed |
| Caddy `p013-ingress.py restore`; browser probe `--public` | Same browser checks passed through canonical HTTPS with normal certificate validation. Route is LAN/hairpin to public hostname, not an off-LAN authenticated test |
| `python3 /srv/fincopilot/deployment-records/p013-finish-publication.py` | Six healthy services, exact schema/source/images, endpoint negatives and scope cleanup checked before healthy metadata; temporary probe disabled/logout and its project/tenant grants revoked; temporary passwords removed from escrow |
| Monitoring external negatives | VM LAN9001 connection from control computer failed. Public /identity/admin/ and /identity/metrics404; portal anonymous401. Public /metrics redirects to /login, returns HTML200 there and contains no metric exposition; private API /metrics remains404 |
| Source-bound periodic units | Existing scan/backup service paths updated to exact immutable checkout; original unit files retained, schedules unchanged, prior active timers/scanner resumed. New-source periodic scan completed successfully with candidate_test:false |
| Final Caddy/source state | Full Caddyfile byte-for-byte equals pre-maintenance backup; digest `acaa8d507fa226c30a41d9bbeb05d8a52460ac7c741c5eadc5c91f3d1edf960e`. Six services healthy; release.json healthy and progress9/16 |

The first ingress preparation rejected an unrecognized host-line format before
any live edit; the parser was corrected for the existing explicit https:// prefix
and validation then passed. The initial final-HTTP verifier expected public
/metrics404, but found the existing frontend redirect to /login (HTML200). No
metrics were exposed. Verification was corrected to assert the actual login
destination/HTML and absence of metric content, retaining private API404 and
network denial checks. No runtime/source/security assertion was bypassed.

## Recovery, limitations and handoff

No rollback/reset or financial correction was performed. Current schema changed;
blind previous-image rollback over it is prohibited. Use the proven consistent
pre-upgrade DB/blob/realm/config set with matching prior images under maintenance,
or a reviewed forward repair, preserving any post-release feedback. The source
checkout, previous units/configuration and protected recovery point are retained.

The temporary synthetic validation identity leaves a disabled/revoked audit
record; it changed no human credentials, existing financial records or submitted
notes. General production readiness, bank/LLM processing, worker authority,
Prometheus/Grafana hosting and the final P0-11 threat model remain separately
gated. Existing ingress policy modes/expiry times were preserved. The daily
backup schedule is restored; no extra post-release daily backup execution is
claimed. Fresh pre-upgrade recovery and prior implementation restore→p012_0009
evidence remain distinct. No GitHub push/merge or additional development task.

Sanitized operational outputs are retained in protected deployment-records and
ignored local artifacts/p013-deploy.log, p013-public-smoke.log and
p013-publication-final.log. This receipt is a later documentation commit; the
running exact source remains ccf448c, not the receipt's eventual Git revision.
