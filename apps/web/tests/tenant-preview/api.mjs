// Synthetic contract fixture. Never use this server as an application backend.
import http from "node:http";
if (process.env.FINCOPILOT_PREVIEW_SYNTHETIC !== "1")
  throw new Error("Synthetic guard required");
const actor = "11111111-1111-4111-8111-111111111111";
const tenants = [
  {
    id: "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa",
    slug: "fincopilot",
    display_name: "FinCopilot",
    role: "tenant_user",
    tenant_version: 1,
    membership_version: 1,
  },
  {
    id: "bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb",
    slug: "harbor",
    display_name: "Harbor",
    role: "tenant_admin",
    tenant_version: 1,
    membership_version: 1,
  },
];
let state = {},
  forbidden = 0;
let generation = 1,
  active = null;
const proof = () => String(generation).padStart(64, "0");
const session = () => ({
  user: { id: state.actor ?? actor },
  csrf_token: proof(),
  session_generation: proof(),
  active_tenant: active,
  expires_at: "2099-01-01T00:00:00Z",
});
function config(t) {
  return {
    tenant_id: t.id,
    tenant_version: 1,
    membership_version: 1,
    settings_version: 1,
    brand: {
      display_name: t.display_name,
      logo_asset: "orbit",
      accent_color: t.slug === "harbor" ? "#7a3f18" : "#245cbd",
      canvas_color: t.slug === "harbor" ? "#fff7ed" : "#f6f8fb",
      text_color: t.slug === "harbor" ? "#332419" : "#16283f",
    },
    features: { workspace_management: true },
  };
}
http
  .createServer(async (req, res) => {
    res.setHeader("Content-Type", "application/json");
    res.setHeader("Cache-Control", "no-store");
    const send = (status, data) => {
      res.writeHead(status);
      res.end(JSON.stringify(data));
    };
    const url = new URL(req.url, "http://api:8000");
    if (url.pathname === "/api/v1/_fixture") {
      if (req.method === "POST") {
        let body = "";
        for await (const chunk of req) {
          body += chunk;
          if (body.length > 1024) {
            send(413, {});
            return;
          }
        }
        try {
          state = JSON.parse(body);
          forbidden = 0;
          active = null;
          generation++;
        } catch {
          send(400, {});
          return;
        }
      }
      send(200, { forbidden });
      return;
    }
    if (url.pathname === "/api/auth/session") {
      send(state.expired ? 401 : 200, session());
      return;
    }
    if (url.pathname === "/api/auth/tenant" && req.method === "POST") {
      let raw = "";
      for await (const chunk of req) {
        raw += chunk;
        if (raw.length > 1024) {
          send(413, {});
          return;
        }
      }
      let body;
      try {
        body = JSON.parse(raw);
      } catch {
        send(400, {});
        return;
      }
      if (
        req.headers["x-csrf-token"] !== proof() ||
        body.session_generation !== proof()
      ) {
        send(403, {});
        return;
      }
      const tenant = tenants.find((t) => t.id === body.tenant_id);
      if (!tenant || state.empty) {
        send(404, {});
        return;
      }
      active = {
        tenant_id: tenant.id,
        tenant_version: 1,
        membership_version: 1,
      };
      generation++;
      send(200, session());
      return;
    }
    if (url.pathname === "/api/auth/logout") {
      send(503, {});
      return;
    }
    if (url.pathname === "/api/v1/tenants") {
      send(200, {
        items: state.empty ? [] : tenants,
        limit: 100,
        offset: 0,
        has_more: false,
      });
      return;
    }
    const t = tenants.find(
      (t) => url.pathname === `/api/v1/tenants/${t.id}/settings`,
    );
    if (t) {
      if (
        req.headers["x-tenant-id"] !== t.id ||
        req.headers["x-session-generation"] !== proof() ||
        active?.tenant_id !== t.id
      ) {
        send(404, {});
        return;
      }
      const current = { ...state };
      const result = config(t);
      if (current.malicious)
        result.brand.logo_asset = "https://evil.invalid/private-canary.svg";
      if (current.delay)
        await new Promise((resolve) =>
          setTimeout(resolve, Math.min(Number(current.delay) || 0, 5000)),
        );
      send(
        current.denied ? 403 : 200,
        current.denied ? { private: "private-canary" } : result,
      );
      return;
    }
    // Synthetic empty workspace surface; real ownership/writes are exercised
    // only by the separately hosted PostgreSQL/Keycloak workflow.
    if (
      ["/api/v1/workspaces", "/api/v1/workspaces/scope"].includes(url.pathname)
    ) {
      if (
        req.method !== "GET" ||
        req.headers["x-tenant-id"] !== active?.tenant_id ||
        req.headers["x-session-generation"] !== proof()
      ) {
        send(404, {});
        return;
      }
      send(
        200,
        url.pathname.endsWith("/scope")
          ? { tenant_id: active.tenant_id, mode: "unified", workspace_ids: [] }
          : { items: [], limit: 100, offset: 0, has_more: false },
      );
      return;
    }
    if (url.pathname === "/api/v1/meta") {
      send(200, {
        service: "fincopilot-api",
        version: "0.0.0",
        api_version: "v1",
        environment: "development",
        data_mode: "synthetic",
        capabilities: ["foundation"],
      });
      return;
    }
    ++forbidden;
    send(503, {
      error: {
        code: "unavailable",
        message: "Synthetic fixture has no financial or identity operations",
      },
    });
  })
  .listen(8000, "0.0.0.0");
