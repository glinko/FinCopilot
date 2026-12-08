# P1-21/22/24 review publication

Status: published and verified — review/synthetic.

The maintainer accepted9812b5426a3750977b536f11c3b7efbb08b258e4 on2026-12-08 and authorized GitHub push, merge into main and deployment to the existing fincopilot.rootnode.cv review/synthetic instance. Accepted dashboard/admin/end-user planning commits through07db876 and supplemental audit5a311f5 are preserved as planning, without implementing them. Original dirty user checkout is untouched.

Author branch histories are integrated without replaying changes already cherry-picked and verified: P1-21 has51 equivalent patches; P1-24 has8; P1-22 has12 equivalent patches plus04380ba, whose16 touched paths exactly match integrated ancestor f2a7f647c6ccd7eadf7e5c9bdd69a6dd065da785 and original ba5588f. Ancestry-only merges preserve the accepted integration tree.

Runtime source remains the accepted batch; new P1-23/P1-25 development is isolated and excluded. Preserve review/synthetic, all existing financial/identity/blob/configuration data, source facts, consent and grants. No seed/reset, external provider or worker activation, new roles, paid service or new public endpoint authority. Privacy control remains unset: the lifecycle UI truthfully reports unavailable; review-compatible lifecycle/worker activation remains follow-up. Existing consent controls remain separate.

Apply only additive p118_0028 -> p122_0029 -> p121_0030 -> p124_0031 with immutable historical hashes.0029/0030 prohibit downgrade: use proven consistent recovery or reviewed forward repair, never blindly run an old binary after migration. Reuse P1-19 guarded publication: resource/operation/snapshot locks, scoped TLS503 maintenance, fresh encrypted consistent recovery with restore proof, exact source/image fingerprints, original row/ACL/RLS checks, private real-OIDC smoke, normal-certificate public smoke, temporary-probe cleanup, source-pinned existing schedules and truthful release markers.

Detailed baseline: P1-21/22/24 reports include784 unit,524 restricted PG/broker, exact10k replay, actual OIDC/preview and dump/restore evidence. Planning-only main integration does not change those product inputs. Required publication checks/results will be appended after execution.


## Publication result — 2026-12-08

Source489581825abafd9b7d3afb908ab2a16543941aed released at19:06:56.179329Z as review-20261208-p12124-4895818, schema p124_0031. All six steady services are healthy; liveness/readiness200. API immutable image sha256:3111aee24e880d72aa6faa9ad84b43b06db23479fcebea470fd22e9a5b433493 and web sha256:ed7331bf86265ece2450cad23a4f32fa1f262979c75a102b1c5313e1914f12c7 exactly match tested production-input fingerprints.

Preflight release-check exits0:39 projection/publisher tests plus12subtests/5.13s;125 repository cases/2.551s (one Windows-only DPAPI omission on Linux), actual OpenAPI equivalence,754-file hygiene, unchanged historical migration hashes and zero source-delta secret findings. Product/test inputs equal prior accepted4ee0c06 evidence; no fresh full regression is claimed for this documentation-only integration.

Deployment driver exits0 after normal-certificate scoped503, fresh encrypted backup and real isolated restore proof preserving database fingerprints/owners/ACL, then additive0029–0031 migration. Exact old application rows except Alembic checkpoint and original owners/RLS/ACL/policies compare equal; all ten expected added tables have default-off contents, no new worker authority or provider activation. Private-control settings remain unset and API env/mounts unchanged.

Private real-OIDC browser and public normal-TLS browser exit0: financial foreign-workspace404, product polling/tab return preserves unsubmitted state,26 listed/23 completed/no percentage and two explicitly expected503 lifecycle endpoints. All other unexpectedAPI5xx fail the probe. Public checks: / and /roadmap/200; anonymous portal401; identity admin/metrics404; /metrics redirects to login and exposes no metrics. This is LAN/hairpin access to the public hostname, not off-LAN authenticated evidence. No notes/financial submissions or human credential changes. Temporary scoped probe disabled, grants revoked and generated passwords removed; retained-data comparison repeated. Three original timers restored, two existing scan/backup service source pins advanced; scoped ingress restored with other host policies unchanged.

Final observation exits0: stale=false, Phase1/P1-24,23/26, six healthy services, healthy release markers, probe disabled/passwords removed, three timers restored and two source pins updated. Owned helpers/logs/receipts are under /srv/fincopilot/deployment-records/p12124-* and protected /srv/fincopilot/review/p12124-publication-final.private.json. FinCopilot VM fincopilot@192.168.88.57; existing Caddy ingress alex@192.168.88.5(hostname websrv), changing only this site's block. No DNS/NAT/new service or capacity change.

## Hosted CI limitation

[CI48135580488](https://github.com/glinko/FinCopilot/actions/runs/48135580488) on4895818: Python/web quality succeeds; three integration/security/browser jobs fail during image build before application tests. APT selects libc-dev-bin2.41-12+deb13u6 while pinned libc6-dev2.41-12+deb13u5 requires its exactu5 companion. Hosted CI is not green. Accepted deployment reuses verified immutable images above. The minimal builder companion pin is being tested in the separate P1-25 branch; no runtime glibc/security upgrade or scanner-threshold change is implied.
