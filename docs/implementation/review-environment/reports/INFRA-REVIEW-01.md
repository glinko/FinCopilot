# INFRA-REVIEW-01 — implementation evidence

Current follow-up: [background refresh regression remediation](INFRA-REVIEW-01_REFRESH_FIX.md).
The historical checkpoints below are preserved. The maintainer accepted and
published the frontend follow-up at82ea9ba; see its
[publication receipt](../REFRESH_PUBLICATION_ACCEPTANCE.md). The item remains
`review`, awaiting final independent task acceptance.

Status: `review` (deployed; final independent task acceptance pending). Branch `infrastructure/review-portal`; Git base
`0ed9df8591a9ec47ffd9f6ebe20eb9126ce5238c` plus accepted P0-07/closure source and
approved discovery plan; all pre-existing worktree changes preserved. Maintainer
«Подтверждаю» on2026-12-03 accepts the plan. No subagents or AWS resources.

## Reconciliation / baseline

P0-01–07 accepted, foundational CR closed, P0-08 pending. Guarded live discovery
found seven healthy original services and p007_0004, not the accepted tenant source.
Reuse architecture/UI/session/DB patterns; separate collaboration authorization,
review settings, resource ownership, snapshot exporter and attachment quarantine.
The private approved-plan manifest records all271 baseline source hashes. Existing
P0-07 check evidence is historical, not a portal test result. Initial source check
passed271 files. Current implementation is not yet accepted or publicly deployed.

## Plan / gates

Follow the approved plan stages: strict review profile; repository snapshot and UI;
collaboration migration/RLS/API; uploads/quarantine; release/recovery; scoped ingress;
independent acceptance. Preserve dev state and migration predecessors. No shared
cutover. Public promotion requires a safe accepted release, WAN/NAT confirmation,
capacity and off-guest recovery. Missing prerequisites block promotion, not private
source implementation.

## Documentation lifecycle / planning

Created separate item/manifest/report, linked the approved plan; no Phase0 graph or
progress changes. Remaining architecture/security/product/deployment documents are
maintained with corresponding implementation. Phase0 remains7/16; no50%/75% or
phase closure. Phase1 pack not authorized; existing later-phase proposals retained.

## Checks and remaining work

Implementation and validation in progress; no new passing runtime evidence claimed.

## Implementation checkpoint (not final acceptance)

Implemented source: strict review profile, private config renderer/deployment guard,
validated sanitized snapshot/exporter and English nine-phase UI; dedicated portal
migration/RLS/note/reply/edit/audit/archive/redaction/grant APIs; raw bounded upload,
protected UUID storage, quotas and separate quarantine worker. Financial code and
seven predecessor migrations preserved. OpenAPI/client regenerated.

At the294-file checkpoint, `make verify` passed177 backend units +41 safety +40 web
checks, strict mypy42 modules, lint/type/contracts/locks. Isolated DB harness passed
61 current +1 clean +1 recovery executions; original financial suites retained.
Later quota/immutable-root/visibility/UI tests and operator changes are pending
repeat; earlier passing logs are not proof of the final source revision.

Real infrastructure: protected Vault/PVE SSH and storage inventory succeeded;
BackupDir had831GB free. Installed only a dedicated restricted SFTP chroot/account
and key on Proxmox, preserved unrelated SSH config and verified actual SFTP from the
guest. No new public port or VM allocation. Restic0.16.4 installed on guest; encrypted
repository v2 init, two-file synthetic restore/hash comparison and repository check
passed. Recovery material exported privately to control-host current-user DPAPI.
These file fixtures are not a claimed application DB/blob restore.

Targeted builder-cache maintenance selected19 reclaimable non-shared records whose
descriptions identify FinCopilot/financial-domain, by exact cache ID under verification
lock. Before/after image/container/volume inventories were equal; free disk rose to
4,666,490,880 bytes. No image/volume prune, data removal or resize.

Private ClamAV installed; default new package services disabled in favor of dedicated
socket-only bounded units. Initial config read was denied by enforced Ubuntu
AppArmor; narrow owned-path local rules added, profiles remain enforced. Definition
availability and real clean/EICAR/worker tests remain in progress. Until successful,
uploads stay quarantined. No claim of malware scanning success or portal publication.

