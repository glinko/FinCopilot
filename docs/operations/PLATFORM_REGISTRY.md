# Platform organization registry

## Isolated development only

The maintainer approved this limited application of [ADR-026](../decisions/ADR-026-phase-02-registration-and-tenant-management.md) on 2026-12-16. Only the isolated development instance with synthetic data and the development issuer is eligible. Do not enable on the shared review portal.

1. Sign in using the isolated issuer. Open `/platform/` in the same browser. The inbox belongs to the current verified issuer and subject. It does not require membership or a selected financial tenant.
2. Provision management authority through the existing manual P2-38 process. Registry read, tenant lifecycle and first administrator bootstrap are separate platform grants. The UI needs registry read to show operator controls. An operations reader or tenant administrator receives none of these automatically.
3. Create an unpublished draft using a unique slug and display name. The operator receives no membership. Use the intended existing test identity's immutable subject from the approved fixture. Never enter an email, password or financial information. A second operator may revoke the invitation with current bootstrap authority. Invitations expire in 24 hours. No message leaves the instance.
4. The recipient opens the same page and explicitly accepts. Current identity, original grant and tenant revision are checked again. This grants only the first tenant administrator membership. Admission, branding and financial workspaces have separate controls.
5. Inspect the specific organization before each change. Provide the reason, verify the slug and confirm. A stale or uncertain result requires a fresh read. API clients use the same request ID and exact payload to resolve a retry while authority and result revision remain current. Never replay a stale write with an automatically increased revision.

## Suspension and recovery

Suspension and archive invalidate tenant selection and queued worker authority, revoke pending admission and first-admin offers, and withdraw publication. They preserve memberships, bank facts, consent records and privacy history. A draft archived without an active administrator cannot be reactivated by this route. No deletion or publication is implied.

Recovery requires a current explicit platform lifecycle grant and an active administrator. Old tenant sessions and former public entry do not resume. The user must explicitly select the organization again. Global identity is independent. Recheck affected pending privacy requests, especially jobs with outdated tenant versions. Maintain processing stops and follow the privacy recovery procedure before treating any deletion as complete.

Use a forward fix or a verified protected restore for migration `p248_0060`. Never drop the audit trail. Keep ingress, publication and workers closed during recovery. Apply the privacy replay and manual management grant quarantine. An older snapshot can predate a suspension. Independently reconcile each lifecycle command and public state against authoritative later records before reopening. Without that evidence keep the instance closed. Review each authority manually and issue new invitations when needed.

## API and personal preferences

See [OpenAPI](../api/openapi.json) under `/api/v1/platform-management`. Send the current session generation. Mutations require the existing origin and CSRF checks. Keep proofs, subjects, audit identifiers and filter contents out of logs. The registry returns at most 25 rows per request and contains no customer directory or financial counts. Personal pins keep their order only while tenant revisions remain valid. Saved filters store conditions only and rerun against the current registry. Incompatible conditions are flagged and must not be silently broadened. No new retention period or external delivery is approved.

## Protected statistics on the disposable instance

The maintainer approved a synthetic-only release model on 2026-12-16. Use the development issuer and a dedicated disposable database with lifetime **under 24 hours**. Never use a shared portal, live provider feed or customer record. Keep application identity, migration authority and the release dataset separate.

1. Using the protected migration-owner procedure, supply the existing user UUID, exact active organization, tenant scope, `statistics_read` and the expected grant revision to `app.operations_enroll`. Initial revision is zero. This authorization is independent of registry and financial grants. A registry reader can inspect a detail page without seeing statistics.
2. The protected fixture owner may publish a single release through `app.publish_synthetic_statistics`. Supply UTC observation time, coverage and the permitted synthetic observations for one organization. Use bind parameters and keep inputs out of diagnostics. Never collect amounts, bank identifiers, names, merchants or page content. No HTTP ingestion, external analytics or automatic collection is configured.
3. Read the fixed snapshot using the generated client for `GET /api/v1/operations/tenants/{tenant_id}/statistics` with current browser generation. The response excludes customer references. No date range, export, segmentation or drill-down is supported. Registry filters cannot alter the comparison group. Use the [metric definitions](../implementation/phase-02/TENANT_STATISTICS_PLAN.md).
4. Revocation uses `app.operations_revoke` with exact grant ID and expected revision. Losing any grant retires the shared snapshot conservatively. Suspension, archive, a privacy intent or protected restore removes the values. Regranting authority cannot republish a retired snapshot. Do not drop the release marker to enable a second comparison.
5. After six hours the read returns stale without measures. At 24 hours access is denied to all figures and reads erase the expired values. Destroy the owned fixture before that deadline, including when no further read occurs. The migration owner can run `SELECT app.expire_synthetic_statistics()` for due rows. No persistent cleanup scheduler is installed. Use forward repair or protected restore, quarantine grants and clear releases before reopening. Never use this short-lived protocol as a production retention policy.

## Technical access and incident response on disposable synthetic instances

The maintainer approved this procedure on 2026-12-16. Use the same protected owner channel and revision checks as for statistics. Enroll exact platform scope with no organization for `technical_read`, `incident_read` and `incident_write` individually. For an organization use exact tenant scope and `finding_read` and, for responders, `finding_write`. Organization access also requires current platform management `registry_read`. Write alone never suffices. Verify the signed-in subject and environment before enrollment. Revoke each grant separately. After restore recheck the identity and purpose before any fresh authorization. Never transfer old sessions.

- `GET /api/v1/operations/status` reads local readiness samples only. Unknown and stale (over 60 seconds) need fresh evidence. A process budget denial indicates an observation since process start. It cannot establish current capacity, broker health or worker health.
- `GET /api/v1/operations/incidents` without parameters checks outstanding platform management quarantine. Supply one `tenant_id` for the selected organization's availability instead. Use the current session generation. Changes use POST with CSRF, exact revision and proof. On conflict refresh and reassess. Never replay an old command automatically.
- Assign a current responder or take the issue yourself. Reassign after loss of eligibility. Record only the provided note choices. Verify the underlying state again before resolving. An active organization or cleared management quarantine must be confirmed at write time. Acknowledgment and assignment have no effect on service availability.
- Personal reminders use UTC and cannot hide shared issues or postpone critical warnings. They provide no external delivery. The protected history records actor, change, time and revision. Retain it only until teardown of this disposable instance. Destroy its test volumes and temporary copies together. No production retention or recovery actions are authorized.
