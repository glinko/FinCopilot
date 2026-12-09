"""F2-017 uses the existing explicit canonical writer, never a second matcher."""

from contextlib import asynccontextmanager
from dataclasses import replace
from uuid import UUID, uuid4

import pytest
from financial_fixture import tenant_transaction
from fincopilot_api import economic_relationships as economic
from fincopilot_api import finance, reconciliation
from fincopilot_api.initial_sync import BankPage
from fincopilot_api.providers.contracts import ProviderTransaction
from fincopilot_api.workspace_authorization import resolve_scope
from sqlalchemy import text
from test_analytics_history_proof import trusted_history_source as trusted_history_source
from test_economic_relationship_invariants import current, proposal
from test_economic_relationship_invariants import economic_ledger as economic_ledger
from test_finance import facts
from test_finance import ledger as ledger
from test_initial_sync import execute_page, start

pytestmark = pytest.mark.integration


async def test_pending_posted_existing_canonical_transition_revalidates_relationship_without_double_count(
    economic_ledger, trusted_history_source
):
    ledger = economic_ledger
    selected, _, accounts = trusted_history_source

    async def ingest(*values):
        @asynccontextmanager
        async def observations(_claim):
            class Reader:
                async def fetch(self, claim, cursor):
                    assert cursor is None
                    # Explicit synthetic source observations through the real
                    # normalizer/lease/commit path; no coverage attestation.
                    rows = tuple(
                        ProviderTransaction("cash", identity, replace(facts(amount), status=status))
                        for identity, amount, status in values
                    )
                    return BankPage(rows, None)

            yield Reader()

        hint = await start(ledger, selected)
        assert await execute_page(selected[1], hint, selected[2], observations) == "complete"

    async def transactions():
        async with tenant_transaction(ledger[0], ledger[1]) as context:
            return await finance.list_transactions(
                context, await resolve_scope(context, "workspace", [ledger[3].id])
            )

    await ingest(
        ("economic-pending-authorization", -7500, "pending"),
        ("economic-observed-return", 300, "posted"),
    )
    initial = await transactions()
    assert len(initial) == 2
    pending = next(row for row in initial if row.facts.status == "pending")
    refund = next(row for row in initial if row.facts.normalized().amount_minor == 300)
    candidate = await proposal(ledger, pending, refund, 300)
    await ingest(("economic-posted-with-tip", -9000, "posted"))
    assert len(await transactions()) == 3  # No inferred identity from amount/date.
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        observed = next(
            row
            for row in await reconciliation.candidates(context, selected[0], 100)
            if row["facts"]["amount_minor"] == "-9000"
        )
        await reconciliation.apply(
            context, UUID(observed["id"]), selected[0], pending.id, 1, "pending_posted", uuid4()
        )
    delivered = await transactions()
    assert len(delivered) == 2
    assert {row.id for row in delivered} == {pending.id, refund.id}
    assert sum(row.facts.normalized().amount_minor for row in delivered) == -8700
    posted = next(row for row in delivered if row.id == pending.id)
    assert posted.account_id == accounts["cash"].id
    assert posted.source_revision == 2 and posted.facts.status == "posted"
    changed = await current(ledger, candidate.id)
    assert changed.state in {"needs_review", "invalidated"}
    assert changed.state != "confirmed" and changed.revision > candidate.revision
    assert changed.current_evidence_revision != candidate.current_evidence_revision
    async with tenant_transaction(ledger[0], ledger[1]) as context:
        scope = await resolve_scope(context, "workspace", [ledger[3].id])
        history = await economic.history(context, scope, candidate.id)
        assert history.items[0]["state"] == "candidate"
        assert any(row["reason"] in {"source_changed", "identity_changed"} for row in history.items)
        versions = (
            (
                await context.session.execute(
                    text(
                        "SELECT amount_minor FROM app.transaction_versions WHERE transaction_id=:id ORDER BY revision"
                    ),
                    {"id": pending.id},
                )
            )
            .scalars()
            .all()
        )
        assert versions == [-7500, -9000]
