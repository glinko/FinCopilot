# P2-31 — Accepted review/synthetic publication

Status: published. Maintainer accepted P2-31 and explicitly requested push,
deployment and one next step on 2026-12-12. This records that instruction and the
actual publication; it is not independent Phase 2 acceptance.

Published source: `9769670e3a0e326191f48b8534a7353978e38c40`.
Fully tested implementation: `9e2e8f563b6a0a00155d131319a5195c907d5bd1`.
Release: `review-p231-9769670`; schema: `p231_0052`.
Actual healthy receipt: `2026-12-12T16:32:53.445374+00:00`.
Checkout: `/srv/fincopilot/review-source-9769670`.
Protected final receipt: `/srv/fincopilot/review/p231-publication-final.private.json`.

## Source and verification

The accepted branch `codex/p2-31-tenant-members` was pushed to GitHub at 9769670.
No main merge or manually dispatched GitHub Actions run was performed by this
publication. Source 9769670 changes closure documentation/progress/seals only
relative to the fully tested implementation. Runtime, tests, dependencies,
infrastructure and operator scripts compare unchanged.

The [implementation report](../phase-02/reports/P2-31_REPORT.md) and
[strict evidence](../phase-02/reports/P2-31_EVIDENCE.json) retain the actual
1,770 Python, 531 frontend, 476 PostgreSQL/RabbitMQ, actual OIDC/member and
57 browser results, clean/nonempty upgrade and protected restore. These are
source-bound implementation results, not newly attributed hosted test counts.

Release preparation passed scanner controls, full fetched-history Gitleaks with
zero findings, repository hygiene, progress tests and the exact committed
projection. Both production images were built from the clean release checkout,
and production-input fingerprints and immutable image IDs were verified:

- API: `sha256:7bbd1d98aaf5ee8cd0e61ac23e3b43ea4f8fc9629db59d8509f220291c072fdd`.
- Web: `sha256:c7e5c69922279b7b50e09bf6c3181fa246a2775c5e2936b9ca3b273763005b79`.

The existing 4 GB disk reserve stopped preparation after successful builds.
Bounded completed compiler/type caches and one verified superseded own test
checkout were reclaimed; source history/private artifacts, dependency targets,
images, live volumes and the existing VM size were preserved. The same source
and images were revalidated before completing preparation. Private records retain
the failed cache-inventory/order and ineffective scoped-cache attempts; they are
not passing checks or application changes. No broad image/volume prune occurred.

## Guarded rollout and actual recovery

Only this hostname entered verified normal-certificate HTTPS 503 maintenance.
Existing timers were paused, the current write services quiesced, and a consistent
encrypted recovery packet passed actual isolated application/identity database,
blob/configuration, ownership/ACL/RLS and financial-access restore checks before
the additive 0043 to 0052 migration. All predecessor migration bodies remained
unchanged. No destructive downgrade or application-data repair was performed.

The first post-upgrade operator comparison incorrectly expected newly initialized
invalidation revisions at 1; migration 0045 explicitly initializes them at 0.
It stopped before readmission. The helper was corrected to the approved zero
baseline, without changing application code, data, test thresholds or migration.
A first post-upgrade resume had an operator-script indentation error and did not
run its body. The corrected resume revalidated the exact source/images/schema
and original recovery/fingerprint, then passed all remaining checks. Initial
failed logs remain private alongside the final successful receipt.

Original financial rows, canonical identities, ownership, consent, table owners,
ACLs and policies were compared across the upgrade. The three new nullable
executor-provenance columns in existing history tables were checked null and
excluded only from the old-shape hash comparison. Seven new application tables
have their exact approved empty/default initialization; current worker authority
remains empty. Original API environment/volumes and human credentials are retained.

Private and normal public HTTPS browser checks pass against the exact release:
actual OIDC login, selected-tenant/foreign-financial denial, polling/form/scroll
retention, roadmap tab return and Platform Observer. Roadmap reports Phase 2,
P2-31, 25 of 52 listed steps closed; the mandatory denominator/percentage remains
null. Phase 1 remains 26 of 26 listed steps. The browser route is LAN/hairpin to
the canonical hostname, not off-LAN or physical-phone evidence.

All six steady services are healthy. Public root and roadmap return 200;
anonymous portal API returns 401; issuer admin/metrics return 404. The separate
private metrics endpoint remains private; public `/metrics` redirects to login
HTML without metric exposition. The temporary probe is disabled, its grants
revoked and password fields removed from escrow. Three original timers are
restored, and the two periodic service source pins reference the new immutable
checkout. The entire outer Caddyfile compares byte-for-byte with the original.

Provider, worker, broker and privacy processing remain disabled. Existing P0-14
security follow-ups, external provider permissions and Phase 2 acceptance remain
separate. Load/25k/1M tests stay maintainer-deferred. This publication adds no
real-data, external delivery, new infrastructure or next-phase authorization.
