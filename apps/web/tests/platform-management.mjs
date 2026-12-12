// Actual OIDC/BFF and protected manual fixture enrollment; no product grant writer.
export async function verifyPlatformManagement({ page, api, session, control, require, stage }) {
  stage("P2-38 management authority is separate from tenant roles");
  let current = await session(page);
  const clear = await api(page, "/api/auth/tenant", {
    method: "POST",
    headers: { "Content-Type": "application/json", "X-CSRF-Token": current.csrf_token },
    body: JSON.stringify({ tenant_id: null, session_generation: current.session_generation }),
  });
  require(clear.status === 200);
  current = await session(page);
  require(current.active_tenant === null);
  const endpoint = "/api/v1/platform-management/context?capability=registry_read&scope_kind=platform";
  const headers = { "X-Session-Generation": current.session_generation };
  require((await api(page, endpoint, { headers })).status === 404);
  require((await api(page, endpoint, { headers: { ...headers, "X-Platform-Role": "manager" } })).status === 404);
  control("management_enroll");
  stage("P2-38 actual manually enrolled management context without financial selection");
  const granted = await api(page, endpoint, { headers });
  require(granted.status === 200);
  require(Object.keys(granted.data).sort().join(",") === "capability,grant_id,revision,scope_kind,tenant_id");
  require(granted.data.capability === "registry_read" && granted.data.scope_kind === "platform");
  require(granted.data.tenant_id === null && granted.data.revision === 1);
  require((await api(page, "/api/v1/platform-management/context?capability=tenant_lifecycle&scope_kind=platform", { headers })).status === 404);
  require((await api(page, endpoint + "&role=platform_admin", { headers })).status === 422);
  require((await api(page, "/api/v1/workspaces", { headers })).status === 404);
  control("management_revoke");
  stage("P2-38 current management revocation and no cached authority");
  require((await api(page, endpoint, { headers })).status === 404);
  require((await session(page)).active_tenant === null);
}
