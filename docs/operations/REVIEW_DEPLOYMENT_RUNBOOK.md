# Review deployment and recovery runbook

Verified 2026-12-22: application remains `review-p225-progress-3da163c`, source
`3da163c8cd47eefe63a73f7ff9f11f9b556c669b`, recorded schema p229_0070 and 48
closures at release. Main now has 50 closures after accepted P2-24 integration.
The previous publications at b4d864b2/e0c0ddb1 reflected 50 closures and the
started phase review. Current public source 17874afc has 51 closures after
scoped P2-30 acceptance, with P2-52 in review. The
[December 22 audit](../implementation/review-environment/reports/ROADMAP_AUDIT_2026-12-22.md)
matches the committed source and protected publication receipt, then preserves
the existing progress/sync pair. No metadata rewrite, app rollout or migration
is performed. All six services remain healthy and unchanged during verification.
Phase acceptance, full hosted capability evidence and candidate CI proof remain
separate; no existing finding is relabeled as remediated.

Historical observation — 2026-12-20: `review-p225-progress-3da163c`, source
`3da163c8cd47eefe63a73f7ff9f11f9b556c669b`, released 2026-12-20T06:34:26.292308Z.
Both release markers are healthy; six services are healthy. Protected deployment
state records schema `p229_0070`, preserved data/security, private smoke/metrics
checks and empty worker state. These are retained deployment records, not those
tests rerun by the daily audit. The release source contains 48 listed closures.
Later accepted P2-25 metadata at source 1bdb24c3 brings the public list to 49.
The [December 20 audit](../implementation/review-environment/reports/ROADMAP_AUDIT_2026-12-20.md)
checks source/receipt agreement and preserves the existing valid projection.
At that earlier audit, main recorded 45 closures and P2-24/P2-30 were open on the newer branch.
No app rollout, metadata rewrite, authority grant or provider operation occurs
in this audit. Original CI limitations are not relabeled as passing.

Historical release b6e951af and its later metadata-only publications are retained
in the [application receipt](../implementation/review-environment/P2-34_PUBLICATION.md),
[P2-51 receipt](../implementation/review-environment/P2-51_PUBLICATION.md) and
[December 19 audit](../implementation/review-environment/reports/ROADMAP_AUDIT_2026-12-19.md).

Management connection: `ssh -o BatchMode=yes fincopilot-dev`, currently
192.168.88.56/Userfincopilot after the maintainer's DHCP correction. Local alias
retains strict verification against the previously trusted.57 host identity;
no key-check bypass or server-key replacement. See [restored connection evidence](../implementation/review-environment/reports/ROADMAP_CONNECTION_RESTORED_2026-12-16.md).

Management access was restored on 2026-12-16 after the
[initial audit](../implementation/review-environment/reports/ROADMAP_AUDIT_2026-12-16.md).
The [release receipt](../implementation/review-environment/reports/ROADMAP_PUBLICATION_EB45D5B.md)
records the verified backup and deployment of `eb45d5bc` with P2-44 visible.
Check the live reader and ancestry under the operation lock before each
metadata publication. Preserve the previous valid snapshot and its receipt.

Historical release — 2026-12-15: `review-p225-progress-d1e522d`, exact source
`d1e522dc3110efcb4ecf69f88bdae3f70d8c195c`, recorded schema `p225_0059`.
The [actual publication note](../implementation/review-environment/P2-25_P2-42_PROGRESS_D1E522D.md)
records publication from the working branch without main integration, protected
restore before0055→0059, six healthy services and private/public browser checks.
The [daily audit](../implementation/review-environment/reports/ROADMAP_AUDIT_2026-12-15.md)
independently confirms marker/source/reader/HTTPS consistency; it performs no rollout.
Do not prepare/import/restore older main as if it represents this runtime schema
or the existing realm registration setting. Use the source-bound current release/
recovery records. P2-25/P2-42, image-audit and phase/load limits remain open.

