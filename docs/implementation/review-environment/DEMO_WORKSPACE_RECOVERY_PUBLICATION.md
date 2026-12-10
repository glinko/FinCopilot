# Synthetic demo workspace recovery — publication

Status: published. Actual receipt: `2026-12-10T20:51:14.381574+00:00`.
Maintainer confirmed the reported scenario works and accepted this correction
on2026-12-10: «Проверил, теперь работает. Принято.»
Selected source: `679ec099721a07795ef7da4d86f5e7f5af5d55e1`.
Release: `review-demo-recovery-679ec09`, review/synthetic.
Immutable checkout: `/srv/fincopilot/review-source-679ec09`.
Protected final receipt destination:
`/srv/fincopilot/review/demo-recovery-publication-final.private.json`.

## Verified correction

The workspace choice was discarded after failed verification and could also be
lost when a session/tenant error reconstructed the provider. Recovery then chose
the first workspace, matching the reported return to Synthetic Personal. The
correction preserves only scoped selection intent, always rechecks authority,
prioritizes verification within the original deadline and coalesces duplicate
same-query analytics refreshes. Genuine denial/expiry still removes facts; no
cached grant, additional grace, write replay or browser persistence is introduced.

Frozen tested source `e9f60f78e1a3e910154e85925c1ad7b10354c485` passes223frontend
tests/31files, types/lint/build,23browser scenarios and actual Keycloak OIDC,
registration, A/B isolation, privacy/step-up/revocation/expiry/logout/replay.
The actual Salaried activation scenario verifies the exact new workspace,
populated analytics, focus and16seconds of periodic checks, with zero unexpected
API5xx. Three additional old-source regressions and the initial five workspace
regressions fail on their actual baselines and pass in the final suite.

The6stage native status is complete=true, all exit0:
`deployment-records/demo-recovery-r7-status.json`. The prior six failed diagnostic
revisions remain failed evidence in the [correction report](reports/DEMO_WORKSPACE_RECOVERY.md).
Source679ec09 adds verification documentation only; application/test/infrastructure
bytes match the frozen tested source. Release preparation passes full fetched
history Gitleaks with0findings, scanner controls, hygiene,29progress tests and the
exact committed projection. Lint retains one existing warning,0errors.

The unchanged backend/domain/migrations/workers retain1581unit/368PG-broker and
clean/upgrade/protected-restore evidence after actual byte comparison and
revalidation of the5original frozen receipt/XML pairs. These are inherited
results, not backend reruns attributed to the frontend correction.

## Selected immutable artifacts

- Retained healthy API: `sha256:a9e0c92c2cd01f8f8071369daa99e7954ec700466714f6c0086cd04be9e3a13f`.
- New web: `sha256:d5448eb6a3ee222eebfb3ffbdaa8149865b93b9600af7598a8c183cfe687ed64`.

The API production-input fingerprint matches the selected source. Schema remains
`p216_0043`, with all45sealed migration bodies/parents unchanged. Worker, RabbitMQ,
provider processing and privacy lifecycle configuration remain disabled in this
hosted profile. Load/security follow-ups and independent Phase2 acceptance remain
separate; this corrective publication grants none of them.

## Runtime outcome

The guarded deployment exits0. Normal-certificate HTTPS503 was observed before
quiescence; a consistent encrypted recovery packet and actual isolated
app/realm/blob/config restore preceded promotion. The migration was a same-head
no-op. Original financial rows, ownership, RLS, ACL and policies are retained;
API environment/volumes and human credentials are unchanged.

Private and normal public-HTTPS browser checks pass against the exact selected
source. All6steady services are healthy. The temporary probe is disabled, grants
revoked and password fields removed from its escrow. The3original scan/backup/
signature timers are restored and the2periodic service source pins now reference
the immutable679ec09checkout. Provider/worker/privacy processing stays disabled.

Public `/` and `/roadmap/` return200; anonymous portal API returns401; issuer
admin/metrics return404. Private API metrics remain private. Public `/metrics`
resolves to login HTML with no metric exposition. Caddy was restored and its
entire configuration compares equal to the original, preserving other hosts.

Roadmap remains Phase2/P2-16,17of52listed closed steps with unapproved mandatory
percentage=null; Phase1 remains26of26listed. Canonical HTTPS checks use the
LAN/hairpin public hostname with normal certificate validation; they are not an
authenticated off-LAN or physical-phone reproduction. Refresh the existing tab
to load the published frontend before repeating the reported activation.
