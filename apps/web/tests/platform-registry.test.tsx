import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import { it, expect, vi } from "vitest";
import { Registry } from "@/app/platform/registry";
import { execute, loadRegistry } from "@/app/platform/client";

const id = "00000000-0000-4000-8000-000000000001";
const tenant = {
  display_name: "Synthetic North",
  slug: "north",
  tenant_id: id,
  revision: 5,
  status: "active",
  has_admin: true,
  bootstrap_id: null,
  bootstrap_expires_at: null,
};
const query = {
  q: "",
  status: "all" as const,
  sort: "name" as const,
  offset: 0,
};
function server(mode = "operator") {
  const calls: Request[] = [];
  const other = {
    ...tenant,
    tenant_id: id.slice(0, -1) + "2",
    display_name: "Synthetic South",
    slug: "south",
  };
  let generation = "one";
  vi.stubGlobal("fetch", async (input: Request) => {
    const r = input instanceof Request ? input : new Request(input);
    calls.push(r);
    const url = new URL(r.url),
      path = url.pathname;
    const reply = (data: unknown, status = 200) =>
      Response.json(data, { status });
    if (path === "/api/auth/session")
      return reply({
        session_generation: generation,
        user: { id },
        csrf_token: "local-proof",
      });
    if (r.headers.get("X-Session-Generation") !== generation)
      return reply({}, 409);
    if (path.endsWith("/bootstrap")) return reply({ items: [] });
    if (path.endsWith("/context")) {
      const grant = url.searchParams.get("capability");
      return mode === "recipient" || grant !== "registry_read"
        ? reply({}, 404)
        : reply({
            grant_id: id,
            revision: mode === "changed" ? calls.length : 1,
          });
    }
    if (path.endsWith("/preferences"))
      return reply({
        revision: 1,
        pinned_tenant_ids: mode === "pins" ? [id, other.tenant_id] : [],
        saved_views: [],
        incompatible_views: mode === "incompatible" ? 1 : 0,
      });
    if (path.endsWith("/tenants"))
      return reply({
        items: mode === "pins" ? [tenant, other] : [tenant],
        next_offset: null,
      });
    if (path.endsWith("/lifecycle")) return reply({}, 409);
    return reply(tenant);
  });
  return {
    calls,
    change() {
      generation = "two";
    },
  };
}
it("shows a verified recipient's inbox without querying the registry", async () => {
  const s = server("recipient");
  render(<Registry />);
  expect(await screen.findByText("No pending invitations.")).toBeVisible();
  expect(s.calls.some((x) => x.url.includes("/tenants"))).toBe(false);
});
it("uses the real typed client, refreshes applied conditions and hides writer-only controls", async () => {
  const s = server();
  render(<Registry />);
  expect(await screen.findByText("Synthetic North")).toBeVisible();
  expect(screen.queryByText("Create draft")).toBeNull();
  fireEvent.change(screen.getByLabelText("Name or slug"), {
    target: { value: "North" },
  });
  fireEvent.click(screen.getByText("Apply filters"));
  await waitFor(() =>
    expect(
      s.calls.some((x) => new URL(x.url).searchParams.get("q") === "North"),
    ).toBe(true),
  );
  expect(await screen.findByText("Synthetic North")).toBeVisible();
  expect(s.calls.every((x) => !x.headers.has("X-Tenant-Id"))).toBe(true);
});
it("drops a snapshot if the read grant was replaced during loading", async () => {
  server("changed");
  render(<Registry />);
  expect(await screen.findByRole("alert")).toHaveTextContent("changed");
  expect(screen.queryByText("Synthetic North")).toBeNull();
});
it("checks generation again before writing and does not retry a conflicted operation", async () => {
  const s = server();
  const signal = new AbortController().signal;
  const data = await loadRegistry(signal, query);
  const command = {
    kind: "lifecycle" as const,
    action: "suspend" as const,
    reason: "maintenance" as const,
    tenant: data.registry!.page.items[0],
  };
  await expect(execute(signal, data.key, command)).rejects.toThrow("409");
  s.change();
  await expect(execute(signal, data.key, command)).rejects.toThrow("409");
  const posts = s.calls.filter((x) => x.method === "POST");
  expect(posts).toHaveLength(1);
  expect(posts[0].headers.get("X-CSRF-Token")).toBe("local-proof");
  expect(await posts[0].json()).toMatchObject({
    action: "suspend",
    confirmed: true,
    expected_revision: 5,
  });
});
it("persists personal pin order without copying tenant records", async () => {
  const s = server("pins");
  render(<Registry />);
  fireEvent.click(
    await screen.findByRole("button", { name: "Move up Synthetic South" }),
  );
  await waitFor(() =>
    expect(s.calls.some((x) => x.method === "POST")).toBe(true),
  );
  const write = s.calls.find((x) => x.method === "POST")!;
  expect(await write.json()).toEqual({
    expected_revision: 1,
    request_id: expect.any(String),
    pinned_tenant_ids: [id.slice(0, -1) + "2", id],
    saved_views: [],
  });
  await screen.findByText("Preferences saved.");
});
it("makes incompatible views visible without silently replacing the stored filters", async () => {
  const s = server("incompatible");
  render(<Registry />);
  expect(await screen.findByRole("alert")).toHaveTextContent(
    "older saved filter",
  );
  expect(screen.queryByText("Save applied filters")).toBeNull();
  expect(
    screen.getByRole("button", { name: "Pin Synthetic North" }),
  ).toBeDisabled();
  expect(s.calls.some((x) => x.method === "POST")).toBe(false);
});
