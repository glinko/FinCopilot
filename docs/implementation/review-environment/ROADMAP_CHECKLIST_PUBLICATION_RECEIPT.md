# Phase1 roadmap checklist — publication receipt

Published2026-12-07T15:16:44.790615Z to the existing
https://fincopilot.rootnode.cv/roadmap/, review/synthetic.
Release `review-20261207-rmck-8e9ca1c`, immutable checkout
`/srv/fincopilot/review-source-8e9ca1c`, source
`8e9ca1cc301d3bace7531427df6dd7ce83f1808c`. The maintainer accepted
`846b2fb63844e0354017d86c6e517e68b3187b9f` with «принял. подтверждаю»;
8e9ca1c adds only the [approval/plan](ROADMAP_CHECKLIST_PUBLICATION.md).
Production inputs equal the accepted revision; no P1-15 code was deployed.

Exact source-fingerprinted images:

- API `sha256:0c76955cc00d68854e57ad393eaad220b1586ff365cafeed7d01efad791f4616`.
- Web `sha256:6c406fa40fbb50438b9cbebebccf7ade7ceba7f81c3a6fc1dcab1361e629a605`.

## Runtime and data evidence

Prepared both images and validated the committed26-step projection using the
new runtime's actual reader before maintenance. Free disk after preparation was
6,161,043,456 bytes, above the4GB reserve. Resource acquisition waited for the
existing shared verification window; no other verification was terminated.
The initial prepare/deploy window held the resource lock and existing operation
lock. Actual normal-certificate HTTPS503 was verified only for FinCopilot.

The guarded deployment created an encrypted consistent recovery set and proved
actual isolated restoration, including data, owners/ACLs and runtime security.
Recovery snapshot prefixb3387f23; full identifier and proof remain protected.
All22 applied migration fingerprints and headp114_0022 were retained; running
the existing migration head made no schema change. Immediate pre/post-deploy
application data/security fingerprints were exactly equal.

The actual new API reader and authenticated UI confirm Phase1/checkpointP1-14,
26 listed steps,14 completed checkmarks, mandatory=null and progress=null. Phase1
opens by default. The approved counting inventory remains[0]; visible tasks are
[0,1]. No denominator or phase acceptance was inferred from the checklist.

Actual private and public-hostname Chromium checks passed: temporary scoped
Keycloak/BFF login; all26 numbered steps and14 checks; no Phase1 percentage;
draft, DOM and scroll retention across at least two real session refreshes and
32 seconds; task expansion, author filter and feedback draft retained after tab
return; foreign financial workspace denied. No feedback or financial transaction
was submitted. Public browser used normal certificate validation over the
LAN/hairpin route, not an off-LAN authenticated test.

All six services are healthy. Canonical `/` and `/roadmap/` return200;
anonymous project API401; identity admin/metrics404; `/metrics` ends at login HTML
and exposes no metric data. Private metrics and bounded labels pass. Existing
provider/consent environment is preserved; worker authority/effects remain zero,
with no worker/RabbitMQ/provider activation.

The one temporary synthetic browser principal and its two scoped memberships
were disabled/revoked, and temporary/validation passwords removed. A second
fingerprint check retained every original row, excluding only this exact owned
principal/memberships and their trigger-generated membership audit event; the
remaining hashes equal the pre-release hashes. Human credentials and financial
records are preserved. Scanner/backup service pins now reference8e9ca1c; the
same three prior timers and scanner state were restored, with unchanged schedules.
Other Caddy hosts, DNS/NAT and RootNode access policies were preserved.

## Attempts and operational corrections

The first private browser invocation stopped because the Windows-written helper
body used cp1252 for its middle-dot text. Converted that isolated helper toUTF-8;
no product source or dependency changed. Subsequent probes captured a draft
before the asynchronous organization selection/reset settled. Their assertions
correctly failed: detached DOM and lost draft were recorded, not passing tests.
The corrected setup waits for organization activation before capturing the draft;
the assertions still require at least two actual refreshes, the same DOM nodes,
unchanged draft/context and stable scroll. Both private and public runs pass.

No second deployment or backup was needed. Finalization resumed under the
operation/snapshot locks, with read/fingerprint checks and bounded probe cleanup;
it did not claim or interrupt the separate P1-15 verification resource window.
An initial post-probe comparison caught the additional membership audit event.
The subsequent exact hash comparison excludes only the recorded probe rows and
that specific audit target, proving all original rows unchanged; no broad table
exemption, weakened product check or data rewrite was used.

Protected evidence resides under `/srv/fincopilot/deployment-records/rmck-*`
and `/srv/fincopilot/review/rmck-*.private.json`. Healthy source/release/deployment
markers were written only after the successful public browser check and cleanup.

## Durable handoff

The bounded checklist correction is published; final independent acceptance of
INFRA-REVIEW-01 and phase acceptance remain separate. Daily09:00 America/New_York
documentation upkeep remains active; no systemd publisher was installed. No main
merge/push or Actions run was authorized/performed. Existing CI/security and
F16-01/02 follow-ups remain as recorded in the P1-14 receipt.

Before later progress publication from another development branch, retain the
accepted exporter/model, public_task_phases=[0,1] and curated Phase1 descriptions.
A legacy source without those fields would hide the checklist again despite the
new compatible reader. Integrate the accepted correction through the normal
authorized source workflow before generating that later committed projection;
do not overwrite a newer checkpoint or fabricate source digests. Runtime release
and later verified development checkpoints remain independent.
