"""Exact predecessor projection plus explicit null-only additive provenance."""

PROVENANCE_COLUMNS = {
    "binding_id",
    "source_proof",
    "retrieved_at",
    "timestamp_source",
    "timestamp_precision",
    "provider_balance_id",
    "provider_source",
    "raw_values",
    "rule_version",
}


def legacy_balance_rows(rows):
    if rows is None:
        return None
    result = []
    for row in rows:
        present = PROVENANCE_COLUMNS.intersection(row)
        assert not present or present == PROVENANCE_COLUMNS
        assert all(row[key] is None for key in present), "Legacy provenance was fabricated"
        result.append({key: value for key, value in row.items() if key not in PROVENANCE_COLUMNS})
    return result
