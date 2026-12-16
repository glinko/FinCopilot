# P2-36 — Incident workflow decision record

**In progress, contract analysis only.** 2026-12-16, branch `codex/p235-36-48-operations`, baseline b26a8437. The maintainer requested clarification under section 12. The separate approval for synthetic statistics does not authorize incident access or retention. No incident route, table, browser control, repair or message delivery is enabled. No P2-36 test pass is claimed.

## Existing evidence and proposed rules

The [operations plan](../../SYSTEM_ADMINISTRATION_PLAN.md) separates technical incident handling from tenant management. The existing P2-38 management context and P2-48 registry permit neither technical incident handling nor responder enrollment. P2-35 currently implements only a per-organization statistics capability. A current signed-in identity is necessary but does not grant these rights.

Proposed for the disposable development instance only, awaiting a maintainer decision.

- The platform owner manually authorizes each reader and responder. Separate scopes for platform technical health and a specific organization's operational findings. The second also requires registry read. No customer identities, financial data, infrastructure commands or raw diagnostic text.
- Technical restore review would report only whether grants remain in quarantine. A separate organization availability check would distinguish a draft awaiting an administrator from an active or suspended organization. Acknowledging, assigning or starting work never changes the source. Resolution would require a fresh successful check. Failure or missing evidence leaves the issue open.
- Only a currently eligible responder can take or receive an assignment. Recheck grants and source versions on every read and change. Conflicts require a fresh read. Revoked responders must be replaced. A restored environment starts with privileges disabled.
- Restrict notes to predefined states. Keep an internal actor reference, action, timestamp and revision in a protected change history only for the lifetime of the disposable instance. Personal reminders use UTC and the database clock. They do not remove shared problems or critical warnings. Clear them on resolution, loss of authority or expiry. No external notification or automatic remediation.

## Next work after decision

Bind approved rights and lifecycle to an additive migration after the verified P2-35 head. Exercise actual restricted-role denial, concurrent transitions, assignment and loss of eligibility, personal reminder isolation and escalation, recovery and browser conflict scenarios. Map SADM-TEST-03/04/05/08/10, PRIV-01 and OPD-19–21 AC1–4. Keep P2-48 incident controls unavailable until the real interface is verified. No P2-37 console work is included.
