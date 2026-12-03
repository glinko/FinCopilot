# FinCopilot review DNS and ingress

Planned route: fincopilot.rootnode.cv through the existing RootNode Caddy. The plan
is approved; DNS/host publication has not been performed at this checkpoint.

Verified delegation: Porkbun authoritative nameservers. Exact DNS retrieval through
protected Vault injection succeeded. Previous fincopilot A/AAAA/CNAME state: absent.
Proposed A record: fincopilot →99.71.175.51, TTL600; root record agrees with public
resolvers. On2026-12-03 the maintainer confirmed the router's new SSH fingerprint.
Authenticated read-only RouterOS7.20.8 inspection verified that WAN address and
existing TCP80/443 destination NAT to the existing Caddy host. No NAT change is
needed or made. Confirm actual external ingress before promotion; no AAAA until IPv6 has
been validated. Create/update this name only, preserve unrelated records, save the
exact prior ID/value and verify authoritative plus external propagation. Rollback
is targeted to that ID/value, not a whole older zone restore.

Existing Caddy is available and already serves other RootNode services. Add one
validated virtual host with automatic HTTPS/renewal, exact canonical host/origin,
bounded request sizes/timeouts and trusted forwarding. Do not expose the local
unrestricted development Keycloak gateway. Review realm browser endpoints/assets
are explicitly allowlisted; admin/master/metrics/debug/unmatched identity paths
are denied. DB/cache/queue/SSH/PVE remain private.

Both RootNode catalogues and access registry must receive this service together.
Use separate host and roadmap path policies, mapping `/api/v1/portal/*` and protected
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

The six-file RootNode integration patch and normalized before/after hashes live in
`infrastructure/review/rootnode-portal.patch` and `rootnode-integration.json`.
The patch is staged, not live: Go scope gate/tests, both card catalogues, registry
and JavaScript access controls. A reverse-apply check matches the current local
RootNode source. Captured registry/catalogue bases came from the live services;
Go source came from the existing metrics deployment. Recheck current live hashes
before applying; reconcile drift rather than overwriting it. Preserve every saved
policy/expiry and start both new scopes LAN-only. The dedicated Caddy fragment is
separately validated and includes a maintenance503 gate until accepted promotion.
