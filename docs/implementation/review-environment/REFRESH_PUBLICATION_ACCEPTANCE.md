# Background refresh fix — source acceptance and publication

INFRA-REVIEW-01; 2026-12-03. Final independent task acceptance remains pending.

Maintainer glinko explicitly answered **«Принимаю ревизию для публикации»** to
the source-bound question for
`82ea9ba60f744be9c06fc00a50b19d0c15811899` in
[PR #3](https://github.com/glinko/FinCopilot/pull/3), response to
`call_89c130a9d2da4e2092db42caed14b0bd`. The question excluded final acceptance of
the entire infrastructure item. This is a recorded maintainer decision, not agent
self-acceptance, merge authorization, Phase0 closure or P0-08 authorization.

Published release: **review-20261203-82ea9ba**, at **21:47:33 UTC**.
The tested web image is
`sha256:b7ddd14a066218bc3a3713148ba0848b1a5d483636f38ba0f881f93c35e0ad3c`.
Its production fingerprint is
`fc227ac9c2827900365fba7de8ad64a7dee96e359e9ee6a811c8e5fe9583cc6f`;
the accepted complete source digest is
`89fec85ed7978f8acd08a43d228510c198fa7db86e40aaec1ba136dd1edf05a5`.
The API image, all eight applied migrations and financial implementation remain
unchanged. Deployment checked the applied ledger and retains `review_0008`.

The source is a separate read-only checkout at
`/srv/fincopilot/review-source-82ea9ba`; the prior accepted80c5aa6 checkout is
preserved. Current review data, realm, private configuration and binary storage
remain in the existing sibling review directory. Original dev resources and
p007_0004 remain preserved/paused; VM sizing stays4GiB/20GiB.

Normal-certificate HTTPS503 maintenance was observed before the guarded rollout.
Fresh consistent encrypted recovery snapshot
`2a6b4c909259e7d0020e07fbbec29ff6b04932ee32ac1dcdf790f92c19070fa5`
passed restoration/content/security/owner/ACL/RLS and runtime isolation checks.
Application data/security fingerprints matched before and after deployment,
before test login. No DB reset, applied-migration rewrite or financial data
correction occurred. Compatible previous-image/config rollback remains available;
the historical actual rollback drill is retained, not claimed rerun for this fix.

Private real-authentication smoke and then actual normal-HTTPS Chromium through
the public hostname passed: business form values and DOM/scroll across32 seconds
(two polling rounds); roadmap task expansion, author filter, draft and scroll
after tab return; anonymous portal401 and foreign workspace404. The public browser
used the existing LAN/hairpin route, with no certificate override; this is not an
off-LAN authenticated-browser claim. The source's294 checks,8 isolated Chromium
cases and real disposable OIDC/DB regressions remain linked in the
[implementation follow-up](reports/INFRA-REVIEW-01_REFRESH_FIX.md).

Two private smoke attempts failed in the operator harness: an unbounded CONNECT
proxy shutdown and a noncanonical project UUID in a response waiter. The application
was kept behind maintenance. Corrected bounded cleanup and canonical UUID matching
passed before reopening. Neither failure was relabeled as an application pass.
Private failed/successful logs and the previous release/config selections remain.

Both public routes return200; unauthenticated portal API401 and identity admin404.
All six steady services are healthy. The proxy's original configuration hash
`acaa8d507fa226c30a41d9bbeb05d8a52460ac7c741c5eadc5c91f3d1edf960e`
was restored after validated maintenance. RootNode policy hashes and existing
host/path expiry values were preserved; no DNS, NAT or unrelated service change.

A separate nonce-bound probe identity had a reviewer collaboration grant and an
independently scoped synthetic tenant grant, with no workspace ownership. It
submitted no note, upload or workspace. After testing it was disabled, its two
grants revoked, provider sessions logged out and temporary plaintext credentials
removed. The five human review accounts/passwords were not reset or rearmed.

Only the two marked periodic service source paths were updated to the newly
accepted immutable checkout; timer definitions/schedules remain unchanged.
Scanner, queue and backup timers were restored. The protected runtime metadata
identifies the accepted release; repository progress remains a distinct committed
snapshot. No task completion or broader production approval follows from rollout.

The actual stable scan one-shot then passed from accepted82ea9ba with
candidate_test=false. Post-publication comparison confirmed unchanged financial
records, notes and database security; only the expected temporary probe identity/
grant rows changed. Probe disablement, removed temporary credentials and both
new immutable operator paths were checked. No new full daily backup run is claimed
after opening; the fresh predeployment full recovery proof above passed, and the
existing daily schedule remains active.

Existing browser tabs need one reload to load the new frontend bundle. Routine
background checks then preserve state; actual session/access failures still purge
protected content. See the [operating runbook](../../operations/REVIEW_DEPLOYMENT_RUNBOOK.md).
