# P0-13 — authorized existing review rollout

Date:2026-12-04. Status: deployed/healthy; see the
[actual publication receipt](P0-13_PUBLICATION_RECEIPT.md). The pre-deployment plan
and discovered baseline below are preserved.
Authority: maintainer «принято. раскатай в прод.», clarified as «Обновить
fincopilot.rootnode.cv, сохранив review/synthetic». Accepted implementation:
422ed73d87dbe3c37b455966dd2263bb6b9903d1. Acceptance metadata and this operational
plan add no runtime code. No Phase1/production-data/provider/LLM authorization.

## Discovered baseline and scope

Existing healthy release review-20261203-82ea9ba at source82ea9ba; six services on
the existing4GiB/20GiB review guest. Applied head review_0008; original dirty dev
checkout/data and previous immutable release stay preserved. Current free disk
4263190528 bytes before packaging/build; enforce the existing4,000,000,000-byte
deployment reserve. No automatic global prune, resizing or public metrics route.

Ship the accepted P0-13 API/CLI logging/private metrics and accepted P0-12
prerequisite code. Renderer inherits API metrics9001 from source Compose, inside
the private network only. Worker profile remains opt-in; no RabbitMQ/worker
service, operator principal/scope or financial processing is enabled on review.
Web source is unchanged; image/source fingerprints still must match the exact
selected release. Additive p012_0009 creates scoped worker schema/functions only;
no financial row or applied predecessor is changed, no worker login enrolled.

## Procedure and gates

1. Export exact committed source into a separate immutable checkout. Verify full
   source digest, pinned runtime/image-input fingerprints and applied history.
   Generate private staged progress showing9/16 accepted tasks; do not publish yet.
2. Build/select immutable API/web runtime images; enforce resource reserve before
   maintenance. Preserve current images/configuration/metadata and timer state.
3. Change only the FinCopilot virtual host to observed normal-HTTPS503 maintenance,
   preserving the surrounding Caddy configuration, policies, DNS/NAT and TLS.
4. Under existing operation/resource locks, pause only review periodic jobs and
   scanner. Quiesce writes, create encrypted consistent DB/blob/config backup and
   prove isolated restoration/owners/ACL/RLS before migration. Never reset live DB.
5. Execute guarded review deploy with exact source/image approval and fresh
   maintenance receipt; apply accepted additive p012_0009. Verify pre-existing
   financial/security fingerprints unchanged except the migration-version row;
   new worker tables empty with no enrolled authority. An incompatible failure
   retains maintenance and requires consistent recovery/forward repair, not blind
   old-image rollback over changed schema.
6. While maintenance remains, verify six healthy services, actual private metrics,
   no host9001/public metrics exposure and redacted structured request events.
   Use a separately scoped temporary synthetic probe for real Keycloak/BFF and
   financial negative access checks; never reset human passwords or submit notes.
7. Restore only the same virtual-host route; verify normal-certificate HTTPS,
   authenticated probe positives, anonymous/foreign/admin/metrics negatives and
   original product refresh behavior. Disable probe/revoke its grants afterward.
8. Publish factual healthy release metadata only after verification. Point the
   existing two periodic service units to the exact immutable accepted checkout;
   preserve timer schedules/previous units and resume their prior active state.
   Record actual commands, revisions, proof and limitations in a follow-up receipt.

## Evidence and limitations

Accepted implementation evidence:259 tests,80 actual worker/PG/RabbitMQ cases,
65 baseline DB cases plus clean/recovery/stopped-DB, recorded in the
[P0-13 report](../phase-00/reports/P0-13_REPORT.md). Those are implementation
evidence, not a substitute for new rollout/restore/authentication checks.
Acceptance metadata regression:2 targeted progress tests, repository syntax/
hygiene, Ruff and whitespace checks passed before release packaging.
Final threat model, general production readiness and hosted Prometheus/Grafana
remain outside this rollout. Existing synthetic review ingress/policy expiries
and separate tenant/source/consent authorization remain in force. No task or
phase is selected after this deployment.