Previous verified release: `review-p225-progress-6fe9385`, source
`6fe93859637fe62d3754878f75714205868a6651`, schema `p225_0055`, review/synthetic.
See the [actual publication](../implementation/review-environment/P2-25_PROGRESS_PUBLICATION.md)
and minimized receipt. Six healthy services, consistent encrypted backup and
isolated restore, original data/security/credentials, actual private/public HTTPS
browser checks, probe cleanup and source-bound schedules are verified. Progress
remains Phase2/P2-39,27of52 listed closures; P2-25 remains in progress. Processing
activation/load/phase acceptance are separate. Native regression is explicitly
mixed-source with exact unchanged-input proof, not a new-head full rerun. Hosted
CI/image audit still have the recorded follow-ups; do not claim them green.

Current operational registration setting — 2026-12-14: the maintainer authorized
self-registration for this review/synthetic realm. Live registration and the
current protected seed are enabled; the genuine public HTTPS signup form is
verified. Signup grants no organization or financial access. The canonical
new-instance template still defaults off; reconcile this recorded activation
before prepare/import/restore. See [activation and rollback evidence](../implementation/review-environment/REVIEW_REGISTRATION_ACTIVATION.md).

0054 adds default-Mock origin columns;0055 changes only the existing private reset
leaf batch128->32, preserving OID/owner/ACL/security/body otherwise. Preserve sealed
migration history; changed-head rollback requires a verified compatible forward
repair or consistent protected restore, never an improvised downgrade.

Operational finding: existing gateway health probes /login through web. Planned
web quiescence can mark that already-running gateway unhealthy and make a combined
Compose wait refuse during recreation even as the new services recover. Keep
maintenance and original recovery evidence; verify all six actual source-bound
services, expected migration head and original rows/security before continuing
post-deploy checks. Do not repeat migration, recapture the pre-upgrade baseline,
relax health checks or publish healthy metadata from a failed invocation. This
release used the preserved original baseline and unchanged post-deploy checks;
the failed first attempt remains retained beside the verified forward resume.

## Historical publication records

Historical verified release: `review-p238-e485daa`, exact source
`e485daa2e1bc33568ae90c90ff3f20c27eba6550`, schema `p238_0053`, review/synthetic.
The [actual P2-38 receipt](../implementation/review-environment/P2-38_PUBLICATION.md)
records healthy publication2026-12-12T21:08:31.343657Z, immutable images, six services,
actual private/public browser checks and preserved data/security/credentials.
The2026-12-13 [metadata refresh](../implementation/review-environment/reports/ROADMAP_AUDIT_2026-12-13.md)
updates only roadmap evidence to local P2-39/27closures; it retains this runtime,
both release markers and all container identities/images/start times. It neither
activates shared P2-39 capture nor deploys the incomplete P2-25 integration.

Published review/synthetic — 2026-12-12: `review-p231-9769670`, source `9769670`, schema `p231_0052`. Six steady services and private/public browser checks pass; original data/security and human credentials remain. Roadmap: Phase2/P2-31,25 of52 listed closed; load and processing activation remain separate. See [publication evidence](../implementation/review-environment/P2-31_PUBLICATION.md). Earlier release/checkpoint paragraphs retain their historical scopes.

Historical verified release: `review-demo-recovery-679ec09`, source679ec09, schema
`p216_0043`, review/synthetic. See [actual demo workspace recovery publication](../implementation/review-environment/DEMO_WORKSPACE_RECOVERY_PUBLICATION.md).
Immutable checkout: `/srv/fincopilot/review-source-679ec09`. API image/schema and
original data/security/credentials are retained.223frontend/23browser and actual
OIDC/Salaried activation/periodic retention pass;6services and private/public
hosted auth are verified. Existing timers and source pins are restored; worker,
provider and privacy processing remain disabled. Earlier receipts follow.

Previous verified release: `review-sessionfix-183bede`, source183bede, schema
`p216_0043`, review/synthetic. See [actual organization revalidation publication](../implementation/review-environment/SESSION_REVALIDATION_PUBLICATION.md).
Immutable checkout: `/srv/fincopilot/review-source-183bede`. API production source
and its previous healthy immutable image are retained; only the web repair is
promoted. Six healthy services and private/public hosted auth are verified, with
data/permissions/credentials/schedules preserved. Prior release records follow.

