# Review connection restored — 2026-12-16

The maintainer corrected the DHCP address to192.168.88.56. SSH reaches the existing
`fincopilot-dev` host and strict verification matches its previously trusted
192.168.88.57 host identity. The mistaken192.168.88.19 endpoint did not match;
its keys were not trusted and no credential was sent after verification refusal.
The initial blocked [daily audit](ROADMAP_AUDIT_2026-12-16.md) remains historical.

The local SSH client now has a `fincopilot-dev` alias: HostName192.168.88.56,
Userfincopilot, HostKeyAlias192.168.88.57, StrictHostKeyCheckingyes. Existing
configuration and host keys are preserved; no private key, server credential,
service, router, firewall, VM address or DHCP setting is changed by this work.
The old address in HostKeyAlias identifies the trusted key, not the connection
destination. Prefer `ssh -o BatchMode=yes fincopilot-dev` for future checks.

## Verified state after reconnection

The actual deployed reader reported sourceb9617727, Phase2/P2-47,34of52 listed
closures and stale=false. Release/deployment markers still identified healthy
`review-p225-progress-eb45d5b`, exact runtime source
`eb45d5bceae508a729f99aef715db2341ce1b325`. API/web images were respectively
`sha256:fbc26e3832ecb18339044815a751f65d0031c0792a77f9d91f319b9b3a8d28fd`
and `sha256:10382374daf864d59e7efd8f9350f0b0df552e53a890f4e7ce67d50467b12322`.
That replaces the obsolete assumption that the prepared32-step snapshot is still
needed. The existing [publication receipt](ROADMAP_PUBLICATION_EB45D5B.md) retains
actual backup, restore, release and public/private browser evidence.

Main's accepted P2-46 source `a0381a1efe67e14c07830660ceb96fa7d5867a6f` records35
closures,16pending and P2-25in_progress. The trusted exporter/model and accepted
revision ancestry pass on a clean committed source. Prepared snapshot SHA256
`5f501efe5ebaaa533ccc947d2126034608e0048ed302cd7919105a042b3286c4`,
source content digest `8d6120f350e2f2e3f476650e014c080cea1d8b74d77b6203a7c4fba4068d6975`,
size140509bytes. P2-46 is isolated Apple L0/L1 only; shared Apple/Google/Facebook
login remains disabled. No phase/percentage or hosted-provider acceptance.

The first dry run correctly refused two unaccounted evidence-label changes:
P2-45/P2-47 already had completed implementation at90870f06 and now have explicit
maintainer acceptance of the same revision. Their reports confirm that decision;
the candidate reconciles those exact labels without altering source revisions or
inventing two more closures. Only P2-46 changes pending→completed.

Before publication, an existing operator action acquired the review operation
lock and quiesced API/web/issuer services. A separate development chat is executing
the already requested release. This metadata-only run does not take over that
operation, restart services, release its lock or race its source publication.
No live progress/sync pair, runtime or marker has been written by this run.

## Completion evidence

The existing operator completed healthy release `review-p225-progress-a0381a1`
at2026-12-16T20:53:45.119638Z. Normal-certificate `/roadmap/` and `/observer` then
both return200. The actual deployed reader confirms sourcea0381a1, checkpointP2-46,
35closed/52listed and stale=false; Phase1/2 mandatory/progress remain null.
No duplicate metadata publication is needed. This connection-maintenance run
neither deployed that application nor wrote the live progress/sync pair.

Local candidate/source/accepted-ancestry checks pass; `git diff --check` exits0
and existing `python scripts/check_repository.py` exits0,1451text files and no
hygiene/link/heuristic secret-pattern errors. Runtime publication evidence above
is verified separately from source acceptance and local tests. Original guard
refusals and initial timeout/key mismatch records remain historical; no trust,
source-ancestry, parser or operation-lock check was disabled to recover access.
