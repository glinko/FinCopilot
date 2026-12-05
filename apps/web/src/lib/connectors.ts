import type { components } from "@fincopilot/api-client";
import type { TenantScope } from "./tenant-controller";
import { checkResponse, csrfHeaders, workspaceApi } from "./workspaces";

export type ConnectorAttempt = components["schemas"]["Attempt"];
export type ConnectorIntent = components["schemas"]["Start"];

export function newConnectorIntent(workspace: string): ConnectorIntent {
  const bytes = crypto.getRandomValues(new Uint8Array(32));
  return {
    workspace_id: workspace,
    request_id: crypto.randomUUID(),
    nonce: Array.from(bytes, (b) => b.toString(16).padStart(2, "0")).join(""),
    confirmed: true,
    consent_version: "phase0-synthetic-v1",
  };
}

export async function startConnector(
  scope: TenantScope,
  intent: ConnectorIntent,
  signal: AbortSignal,
): Promise<ConnectorAttempt> {
  const { data, response } = await workspaceApi(scope).POST(
    "/api/v1/connectors",
    {
      headers: await csrfHeaders(scope),
      body: intent,
      signal,
    },
  );
  if (!data) checkResponse(response.status);
  if (
    data!.workspace_id !== intent.workspace_id ||
    data!.issuer !== "mock" ||
    data!.environment !== "synthetic"
  )
    throw new Error("Connector context changed");
  return data!;
}

export async function connectorAction(
  scope: TenantScope,
  attempt: ConnectorAttempt,
  nonce: string,
  action: "complete" | "status" | "cancel",
  signal: AbortSignal,
): Promise<ConnectorAttempt | null> {
  const common = {
    headers: await csrfHeaders(scope),
    signal,
    params: { path: { attempt_id: attempt.id } },
  };
  const api = workspaceApi(scope);
  if (action === "cancel") {
    const result = await api.POST("/api/v1/connectors/{attempt_id}/cancel", {
      ...common,
      body: { nonce },
    });
    if (result.response.status !== 204) checkResponse(result.response.status);
    return null;
  }
  const result =
    action === "complete"
      ? await api.POST("/api/v1/connectors/{attempt_id}/complete", {
          ...common,
          body: {
            nonce,
            issuer: "mock",
            connection_id: attempt.connection_hint!,
          },
        })
      : await api.POST("/api/v1/connectors/{attempt_id}/status", {
          ...common,
          body: { nonce },
        });
  if (!result.data) checkResponse(result.response.status);
  if (
    result.data!.id !== attempt.id ||
    result.data!.workspace_id !== attempt.workspace_id ||
    result.data!.issuer !== "mock" ||
    result.data!.environment !== "synthetic"
  )
    throw new Error("Connector context changed");
  return result.data!;
}