Previous verified release: `review-p216-07038f7`, source07038f7, schema
`p216_0043`, review/synthetic. See [actual P2-16 publication](../implementation/review-environment/P2-16_PUBLICATION.md).
Immutable checkout: `/srv/fincopilot/review-source-07038f7`. Six services and
private/public hosted OIDC are verified; existing data/security, human credentials
and schedules are preserved. Roadmap is Phase2/P2-16,17of52listed closed steps,
without an approved mandatory percentage. Earlier release records below are historical.

P2-16 integration adds single-head p216_0043 after the empty p216_merge1 join of
sealed p215_0042 and p226_pref1. Preserve both predecessor bodies/parents and their
history.0043 adds only the Owner plan-picker read function; no rows are rewritten.
Use the protected full upgrade/restore/quarantine procedure below before traffic.
Rollback compatible application source while keeping schema/data; do not downgrade
sealed branches or drop presentation/planning/staff records. This is source guidance,
not permission or evidence of a review deployment.

Source0042 adds a required protected-recovery step; this paragraph does not claim
that0042 is deployed. Keep restored databases offline from application and worker
traffic until migration and `privacy_lifecycle.replay_authority` finish. That
operator-only routine now unconditionally quarantines all restored staff analysis
authority **even if the external privacy head already matches**. Never skip it
because the head is current. Customer agreements become technical `quarantined`
state (the original customer `recorded_at` is preserved), source-review rights and
delegations become inactive, and stale request receipts are cleared. Require fresh
customer agreement/source permission and administrator delegation before staff
reads. This deliberately conservative restore behavior avoids resurrecting access
from a backup predating withdrawal. No new retention period or provider rights are
introduced. See [the API contract](../architecture/ANALYTICS_API.md).

Previous verified release: `review-20261209-p211-c98cd65`, sourcec98cd65, schema
`p214_0040`, review/synthetic. See [actual receipt](../implementation/review-environment/P2-11_PUBLICATION.md).
Immutable operator checkout: `/srv/fincopilot/review-source-c98cd65`. Existing
periodic pins/schedules restored; Phase2/P2-11 count12/52 and P214in_progress,
Owner isolation/Observer/private-public hosted OIDC verified. Current GitHub CI
browser/image follow-ups are recorded separately, not declared green. Earlier
release paragraphs below retain their historical evidence.
Production web builds regenerate next-env.d.ts: use an owned disposable build
checkout, verify/restore only that generated file to the selected source, then
build the source-bound image from the clean commit. Never relax source digest
validation or promote an image labeled from a dirty generated checkout.

Latest verified release: `review-20261207-p119-91255b1`,
source `91255b141bba7266081b6b9cabddb2a46019f7c4`, schema `p118_0028`;
see [actual receipt](../implementation/review-environment/P1-19_PUBLICATION.md).
Its immutable checkout is `/srv/fincopilot/review-source-91255b1`. Provider workers
remain disabled. The [Phase1 checklist correction](../implementation/review-environment/reports/ROADMAP_PHASE1_CHECKLIST.md)
was historically accepted at846b2fb with compatible API/web. The latest release
retains26 listed/19 completed, null percentage and the accepted0023–0028 upgrade.
Keep that compatibility in later releases.
Preserve identities, consent, review data and exposure policies.

Historical release: review-20261205-p104-e6686e1 at source e6686e1, schema p104_0013, published healthy 2026-12-05 23:30 UTC. See [P1-04 receipt](../implementation/review-environment/P1-04_PUBLICATION_RECEIPT.md). Six services were healthy, review/synthetic only, no worker/provider activation. Scan/backup jobs then pinned /srv/fincopilot/review-source-e6686e1; the earlier P0-13 deployment details below are historical. Preserve existing identities, explicit consent requirements and exposure policies.

