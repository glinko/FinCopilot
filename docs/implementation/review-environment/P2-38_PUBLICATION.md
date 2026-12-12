# P2-38 — Accepted main integration and review/synthetic publication

Status: published. The maintainer accepted snapshot `5546e8b` and explicitly
requested push, main integration, deployment and then P2-39 with subagents.
This is not Phase 2 acceptance. Load testing remains deferred.

Published main source: `e485daa2e1bc33568ae90c90ff3f20c27eba6550`.
Fully tested implementation: `ae840d68a80ef8ebdaf1a1d63db5643ac3cc9fa3`.
Release: `review-p238-e485daa`; schema: `p238_0053`.
Actual healthy receipt: `2026-12-12T21:08:31.343657+00:00`.
Immutable checkout: `/srv/fincopilot/review-source-e485daa`.
Protected final receipt: `/srv/fincopilot/review/p238-publication-final.private.json`.
Minimized observed evidence: [P2-38_PUBLICATION_EVIDENCE.json](P2-38_PUBLICATION_EVIDENCE.json).

## Git and source verification

P2-38 acceptance was recorded, then current main's two separate documentation
commits were merged into `codex/p2-38-identity-contracts`. README/ROADMAP conflicts
were resolved by preserving the historical metadata-only audit and the current
P2-38 checkpoint. All other main audit/Observer documents were retained. Runtime,
tests, scripts, infrastructure and dependency locks remain byte-identical to the
fully tested implementation. The branch was pushed, local main fast-forwarded,
and main pushed successfully to e485daa. No forced history change, branch removal
or manually dispatched Actions run occurred.

Current source-bound implementation evidence is [P2-38](../phase-02/reports/P2-38_REPORT.md):
1818 Python, 531 frontend, 485 restricted PG/RabbitMQ, actual OIDC/management,
57 browser and clean/nonempty upgrade/full protected restore. These are actual
implementation results, not new hosted test counts. Release preparation separately
passes scanner controls, full available Git history Gitleaks with zero findings,
repository hygiene, progress tests and exact committed projection.

The completed frozen-source isolated identity run had already built and exercised
both production runtime images. Release preparation reverified every production
input fingerprint against e485daa and pinned/reused those immutable images:

- API: `sha256:bec348d19676fc73720b863f998ccb6f98744c121780def48597957f7a22aa2d`.
- Web: `sha256:8171ad81e5e553dcbf378c03131a5986e2d6dd5b8242fc3d53a6fa9a77f63960`.

No rebuilt or unverified image is substituted. Only completed reproducible API/web
compiler-cache branches and two source-attested unused test images were reclaimed
under the existing locks, preserving all runtime images, source/dependency
checkouts, volumes and steady containers. Available space increased from
2798596096 to 4722855936 bytes before source preparation. The existing 4 GB reserve,
VM size, test/SQL/worker limits and scanner thresholds remain unchanged. No broad
prune or live-data cleanup occurred.

## Guarded rollout and observations

Only fincopilot.rootnode.cv entered normal-certificate HTTPS 503 maintenance.
Three existing timers were paused; write services were quiesced. A consistent
encrypted recovery packet passed actual isolated application/identity database,
blob/configuration, ownership/ACL/RLS and financial-access restore checks before
0052 to 0053. No predecessor migration body, data repair or downgrade occurred.

The additive management table starts empty, forced RLS remains active and the app
has no direct table SELECT. Existing table contents/security compare unchanged,
except Alembic head and precisely identified temporary probe metadata. No ordinary
administrator or technical operator receives inferred management authority.
Actual private and normal-TLS public browser checks pass: current-generation
management context404, financial own-empty/foreign404, OIDC login, retained
unsubmitted UI state across real polling/tab return, Phase2/P2-38 26 of52/no
percentage, complete Phase1 checklist and Platform Observer. No feedback/financial
submission or human credential change occurs.

Six steady services are healthy. Provider processing, privacy lifecycle, workers,
broker and analytics background authority remain inactive/empty. Temporary probe
is disabled, grants revoked and generated passwords removed. Three timers resume;
two existing scan/backup service source pins advance to e485daa. The entire Caddy
configuration compares byte-identical to its saved pre-rollout version after
restoration; other hosts/policies, DNS and NAT are unchanged.

Browser access uses the canonical hostname over LAN/hairpin, not physical-device
or off-LAN authenticated proof. P2-39 capture/SMTP is not deployed or enabled here;
its new isolated resource still needs the scoped decision required by its spec.
