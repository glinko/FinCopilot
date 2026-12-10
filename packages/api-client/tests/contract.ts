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

const selection: components["schemas"]["AnalyticsQuery"] = {
  view: "personal", workspace_ids: ["synthetic-workspace"],
  start: "2026-11-01", end_exclusive: "2026-12-01", basis: "account_activity", include_pending: false,
};
void api.POST("/api/v1/analytics/owner/spending", { body: { query: selection, period: "month" } });
void api.POST("/api/v1/analytics/owner/evidence/page", { body: { query: selection, limit: 25 } });
void api.POST("/api/v1/analytics/recipient/summary", {
  body: { business_id: "synthetic-business", projection_ids: ["synthetic-projection"] },
});
const exact: components["schemas"]["MoneyValue"] = {
  amount_minor: "9007199254740993", currency: "USD", currency_exponent: 2,
};
void exact;
void api.GET("/api/v1/staff-analysis/authority");
// @ts-expect-error financial minor units cannot be represented by a JS Number
const imprecise: components["schemas"]["MoneyValue"] = { ...exact, amount_minor: 9007199254740993 };
void imprecise;
// @ts-expect-error caller freshness claims are not analytics request authority
void api.POST("/api/v1/analytics/owner/spending", { body: { query: selection, period: "month", profile: "forged" } });
// @ts-expect-error durable refresh requires explicit confirmation
void api.POST("/api/v1/analytics/owner/recurring/refresh", { body: { query: selection } });