Still required: final positive/negative/concurrency and real browser/HTTPS/profile
checks; full consistent restore/rollback, reviewer enrollment, scoped ingress/DNS/
RootNode catalogue controls and independent acceptance. Status remains in_progress.

## Pre-candidate validation, 2026-12-03

Accepted baseline is now preserved in local commit2868554c56c556db7829ef49dca9081aedf299cd,
without changing its sealed historical files or the VM Git index. Portal work is
separate. Repo-local author identity is the maintainer-authorized glinko noreply
profile. No implementation acceptance, task completion or stable promotion follows.

At this checkpoint `make verify` passed177 backend units,47 frontend checks and41
repository/infrastructure safety checks, strict mypy43 modules, lint, TypeScript,
offline lock and generated contract validation. The actual disposable PostgreSQL
run passed65 current tests,1 clean-install and1 protected recovery execution,
including hidden-row quotas, concurrent insertion, immutable project roots,
redacted history, viewer isolation and unchanged financial regression scenarios.

The first new hosted browser run failed due to an overbroad placeholder replacement
in its fixture generator, before portal assertions. Fixed the generator and added
pre-execution compilation. Corrected real Keycloak/PKCE/browser run passed: nine
repository phases,7/16 acceptance, persistent feedback after reload, internal-note
denial after role change, previous tenant/financial/revocation/expiry flows. Failed
and successful private logs are retained separately; no mocked OIDC claim.

Real ClamAV private socket probe accepted clean text and rejected EICAR using
current actual definitions. This is scanner RPC evidence; full portal worker/file
publication is still pending. Temporary scanner stop and development-container
pause provide the approved sequential resource window; images and volumes remain
preserved. No change to shared development schema or financial data.

RootNode integration source adds both catalogue cards and separate host/roadmap
policies. Additional scoped API prefix and host AND path checks prevent domain
opening from bypassing the roadmap control. Ten Go tests plus two subtests and18
Portal JavaScript tests passed on staged source. Race instrumentation was unavailable
because the proxy Go setup lacks cgo; it is not claimed as passed. No live registry,
policy, Caddy, DNS or MikroTik change has been applied for this portal yet.

Maintainer requested all five role accounts. Enrollment command and real strict
review-profile probe are prepared; temporary secrets remain outside source and
are not yet customer credentials. Private candidate, full recovery, public WAN/TLS,
service continuity and independent acceptance remain required. No P0-08 dispatch.

## Private deployment/recovery checkpoint

Commitdf16a6498750459ef42733847963caf3b8eb387a is the first committed private
candidate source, not an accepted release. Git objects were fetched into a separate
VM review ref; its historical HEAD/index were not reset. Full-source export matched
the commit and was marked committed. Candidate applied the appended review_0008
only to the isolated review DB; its migration is now applied history and must not
be rewritten. Shared dev remains p007_0004 with its original volumes/images.

First gateway start exposed a Docker allocation collision: the first dynamic
database endpoint took the planned static gateway address. Reserve a distinct
dynamic address range; repair only the owned review network after a proven backup,
preserving both persistent volumes. No LAN/WAN listener or public route was opened.
The deployment guard now refuses blind adoption of persistent volumes with missing
service containers and measures cold-start memory after the recovery barrier has
quiesced the previous instance.

All five explicitly requested role logins were provisioned and verified in the
private realm; no financial memberships created. Temporary-password escrow is
mode0600 outside source and copied to control-host current-user DPAPI custody.
First-use password changes and browser role tests remain pending at this checkpoint.

Full encrypted recovery proof succeeded with snapshot
f73c79eaa0bad160b5e4fda55a167c9301b5c85fe1d6fe468d250ac0face1f73:
eight packet files verified, both database content fingerprints equal, owners/ACL/
RLS restored, runtime missing-context denial and positive project-role check passed.
This initial packet has no uploaded customer files; the post-upload recovery proof
is still required. Failed probes are retained. Fixes included PostgreSQL's semantic
policy deparser for associative AND representation and avoiding a local project-ID
variable shadowing the disposable Compose project name. Exactly two leftover owned
tmpfs recovery projects were identified by nonce/labels and removed; permanent
review/development data were preserved. Batched content fingerprinting avoids one
Compose process per table and does not omit any table/hash comparison.

