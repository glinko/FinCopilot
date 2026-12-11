import type { FinancialPage } from "@/lib/financial";
import type { ReviewOccurrence } from "@/lib/review-commitments";
import {
  A,
  HASH,
  INSTANT,
  O,
  P,
  T,
  W,
  plan,
  result,
  usd,
} from "./future-fixtures";
import { record } from "./understand-fixtures";

export const PAYMENT = "99999999-9999-4999-8999-999999999999";
export function occurrence(): ReviewOccurrence {
  return {
    id: O,
    account_id: A,
    tenant_id: T,
    plan_id: P,
    workspace_id: W,
    kind: "bill",
    amount: {
      minimum: usd("9007199254740993"),
      maximum: usd("9007199254740993"),
    },
    due: { start: "2026-12-12", end: "2026-12-13" },
    state: "confirmed",
    origin: "manual",
    series_id: null,
    revision: 1,
    effective_state: "confirmed",
    series_revision: null,
    settlement_id: null,
    settlement: null,
    reason: null,
    current_evidence_revision: HASH,
    created_at: INSTANT,
    updated_at: INSTANT,
  };
}
export function commitmentResult() {
  const calendar = result().calendar!;
  const item = occurrence();
  calendar.items = [item];
  calendar.prepared.calendar = [
    {
      occurrence: {
        id: item.id,
        account_id: A,
        kind: item.kind,
        amount: item.amount,
        due: item.due,
        state: item.effective_state,
        origin: item.origin,
        series_id: null,
      },
      presentation: "confirmed_upcoming",
    },
  ];
  return { plan: plan(), calendar };
}
export function payment() {
  const item = record(PAYMENT);
  item.transaction = {
    ...item.transaction,
    id: PAYMENT,
    tenant_id: T,
    source_workspace_id: W,
    account_id: A,
    amount: usd("-50000"),
    source_amount: usd("-50000"),
    source_revision: 3,
  };
  return item;
}
export function paymentPage(): FinancialPage {
  return {
    tenant_id: T,
    items: [payment()],
    scanned: 1,
    provider_calls: 0,
    next_cursor: null,
    coverage: "bounded_local_window",
  };
}
