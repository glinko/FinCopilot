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
