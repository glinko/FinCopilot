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
