# Portal access and attachment security

Approved role design: administrator, developer, owner, reviewer, viewer.
All roles can read granted customer-visible project content; viewer is read-only.
Reviewer can add/reply/edit own text and archive own feedback. Staff can read
internal content and triage feedback; only administrators manage grants and redact
other authors' notes. No role overrides financial tenant/source/workspace checks.
No anonymous access; no implicit grants by email, hostname, financial admin role,
registration or tenant switch. Retain immutable issuer/subject identity mapping.

The browser keeps its already verified view during bounded background session
checks (15 seconds, focus/pageshow/visibility return). A healthy same-principal
response refreshes project grants and notes without remounting drafts, filters or
expanded sections. Observed principal changes, explicit logout/cross-tab reset,
malformed/denied/failed session checks or the four-second session deadline purge
protected descendants. Failed project/note refresh clears project content; an
access epoch prevents an older in-flight progress response from restoring it.
Role changes reset the composer and note state; note version changes reset cached
history/previews. Already delivered content is not instantaneous revocation proof.
These UI checks grant no authority; every request remains server-authorized.

Every API operation uses the opaque BFF credential, fresh global principal,
revocation/generation verification, CSRF/Origin on mutations and fresh project grant.
No bearer-only portal fallback. FORCE RLS supplements SQL/service checks and same-
tenant/project FKs. Active grant/project/tenant locks define write-before-revocation
ordering; already delivered content cannot be recalled. Privileged helper search
paths are fixed and PUBLIC execution revoked. Runtime cannot edit audit events or
relabel a quarantined upload clean. Internal notes also hide replies/files/history.

Writes are distributed-rate-limited, uploads streamed with byte/deadline bounds,
project-level serialization and quotas. Initial stored limits100MB/author,500MB/
project; retained/rejected/quarantined/deleted bytes count. DB quotas include hidden
rows without exposing their names/counts. Hard ceilings200 attachments/author and
2000/project bound metadata. Lower configured byte quotas apply in the service.

Reject executables/archives/HTML/SVG, spoofed formats, binary TXT and unsupported
active PDF constructs. Actual image decode and PDF structure checks run in bounded
children, followed by real malware scan with fresh definitions. Missing/timeout/
error remains quarantine; malformed/detected malicious files are rejected. No
agent follows embedded instructions or fetches links. Downloads are authenticated,
no-store/nosniff, attachment disposition and sandbox CSP; image previews are local
browser blobs, never a public image optimizer. Random storage IDs are never paths.

Initial review content is project feedback only, not real customer financial data
or identity/credential documents. Administrator redaction is not physical erasure
from audit/backups. Purge/retention changes require approval and must account for
seven-day backup recovery points. No automatic production/privacy certification.

RootNode WAN gates and application ACL are independent controls. Host and path
policies must cover HTML, APIs, attachments and callbacks without opening other
services. Never trust caller identity/forwarded headers as a permission grant.
