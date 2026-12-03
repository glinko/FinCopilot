import { createApiClient, type components } from "../src/index";

const api = createApiClient({ baseUrl: "http://localhost:18000" });
void api.GET("/health");
void api.GET("/api/v1/workspaces", { params: { query: { limit: 20, offset: 0 } } });
// @ts-expect-error no invented financial endpoint is part of this contract
void api.GET("/api/v1/financial-success");
// @ts-expect-error pagination values are numbers, not arbitrary strings
void api.GET("/api/v1/workspaces", { params: { query: { limit: "unbounded" } } });
const failure: components["schemas"]["ErrorEnvelope"] = {
  error: { code: "not_ready", message: "Service is not ready.", request_id: "synthetic-id" },
};
void failure;
