# P1-05 — Connector integration

Status: in_progress. Continuation after verified P1-04 rollout. Base82b82ce;
branch codex/p1-05-connector. One task, no subagents. Runtime stays at accepted
e6686e1/p104_0013; no unreviewed P1-05 deployment.

Task selected under maintainer «Принял. Задеплой и продолжай». P1-04 accepted at
ee51f48; deployed existing review/synthetic system with real backup/restore/auth/
normal-HTTPS proof, recorded separately. Read current task/phase/reconciliation,
root AGENTS, execution/documentation/planning protocols, accepted ADR-014/016/017,
gateway/Profile/consent/BFF/workspace and frontend contracts.

## Actual contract gap and proposed scope

Metadata lease is not a Connector bearer token. Existing P1-DEC-02/03 and ADR-017
require explicit review of client token scope/finer purposes before affected
implementation. ADR-018 is the concrete Sandbox-only proposed contract. Material
consent/client-token/temporary encrypted-secret storage decision is pending; do
independent provider-neutral/Mock work under existing synthetic rights while it
is reviewed. Do not self-approve the new policy or silently reduce full Quiltt
scope. Existing SDK examples do not prove safe storage behavior or client scope.

Implement one bounded connect attempt: visible permission/environment, current
BFF/Owner/consent binding, nonce/issuer/expiry, server verification, accessible
loading/cancel/error/success UI, typed API and negative/replay/browser evidence.
Minimal verified connection/account identities are staged for P1-06; no canonical
account attribution, transaction sync, financial calculations, enrichment or new
infrastructure. Record actual tests and source-bound limits before review.
