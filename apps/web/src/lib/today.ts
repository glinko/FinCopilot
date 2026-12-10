import type { components } from "@fincopilot/api-client";
import type { Workspace, WorkspaceScope } from "./workspaces";

export type TodayAccount = components["schemas"]["AccountView"];
export type TodayTransaction = components["schemas"]["TransactionView"];
export type TodayCash = components["schemas"]["CashSummary"];
export type TodayFacts = Readonly<{
  accounts: TodayAccount[];
  transactions: TodayTransaction[];
  cash: TodayCash;
}>;

const uuid = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;
const record = (value: unknown): value is Record<string, unknown> =>
  !!value && typeof value === "object" && !Array.isArray(value);
const text = (value: unknown, limit = 200): value is string =>
  typeof value === "string" && value.length > 0 && value.length <= limit;
const id = (value: unknown): value is string =>
  typeof value === "string" && uuid.test(value);
const count = (value: unknown): value is number =>
  Number.isSafeInteger(value) && Number(value) >= 0;
const minor = (value: unknown): value is string =>
  typeof value === "string" && /^(?:0|-?[1-9][0-9]{0,99})$/.test(value);
const currency = (value: unknown) => value === "USD" || value === "EUR";
const instant = (value: unknown) =>
  typeof value === "string" &&
  /T.*(?:Z|[+-][0-9]{2}:[0-9]{2})$/.test(value) &&
  Number.isFinite(Date.parse(value));
const ownership = (value: unknown) =>
  ["individual", "joint", "business", "unknown"].includes(String(value));

export function todayContext(
  items: Workspace[],
  scope: WorkspaceScope | null,
  tenant: string,
): Workspace | null {
  if (
    !scope ||
    scope.tenant_id !== tenant ||
    scope.mode !== "workspace" ||
    scope.workspace_ids.length !== 1
  )
    return null;
  const selected = items.find((row) => row.id === scope.workspace_ids[0]);
  return selected &&
    selected.tenant_id === tenant &&
    selected.role === "Owner" &&
    (selected.type === "personal" || selected.type === "household")
    ? selected
    : null;
}

/** Adapts only existing generated DTOs. No prospective P2-15 fields, financial
 * calculations, source filtering, FX, freshness threshold or spending estimate.
 * Invalid/foreign/duplicate replies are rejected, never repaired into totals. */
export function validateTodayFacts(
  tenant: string,
  scope: WorkspaceScope,
  accounts: unknown,
  transactions: unknown,
  cash: unknown,
): TodayFacts {
  const fail = (): never => {
    throw new Error("Today data is unavailable for this context");
  };
  const selected = new Set(scope.workspace_ids);
  if (
    !id(tenant) ||
    scope.tenant_id !== tenant ||
    !selected.size ||
    selected.size !== scope.workspace_ids.length ||
    !scope.workspace_ids.every(id) ||
    !record(cash) ||
    cash.tenant_id !== tenant ||
    cash.mode !== scope.mode ||
    !Array.isArray(cash.workspace_ids) ||
    cash.workspace_ids.length !== selected.size ||
    new Set(cash.workspace_ids).size !== selected.size ||
    !cash.workspace_ids.every((v) => selected.has(v)) ||
    !Array.isArray(cash.groups) ||
    cash.groups.length > 8 ||
    !Array.isArray(accounts) ||
    accounts.length > 20 ||
    !Array.isArray(transactions) ||
    transactions.length > 20
  )
    fail();
  const accountIds = new Set<string>();
  for (const account of accounts as unknown[]) {
    if (
      !record(account) ||
      !id(account.id) ||
      accountIds.has(account.id) ||
      account.tenant_id !== tenant ||
      !id(account.source_workspace_id) ||
      !selected.has(account.source_workspace_id) ||
      !text(account.name) ||
      !text(account.account_type, 50) ||
      !currency(account.currency) ||
      account.currency_exponent !== 2 ||
      !text(account.provider, 50) ||
      !ownership(account.ownership)
    )
      fail();
    accountIds.add((account as TodayAccount).id);
  }
  const transactionIds = new Set<string>();
  for (const transaction of transactions as unknown[]) {
    if (
      !record(transaction) ||
      !id(transaction.id) ||
      transactionIds.has(transaction.id) ||
      transaction.tenant_id !== tenant ||
      !id(transaction.source_workspace_id) ||
      !selected.has(transaction.source_workspace_id) ||
      !id(transaction.account_id) ||
      !record(transaction.amount) ||
      !minor(transaction.amount.amount_minor) ||
      !currency(transaction.amount.currency) ||
      transaction.amount.currency_exponent !== 2 ||
      typeof transaction.transaction_date !== "string" ||
      !/^\d{4}-\d{2}-\d{2}$/.test(transaction.transaction_date) ||
      !["pending", "posted", "removed"].includes(String(transaction.status)) ||
      !(
        transaction.merchant_name === null ||
        (typeof transaction.merchant_name === "string" &&
          transaction.merchant_name.length <= 500)
      )
    )
      fail();
    transactionIds.add((transaction as TodayTransaction).id);
  }
  const groupIds = new Set<string>();
  for (const group of (cash as TodayCash).groups) {
    if (
      !record(group) ||
      !ownership(group.ownership) ||
      !currency(group.currency) ||
      group.currency_exponent !== 2 ||
      !count(group.account_count) ||
      group.account_count < 1 ||
      !count(group.valued_account_count) ||
      group.valued_account_count > group.account_count ||
      typeof group.observation_complete !== "boolean" ||
      !(
        group.known_current_minor === null || minor(group.known_current_minor)
      ) ||
      (group.valued_account_count === 0) !==
        (group.known_current_minor === null) ||
      !(
        group.oldest_observed_at === null || instant(group.oldest_observed_at)
      ) ||
      (group.observation_complete && group.oldest_observed_at === null)
    )
      fail();
    const key = `${group.ownership}:${group.currency}:${group.currency_exponent}`;
    if (groupIds.has(key)) fail();
    groupIds.add(key);
  }
  return {
    accounts: accounts as TodayAccount[],
    transactions: transactions as TodayTransaction[],
    cash: cash as TodayCash,
  };
}

export const ownershipLabel = {
  individual: "Individual ownership",
  joint: "Joint ownership",
  business: "Business ownership",
  unknown: "Ownership unconfirmed",
} as const;

export function accountTypeLabel(value: string) {
  return (
    (
      {
        checking: "Checking",
        savings: "Savings",
        credit_card: "Credit card",
        loan: "Loan",
        investment: "Investment",
        other: "Other account",
      } as Record<string, string>
    )[value] ?? "Account"
  );
}