Historical release: review-20261204-p013-ccf448c; accepted runtime422ed73 with
acceptance-only release metadata atccf448c. See the
[P0-13 publication receipt](../implementation/review-environment/P0-13_PUBLICATION_RECEIPT.md).
Schema is p012_0009, metrics are private, worker/RabbitMQ remain disabled.
Prior82ea9ba/80c5aa6 source/configuration/recovery evidence is preserved, including
the [prior refresh receipt](../implementation/review-environment/REFRESH_PUBLICATION_ACCEPTANCE.md).
Public deployment and runtime recovery checks are recorded in the work-item
SOURCE_PUBLICATION_ACCEPTANCE document. Final task acceptance is pending. Only
commands explicitly implemented below are available; future releases retain
independent source-bound approval and maintenance/recovery gates.

1. Verify accepted source, source/content/image digests, closure, owned guard and
   current health. No deployment from base Git HEAD without the accepted changes.
2. Run `uv run python scripts/review-stack.py prepare` as the named guest operator;
   private config remains outside checkout. Preserve original dev images/state.
3. Generate public projection with `uv run python scripts/review-sync.py --output
   <absolute protected progress directory> --source-commit <verified-commit>`. The
   exact committed export is required for deployment. Without this option a local
   preview is marked working_tree; it cannot be promoted. Preserve last valid snapshot on error;
   show stale/unavailable states. CI later calls the same command under P0-14.
4. Install/check the dedicated confined scanner with the reviewed scanner-setup
   script. Verify real clean/EICAR verdicts and current definitions; no fake scan.
5. Initialize encrypted backup repository once, then run `scripts/review-backup.py
   verify-fixture` and `check`. File fixture verification is not an application DB
   restore. The consistent application recovery routine must verify both databases,
   blobs, private realm/config, hashes, ownership/ACL and runtime access matrix.
6. Select a source/image-bound independently accepted release. Under the shared
   operation lock, quiesce review writes, take/prove the consistent backup, apply
   only approved additive migrations, start exact images and run auth/health/browser
   checks. Publish revision/time/health only after these pass. Failures keep public
   ingress closed; no blind old-image restart over an incompatible schema.
7. Validate current Caddy/DNS/policies diff, then the named ingress change. Test
   anonymous/foreign-project/internal-note/direct-origin denial and authenticated
   reviewer/owner positives. Confirm other services and policy expiries unchanged.
8. Prove notes/files survive restart/update, review account lifecycle and restore
   before independent final acceptance. Enable daily protected backup only for the
   review project, retain seven daily recovery points; no unrelated backup jobs.

After failed migration use reviewed forward repair or the exact proven DB/blob/
realm/config set and matching images. Do not claim a partial binary rollback as
recovery, or discard newly submitted feedback silently. Restore into owned isolated
resources first; never extract uploads into source/public paths or execute contents.

Backup target is the dedicated Proxmox SFTP chroot, encrypted at rest. Protect the
restic key independently; current-user DPAPI recovery custody is on the control
host outside this VM. Access shell/forwarding are disabled. Root host loss still
needs a separately approved independent failure-domain copy. Ongoing dev backups
remain owner-deferred. No backup or credentials enter Git or customer snapshots.

## Publishing development progress independently

`/roadmap` periodically rereads `/srv/fincopilot/review/progress/progress.json`.
It does not read Git directly. Existing scan/backup timers do not run review-sync;
Git push or task acceptance alone therefore leaves that snapshot unchanged.
Until the separately authorized P0-14 publication pipeline exists, publish a new
customer-safe committed projection as an explicit acceptance/handoff step.

Use a clean source checkout at the intended committed revision, update both task
manifest/report and `docs/product/progress-public.json` acceptance evidence, run
the progress snapshot tests, then stage with `scripts/review-sync.py --root
<clean-source> --output <protected-staging-directory> --source-commit <revision>`.
Validate the staged projection with the deployed API's ProgressSnapshot schema
before publishing. Preserve the previous progress/sync-state under protected
deployment records, acquire the existing review operation lock followed by the
snapshot sync lock, and use the same atomic publisher for the live progress path.

