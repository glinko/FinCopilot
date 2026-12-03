# Source acceptance and controlled publication

Work item: INFRA-REVIEW-01. Date:2026-12-03. Final task acceptance: **pending**.

Maintainer glinko explicitly answered **«Принимаю ревизию для публикации»** to the
source-bound approval question for revision
`80c5aa6784b67086da7c9802d5eaa420c7007a23` in
[PR#1](https://github.com/glinko/FinCopilot/pull/1). The question explicitly excluded
final acceptance of the whole work item. This records the maintainer's decision;
it is not agent self-acceptance, a merge, Phase0 closure or P0-08 authorization.

The runtime release is `review-20261203-80c5aa6`, using the already tested immutable
API/web images whose production-input fingerprints match that exact accepted
source. A separate read-only operator checkout pins the same revision independently
of development and later documentation commits. Deployment checked the complete
source digest, guarded review instance, eight-file applied-migration ledger,
resource reserve and a freshly observed actual HTTPS503 maintenance response.
A new consistent encrypted recovery proof preceded migration/start; only the
isolated review database is at review_0008. Existing dev remains p007_0004.

Published routes:

- https://fincopilot.rootnode.cv/ — implemented synthetic financial foundation.
- https://fincopilot.rootnode.cv/roadmap/ — progress, notes and protected attachments.

The current DNS record was discovered to be an existing CNAME to rootnode.cv,
TTL600. A guarded A-creation attempt stopped before any write when it saw that
record. Existing CNAME was reused without zone changes; all four authoritative
nameservers plus Cloudflare/Google resolve it to the verified WAN address. Public
Let's Encrypt hostname/chain validation passed normally; no certificate bypass.
An external SSL Labs assessment reached the public endpoint, reported HTTP200,
TLS1.2/1.3 and grade A. Built-in web-reader failures and third-party probe-service
access restrictions were not counted as application failures or passing tests.

Actual normal-HTTPS Chromium tests passed all five individual role identities,
forced password change, independent financial scope, notes/replies/internal-note
and Viewer denials, five real file formats, ClamAV/EICAR, protected downloads and
full six-service restart persistence. This browser used the public hostname through
the existing LAN/hairpin route; the separate external assessment proves public
TLS/root HTTP reachability. Do not relabel it as an off-LAN authenticated browser.

Both RootNode catalogues and host/path policies were deployed together. All19
prior saved policies were preserved. The actual owner then opened both new scopes
for24 hours via the existing authenticated controls. Their exact expiry times were
preserved:2026-12-04 18:46:55 UTC (host),18:47:02 UTC (roadmap/API scope). A subsequent
owner-authenticated read confirmed both live cards and unchanged policies; forged
owner headers were denied. No automatic permanent opening or unrelated mode reset.
Go tests10 plus revoke/expiry subcases and18 Portal JS cases passed.

The restricted SSH origin transport is active. Actual probes denied shell, other
destinations, reverse forwarding and direct LAN origin; the tunneled portal API
returned401 without authentication. Real stable systemd scan/backup one-shots
passed before enabling their timers. Latest recovery proof restored both databases
and16 packet files with fingerprints/ACL/RLS/password/own-versus-foreign tenant
checks. Daily retention preserved the new verified point and manual/pre-upgrade
copies; seven days of operating history are not claimed. Earlier actual compatible
rollback proof remains linked in the implementation report.

All five review accounts again require a first-human password change. Current
credentials remain in protected guest escrow and control-host DPAPI custody,
outside Git/chat/logs. No actual customer financial data, live bank or AWS service.

Final independent reviewer must inspect this evidence, published behavior and the
remaining documented nonproduction limits before marking the work item completed.
Phase0 remains7/16 accepted (43.75%); CR-0001 foundational closure is unchanged.
