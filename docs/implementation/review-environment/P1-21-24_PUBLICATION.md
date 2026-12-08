# P1-21/22/24 review publication

Status: authorized; preparation in progress. No deployment success is claimed.

The maintainer accepted9812b5426a3750977b536f11c3b7efbb08b258e4 on2026-12-08 and authorized GitHub push, merge into main and deployment to the existing fincopilot.rootnode.cv review/synthetic instance. Accepted dashboard/admin/end-user planning commits through07db876 and supplemental audit5a311f5 are preserved as planning, without implementing them. Original dirty user checkout is untouched.

Author branch histories are integrated without replaying changes already cherry-picked and verified: P1-21 has51 equivalent patches; P1-24 has8; P1-22 has12 equivalent patches plus04380ba, whose16 touched paths exactly match integrated ancestor f2a7f647c6ccd7eadf7e5c9bdd69a6dd065da785 and original ba5588f. Ancestry-only merges preserve the accepted integration tree.

Runtime source remains the accepted batch; new P1-23/P1-25 development is isolated and excluded. Preserve review/synthetic, all existing financial/identity/blob/configuration data, source facts, consent and grants. No seed/reset, external provider or worker activation, new roles, paid service or new public endpoint authority. Privacy control remains unset: the lifecycle UI truthfully reports unavailable; review-compatible lifecycle/worker activation remains follow-up. Existing consent controls remain separate.

Apply only additive p118_0028 -> p122_0029 -> p121_0030 -> p124_0031 with immutable historical hashes.0029/0030 prohibit downgrade: use proven consistent recovery or reviewed forward repair, never blindly run an old binary after migration. Reuse P1-19 guarded publication: resource/operation/snapshot locks, scoped TLS503 maintenance, fresh encrypted consistent recovery with restore proof, exact source/image fingerprints, original row/ACL/RLS checks, private real-OIDC smoke, normal-certificate public smoke, temporary-probe cleanup, source-pinned existing schedules and truthful release markers.

Detailed baseline: P1-21/22/24 reports include784 unit,524 restricted PG/broker, exact10k replay, actual OIDC/preview and dump/restore evidence. Planning-only main integration does not change those product inputs. Required publication checks/results will be appended after execution.