This updates development status only. Do not change release.json, deployment.json,
runtime source/image selection, applied migrations, data, identities or schedules.
The page must continue to distinguish newer repository progress from the older
deployed release. Verify the mounted reader's count/revision and non-stale state;
the authenticated UI picks it up on its next refresh. Record actual publication
evidence separately from application deployment. Never derive acceptance from
a branch merge or export a working-tree/secret/unreviewed private projection.

## Private candidate and reviewer enrollment

`python3 scripts/review-stack.py candidate --descriptor <private-file>` runs an
explicit loopback-only candidate after verifying the accepted financial baseline,
exact committed source projection, immutable images and production-input image
fingerprints. A descriptor uses decision `candidate_for_review`, work_item
`INFRA-REVIEW-01`, scope `loopback_only`, release_id, source_commit,
source_content_digest, api_image and web_image. It is not an acceptance record.
`deploy --approval <private-file>` separately requires decision `accepted` and an
independent reviewer. Never fabricate either human acceptance or a healthy release
marker. Public ingress remains a separate guarded change after acceptance.

Stable `deploy` additionally requires `--maintenance <private-receipt>`: source
commit, instance_id, host `fincopilot.rootnode.cv`, state `maintenance`, HTTP503 and
timezone-aware observed_at within five minutes. The operator must actually put
the named ingress into maintenance and verify it; the receipt does not change
Caddy by itself. Keep it closed throughout migration and authenticated validation.
Rendering profile updates is inside the backed-up deployment/rollback boundary.
Same-schema automatic rollback requires the same immutable backend image, or
explicit `rollback_compatible: true` in independent stable release approval. It
restores previous configuration, images and deployment metadata. Changed/unknown
schemas require deliberate consistent restore or forward repair; no blind binary
downgrade. A rollback marker is operational evidence, not implementation acceptance.

After an approved sequential pause, `resume-dependencies` starts the exact previous
PG/Redis/Keycloak configuration and checks its schema. It applies no migration and
does not promote the application. Never reconstruct persistent volumes using an
arbitrary current source tree. The review network reserves a separate dynamic IP
range so PostgreSQL cannot take the gateway's fixed trusted proxy address.

The maintainer requested all five role accounts. On the private owned review stack,
run `python3 scripts/review-enroll.py --escrow
/srv/fincopilot/review/reviewer-accounts.private.json`. It creates one distinct
`review-<role>` login for each role, with random temporary passwords and required
password change. It refuses unmanaged identities and never creates financial
tenant/workspace grants. Repeating the command verifies existing managed grants
without rotating credentials. Partial failures leave disabled accounts or the
private escrow for deliberate recovery; inspect before retrying. Protect the
escrow with mode0600 and transfer only through an encrypted operator channel into
control-host current-user DPAPI custody. No credentials belong in chat, Git,
screenshots, browser traces or test reports. These are role-specific review logins;
enroll named individuals before broader customer collaboration.

The enrollment identity receipt pins immutable provider subjects. Mutable or
unsupported custom profile attributes are not ownership evidence. Existing names
with a different/unrecorded subject are refused. Placeholder `example.invalid`
addresses are synthetic profile metadata, remain unverified and authorize nothing.
The private escrow and identity receipt are included in encrypted recovery sets.

The maintainer separately authorized financial demo access for all five accounts.
After the portal-only isolation check, run `python3 scripts/review-seed-finance.py`.
It is an explicitly scoped toy review fixture, not P0-10 or a general reset/seed
engine. It creates one separate synthetic demo tenant, five tenant_user grants,
ten individually owned Personal/Business workspaces, ten mock checking accounts
and twenty fictional transactions through existing app-role/RLS writers. Existing
Owner-only financial behavior is reused; each account sees its own fixtures.
The portal Viewer stays read-only in collaboration. Financial demo permissions are
independent and explicitly authorized; no financial role follows from a portal role.
Reruns reuse fixed IDs and never overwrite user edits or immutable source revisions.

