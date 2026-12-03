# FinCopilot review DNS and ingress

Planned route: fincopilot.rootnode.cv through the existing RootNode Caddy. The plan
is approved; DNS/host publication has not been performed at this checkpoint.

Verified delegation: Porkbun authoritative nameservers. Exact DNS retrieval through
protected Vault injection succeeded. Previous fincopilot A/AAAA/CNAME state: absent.
Candidate A record: fincopilot →99.71.175.51, TTL600; root record agrees with public
resolvers. Confirm WAN/end-to-end ingress before mutation; no AAAA until IPv6 has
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

Origin protection must be demonstrated from another client. A restricted SSH
loopback tunnel is a possible hardened transport instead of a new LAN HTTP listener;
if selected, pin host identity and restrict its key to that destination/port only.
No unrelated MikroTik/NAT/service or parent-domain toggle changes are authorized.
