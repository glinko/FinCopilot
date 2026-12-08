"""Small source/measurement checks; no native capacity or load claim."""

import importlib.util
import sys
from pathlib import Path
from types import SimpleNamespace
from uuid import uuid4

import pytest

path = Path(__file__).resolve().parents[1] / "integration/p125_load_support.py"
spec = importlib.util.spec_from_file_location("p125_load_support_unit", path)
support = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = support
spec.loader.exec_module(support)


@pytest.mark.parametrize("count", [0, 1, 2, 997, 998, 10000, 25000])
def test_independent_period_totals_match_source_and_currency_partitions(count):
    assert support.reference_total(count) == sum(support.amount(i) for i in range(count))
    for parity in (0, 1):
        assert support.reference_total(count, parity) == sum(
            support.amount(i) for i in range(parity, count, 2)
        )


def test_technical_percentiles_have_explicit_nearest_rank_and_unknowns():
    assert support.percentile([0.1, 0.4, 0.2, 0.3], 0.95) == 0.4
    for values in ([], [float("inf")], [-1]):
        with pytest.raises(ValueError):
            support.percentile(values, 0.95)
    result = support.Measurement("api", 50).record()
    assert result["p95_seconds"] is None and result["operations"] == 0


async def test_bounded_load_source_keeps_exact_records_cursor_scope_and_all_pages():
    binding = uuid4()
    claim = SimpleNamespace(
        binding=binding,
        adapter="mock",
        environment="synthetic",
        tenant=uuid4(),
        accounts=(SimpleNamespace(external_id="cash"),),
    )
    factory = support.readers(103, binding)
    rows, cursor = [], None
    async with factory(claim) as reader:
        for expected in (50, 50, 3):
            page = await reader.fetch(claim, cursor)
            assert len(page.rows) == expected
            rows.extend(page.rows)
            cursor = page.next_cursor
        assert cursor is None
        with pytest.raises(Exception, match="invalid_checkpoint"):
            await reader.fetch(claim, "untrusted:50")
    assert len({row.external_id for row in rows}) == 103
    assert sum(row.facts.normalized().amount_minor for row in rows) == support.reference_total(103)
    assert {row.facts.source_amount.currency for row in rows} == {"USD"}
