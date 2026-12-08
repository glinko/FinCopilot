# Manual accounts and CSV import — P1-23

This is a local **synthetic-only** source. Use `/accounts/manual` in one selected
owned workspace, with current financial-data consent. Tenant administration,
membership, or a business allocation does not grant source access. No external
Profile, bank connection, enrichment, money movement or provider call is created.

| Current scope | Behavior / limit |
|---|---|
| Input | UTF-8 CSV, optional BOM; at most 128 KiB, 100 records, 20 columns |
| Account picker | Manual sources from the first 100 scoped accounts; bounded picker pagination is a follow-up for larger account lists |
| Currency | Existing exact USD/EUR, exponent 2; each row must match its account |
| Dates | Explicit YYYY-MM-DD, MM/DD/YYYY or DD/MM/YYYY; no guessing |
| Amounts | Chosen dot/comma decimal separator, zero to two fractional digits; no rounding, exponent notation or thousands separators |
| Signs | Explicit spending-negative or spending-positive; original signed source amount is preserved separately from normalized money |
| Storage | Raw CSV and filename are never archived, staged on disk, queued or logged; preview/draft stays in request/browser memory |
| Identity | Stable transaction source ID hashes are account scoped; request/row IDs identify rows without a source ID |
| Changes | No source editor, provider overwrite, automatic merge, local delete shortcut, inferred balance or complete-history claim |
| Privacy | Current Owner/consent at preview and commit; protected export/deletion and restored suppression reuse P1-21 |

## Example (fictional data only)

```csv
date,description,amount,currency,transaction_id
2026-12-01,Synthetic office shop,-87.15,USD,synthetic-purchase-1
2026-12-02,Synthetic client,2400.00,USD,synthetic-income-1
```

Choose comma, YYYY-MM-DD, dot decimal and spending-negative. Map `date`,
`description`, `amount`, optional `currency` and optional `transaction_id` to the
visible fields. Omit the source-ID mapping if the file has no stable transaction
identifier. Uploaded bytes must decode as valid UTF-8; invalid encoding is rejected before preview. Headers must be unique and each row must have the same column count.
Description length is bounded to 200 characters. Sensitive field names, SSN/full
bank/card-number shaped text (including known patterns in unselected columns), controls and formula-like descriptive/ID values are
rejected with closed reasons. A hash does not make a forbidden identifier allowed.
Do not upload real records, credentials, full account/card numbers, CVV, SSN or EIN.

## Preview, duplicates and confirmation

Preview validates the chosen mapping and shows normalized exact money, row issues
and possible duplicate matches. It writes no financial facts. All issues must be
resolved before confirmation. Review every listed possible duplicate explicitly;
matching amount, date and description is not proof of the same purchase.

The same stable source ID with identical source facts reuses the canonical
transaction. Changed facts under the same source ID produce `source_id_conflict`;
they do not overwrite earlier facts. Without a stable ID, two identical rows
remain two purchases after explicit duplicate review. A fresh import of the same
file without IDs warns again and does not silently remove legitimate purchases.

Confirmation reparses the original draft on the server, rechecks current source,
consent, permissions and duplicate candidates, and verifies the preview digest.
Changes require a fresh preview. One transaction commits the import and receipt;
failure preserves the previous valid state. The same confirmation request ID and
input is idempotent. A changed input under that request ID is rejected.

After an ambiguous network result, keep the draft and retry the same confirmation
identity; the UI preserves it. Cancel clears local memory. A confirmation already
submitted may have committed: inspect the account before starting a fresh import.
Switching actor, tenant or selected workspace clears the draft and ignores late
responses. Nothing is stored in localStorage/sessionStorage.

## Provenance, export and erasure

Canonical accounts/connections/transactions use provider `manual`, separate from
Mock and Quiltt. Minimal source metadata records `manual_csv`, first import request
and row, and whether a stable ID was supplied. The raw ID is not stored. The
existing financial source model, versions, classification/allocation and exact
money remain authoritative; manual provenance is not bank verification or tax
deductibility evidence. No balance is inferred from an incomplete CSV history.

The existing authenticated encrypted P1-21 JSONL export labels source versions
`manual_version` with `manual_csv` provenance; no raw CSV, source-ID hash, filename
or personal remainder is added to a recipient projection. There is no new CSV
export endpoint. Existing protected JSONL does not execute spreadsheet formulas;
any future spreadsheet export must neutralize formula cells before delivery.

Workspace erasure stops processing and drains import receipts in bounded batches
before deleting canonical parents. Source metadata cascades with its transaction;
receipts cascade with their account after the bounded drain. Other workspaces and
shared external obligations remain protected. A local manual source adds no
external deletion obligation; real bank tokens/Profiles still retain theirs.
Backup confirmation and independent restore suppression remain separate stages.
No new retention duration, production capability or deletion SLA is introduced.

## API and verification

- `POST /api/v1/manual/accounts`: current Owner creates an account under an
  explicit synthetic manual namespace; retries preserve the account identity.
- `POST /api/v1/manual/csv/preview`: bounded memory-only preview.
- `POST /api/v1/manual/csv/confirm`: explicit preview-bound atomic import.

The actual OpenAPI/client is coordinator generated. Dedicated tests are
`test_manual_csv.py`, `test_manual_import.py` and `manual-import.test.tsx`.
Native PostgreSQL/BFF/worker/privacy execution and combined regressions belong to
the coordinator; see [the source-bound report](../implementation/phase-01/reports/P1-23_REPORT.md).
No unit/collection result is a substitute for those checks.