Additional cache maintenance used exact IDs of reclaimable nonshared FinCopilot
build records. The first filtered attempt freed no meaningful space. The corrected
attempt overlapped candidate container creation, so its broad inventory-equality
assertion failed; do not claim that check passed. Only cache-prune commands ran,
not image/container/volume deletion. Free disk subsequently measured4.53GB. Source-
bound application images and original development resources remain available.

The new Caddy fragment validates against the actual current proxy configuration;
its maintenance responder deliberately prevents premature application promotion.
No DNS, live Caddy/RootNode registry, MikroTik or AWS change at this checkpoint.
Public ingress/TLS/WAN verification and independent acceptance remain outstanding.

The corrected private candidate3283fa6 started six owned services successfully.
Real review-profile login then exposed a deployment-only discovery mismatch:
Keycloak advertised URLs without `/identity`. The strict issuer check correctly
returned503. The original Compose API probe measured liveness, not dependency
readiness; the review renderer now uses `/ready`. Configure the full public
Keycloak hostname including its context path, following the
[official hostname contract](https://www.keycloak.org/server/hostname). Do not
accept an alternative issuer or weaken verification. Rendering current profile
settings now happens inside the backed-up deployment transaction, preserving
credentials, storage and prior pinned images. Public promotion remains closed.

## Five-role private validation and explicit financial demo

Later checkpoints supersede the earlier pending-test statements above; they do
not rewrite historical results. Candidate74305a0 runs six healthy services on
loopback only. The scanner has actual current ClamAV definitions. Original dev
services are paused for the approved sequential4GiB test window, with original
images/configuration and p007_0004 data preserved.

`review-proof-refresh-verify.private.log`: `make verify` exited0 with177 backend
unit,41 repository/infrastructure and51 frontend tests (269 total), mypy43
modules, lint, TypeScript and contract/lock checks. Real isolated hosted
Keycloak/PKCE, tenant/financial and portal browser tests also passed. Separate
`review-portal-final-backend.private.log` records65 current integration/security
tests plus clean-database and protected-recovery checks (67 total).

`verify-review-profile.py` passed against the actual private review profile:
all five distinct identities completed first-use password changes; project roles
were verified with zero financial memberships; internal-note and Viewer denials,
notes/replies and all six service restarts were exercised. Actual TXT/PNG/JPEG/
WebP/PDF uploads were unavailable during quarantine, published only after parser
and ClamAV success, then downloaded after restart. Actual EICAR was rejected.
The private ephemeral TLS/SPKI pin verifies this test transport only; it is not
evidence of a public certificate or Internet reachability.

The maintainer subsequently explicitly authorized synthetic financial demo access
for all five accounts. `review-seed-finance.py` created one separate demo tenant,
five tenant_user grants, ten individually owned workspaces/accounts and twenty
fictional source transactions using existing app-role financial writers. It did
not grant access by project role, change dev, reset source facts or implement
P0-10. `verify-review-profile.py --financial-demo` exited0: each account can read
its own two accounts/four exact-money transactions, foreign workspace/account
queries return404, unavailable balances remain null and the portal Viewer remains
read-only. Notes, five clean file formats, EICAR denial and restart persistence
passed again (`review-profile-financial-refreshed.private.log`).

A simultaneous proof-generation refresh correctly returned409; no authorization
check was relaxed. The portal retries one safe GET after refreshing proof only
for the same principal. Mutations never retry; changed principals clear drafts.
Four transport tests and the actual five-role financial browser run cover this.
Desktop screenshot inspected: nine phases,7/16 accepted, private candidate versus
unpublished release, real persisted discussion and file states are visible.

Operator hardening now verifies the entire source tree against the selected
commit, including deployment scripts/docs, not just image inputs. A protected
eight-file applied-migration ledger was bootstrapped by comparison with the
first-applieddf16a649 source. Existing migration files are immutable. Backup
packets include this ledger, pinned identity receipt and explicit financial
fixture manifest; recovery also checks missing-context financial denial and
positive/foreign tenant scope. The post-data recovery and injected health-failure
rollback drill are pending execution at this checkpoint.

Public DNS, valid public TLS, verified WAN/NAT management, live RootNode scope
gates, ingress continuity and independent source acceptance remain required.
No stable release marker, self-acceptance, Phase0 status reset or P0-08 work.

## Recovery, rollback and WAN verification checkpoint

The real private fault drill exited0 on operator source767f86f: a deliberately
failing Docker gateway health check caused deployment failure, followed by
automatic same-backend/same-schema rollback. Previous Compose configuration
matched byte-for-byte, all application/infra data and security fingerprints were
unchanged, and all six services were healthy. This proves compatible private
rollback only, not a changed-schema downgrade or public acceptance.

The post-data encrypted recovery proof verified twelve packet files, both
restored database content/security fingerprints, owners/ACL/RLS, actual recovered
runtime password authentication, missing-context denial, positive collaboration
grant and synthetic financial own/foreign tenant scope. Snapshot before the drill:
3370f2106f4aef9ecd2c5d80cc7ba523951881df79cef5e45187ab3b8e3ba18c.
Final snapshot after rearming human password changes:
00d349710ed32012a1bd1be6190f52f7dde5dc7f5608d43874e9d6aedb8d5608.
`review-final-recovery.private.log` exited0 and also proves a repeated financial
fixture seed leaves every application data/security fingerprint unchanged.

All five pinned identities now require UPDATE_PASSWORD for first human use;
other required actions and current credentials/grants were preserved. Current
escrow custody was refreshed under control-host current-user DPAPI outside Git.
No password, token or router credential is in the repository/report.

Maintainer supplied router access and explicitly confirmed its first-use SSH
fingerprint. Strict pinned authenticated read-only RouterOS7.20.8 discovery
verified WAN99.71.175.51 and existing TCP80/443 destination NAT to Caddy. No router
configuration changed. WAN management is no longer a blocker; actual external
DNS/HTTPS, scoped ingress promotion and service continuity checks are still pending.

Latest operator checks: repository7, Proxmox22, infrastructure19 =48 unittest
cases, exit0; seven new cases cover operator/docs/untracked/secret source drift,
append-only migration history, wrong instance/head and unsafe history permissions.
Ruff and316-file repository syntax/hygiene passed. A separate pytest invocation
reported26 tests and13 subtests; it excludes the22 Proxmox unittest cases and is
not an additional independent test total. Earlier269/67 results remain separately
scoped evidence, not silently relabeled as final-revision full regression runs.

The RootNode six-file integration patch/hashes are now reviewable in this repo.
Both catalogues, registry, host AND path gate and tests move together; saved modes/
expiries are not replaced. Reverse-apply check against local RootNode source
passed. Actual live integration remains pending; no unrelated GPU work was moved.

### Acceptance matrix and remaining gate

| Requirement | Current evidence / remaining work |
|---|---|
| Nine phases, accepted/reopened status, source/deployed distinction | Unit validation and actual private browser pass; future progress remains unavailable |
| Authentication, roles, notes/replies/history/internal visibility | Actual five-role browser plus real DB security/concurrency suites pass |
| Attachments, quarantine, type limits and foreign access | Real parser/ClamAV/EICAR/download/restart and negative DB/API suites pass |
| Financial isolation and synthetic-only access | Preserved accepted financial source,67 DB checks, explicit five-user browser/restore scope pass |
| Synchronization failures | Validated atomic last-good snapshot and stale-state unit checks pass |
| Persistent data, recovery and compatible rollback | Actual restart, twelve-file encrypted restore and injected health-failure rollback pass |
| Public URLs, certificate and direct-origin isolation | Pending accepted source, restricted origin transport, scoped live gates, DNS/TLS and external smoke |
| Ongoing operations | Activate and test scheduled quarantine processing and seven-point daily review backups before customer writes; manual commands already pass |
| Independent acceptance | Pending source-bound maintainer/reviewer decision; task remains in_progress |

Next gate is independent review of this private source/configuration package and
authorization to promote that exact reviewed source through the already approved
ingress plan. This is not a request to accept the entire unfinished work item.
After source approval: resume the isolated review window; deploy accepted images;
validate restricted proxy transport and periodic operations; apply only the named
DNS/vhost/scoped registry/catalogues; verify public HTTPS/auth, owner controls,
origin denial and existing services; then seek final independent acceptance.

### Documentation impact and planning review

| Trigger | Documents | Action / state |
|---|---|---|
| Review profile and infrastructure | REVIEW_DEPLOYMENT, DNS_AND_INGRESS, ENVIRONMENT_ISOLATION | Updated actual boundaries/WAN; public validation pending |
| Collaboration contract | ADR-015, PROJECT_PROGRESS_PORTAL_ARCHITECTURE, PORTAL_ACCESS_CONTROL | Approved design reflected; independent implementation review pending |
| Customer view and snapshot | PROJECT_PROGRESS_PORTAL, progress-public.json | Implemented view/limits; no invented future completion |
| Operations and recovery | REVIEW_DEPLOYMENT_RUNBOOK | Actual commands, source/ledger guards and scoped rollback; scheduled/live cutover evidence pending |
| Execution and contracts | README, tests/README, separate pack/report, OpenAPI/client | Updated commands/evidence; Phase0 manifest/history unchanged |

Rolling-wave review: Phase0 remains7/16 (43.75%) even if this separate item is
accepted; no50%/75%/closure trigger. Phase1 stays specified/unreconciled without
an approved pack; Phase2 remains provisional draft. Existing planning proposals
remain, no duplicate pack or future product code. Portal controls must be carried
into P0-11 security, P0-14 CI and P0-15/16 integration/closure when those tasks run.

Private testing window is now closed while source acceptance is pending. All seven
original development containers are healthy with identical IDs/images and original
p007_0004; review containers and the dedicated scan daemon are parked, with all
volumes/files retained. No private candidate is advertised as currently available.
The first parking probe used an unqualified migration-table name and failed after
dev had already started; the corrected read of app.alembic_version passed. Both
logs remain. No migration, recreation, reset or data repair was used.

## Operations follow-up after maintainer continuation

Maintainer requested continuation after the initial draft PR was created. Source
review remains pending; this authorizes completing private operations, not agent
self-acceptance. Draft PR: https://github.com/glinko/FinCopilot/pull/1. No merge.

Source99f9e78 adds the dedicated origin SSH transport, guarded periodic runner,
four disabled systemd templates and daily-only retention. Existing accepted
financial/domain code and all eight applied migrations remain unchanged. A new
private candidate was started from exact committed operator source with the same
immutable API/web images; no public deployment was made.

Actual transport proof on the Caddy host exited0: restricted dedicated key and
pinned guest identity; shell denied; other port denied; reverse forwarding denied;
proxy listener127.0.0.1 only; direct LAN origin denied; real tunneled portal API401
without authentication. The initial new account could not read its root-owned
authorization directory; group-readable/non-writable root-owned public-key paths
fixed that without granting shell or broad forwarding. Failed probe logs remain.
Only the new SSH user/config include and dedicated loopback tunnel unit changed;
existing Caddy/RootNode routes, policies, DNS and router configuration remain intact.

`review-periodic-probe.private.log` exited0. Actual transient systemd services ran
scan and backup with the intended operator, read-only filesystem/home restrictions,
explicit writable review/backup paths, CPU and memory limits. Both explicit
loopback candidate rehearsals passed. Default stable mode rejected the unaccepted
candidate. These tests did not create an acceptance record or enable permanent
timers. Protected-home Git global-ignore lookup emitted a harmless permission
warning; exact full-source verification still passed. Do not claim zero warnings.

The daily backup rehearsal restored fifteen packet files, now including release
and progress metadata, and both database/security/runtime authorization proofs.
Snapshot: c916e7b4088625a0de5524049099a88afa1ae1188770da258ffa0e143dcc801a.
Retention kept the one new daily point, removed zero and touched no manual or
pre-upgrade copy. Seven days of operating history have not elapsed. Three safety
tests cover exact-ID daily deletion, foreign/manual snapshot refusal and mandatory
preservation of the new verified point. Latest repository/Proxmox/infrastructure
unittest counts are7+22+22=51, exit0; scoped ruff, systemd verification and323-file
syntax/hygiene pass. Earlier aggregate/backend/browser results retain their scopes.

Permanent polling and daily timers are implemented and validated but deliberately
disabled until independent source acceptance and stable release validation. The
runner checks accepted source/digest, release identity, image selection, schema
ledger and shared operation lock before work; source changes fail closed. Scan
contention waits for the next poll; backup failures have bounded retries. No CI/CD
replacement, scheduler platform, automatic deployment or AWS dependency was added.

The remaining release gate is independent source acceptance followed by controlled
DNS/Caddy/RootNode promotion, activation of the validated timers, actual external
certificate/authentication/owner/service-continuity checks and final acceptance.
The source implementation itself is not marked completed or accepted by its author.

After these rehearsals the private operations window was closed again: seven
original development containers healthy, identical IDs/images and p007_0004;
review containers/scanner parked with persistent data retained. The new tunnel
was stopped and disabled pending stable promotion; its verified configuration,
restricted identity and key pins remain. Existing Caddy remains active. No permanent
quarantine/backup timer, public DNS record or application route has been enabled.

## Accepted-source publication — ready for final independent review

The maintainer explicitly accepted revision80c5aa6 for publication in response to
the source-bound question. See SOURCE_PUBLICATION_ACCEPTANCE.md for exact scope.
This closes the source-publication prerequisite only; the implementing agent has
not accepted the complete task or merged the PR. Current manifest task state is
review. Application/runtime source remains80c5aa6; later commits contain evidence
and repository status, with separately identified snapshot versus deployed source.

The accepted source was copied into the separate read-only sibling operator
checkout `/srv/fincopilot/review-source`. Its full-tree digest and both immutable
image input fingerprints matched the accepted commit. This avoids mutable dev
source changes disabling or changing stable background jobs. Original shared Git
HEAD/index and dev volumes/images were not reset. Stable deployment verified a
fresh actual HTTPS503 maintenance response and completed its consistent encrypted
recovery barrier before starting the six reviewed services at review_0008.

Fresh DNS discovery found CNAME fincopilot→rootnode.cv, TTL600, ID608516782.
The attempted A creation stopped on its existing-record assertion before any write.
This corrects the initial absent-record observation without overwriting history.
The alias already reaches the verified WAN IP, so it was reused. All four Porkbun
authoritative nameservers and Cloudflare/Google agreed. No DNS or IPv6 mutation.
The current DNS rollback action is no-op; never delete that pre-existing alias.

Proxy rollout validated the accepted Go source, candidate registry/policy and Caddy
configuration first. It preserved all19 prior saved policy values, installed the
new host/path scopes LAN-only and added only the Fin maintenance virtual host.
Both live card catalogues were updated with unchanged prior entries. Targeted
backup sets are on the proxy and portal hosts; fresh-state checks and atomic file
replacement protected against overwriting concurrent edits. Maintenance responder
was removed for LAN validation only after accepted runtime health/tunnel checks.

`review-public-tls-profile.private.log` exited0: actual normal Chromium HTTPS,
five distinct role accounts, forced password changes, separately granted own
financial data/foreign404, internal-note and Viewer denials, notes/replies, five
real clean formats, EICAR rejection, protected downloads and six-service restart
persistence. The private probe's proxy/certificate override was removed; normal
browser certificate verification remained enabled. The browser used the actual
public hostname through LAN/hairpin ingress, not a simulated response or off-LAN
authenticated session. User-facing nonproduction/synthetic indicators are visible.

Public Let's Encrypt hostname/chain verification passed on the operator host;
certificate expires2027-03-03 17:37:04 UTC. Caddy retains automatic HTTPS/renewal.
The independent external SSL Labs API assessment completed READY for99.71.175.51,
grade A, HTTP200 and TLS1.2/1.3. It proves external TLS/root HTTP reachability, not
an external authenticated browser or blanket production security certification.
Built-in web readers could not fetch the new hostname; Jina rejected the operator
network reputation and Check-Host rejected its API request. None were counted as
passing application tests or site failures. External assessment data is private
operator evidence; the public report URL contains no credentials or financial data.

At18:46:55/18:47:02 UTC the actual RootNode owner opened both new scopes for24h
through the existing authenticated controls. A subsequent agent opening helper
correctly refused its stale LAN-only precondition and made zero changes. Owner
authenticated read-only verification then confirmed21 policies, both served card
catalogues, forged-owner denial and unchanged selected expiry values. Preserve the
owner's24h choice; do not overwrite it with the initially planned permanent mode.
All unrelated modes/expiries remain outside this item's mutation scope. Go10 cases
plus two revoke/expiry subcases and18 JS cases passed. Live hour-long expiry was
not waited out; timer expiration/revocation behavior is covered by the Go tests.

Stable scan/backup one-shots passed with candidate_test=false using the immutable
accepted operator checkout. Then30-second polling and04:15 UTC daily recovery
timers were enabled; both are active. Last stable recovery snapshot:
22811e825e9900876c9c9ff1d29579e4f7b6f09ea3a5879b8dab97f942d7f330.
Sixteen packet files and both restored databases passed content/security/ACL/RLS,
real runtime password and positive/negative financial/project scope checks. Daily
policy kept two daily-tagged recovery points, removed zero and preserved manual/
pre-upgrade snapshots. Seven days of operating history have not elapsed. Recovery
proof used isolated PostgreSQL and protected blob extraction; no destructive active
database cutover or silent feedback loss was performed. Earlier actual same-schema
health-failure rollback proof remains valid because production code/images and
applied migration files are unchanged.

All five accounts again require first-human password change; current custody was
refreshed under control-host DPAPI. A local masked credential viewer was prepared
and initialized for five accounts without printing credentials; passwords are not
in Git/chat/reports/clipboard or automatically submitted to the user's browser.
RootNode owner credentials were used through the protected Vault helper for the
authorized control checks only; no identity headers or authentication bypass.

### Final evidence assessment

| Criterion | Result / exact scope |
|---|---|
| Required app/roadmap URLs, HTTPS and no anonymous protected data | Published; normal HTTPS browser exercises both routes, external TLS/root200, API401 and admin/master404 |
| Source-driven nine-phase progress, reopened and stale semantics | Existing validated exporter/unit evidence retained; repository snapshot and deployed80c5aa6 are distinct |
| Individual roles, persistent notes/replies/files | Real five-account HTTPS/DB/ClamAV/restart suites pass; first-human credentials rearmed |
| Cross-tenant financial and project security | Existing current-source DB/concurrency suites, actual own/foreign browser and recovered RLS/password checks pass |
| Deployment/rollback/recovery and periodic operations | Proven compatible rollback, stable16-file restore and actual stable systemd one-shots; timers active |
| Existing services and owner controls | Prior Caddy routes retained; live Authelia/Portal owner checks succeed,19 policies preserved, both catalogues verified; specific unchanged-service health controls are recorded separately |
| Documentation and governance | Current docs/manifest updated; source accepted by maintainer, final task acceptance pending; no P0-08 dispatch/reset/merge/AWS |

Current resource state is six healthy steady review services plus bounded scan
workers/daemon. Original dev services are paused within the approved sequential
4GiB/20GiB window, with IDs/images, volumes and p007_0004 preserved. Observed free
memory about1.4GiB and disk about4GiB are nonproduction measurements, not a capacity
SLA. Disk reserve can limit uploads before the nominal500MB project quota. Backup
storage shares the physical PVE failure domain; protected key custody is separate.
These limits are documented, not waived for production or real financial data.

No change to rolling-wave counts: Phase0 remains7/16,43.75%; accepting this separate
item will not cross its50%/75% thresholds. Phase1 pack and Phase2 provisional detail
retain their earlier planning conditions. Carry portal controls into P0-11/14/15/16.
Final independent reviewer must assess the published behavior/evidence before
marking this task completed; no automatic execution of customer feedback.

Final existing-service controls: actual Authelia health200, Karakeep health200,
Vaultwarden alive401 (protected response, not an authenticated application check),
and owner-authenticated Portal controls/catalogues200. Existing Caddy route bytes
were preserved as the prefix of the dedicated Fin addition. Scope-specific RootNode
README and verification evidence were updated without claiming Voice Agent Lab
Python/model tests. Documentation/projection follow-up checks passed324-file
syntax/hygiene, four snapshot unit cases and seven repository cases. No application
code or applied migration changed after the accepted source revision.
