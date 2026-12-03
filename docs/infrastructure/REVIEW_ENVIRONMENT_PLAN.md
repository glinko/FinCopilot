# Review Environment & Project Progress Portal — discovery and implementation proposal

Date: 2026-12-03. Proposed work item: `INFRA-REVIEW-01`.
Status: **approved plan; implementation in progress**.
Maintainer decision on2026-12-03: «Подтверждаю». See the
[separate work item](../implementation/review-environment/README.md).
Discovery observations below retain their original timestamps/scope.
This is separate infrastructure/project collaboration work, independent of AWS and
P0-08. It does not modify the Phase 0 task graph, reopen completed tasks, approve a
shared cutover, or add to the Phase 0 progress denominator.

## 1. Verified checkpoint and discovery evidence

Authoritative checkout: existing Financial Copilot repository, branch
`cr-0001/p0-07`, HEAD `0ed9df8591a9ec47ffd9f6ebe20eb9126ce5238c`, with preserved
uncommitted accepted implementation and closure metadata. Do not deploy HEAD alone:
it predates the accepted financial tenant changes. Acceptance identifies a sealed
269-file source snapshot (`ae5f1a0b7efd10014c37079e4282d3ece1e5cf9cce8a5a6b19f4dde6d9cb849b`);
subsequent closure metadata has a separately preserved 270-file snapshot.
See [closure](../implementation/phase-00/CR-0001_CLOSURE.md) and the
[current P0-07 report](../implementation/phase-00/reports/P0-07_CR-0001_REMEDIATION.md).

P0-01–07 are accepted: 7/16 mandatory tasks, 43.75%. CR-0001 foundational gate is
closed; tenant/source/consent invariants remain mandatory. P0-08 is pending.
Phase 1 has a proposed specification without a reconciled/approved pack; Phases 2/3
have provisional specifications; Phases 4–8 are conceptual. No meaningful overall
nine-phase percentage exists. No 50%/75% planning milestone is reached.

Read/inspected: root instructions, vision, roadmap, infrastructure bootstrap,
execution/lifecycle/planning protocols, current manifest/acceptance reports and
CR documents; Compose, migrations, settings, BFF sessions, Next.js rewrites and
UI/component sources, existing environment isolation and cutover documents.
The GPU/Voice Agent Lab is a separate project; its code is not part of this product.
Its supplied RootNode service-access rules apply to integration with that Portal.

Actual read-only checks this run:

| Surface | Observation |
|---|---|
| Existing app guest | 4 GiB class / 20 GiB disk configuration retained; MemTotal 4,009,112 KiB, MemAvailable 2,453,584 KiB, filesystem free 4,516,868,096 bytes at inspection |
| Existing application | All seven Compose services running/healthy; API health and readiness 200; login 200 |
| Existing DB/runtime | Original `p007_0004`, zero transaction rows; no migration or customer-data access/copy performed |
| Published ports | Only loopback identity/API/web ports; DB/cache/queue not published; proxy-to-dev web connection blocked |
| Public DNS | Four Porkbun authoritative nameservers; `fincopilot.rootnode.cv` NXDOMAIN at authoritative server and external Google resolver; root A `99.71.175.51` also confirmed via Cloudflare resolver |
| Porkbun access | Exact Vault item identified; protected credential injection successfully called read-only DNS retrieval; no fincopilot A/AAAA/CNAME present, root A TTL600 confirmed |
| Shared reverse proxy | Existing Caddy active, v2.11.3; dedicated FinCopilot host absent; existing WAN-access/Authelia integration present; gateway default route identified |
| Direct management discovery limits | Existing SSH key did not authorize PVE root access; MikroTik SSH host identity was not verified, so connection was stopped. NAT/WAN ownership/host capacity not directly verified |

Plain Docker discovery initially lacked permissions; the existing guarded operator
helper subsequently verified the owned stack without exposing secrets. No checks
were bypassed. No product regression suites were rerun: this run changes planning
documentation only. Prior P0-07 passing suites remain historical acceptance evidence,
not evidence that this new portal exists.

Private API result and read helper are outside Git under the control host's
`fincopilot-review-discovery` directory. No secrets, full DNS zone, raw Caddyfile,
financial rows or identity credentials are included in this plan.

