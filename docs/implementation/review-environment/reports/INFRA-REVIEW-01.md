# INFRA-REVIEW-01 — implementation evidence

Status: `in_progress`. Branch `infrastructure/review-portal`; Git base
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
