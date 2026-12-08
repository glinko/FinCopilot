# P1-23/P1-25 review publication

Status: published and verified, review/synthetic.

Maintainer accepted1ac0cfa7f7f51fcda3a6ac5d945008691470f25c with further load
testing deferred and authorized push/main merge/deployment plus P1-26 review.
Current Phase2 planning from9cdc6de was preserved in the integration. Main and
the accepted integration branch were pushed at
`b055940cf4b60b2d2f04ac727363df99eaa82aad`.

Release `review-20261208-p12325-b055940`, published2026-12-08T23:20:24.521697Z
(18:20 America/New_York), schema `p123_0032`:

- API `sha256:0d34debd92f7fffcb064f49624dd169109a2d9ae3a5ad8637ad9c3bb75987c35`.
- Web `sha256:8de25e0e43ded64e501cbee988801fbf86e0ffcd95bb89a4e8c68f7e96de914a`.

Both immutable images match the previously tested production-input fingerprints.
Fresh Linux release/projection/publisher checks56 pass with24 subtests; repository,
syntax/hygiene and actual OpenAPI checks exit0. Preflight caught an invalid public
summary type before publication; it was corrected and rerun. Binary reference
files are now verified without modifying embedded CRLF, with a passing binary
drift-rejection test. Windows-only fcntl failures are not counted as passes.
No fresh full regression or green hosted CI is claimed: source-bound full evidence
is retained in the [P1-25 report](../phase-01/reports/P1-25_REPORT.md).

The guarded driver held resource/operation/progress locks, restricted only this
site to a normal-TLS503 maintenance response, made a fresh encrypted consistent
backup and proved an actual isolated restore before the additive0031-to0032
migration. All31 predecessors remain immutable. Original application rows, owners,
RLS, table ACLs and policies are preserved; the two new manual-import tables are
empty. Existing API environment/mounts are unchanged and worker authority is empty.
No reset/seed, external call, new service, provider or worker activation occurred.
Privacy lifecycle control remains unset/unavailable; manual source UI is published
but does not authorize real financial uploads or broaden disclosure.

The first private browser probe stopped at an immediate visibility assertion on
the new manual route. A bounded wait for the asynchronously loaded no-workspace
state fixed the probe; application code was unchanged. The initial failure is
retained. A guarded resume reacquired all locks and rechecked source/schema,
retained rows, environment and authority, without replaying the migration.
Private and public actual OIDC/browser probes then passed, including the manual
route, foreign-workspace404, unchanged draft state under polling/tab return,
25 accepted/26 listed Phase1 tasks and no percentage. Public TLS validation is
normal; this is LAN/hairpin access, not off-LAN authenticated evidence.

Finalization verified six healthy services, public health/ready200, anonymous
portal401, identity admin/metrics404 and no metrics exposition. The temporary
probe was disabled, grants revoked and generated passwords removed; original
rows/security were compared again. Three existing timers were restored, two
scan/backup source pins advanced, and other ingress host blocks were preserved.
No load test was run for this publication; failed API loads and unexecuted1M
remain explicitly deferred under maintainer acceptance.

Protected operator records are under `/srv/fincopilot/deployment-records/p12325-*`
and `/srv/fincopilot/review/p12325-publication-final.private.json`. No secrets,
identity values or financial payloads are copied here. P1-26 and Phase1 acceptance
remain separate from this completed publication; Phase2 implementation is not run.
