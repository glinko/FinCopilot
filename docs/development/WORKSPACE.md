# Workspace and developer commands

The VM has an owner-controlled development checkout at `/srv/fincopilot/source`.
It is separate from future stable review releases/data. Source transfer uses
the owner's approved SSH key; no GitHub token or deploy credential is stored in
the guest. A private Git bundle initialized its history, then reviewed working
files are synchronized. Remote origin points to the existing private repository;
future fetch/deploy authentication is a separately scoped credential decision.

## Language conventions

- Python3.12 with uv0.13.12, one root `uv.lock`, a virtual root project and
  `tool.uv.workspace`. P0-03 adds the real apps/api package; P0-07 adds the Python financial-domain
  package; P0-12 adds workers. No empty Python implementation/package is installed.
- Node24.22.3 with pnpm10.34.9, root `pnpm-lock.yaml`, private root manifest,
  exact dependency saves and workspace paths for web/ui/generated client.
  A workspace directory without package.json is a documented future boundary,
  not an implemented application. P0-04 adds the actual web/UI manifests.
- API/domain/worker tests and generated OpenAPI client contracts share their
  real definitions when available. No frontend financial calculation copy is
  authoritative. Never create per-package lockfiles without an approved migration.

`toolchain.json` records verified official download hashes/requirements.
The Node checksum comes from its versioned official manifest, pnpm integrity
from the exact npm release, and uv wheel SHA256 from its exact PyPI release.
The bootstrap checks each before installing. Operator tools live under
`~/.local/share/fincopilot/toolchain` with links in `~/.local/bin`; no global
Node/npm/uv, Docker configuration, root account or GPU model is changed.

## Current checks

Run `make doctor`, `make check`, `make lint`, `make test` and `make check-locks`,
or their aggregate `make verify`. The lock check is frozen/offline; it must not
rewrite dependencies. Refresh locks explicitly with `uv lock` and
`pnpm install --lockfile-only --ignore-scripts` after an authorized manifest change.
Keep local caches and environment/data files ignored. A heuristic credential
scan is an aid, not a security certification or a substitute for diff review.

P0-14 separates `checks`, `runtime` and default `dev` dependency groups. Docker
runtime/test builds explicitly select the system-linked Psycopg C profile and
exclude default groups; normal operator installation retains the binary profile
for existing host prerequisites. See the [backend profile contract](BACKEND.md).
The operator binary wheel's native-library limitation remains explicit, even
when Python package-metadata auditing reports no matches.

`make install` installs frozen workspace/development dependencies. P0-03 adds
the API build/migration, isolated integration and generated-client checks;
see the [backend runbook](BACKEND.md). Demo reset/seed, financial UI flows
and worker builds remain unavailable. P0-05 adds [hosted identity](IDENTITY.md).
P0-04 adds the synthetic web shell and its
build/browser checks. Measurements in P0-02/P0-03/P0-04 show current dependency/
API/web feasibility on4GiB/20GiB; later worker/concurrent workloads
must still be measured. Tooling checks alone are not a capacity benchmark.

P0-07 installs the local pure financial package and adds scoped API/repository
and guarded migration contracts. See [financial development](FINANCIAL_DOMAIN.md).
Source ingestion remains internal and synthetic-only; no demo seed is implied.
