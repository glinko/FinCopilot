# Tests

`make test` runs foundation checks under `repository/` and the existing Proxmox
bootstrap safety suite, plus development environment/ownership/reset safety
tests under `infrastructure/`. These tests do not establish application, financial,
provider or identity behavior. Each subsequent task adds its own real checks
under the accepted test/migration conventions; broader application/security
targets remain unavailable. P0-03 adds backend unit tests to `make test`
and isolated real-PostgreSQL integration/DB-loss checks to `make test-integration`.
`make verify-infra` separately exercises the
live dependency stack and restarts its active containers (seven with API/web); it uses only synthetic
identity and a temporary owned table. Run it on the designated development host.

P0-04 adds9 frontend component/client tests and4 real Chromium scenarios covering
all14 route shells, mobile/desktop navigation, keyboard/focus/labels and API
failure/retry. `make test-browser` requires the private preview and installed
Playwright browser prerequisites. Synthetic screenshots live in ignored artifacts.

P0-05 raises the combined unit/safety/component suite to100 tests (50 backend,
41 repository/VM/stack safety,9 web). Seven disposable PostgreSQL/Redis integration
tests plus the stopped-test-DB scenario cover real migration, identity races and
encrypted session revocation/expiry. Hosted identity checks run through
`make test-browser` with generated credentials in memory, then reuse an opaque
cookie for the four authenticated shell regressions. No password/token trace,
storageState file or failing screenshot is saved. The identity harness also
checks an open tab's cookie expiry and an owned server session's forced Redis TTL;
it removes only its generated registration identity. See the
[identity runbook](../docs/development/IDENTITY.md) for exact semantics and limits.

P0-06 adds19 backend contract/policy unit cases and2 web form cases, bringing
`make verify` to121 tests (69 backend,41 safety,11 frontend). The isolated suite
has14 real PG/Redis integration tests, including raw RLS/non-bypass/column denial,
atomic Owner FK, fresh schema/idempotence, four contexts, unsupported roles,
source/unified boundaries, version conflict and same-PID commit/rollback reuse.
Actual hosted browser checks additionally create Personal/Household/two Business
workspaces for their random QA identity, switch/edit/check conflict/Unified and
test a second real user's denial. Cleanup removes only that user's records in
dependency order in one transaction, preserving canonical Owner constraints.

P0-07 raises the combined suite to169 tests (117 backend,41 safety,11 web).
Its isolated suite has29 PostgreSQL/Redis integration cases, including preserved
P0-06 upgrade data and idempotent migration, eight-way import retry, competing
corrections/finalizations, stale/null revision denial, exact atomic split/rollback,
deferred database constraints, immutable facts/provenance, all eight financial
RLS/direct-write boundaries, unknown/credit balances and real authenticated HTTP/
CSRF checks. Hosted browser regression additionally checks owned empty financial
reads and a second user's denied source scope. Positive synthetic money is confined
to the isolated test database; no financial demo seed or live provider is implied.


CR-0001 P0-03 remediation passes190 aggregate cases (138 backend,41 safety,11 web)
and37 isolated PG/Redis cases. New cases cover safe tenant config/metadata, missing
selection, same actor in A/B, scope lifetime/generations, active membership/lifecycle,
new-table RLS/direct grants, share-lock ordering, physical pool reuse and a nonempty
p007 upgrade. Source contracts contain20 OpenAPI paths. No shared migration or new
hosted tenant UI/session test is claimed; full financial tenant isolation remains
P0-05/06/07 work. See the [remediation report](../docs/implementation/phase-00/reports/P0-03_CR-0001_REMEDIATION.md).

