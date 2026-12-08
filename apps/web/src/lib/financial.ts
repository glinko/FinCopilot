import type { components } from "@fincopilot/api-client";
import type { WorkspaceScope } from "./workspaces";

export type FinancialRecord = components["schemas"]["FinancialRecord"];
export type FinancialPage = components["schemas"]["HistoryPage"];
export type CategoryCatalogue = components["schemas"]["CategoryCatalogue"];
export type BankHistory = components["schemas"]["SourceHistory"];

/** Presentation only. No Number/float conversion of financial minor units. */
export function exactMoney(amount: string, currency: string, exponent: number) {
  const minor = BigInt(amount),
    scale = 10n ** BigInt(exponent);
  const absolute = minor < 0n ? -minor : minor;
  const fraction = exponent
    ? `.${String(absolute % scale).padStart(exponent, "0")}`
    : "";
  return `${minor < 0n ? "−" : ""}${absolute / scale}${fraction} ${currency}`;
}

export function financialQuery(scope: WorkspaceScope) {
  return {
    mode: scope.mode,
    workspace_id: scope.mode === "workspace" ? scope.workspace_ids : undefined,
  };
}

export function financialMessage(status: number) {
  if (status === 409)
    return "The source, permission or review changed. Your draft was kept. Reload before saving again.";
  if (status === 422)
    return "Check the selected purpose and signed allocations. They must exactly match the source amount and currency.";
  if (status === 404 || status === 403)
    return "This data is unavailable for the selected permissions and workspace.";
  return "The result is unconfirmed. Reload current data before another save.";
}
