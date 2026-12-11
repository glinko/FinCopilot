import type { components } from "@fincopilot/api-client";
import { WorkspaceError } from "./workspaces";

type S = components["schemas"];
export type OwnerMetrics = {
  balances: S["BalanceResponse"];
  spending: S["SpendingResponse"];
  cashflow: S["CashflowResponse"];
};
export type OwnerCashMetrics = Pick<OwnerMetrics, "balances" | "cashflow">;
const revision = /^[a-f0-9]{64}$/;

/** Shared transport checks only; no financial calculations or authorization. */
export function validateAnalyticsWire(value: unknown, depth = 0): void {
  if (depth > 30 || value === undefined) throw new WorkspaceError(503);
  if (value === null || typeof value !== "object") return;
  if (Array.isArray(value)) {
    for (const item of value) validateAnalyticsWire(item, depth + 1);
    return;
  }
  const row = value as Record<string, unknown>;
  if (
    "amount_minor" in row &&
    (typeof row.amount_minor !== "string" ||
      !/^(?:0|-?[1-9][0-9]{0,63})$/.test(row.amount_minor) ||
      !["USD", "EUR"].includes(String(row.currency)) ||
      row.currency_exponent !== 2)
  )
    throw new WorkspaceError(503);
  for (const [key, item] of Object.entries(row)) {
    if (
      ["numerator", "numerator_minor", "denominator"].includes(key) &&
      (typeof item !== "string" || !/^-?[0-9]+$/.test(item))
    )
      throw new WorkspaceError(503);
    validateAnalyticsWire(item, depth + 1);
  }
}

/** Existing P2-16 Owner metric checks, shared by compatible dashboard consumers. */
export function validateOwnerMetrics<T extends OwnerCashMetrics>(
  data: T,
  query: S["AnalyticsQuery"],
): T {
  validateAnalyticsWire(data);
  const spending = "spending" in data ? (data as OwnerMetrics).spending : null;
  for (const envelope of [
    data.balances,
    ...(spending ? [spending] : []),
    data.cashflow,
  ]) {
    if (
      !revision.test(envelope.scope_key) ||
      !revision.test(envelope.revision) ||
      !revision.test(envelope.authority_revision) ||
      !Number.isFinite(Date.parse(envelope.evaluated_at))
    )
      throw new WorkspaceError(503);
    if (
      envelope.scope_key !== data.balances.scope_key ||
      envelope.authority_revision !== data.balances.authority_revision
    )
      throw new WorkspaceError(409);
  }
  const allowed = (workspace: string, account?: string) =>
    query.workspace_ids.includes(workspace) &&
    (!account || !query.account_ids || query.account_ids.includes(account));
  if (
    query.currency &&
    [
      ...data.balances.report.groups,
      ...data.balances.report.workspace_groups,
      ...data.balances.report.accounts,
      ...(spending?.report.groups ?? []),
      ...data.cashflow.income.groups,
      ...data.cashflow.cash.groups,
    ].some((row) => row.currency !== query.currency)
  )
    throw new WorkspaceError(409);
  for (const account of data.balances.report.accounts)
    if (!allowed(account.workspace_id, account.account_id))
      throw new WorkspaceError(404);
  for (const report of [
    ...(spending ? [spending.report] : []),
    data.cashflow.income,
  ])
    if (
      report.request.start !== query.start ||
      report.request.end_exclusive !== query.end_exclusive ||
      report.request.basis !== query.basis
    )
      throw new WorkspaceError(409);
  return data;
}