CR-0001 P0-04 remediation passes215 aggregate tests (138 backend,41 safety,36 web)
and six actual Chromium synthetic contract-preview scenarios. Run
`python3 scripts/verify-tenant-frontend.py` for a separate test-only build/network/
fixture on a random loopback port. These cover14 routes, two safe themes,
320/390/1440px navigation, keyboard access, malicious/denied settings, late responses,
cross-tab reset, history/identity/expiry and failed logout invalidation. Legacy
workspace forms never mount even with a true feature flag, and the fixture records
zero workspace/financial API requests. Unit cases additionally verify scoped draft
unmount, pagination, generation/deadline handling and14 unsafe configuration inputs.
Fake sessions/metadata prove UI contracts only; hosted BFF tenant sessions and
financial DB isolation remain P0-05/06/07 acceptance work. No new DB integration run
is claimed here. See the [P0-04 report](../docs/implementation/phase-00/reports/P0-04_CR-0001_REMEDIATION.md).

P0-05 remediation adds real PostgreSQL/Redis session-generation/selection tests:
explicit A/B context, no default, foreign/forged selectors, platform/admin claims,
CSRF/Host, membership and tenant lifecycle/version invalidation, competing switches,
held-operation ordering, preserved TTL and CAS versus logout. Product workspace/
financial HTTP paths are gated501 until06/07. The original two router integration
cases retain their assertions via an explicitly test-only legacy router fixture;
they establish historical invariants, not an exposed runtime fallback or completed
tenant isolation. New gate tests exercise the actual app factory independently.

`python3 scripts/verify-tenant-identity.py` uses actual disposable hosted Keycloak
and real sessions, with canonical-origin browser interception to private test ports.
Its fixture is separate from the synthetic metadata preview. Both share a bounded
resource lock and clean up only their owned containers/networks. Final results and
limits belong in the [P0-05 report](../docs/implementation/phase-00/reports/P0-05_CR-0001_REMEDIATION.md).

Final P0-05 checks pass216 aggregate cases (138 backend,41 safety,37 web),44
isolated PG/Redis cases,6 synthetic browser scenarios and the separate actual
hosted OIDC workflow. The guarded HTTP proxy proves both canonical origins are
routed to the isolated transport before credentials are used; Chromium handles
cookies/redirects normally. Full financial tenant acceptance remains06/07 work.


P0-06 current-source supersedes the05 workspace availability statement above:
workspaces use the actual tenant/browser/Owner boundary; finance stays501 and old
SQL writers are revoked in0006. `verify-backend.py` independently recreates legacy
0005 (original financial assertions/test-only workspace setup), current0006
(workspace/session/security plus nonempty verified mapping/rollback/history), and
clean0006 databases. No financial privileges are regranted on0006. Hosted workflow
adds actual personal/household/two-business creation, selector/Unified/settings,
stale-version/draft/session proofs and cross-tenant denial. Synthetic frontend
fixture has only empty workspace metadata; it cannot prove writes/authorization.
Actual final counts/evidence belong in the06 remediation report.


P0-07 current-source supersedes the historical0005 split above: all original
financial assertions run current0007 with explicit verified tenant/namespace scope.
Backend verification recreates current, clean and recovery profiles. Recovery
prepares nonempty0006 USD/EUR history, protects pg_dump in owned tmpfs, restores a
fresh separate DB and upgrades only the restored DB to0007; hashes/exact currency
totals/IDs/nulls and app RLS are compared. No product DB-target override, shared
snapshot or ongoing backup service is added. Current results/limits belong in07's
report. Node syntax preflight precedes hosted browser resource creation.

INFRA-REVIEW-01 adds actual portal PostgreSQL/RLS/concurrency and hosted identity
checks to existing verification. `python3 scripts/verify-review-profile.py
--financial-demo` targets only the owned private strict review profile and pinned
five-account escrow after the maintainer's separate synthetic financial grant.
It performs first-use login, independent portal/financial role checks, notes and
real file/parser/ClamAV/restart checks. Its ephemeral private SPKI pin is not public
certificate evidence. It must not target real customers or an unrelated issuer.

`python3 scripts/verify-review-rollback.py` injects real private health failure
after a consistent encrypted recovery proof, then verifies same-schema rollback,
exact previous configuration and unchanged data/security. New infrastructure
release tests reject operator/docs/untracked drift and applied-migration rewrites.
Results and pending public/independent gates live in the separate work-item report;
passing private checks do not complete the task or authorize P0-08.