## 2. Reuse and deployment eligibility

Reuse Next.js/React/TypeScript, the existing UI package and responsive shell patterns,
FastAPI/SQLAlchemy/Alembic/PostgreSQL, Keycloak OIDC/PKCE, Redis opaque encrypted BFF
sessions, CSRF/Origin enforcement, revocation, scoped SQL/RLS patterns, guarded
Compose ownership checks, locked tooling, synthetic fixtures and existing tests.
Reuse the shared Caddy and RootNode external-access registry/catalogues.

Missing: review-specific runtime settings/deployment profile, external OIDC routing,
stable release process, progress exporter, collaboration ACL/data/API/UI, uploads,
scanner integration, recovery for persistent customer feedback, and portal tests.
These are new deliverables; no placeholder is presented as implemented.

Current settings intentionally restrict environment/database/issuer/CORS to the
local dev profile. Current gateway proxies all Keycloak routes on a local-only
port, and Next.js rewrites only existing API prefixes. Do not remove validation or
reuse development secrets to publish it. Add a separate strictly validated review
profile with explicit allowed URLs, isolated resource ownership and database target;
retain dev rejection tests. Add a safe `/roadmap/` return path outside the financial
workspace selector, allowing collaboration-only accounts without financial grants.

Accepted P0-07 source is the financial foundation candidate. Freeze reproducible
source and image digests with a legitimate release commit before deployment; bind
an export to both Git revision and content digest. The accepted snapshot is the
baseline, not automatic acceptance of new review-profile/portal code. Implement
and test this item privately, submit it for independent acceptance, then promote
only the authorized release. Do not expose original pre-tenant runtime as fallback.

## 3. DNS, ingress and external access proposal

Proposed single record, subject to WAN/NAT confirmation before mutation:

| Zone | Name | Type | Value | TTL |
|---|---|---|---|---|
| rootnode.cv | fincopilot | A | 99.71.175.51 | 600 |

