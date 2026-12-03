# Project collaboration architecture

Design approved in INFRA-REVIEW-01; implementation acceptance is separate.
Reuse the modular Next/FastAPI/PostgreSQL application and global OIDC issuer/subject
principal. A dedicated project transaction verifies active project grant, project
and tenant state and holds share locks through commit. It never fabricates a
financial VerifiedTenantScope or grants financial tenant membership.

The appended review_0008 migration adds projects, project_memberships,
feedback_notes, portal_attachments and portal_events; prior migrations are immutable.
Project tenant roots and note/attachment ownership/targets are immutable. Compound
FKs pair tenant/project/parent IDs. FORCE RLS, least privilege and runtime service
checks protect reads, filters, writes, revisions, export and downloads. Narrow
fixed-path privileged functions perform grant changes/redaction; the runtime has
no direct project/grant/history DML or authority to publish clean scanner verdicts.

Notes retain immutable target/type/visibility/parent; content edits and feedback
status changes increment versions and audit before/after values. Replies must
share target/project/visibility. Feedback resolutions are independent of manifest
statuses. Administrator redaction preserves audit history until approved purge;
attachments use audited deletion tombstones and retained-byte quotas.

Repository synchronization is an operator-only deterministic projection. Inputs:
ROADMAP, manifests and explicitly reviewed customer-safe progress-public.json.
No raw internal report text is exported. Structured schema1 includes source commit,
content digest, generation time and validation status. Completion requires linked
acceptance evidence; graph/status/evidence validation fails closed. Atomic export
preserves the last valid snapshot and records failure/staleness separately. HTTP
reads bounded structured files, not GitHub/Markdown/LLM output. Runtime has no
repository write token. New optional-task semantics require exporter reconciliation.

Binary storage is behind a BlobStorage interface: protected local UUID keys now,
future S3-compatible adapter later. DB authorization precedes every binary access;
no public storage URLs or caller filesystem paths. Quarantine workers use real
content parsers in bounded child processes and a private ClamAV Unix socket.
Only guarded migration-role worker may transition to clean/rejected. Scanner
absence/errors/stale definitions never count as success. No semantic/AI processing.

Review is an independent Compose project/profile, credentials/realm/DB/cache/storage,
with synthetic financial data. Shared development stays untouched. Builds/releases,
progress snapshots, notes/binaries and private configuration have separate lifecycles.
One operation lock coordinates deployment, scanning and consistent recovery.

Client refresh preserves component identity for a successfully reverified context.
The session guard owns principal changes and explicit invalidation; the financial
tenant controller separately owns session-generation/tenant/member/settings
boundaries. Routine transport request generations are separate from stable scope
identity. Same-window verification hints contain no credentials or identity and
trigger fresh workspace/project/note reads, without storing choices in browser
storage. Explicit selection, scope changes and verification failures still clear
the applicable view and reject late responses. This avoids periodic tree removal
that collapsed page height and lost scroll, focus, expansion and unsaved drafts.