`python3 scripts/review-stack.py scan` processes a bounded quarantine batch using
the real private scanner. `backup` quiesces API, web and Keycloak, captures both
databases and blob/config state, encrypts it off guest, restores into new disposable
PostgreSQL and checks data fingerprints, ownership, ACL, RLS and positive/negative
runtime authorization. It resumes the same images unless deployment holds the
successful recovery barrier. This command must pass before persistent review
content is exposed. Actual consistent database/blob/config recovery, compatible
rollback and stable daily backup rehearsals have passed. Recovery used new isolated
PostgreSQL resources and protected extraction; no destructive in-place disaster
cutover was performed on active review data. Follow the deliberate recovery gate
before any real cutover; restore proof never authorizes silent write loss.

Restoring the consistent DB/blob/config set uses a fresh empty Redis session store.
Do not resurrect old BFF sessions or revocation state from an inconsistent cache
copy. Hold ingress in maintenance for330 seconds after stopping the old issuer,
covering the accepted315-second token lifetime plus15-second verification leeway;
then require fresh sign-in and positive/negative authorization checks. Recovery
retains immutable issuer/subject identities and financial source data.

After automated first-use validation, run enrollment with
`--require-password-change` against the existing protected escrow/identity receipt
to require another change for the first human use. This preserves all other
required actions and does not reset the current password or financial grants.
Refresh encrypted control-host custody from the current escrow; initial temporary
passwords are no longer valid after validation changed them. Never output the
escrow to a terminal or include it in an issue/PR.

The protected applied-migration ledger records normalized source hashes and the
actual database head. Deployment refuses changed applied files or a mismatched
instance/head. Initial review_0008 ledger creation compared all eight files to
the first-applieddf16a649 commit; subsequent changes must append migrations.
Full source-tree verification also rejects operator/documentation drift from
the selected commit, even if production image fingerprints remain unchanged.

`python3 scripts/verify-review-rollback.py` is a loopback-only fault drill:
inject an actual failing Docker gateway health check, expect deployment failure
and automatic same-backend/same-schema rollback, then compare exact prior
configuration, all application data/security fingerprints and six healthy services.
It makes a new consistent encrypted recovery proof first. It cannot authorize
stable deployment or claim recovery across an incompatible schema.

## Scoped transport and periodic operations

The source-owned `infrastructure/review/ingress-tunnel.py` has three explicit
operator steps: `proxy-prepare` on the existing Caddy host, `guest-install
--public-key <dedicated-client-public-key>` on the guest, and `proxy-start
--public-key <guest-host-public-key>` on Caddy. Retrieve that host key through the
already trusted guest SSH channel. Never copy a private key between hosts.
Dedicated system identities use nologin; the private key stays on Caddy. The guest
root-owned authorization permits only the proxy source and local forwarding to
127.0.0.1:23000, no shell, remote forward, agent, X11 or PTY. The client pins the
guest host key and binds only proxy loopback. Validate sshd before reload; preserve
all unrelated SSH users/configuration. `verify-tunnel.py` tests actual channel
refusals, LAN-origin denial and unauthenticated401 through the real tunnel while
the private candidate is running. This transport never changes public Caddy/DNS.

Four source-owned systemd templates provide a30-second bounded quarantine poll
and daily04:15 UTC backup with up to10 minutes jitter. They call
`review-periodic.py scan|backup`, acquire the shared operation lock and recheck the
independently accepted source, successful release identity, image selections and
applied migration ledger. Any source drift fails closed. They require the existing
trusted operator's guarded sudo Docker access; do not describe that as an
unprivileged container sandbox. Explicit `--candidate` is only a manual private
rehearsal; stable timer commands never include it. Backup lock contention/failure
uses at most five15-minute retries in two hours; scan contention waits for the
next poll. Do not enable these timers before source acceptance/stable validation.

