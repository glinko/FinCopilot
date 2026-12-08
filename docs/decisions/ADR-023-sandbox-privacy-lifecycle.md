# ADR-023 — Scoped Sandbox privacy lifecycle and action reauthentication

Status: accepted maintainer decision. Actual answer to the exact bounded
Sandbox proposal: «Да, предложенная Sandbox-политика». This resolves the
pending decision for the implementation below; no repeated step approval required.
Base fc54fd83b2dd0c4229a1d6393d0d4d14a736d328. P1-21 in the expressly authorized
parallel P1-21/P1-22/P1-24 batch; no P1-23 selection, deployment or new phase.
This resolves the bounded synthetic implementation part of P1-DEC-03, not
production/legal/provider retention rights. Preserve accepted tenant/source/consent
and ADR-021/022 eight-field recipient boundaries.

## Accepted bounded decision

1. Synthetic-only source lifecycle operations: explicit current source Owner and
   selected tenant and whole Owner workspace, or the existing recipient projection.
   No per-account deletion selector is exposed. Existing consent purposes remain;
   no new legal/production consent, implicit sharing, role or admin bypass.
2. Before export/delete, perform a real OIDC prompt=login,max_age=0 challenge,
   validate signed auth_time and same immutable issuer/subject/actor, and bind a
   single-use action proof to the current BFF session generation, tenant and exact
   selected scope. Proof lifetime is at most5 minutes, never beyond session/token
   authority. No password, provider token or action proof in browser storage/logs.
3. Async exports are encrypted in the existing protected application secret/local
   storage boundary; no new external service or production volume is enabled.
   Artifact lifetime is at most1 hour. Authenticated no-store download rechecks
   the actual requester, current session/tenant/source/consent or projection grant
   and expiry; never issue a public/bearer download URL. Erase expired artifacts.
4. Exporting an existing recipient grant can include only its exact eight allowed
   fields. It never reveals source IDs, amount, personal remainder or metadata.
   A recipient cannot delete the Owner's source. Source erasure requires separate
   explicit current Owner/action authority and can remain possible after source
   acquisition consent was revoked; withdrawal alone does not silently erase.
5. Model local erasure, external confirmation, backups and derived artifacts as
   separate durable stages. Revocation blocks subsequent protected commits and
   download; deletion/sync/enrichment races preserve current scope and versions.
   Privacy revoke/delete is independent of financial budgets and has reserved
   execution capacity; financial backlog cannot starve it.
6. Maintain minimum monotonic suppression authority outside the restored financial
   snapshot. A restore must verify/replay the authoritative revocation/deletion
   journal before serving; absent/stale/unverified authority fails closed. Implement
   and verify this with disposable synthetic stores and existing protected runbook
   boundaries, with no live infrastructure installation/rewiring.
7. No new external destructive call is activated. A future external stage requires
   supported capability and independently verified exact scope/authority; a subset
   request must never delete a whole Profile. Unknown/unsupported/partial external
   and backup expiry remain explicit pending/manual_action/failed, never fabricated
   completion. No backup retention duration or deletion SLA is approved here.

## Required evidence and rollback

Real OIDC/action replay/stale generation/same actor negatives; restricted PG
source/recipient/subset/consent/concurrency; genuine worker/queue budget isolation;
protected expired downloads; real restored-old-snapshot suppression/recovery.
Preserve all28 applied migration bodies; new0029 usage and0030 privacy are
coordinated append-only, tested at the combined source. Revert callers/disable
new jobs, retain tombstone authority and protected history; never undo a deletion
by reverting code or publishing a stale restore. P1-25/26 retain integrated and
independent phase closure. Decisions/results are recorded separately from proposals.

## Protocol reference

OIDC reauthentication semantics are verified against [OpenID Connect Core1.0
§3.1.2.1 and§3.1.3.7](https://openid.net/specs/openid-connect-core-1_0.html).
max_age requests require auth_time in the signed ID token; a fresh iat alone does
not prove a new authentication. Validate its integer age/challenge boundary,
issuer/subject/nonce/audience and existing token checks; fail closed on absence,
future time or wrong principal. The five-minute action proof is the proposed
application policy above, not a claimed OIDC/provider default.
