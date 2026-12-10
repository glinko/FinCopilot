# Review session and organization revalidation correction

Status: implementer_verified; published review/synthetic at183bede.
Actual [publication and preservation receipt](../SESSION_REVALIDATION_PUBLICATION.md)
confirms207frontend/23browser plus OIDC verification,6healthy services and unchanged
financial rows/security/human credentials. Physical-phone recheck remains separate.
Authorized scope: investigate/fix the post-login failure on
the existing review/synthetic site following the P2-16 publication. Base/main
25b5ba490673518118f2dbed84dc32c7f6a4ff83; deployed source07038f7 (same product bytes).
Branch: codex/review-session-revalidation. Original dirty user checkout preserved.
This is a P2-16 operational regression correction, not a new phase/step acceptance.

## Evidence and reconciliation

The supplied screenshot is the TenantBoundary error, not proof that the BFF
session itself was destroyed. The runtime remains review/synthetic and all six
services are healthy. No private financial response, cookie or credential is
included in this report. A stored human-account credential did not complete the
diagnostic login; attempts stopped without password rotation, account reset or
impersonation. No successful reproduction on the user's physical phone is claimed.

Two exact-source baseline regressions against25b5ba4 reproduce the failure class:
one temporary GET503 removes the verified session draft; one temporary tenant-list
503 replaces a ready organization with error, despite the next read succeeding.
Both new cases fail on the baseline and pass after correction. Existing focused
session/tenant checks pass36cases before implementation.

The API pool has3connections, no overflow,0.5s acquisition deadline; browser
authority transactions serialize on the session's PostgreSQL advisory lock.
Today previously launched5financial reads concurrently, so lock waiters could
consume shared pool slots while session/organization verification also runs.
The prior real-identity test visited populated Today but left before its periodic
verification; its32second preservation case covered an onboarding form instead.
These are verified code/test properties, not a claim that a captured HTTP trace
from the user's phone established the exact origin of its unavailable response.
The actual sanitized API log additionally contains request not_ready/internal_error
events during17:21–17:30UTC; PostgreSQL logs classify12actual lock-timeout errors.
Only closed error categories/counts were inspected, with no SQL text, object IDs,
credential, financial body or raw exception added here. Internal-error event
counts are not treated as unique requests or a diagnosis of every500response.

## Compatible correction

- Session and tenant metadata retry only GET503, at most3attempts, with150/300ms
  backoff inside the existing caller abort signal and4second total deadline.
  No401/403/404/409/422/429/500 retry, no network-error replay, no write replay,
  no token refresh/lifetime extension or extra grace after the existing deadline.
- Today sends its5reads in sequence under the unchanged12second request deadline,
  instead of filling the pool with same-session lock waiters. Denial or cancellation
  stops subsequent reads. Money, scope and producer validation remain unchanged.
- The existing accounts/transactions/cash source snapshot also uses sequential
  reads, including Business/Unified displays, inside its unchanged8second deadline.
  It stops immediately on denial/cancellation, rather than reserving three pool
  slots for a single browser-session lock. Financial DTO validation is preserved.
- Tests cover transient recovery with identical DOM/draft, persistent failure,
  cancellation, genuine denials/conflicts and no financial-write replay. The real
  OIDC scenario now remains on populated Today across32seconds of periodic checks.

No pool size, SQL timeout, migration, role, consent, provider, retention or scanner
threshold change. Financial access remains server-authorized and fails closed;
authority changes/denials and the original timeout still remove protected content.
Rollback is a compatible frontend/source rollback with the existing schema/API.

## Verification checkpoint

Local command `vitest run --root apps/web tests/session-backpressure.test.tsx
tests/verification-fetch.test.ts tests/tenant-boundary.test.tsx tests/tenants.test.ts
tests/today-analytics.test.tsx`:71passed, exit0. The separate request-budget suite
passes3cases, exit0. Baseline run of the2new backpressure cases:2failed, exit1,
with the actual expected missing-draft/error-state assertions.
Full frontend/build/native browser/identity, source-bound secret scan and eventual
publication evidence are pending; no pass is inferred from these local checks.
The full preliminary Windows run passes204cases; the added cross-realm write
guard and source-snapshot cases bring the final candidate to207. A93c448 native
verification passes205cases, types/lint/build and23browser cases; it remains an
intermediate source before the additional source-snapshot sequencing change.
Its initial1835def attempt correctly failed typechecking because the new scheduling
test omitted required basis/include_pending fields; the fixture was completed
without weakening assertions. Final-source native verification follows separately.

Documentation lifecycle: update this report, frontend/Today revalidation handoff,
and the actual publication record. Phase2 state/count remains17of52, with P2-31/
38/41 partial and the existing downstream planning/load-test deferrals unchanged.
The backend, financial domain, migration chain and worker behavior are unchanged;
reuse their existing exact-source evidence only after a complete byte comparison.

## Final source-bound verification

The maintainer confirmed that the failure is Organization unavailable, without
returning to login, and occurs in any workspace mode. Both the common tenant
boundary and the common source snapshot are therefore covered by this correction.

Frozen tested source: `1e35d98457828f9e94c7ddc632cd2048cfb37da2`, checkout
`/srv/fincopilot/sessionfix-r3-verification`. Actual protected status:
`/srv/fincopilot/deployment-records/sessionfix-r3-status.json`, complete=true,
all6stages exit0. No test, build, SQL/pool deadline or scanner threshold was weakened.

| Actual command/profile | Result |
|---|---|
| `scripts/ci-check.py web` |207tests/28files; web/client types, ESLint, generated/OpenAPI drift and production build, exit0 |
| `verify-tenant-frontend.py` |23actual browser scenarios, including mobile transient session/organization503 with the same draft/DOM, genuine denial, scope changes and liquidity regressions, exit0 |
| `verify-tenant-identity.py` |Actual OIDC/PKCE/registration, A/B/CSRF, revocation, Owner/recipient/privacy, signed step-up and TTL expiry; populated Today retained across32seconds of real periodic checks, exit0 |
| Pinned scanner controls and incremental Git scan |Both exit0; zero findings, no exemptions added |
| `scripts/check_repository.py` |Exit0 |

The API/domain/backend tests/scripts/workers/infrastructure/locks are byte-identical
to dcdc5e7. The5original sanitized receipt/XML pairs were actually revalidated in
their unchanged frozen source:1581units,368restricted PG/broker scenarios and clean/
upgrade/privacy recovery. These remain inherited backend evidence, not new runs
at1e35d98. Current frontend and actual identity/browser checks are fresh as above.
The historical failures and intermediate source results remain preserved separately.

No successful authentication on the user's physical phone is claimed. The shared
failure mechanism is reproduced by baseline differential regressions and current
browser/identity scenarios. Publication uses the existing guarded same-schema
review/synthetic backup/maintenance/hosted-auth procedure, with a separate receipt.