Daily recovery snapshots have distinct `fincopilot-review,daily` tags. Only after
a full restore succeeds does retention dry-run select seven daily points grouped
by host/tags, ignoring the temporary packet paths. Validate every selected ID,
hostname and exact tag set, retain the newly proven point, then remove only those
explicit daily IDs. Manual/pre-upgrade `review` and verification copies are never
selected by this policy. See the [official restic retention contract](https://restic.readthedocs.io/en/stable/060_forget.html).
Seven daily points means seven days containing backups; no seven-day operating
history is claimed by an initial rehearsal. Existing manual recovery evidence is
preserved. Capture release/snapshot metadata with each encrypted packet.

The consistent backup briefly pauses API/web/issuer while capturing and verifying
the recovery set; use the documented nonproduction maintenance window. Scheduling
does not deploy code. Inspect private success receipts/systemd failure state;
never publish credentials or uploaded content in job logs. After independent
acceptance, install only the four named marked units, run systemd-analyze verify,
daemon-reload and explicit one-shot positive/negative checks before enabling timers.

## Current deployment and handoff

Current publication: review-20261206-p110-23ea159, source/operator pin
`/srv/fincopilot/review-source-23ea159`, schema p110_0018. See
[P1-10 actual receipt](../implementation/review-environment/P1-10_PUBLICATION_RECEIPT.md).
Older source/expiry paragraphs below preserve previous operational evidence.
Recovery compares captured actual runtime account scope with the restored copy;
it no longer assumes a fixed two-account demo inventory. Existing backup packets
and unrelated policies remain preserved.

P0-14 separately prepares [accepted-state roadmap automation](ROADMAP_AUTOMATION.md).
Its fixed trusted-main/data-only publisher and dedicated timer are candidates until
independently accepted and installed. It must never replace the immutable operator
source pin of the scan/backup jobs, deploy application code or rewrite runtime markers.

The deployed operator source is a separate read-only sibling checkout at
`/srv/fincopilot/review-source-ccf448c`, commitccf448c, release
`review-20261204-p013-ccf448c`. Read-only systemd inspection during P0-14 on
2026-12-04 verified this WorkingDirectory/ExecStart pin for scan and backup.
The earlier82ea9ba checkout and original `review-source` at80c5aa6 remain
historical recovery material; this documentation correction changes no service.
Render only the template
WorkingDirectory/ExecStart path from `/srv/fincopilot/source` to that approved
checkout (currently `/srv/fincopilot/review-source-ccf448c`). The shared private
review base remains the sibling `review` directory.
This isolates periodic jobs from subsequent development/documentation changes.
Future accepted releases need a new verified checkout, consistent backup, operation
lock and reviewed unit-path update; never repoint active jobs at arbitrary HEAD.

Both stable one-shot services passed with candidate_test=false, then polling and
daily timers were enabled. Backup is04:15 UTC with up to10 minutes jitter; current
next-run time and success receipts are operational facts, not Git task acceptance.
Latest16-file stable recovery set includes release/progress metadata. Manual and
pre-upgrade copies are outside daily pruning. Keep current source/pin/config/key
custody when following the recovery procedure.

The owner selected24h WAN windows through RootNode. Preserve them instead of
resetting to permanent access. Host expires2026-12-04 18:46:55 UTC; roadmap/API
scope expires18:47:02 UTC. Closing either scope cancels matching external streams;
the first expiry closes roadmap access too because both scopes must be open.
After expiry LAN/VPN operation continues; only the owner may extend public access.

Five requested logins are review-administrator, review-developer, review-owner,
review-reviewer and review-viewer. Initial credentials required a first-human
password change; do not assume issued escrow passwords remain current afterwards.
Deployments must not reset passwords or rearm required actions for these accounts.
At the maintainer's request, the protected handoff file is
`/home/fincopilot/access/credentials.txt` (0600, directory0700), outside the web
root and Git. Guest administration uses the existing pinned SSH key; no guest
password/private-key copy was created for this handoff. Original DPAPI custody is
outside Git; the earlier local masked GUI handoff was declined. Named individual
enrollment remains required before broader customer collaboration; project and
financial permissions remain independent.

Review is active within the approved sequential4GiB/20GiB operating window. Dev
containers/data/images are preserved and paused. To switch back, close only the
FinCopilot WAN scopes through real owner controls, put the Fin virtual host into
maintenance, stop review timers/services/scanner, verify no review operation owns
the lock, then start only existing original dev containers and verify p007_0004.
Do not run current migrations against dev or rebuild it as part of that switch.
