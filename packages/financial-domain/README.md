# Financial domain boundary

P0-07 owns the authoritative Python domain package in the root uv workspace.
It implements immutable Money, source/account/balance/classification/allocation
types and deterministic validation without external runtime dependencies. Money
uses signed int64 minor units, USD/2 or EUR/2 and exact string JSON amounts.
No floats, implicit rounding, FX or client-side authoritative calculation.

Install through `uv sync --frozen --all-packages`. The API consumes this package;
PostgreSQL/scoped repositories enforce persistence and concurrency separately.
See the [domain contract](../../docs/architecture/FINANCIAL_DOMAIN.md),
[dictionary](../../docs/product/GLOSSARY.md),
[API](../../docs/api/FINANCIAL_DOMAIN.md) and
[testing/migration runbook](../../docs/development/FINANCIAL_DOMAIN.md).