An explicit A record avoids coupling this review host to unrelated root-site
changes. Previous state: absent. No AAAA, wildcard, MX or other host changes.
Before applying, retrieve exact name/type again and record the selected record ID,
old value and zone-conflict check. If another writer changed it, stop. Rollback
removes only the newly created matching ID, or restores the exact previous value
when updating a pre-existing record; never restore a whole older zone. Verify with
authoritative queries and independent external resolvers after propagation.
API read access works; write permission is not inferred or exercised in this audit.
Official [Porkbun DNS reference](https://porkbun.com/llms/dns).

Intended topology: Internet → existing MikroTik TCP80/443 NAT → existing Caddy →
a new private review gateway listener on the app guest → review web/API/Keycloak.
Caddy/default gateway are verified; MikroTik NAT and current WAN address must be
verified using a pinned, authorized read-only channel before publishing. Do not
change NAT if the existing port-forward is correct. No router-wide/firewall changes.

Add only the `fincopilot.rootnode.cv` virtual host with automatic HTTPS renewal,
HTTP redirect and explicit ordered routes. Proposed same-host path layout:

- `/` and `/roadmap/`: same review Next application, protected by server sessions.
- Existing `/api/auth/*` and `/api/v1/*`: same-origin BFF/API paths.
- `/api/v1/portal/*`: collaboration APIs, including attachment authorization.
- `/identity/realms/fincopilot-review/*` plus only required Keycloak static assets:
  public browser OIDC endpoints for the review realm. Deny admin/master/metrics/debug
  and all unmatched identity routes. Verify the exact Keycloak relative-path and
  issuer behavior in rehearsal; no blanket public proxy of Keycloak.

Issuer proposed: `https://fincopilot.rootnode.cv/identity/realms/fincopilot-review`.
Use an independent review realm/client, exact callbacks/logout redirects and secure
host-only HttpOnly cookies, SameSite/CSRF checks and fresh session verification.
No wildcard redirect or CORS, trust no caller-provided identity/forwarding headers.
Caddy overwrites forwarding metadata; app trusts only the gateway. Reuse supported
[Caddy proxy controls](https://caddyserver.com/docs/caddyfile/directives/reverse_proxy),
validate the full candidate before atomic replacement/reload and compare unrelated
routes. Proposed request-body limit22MB for upload route only, shorter normal API
limits/timeouts, bounded uploads/downloads and application-level distributed rate
limits; do not assume stock Caddy provides a rate-limiter plugin.

The guest listener binds private IP and permits only the proxy source through the
host AND Docker forwarding rules. Verify from a second LAN client that direct
origin access is denied, including API/identity. No new public DB/cache/queue/SSH/
PVE/admin ports. Management remains LAN/VPN.

Add both RootNode catalogue entries and registry policies together:
`fincopilot.rootnode.cv` and separate path-scoped
`fincopilot.rootnode.cv/roadmap`. Route all roadmap page/API/attachment requests
through its path policy, not only the HTML page; explicitly map `/api/v1/portal/`.
Apply the host gate AND additional path gate, so closing the host closes everything.
OIDC callbacks retain the correct host gate. Preserve existing policies/expiry.
Initially LAN/VPN-only; the approved exposure plan can then open these two services
for authenticated reviewers. WAN policy and app ACL are independent gates.

## 4. Review isolation and capacity gates

Use a separate Compose project with its own PostgreSQL/Redis/Keycloak realm and
secrets, bridge network, images, ports and volumes. Dev state stays untouched;
there is no migration of the shared development DB by this item. Start a fresh
synthetic review DB through accepted migrations to0007, then portal migration.
Explicitly create review principals/memberships/source Owners; never infer grants
from email or collaboration roles. Do not copy development `.env`, sessions or data.

Keep the approved 4 GiB/20 GiB guest limit. Current free space/memory are observations,
not proof two complete stacks plus scanner/builds/backups fit. Prefer builds outside
the guest, deploy artifacts; capacity-test the review stack and scanner sequentially.
Propose suspending dev containers during stable review while preserving volumes if
concurrent use cannot fit. No deleting other images/volumes or resizing automatically.

Compare three options before final resource approval: (A) same guest, isolated
projects operated sequentially, no extra allocation; (B) concurrent projects only
if measured limits/headroom pass; (C) separate small review guest, sized from
measurements and separately approved against live PVE capacity. Option A is the
initial proposal. Stop deployment if it cannot preserve current services and agreed
headroom. Initial target: >=20% root free and memory headroom under expected load;
refuse uploads/builds before exhaustion, bounded logs/temp files. These are proposed
operational thresholds, not benchmark claims.

## 5. Portal architecture and repository synchronization

Implement a modular-monolith collaboration module, separate `/roadmap/` UI shell,
and explicit schema-versioned progress JSON. No separate task scheduler, GitHub
write token in runtime, raw Markdown interpreter per request or LLM processing.

Generator input: current ROADMAP phase inventory, phase specs/manifests, approved
acceptance/CR evidence. Add a reviewed customer-safe projection/acceptance registry
for descriptions, outcomes, acceptance revision/digest, approved report/test summary,
limitations and public changelog. Require public fields explicitly; never sanitize
internal reports by merely removing keywords. Reject unknown schemas/duplicate IDs,
invalid links/statuses/dependencies/cycles, unsupported evidence references and
`completed` without matching accepted evidence. Pending packs must not be invented.

Snapshot fields: schema_version, source_commit, source_content_digest, generated_at,
validation_status, phases/tasks/approved changes, scope/acceptance references,
customer-safe changelog and repository update timestamps. Keep deployment metadata
separate: release_id, source/image digests, released_at, last_successful_review and
health state. Generation time is not a task's modification/acceptance time.

Progress is accepted mandatory tasks / defined mandatory tasks for each real pack;
`reopened`, `review`, `blocked`, `in_progress` do not count. No pack means progress
unavailable, not0% or100%. Show phase0 7/16 from evidence, all nine phase descriptions
from reviewed repo data, CR-0001 closed and later approved changes when present.
Do not hard-code statuses in React. Optional separate item progress is not counted
inside Phase 0. Distinguish source implementation from capabilities actually deployed.

Manual operator command proposal: `make review-sync` validates a pinned repository
export, stages a candidate snapshot, and atomically promotes only on success. Do not
fetch arbitrary branches or use frontend GitHub credentials. Preserve last valid
snapshot on failure, persist last attempt/error category separately, show last
successful sync and a stale/failed-sync badge; also show age beyond a proposed24h
threshold. Initial no-valid-snapshot state is explicitly unavailable. Integration
with P0-14's accepted CI later uses this same command, not a second CI/CD system.

## 6. Database, collaboration API and authorization

New append-only migration after0007; never edit predecessors. Proposed entities:
`projects` (immutable tenant root), `project_memberships`, `feedback_notes`,
`feedback_revisions`, `feedback_events`, `attachments`, `attachment_events` and
progress/release metadata. References are project/tenant-paired; note targets use
validated project/phase/task/approved-CR IDs from the snapshot. A stale snapshot
cannot silently retarget an existing discussion. Replies inherit target/project/
visibility, reject cycles and cross-project parents. Use UTC create/update times,
optimistic versions and audit attribution for edits, status changes and membership.

Dedicated collaboration scope verifies global BFF principal and active project
grant plus project state on every request, including download, aggregate, filter,
export and mutation. Derive tenant/project root from verified project grant; reject
mismatched caller roots. A financial tenant selection/Owner role alone grants no
collaboration access. Conversely a project role grants no financial tenant or
workspace membership; collaboration-only users may log in and view only granted
projects. Use dedicated transaction-local collaboration context and FORCE RLS with
least privilege, compound tenant/project FKs, no financial SECURITY DEFINER grants.
Do not forge/reuse financial VerifiedTenantScope to grant project access.

Proposed role matrix (subject to approval):

| Role | Read customer-visible | Add/reply/edit own | Internal notes | Triage | Manage project grants/purge |
|---|---|---|---|---|---|
| Read-only Viewer | Yes | No | No | No | No |
| Customer Reviewer | Yes | Yes | No | No | No |
| Project Owner | Yes | Yes | Yes | Yes | No |
| Developer | Yes | Yes | Yes | Yes | No |
| Project Administrator | Yes | Yes | Yes | Yes | Yes, audited |

Edit history is retained; authors may archive their notes, triagers archive/resolve,
admin performs controlled deletion with audited tombstones. Physical binary/revision
purge obeys a separately approved retention/backup policy. Internal notes are filtered
at SQL/service level, including counts/replies/downloads; hiding only UI is unsafe.
Role revocation races are serialized at write/download authorization boundaries.

Types: general_note, customer_feedback, feature_request, question, bug_report,
design_suggestion, implementation_note, decision_proposal. Feedback status enum:
new, under_review, accepted_for_planning, rejected, resolved, archived; independent
of implementation manifest states. Customer submission cannot assign acceptance.
Filter by target phase/task, author, type and resolution with bounded pagination.
Proposed APIs under `/api/v1/portal/projects/{id}`: progress/release, notes list/create,
note edit/archive/delete, replies, status transitions, attachments upload/download,
audit views and a read-only structured feedback export for authorized future planners.
Export contains untrusted content markers, provenance and visibility checks; no
planner agent/token or automated specification edits are introduced now.

## 7. Attachment safety, quotas and portability

Protected local storage adapter now; interface supports later S3-compatible storage
without AWS runtime dependency. Metadata in PostgreSQL; binaries outside web root,
random opaque storage IDs, no filesystem path/filename from caller. Project/tenant
ownership checked for upload, metadata, thumbnails, download and deletion. Store
original name safely only for display; use sanitized Content-Disposition, nosniff,
private/no-store download responses, no public or unauthenticated object URLs.

Initial proposal: PNG/JPEG/WebP/PDF/TXT, maximum20,000,000 bytes per file,
100MB per reviewer,500MB total project quota including quarantine/revisions and
thumbnails. Lower than a large production quota because the disk is constrained.
Enforce streaming byte limits, concurrent reservation accounting, bounded pixel/
frame/text limits, magic plus actual parser validation, no archive/executable/HTML/
SVG or MIME spoof. Reject unsupported PDF active features/embedded payloads.
Decode/reencode preview images with bounded resource use; no inline PDF execution;
PDF/TXT download as attachment. Browser includes chooser, drag/drop and pasted images,
with authorization/progress/error/quarantine states and accessible keyboard controls.

Uploads begin in quarantine, unavailable to other users until a real scanner with
current definitions returns clean AND content validation passes. Scanner error,
timeout, stale definitions or unavailable resources stay quarantined (fail closed).
Do not accept fake scan success; scan in isolated least-privilege process without
network access to project data. Record hash, size, scan engine/definition version,
status and audit events. Recheck role/visibility at download time. No embedded file
instructions are executed or interpreted by agents. Validate scanner memory/CPU on
the chosen footprint before approving capacity; no unapproved external scanning SaaS.

DB and storage consistency: stage blob→quarantine metadata→scan→publish; atomic
state changes and crash reconciliation, retry-safe deletion and orphan cleanup for
this project only. Uploads stop below storage reserve. Backups must include notes,
revisions, grants, metadata and binaries as one consistent recoverable set.

## 8. Deployment, recovery and release procedure

One guarded manual deployment workflow first, integrated with P0-14 later. Linux
lock (`flock`) prevents concurrent deploy/sync/migration/recovery. Every operation
checks environment/instance, accepted source/content/image digests and ownership.
Never build/deploy arbitrary working tree or automatically promote an unaccepted ref.

1. Independent private implementation review; approve exact release, capacity,
   identity accounts, exposure and recovery destination/retention.
2. Build pinned API/web images, validate snapshot and migrations on clean isolated
   review DB; test login, collaboration and tenant security at HTTPS origin.
3. First install uses empty independent review resources. Subsequent upgrades quiesce
   writes and produce protected consistent DB+attachment snapshot, checksums and
   version/ownership manifest to an approved destination outside this guest/failure
   domain. Include recoverable review realm configuration and separately protected
   secrets; never commit backups/keys or silently copy development accounts.
4. Prove restore in owned isolated resources, verify notes/replies/audit/attachment
   hash and access matrix. Apply only approved additive migrations to review DB;
   retain previous matching image/config/snapshot. No automatic unsafe downgrade.
5. Start candidate private release, health/ready checks and real authenticated browser
   tests. Validate Caddy candidate and route/ACL diff, then atomic proxy reload and
   the single DNS change after WAN confirmation. Publish release timestamp/revision
   only after successful smoke tests. Open approved service policies last.
6. Verify external HTTPS/renewal setup, denial for anonymous/foreign-project/internal
   content, direct-origin denial, existing hosted service positive controls and
   data persistence across restart/update. Supply named review accounts by secure
   enrollment, no shared passwords or credentials in reports.

If health/smoke fails, keep/return ingress to previous accepted release only when
schema compatibility is proven. Otherwise stop review writes and restore the exact
protected DB+blob/realm/config set with matching images; test it before reopening.
Do not roll back only binaries over an incompatible schema or lose newly submitted
feedback silently. Document recovery point and any write-loss decision explicitly.
First-install failure can leave new review resources stopped without touching dev.
DNS/Caddy rollback is targeted against fresh current state; preserve unrelated edits.

The prior owner deferral of development backups remains. Persistent review feedback
introduces new recovery needs: approve off-guest destination, encryption/key custody,
retention/deletion and schedule before customers can store attachments. Proposal:
daily protected backup plus pre-upgrade snapshot;7 daily recovery points, subject
to capacity/privacy approval. No backup job is enabled in this audit. No recoverable
copy means persistent customer review deployment remains blocked.

## 9. Ordered implementation and independent acceptance

Register this separate approved item/pack after plan approval, without changing the
16-task Phase0 manifest or progress. Proposed stages under the item, each reviewable:

| Order | Deliverable | Acceptance evidence |
|---|---|---|
| 1 | Scope/resource/exposure/role/retention decisions; reviewed architecture and strict review settings | Exact release source, allowed origins/realm, grant boundaries and failure behavior approved; dev boundary tests retained |
| 2 | Sanitized deterministic exporter and English responsive nine-phase UI | All statuses match repo evidence;7/16 source baseline; reopened excluded; future no-pack unavailable; no raw/internal leaks; stale/bad/first snapshot tests |
| 3 | Project ACL, notes/replies/edit/history/filter/status APIs and UI | Real DB RLS, foreign project/tenant/ID/role/visibility/race denial; CSRF, XSS/Markdown safety; no financial role escalation; restart persistence |
| 4 | Quarantined uploads/storage/scanner/download controls | All five formats, spoof/traversal/oversize/quota/concurrency/pixel/active-content denials; clean/failed scan behavior; paste/drop/keyboard UI; foreign attachment access denied |
| 5 | Independent review stack, release lock and deployment/recovery commands | Frozen images/source, nonproduction badge/revision/time, actual HTTPS OIDC, role enrollment, capacity and real restore/rollback rehearsal; notes/blobs survive update |
| 6 | Authorized DNS/Caddy/guest ACL and both RootNode catalogues/policies | Authoritative/external DNS, valid HTTPS, path AND host gates open/close/expiry, owner positive check, no origin bypass, existing services unchanged |
| 7 | End-to-end review handoff | Main demo plus `/roadmap/`, all requested fields/functions, named users, original financial negative suites retained, complete docs/evidence; independent acceptance, no self-approval |

No stage can be represented as a fully accepted portal while a mandatory security,
recovery, scanner or external-access criterion is missing. No AWS work, live banks,
financial dashboard fabrication, automatic customer-to-agent instructions or new
orchestrator. P0-08 implementation is not included.

## 10. Impact and required documentation

Reuse P0-02/04/05/07 patterns, extend profile/portal components in this separate item;
no automatic reopening or status reset. P0-03/API/client gets additive portal routes;
P0-06 financial permissions untouched. P0-11 later consolidates portal threat/data/
access/retention controls, but this item's security tests are required before release.
P0-14 integrates existing manual commands later; no competing CI. P0-15/P0-16 must
consider the deployed review boundary and keep product acceptance distinct from
project portal acceptance. No change to CR-0001 accepted tenant architecture is
implied; new collaboration permissions require the reviewed design above.

After approval create/update, with actual implementation evidence:

- `docs/infrastructure/REVIEW_DEPLOYMENT.md`, `DNS_AND_INGRESS.md`, existing
  `ENVIRONMENT_ISOLATION.md`; deployment manifests and specific RootNode registry
  and card catalogues in their existing repository.
- `docs/product/PROJECT_PROGRESS_PORTAL.md` and
  `docs/architecture/PROJECT_PROGRESS_PORTAL_ARCHITECTURE.md`; new focused ADR
  (next unused ID after repository check) for collaboration context/storage.
- `docs/security/PORTAL_ACCESS_CONTROL.md`, attachment threat/quarantine/data
  lifecycle contract and recovery policy; no unsupported certification claims.
- `docs/operations/REVIEW_DEPLOYMENT_RUNBOOK.md`; recovery/rollback drills and
  release/sync receipts. Update API/OpenAPI/client, tests/commands READMEs and
  source/deployed status summaries as behavior changes.
- Proposed separate pack `docs/implementation/review-environment/` with spec,
  compatible manifest and report, revision-bound approvals and single-task review
  boundaries. Do not introduce it as an active scheduler pack before approval.

This plan and ROADMAP proposal registration are the only repository changes in
this audit. Existing code, migrations, acceptance evidence and phase statuses are
preserved. The discovery does not establish that portal acceptance criteria pass.

## 11. Decisions required before implementation/exposure

Approve this separate item and its stages; proposed dedicated project roles,
internal-note visibility and20MB upload/quarantine design; strict review profile and
isolated sequential operation on current sizing as the initial capacity experiment.
Confirm reviewer enrollment owner and off-guest backup destination/key custody/
retention before persistence is made customer-accessible. These decisions can be
recorded in text without passwords or keys.

Authorize only the FinCopilot A record/virtual host, review guest listener/firewall
and both scoped RootNode policies/catalogue additions after pinned read-only WAN/
NAT validation. Current public IP is a candidate, not a proven router observation.
Provide/enable the authorized pinned management channel if further NAT/PVE discovery
is needed; no host-key bypass or guessed password. Porkbun DNS retrieval and Caddy
management already work. No extra VM, resize, NAT rewrite or AWS resources approved.

Stop here for maintainer approval of this concrete plan. The requirement to obtain
approval comes from the user's execution section14 and the repository infrastructure
bootstrap gates B/C; the audit is not asking the maintainer to reaccept P0-07/CR-0001.
