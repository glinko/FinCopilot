# FinCopilot review DNS and ingress

Published route: fincopilot.rootnode.cv through the existing RootNode Caddy, using
accepted source80c5aa6. Final independent task acceptance remains pending.

Verified delegation: four Porkbun authoritative nameservers. Fresh API retrieval
found an existing CNAME fincopilot →rootnode.cv, TTL600, resolving to99.71.175.51.
It supersedes the initial audit's absent-record observation. The A-creation guard
stopped before any write; the correct existing alias was reused. All four
authoritative servers and Cloudflare/Google agree. No DNS/AAAA mutation occurred.
Rollback leaves that existing alias intact; do not delete it as an agent-created
record. On2026-12-03 the maintainer confirmed the router's new SSH fingerprint.
Authenticated read-only RouterOS7.20.8 inspection verified that WAN address and
existing TCP80/443 destination NAT to the existing Caddy host. No NAT change is
needed or made. External SSL Labs verification reached the public endpoint with
HTTP200 and grade A; normal hostname/chain validation also passed in Chromium and
the operator TLS client. No AAAA until IPv6 has been validated. Future DNS changes
remain limited to this name, with fresh prior ID/value and targeted rollback.

Existing Caddy continues serving other RootNode services. The dedicated virtual
host has automatic HTTPS/renewal, exact canonical host/origin,
bounded request sizes/timeouts and trusted forwarding. Do not expose the local
unrestricted development Keycloak gateway. Review realm browser endpoints/assets
are explicitly allowlisted; admin/master/metrics/debug/unmatched identity paths
are denied. DB/cache/queue/SSH/PVE remain private.

Both RootNode catalogues and access registry were deployed together with
separate host and roadmap path policies, mapping `/api/v1/portal/*` and protected
attachments into the roadmap policy as well as `/roadmap/`. Apply host AND path
gates and preserve all existing modes/expiries. Initial mode LAN/VPN-only; external
promotion follows the approved release/control gates. Existing owner/control
forward-auth checks cannot be replaced by anonymous redirect probes.

Origin protection now uses the dedicated SSH loopback transport; its guest host key
was retrieved over the already trusted management channel. Actual private checks
deny shell, remote forwarding, forwarding to another destination and direct LAN
origin access; the tunneled portal API returns401 without authentication. Both
proxy and guest listeners remain loopback-only. No public route follows from this.
No unrelated MikroTik/NAT/service or parent-domain toggle changes are authorized.

The deployed six-file RootNode integration patch and normalized before/after hashes live in
`infrastructure/review/rootnode-portal.patch` and `rootnode-integration.json`.
The source manifest retains its historical staged marker; live publication evidence
is separate. Go scope gate/tests, both card catalogues, registry and JavaScript
access controls were applied. A reverse-apply check matches the current local
RootNode source. Captured registry/catalogue bases came from the live services;
Go source came from the existing metrics deployment. Recheck current live hashes
before applying; reconcile drift rather than overwriting it. Preserve every saved
policy/expiry and start new scopes LAN-only. The Caddy fragment was validated and
applied with maintenance503 first; the responder was removed only after source
acceptance. The owner opened both new policies for24h through actual controls;
preserve those expiry times. Current route, approval and deadline evidence is in
the work item's SOURCE_PUBLICATION_ACCEPTANCE document. Public app data requires
its own Keycloak/BFF authorization independently of the RootNode access window.
