import type { components } from "@fincopilot/api-client";
import type { TenantScope } from "./tenant-controller";
import { checkResponse, csrfHeaders, workspaceApi } from "./workspaces";

export type ManualAccount = components["schemas"]["AccountView"];
export type ManualCreate = components["schemas"]["ManualAccountCreate"];
export type CsvMapping = components["schemas"]["CsvMapping"];
export type CsvRequest = components["schemas"]["CsvPreviewRequest"];
export type CsvPreview = components["schemas"]["CsvPreview"];
export type CsvConfirm = components["schemas"]["CsvConfirmRequest"];
export type CsvReceipt = components["schemas"]["CsvImportReceipt"];

export async function manualAccounts(
  scope: TenantScope,
  workspace: string,
  signal: AbortSignal,
) {
  const { data, response } = await workspaceApi(scope).GET("/api/v1/accounts", {
    params: {
      query: { mode: "workspace", workspace_id: [workspace], limit: 100 },
    },
    signal,
    cache: "no-store",
  });
  if (!data) checkResponse(response.status);
  if (
    data!.some(
      (row) =>
        row.tenant_id !== scope.tenant || row.source_workspace_id !== workspace,
    )
  )
    throw new Error("Manual account scope changed");
  return data!.filter((row) => row.provider === "manual");
}

export async function createManual(
  scope: TenantScope,
  body: ManualCreate,
  signal: AbortSignal,
): Promise<ManualAccount> {
  const { data, response } = await workspaceApi(scope).POST(
    "/api/v1/manual/accounts",
    { body, signal, headers: await csrfHeaders(scope) },
  );
  if (!data) checkResponse(response.status);
  if (
    data!.tenant_id !== scope.tenant ||
    data!.source_workspace_id !== body.workspace_id ||
    data!.provider !== "manual"
  )
    throw new Error("Manual source scope changed");
  return data!;
}

export async function previewManual(
  scope: TenantScope,
  body: CsvRequest,
  signal: AbortSignal,
): Promise<CsvPreview> {
  const { data, response } = await workspaceApi(scope).POST(
    "/api/v1/manual/csv/preview",
    { body, signal, headers: await csrfHeaders(scope) },
  );
  if (!data) checkResponse(response.status);
  if (
    data!.tenant_id !== scope.tenant ||
    data!.account.id !== body.account_id ||
    data!.account.provider !== "manual"
  )
    throw new Error("Manual preview scope changed");
  return data!;
}

export async function confirmManual(
  scope: TenantScope,
  body: CsvConfirm,
  signal: AbortSignal,
): Promise<CsvReceipt> {
  const { data, response } = await workspaceApi(scope).POST(
    "/api/v1/manual/csv/confirm",
    { body, signal, headers: await csrfHeaders(scope) },
  );
  if (!data) checkResponse(response.status);
  if (
    data!.tenant_id !== scope.tenant ||
    data!.account_id !== body.account_id ||
    data!.request_id !== body.request_id
  )
    throw new Error("Manual import scope changed");
  return data!;
}
