import { act, render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, expect, it, vi } from "vitest";
import { TenantMembers } from "@/components/tenant-members";
import {
  tenantMembers,
  tenantMember,
  updateTenantMember,
  type TenantMember,
} from "@/lib/tenant-members";
import { SESSION_INVALID, SESSION_RECHECK } from "@/lib/session-events";

const { state, controller } = vi.hoisted(() => {
  const state = {
    scope: {
      actor: "11111111-1111-4111-8111-111111111111",
      tenant: "22222222-2222-4222-8222-222222222222",
      sessionGeneration: "a".repeat(64),
      tenantVersion: 1,
      membershipVersion: 1,
      settingsVersion: 1,
      generation: 1,
      instance: "synthetic",
    },
    status: "ready",
    role: "tenant_admin",
  };
  const controller = {
    accepts: (scope: unknown) =>
      state.status === "ready" && scope === state.scope,
    reload: vi.fn(async () => {}),
  };
  return { state, controller };
});
const initial = { ...state.scope };
const other = "33333333-3333-4333-8333-333333333333";
const foreign = "44444444-4444-4444-8444-444444444444";
vi.mock("@/components/tenant-provider", () => ({
  useTenant: () => ({
    ...state,
    items: [{ id: state.scope.tenant, role: state.role }],
    controller,
  }),
}));
const json = (value: unknown, status = 200) =>
  new Response(JSON.stringify(value), {
    status,
    headers: { "Content-Type": "application/json" },
  });
const member = (user = other): TenantMember => ({
  tenant_id: state.scope.tenant,
  user_id: user,
  role: "tenant_user",
  active: true,
  version: 3,
});
const page = (items = [member()]) => ({
  tenant_id: state.scope.tenant,
  items,
  limit: 25,
  offset: 0,
  has_more: false,
});
const session = () => ({
  user: { id: state.scope.actor },
  session_generation: state.scope.sessionGeneration,
  active_tenant: {
    tenant_id: state.scope.tenant,
    tenant_version: 1,
    membership_version: 1,
  },
  csrf_token: "synthetic-csrf",
});
const defaults = (request: Request) => {
  const url = new URL(request.url);
  if (url.pathname.endsWith("/session")) return json(session());
  if (url.pathname.endsWith("/members")) return json(page());
  if (url.pathname.endsWith("/" + other)) return json(member());
  throw new Error("Unexpected request");
};
beforeEach(() => {
  state.scope = { ...initial };
  state.status = "ready";
  state.role = "tenant_admin";
  controller.reload.mockClear();
});
const edit = async (id = other) => {
  await screen.findByText(id);
  await userEvent.click(
    screen.getByRole("button", { name: `Edit participant ${id}` }),
  );
  await screen.findByRole("group", { name: "Edit participant" });
};
const prepare = async () => {
  await edit();
  await userEvent.selectOptions(
    screen.getByRole("combobox", { name: "Role" }),
    "tenant_admin",
  );
  await userEvent.click(screen.getByRole("checkbox", { name: /I confirm/ }));
};

it("reads a bounded selected-tenant directory and presents no contact or financial details", async () => {
  const seen: Request[] = [];
  vi.stubGlobal("fetch", async (request: Request) => {
    seen.push(request);
    return defaults(request);
  });
  render(<TenantMembers />);
  expect(await screen.findByText(other)).toBeVisible();
  const url = new URL(seen[0].url);
  expect(url.pathname).toBe(`/api/v1/tenants/${state.scope.tenant}/members`);
  expect(url.searchParams.get("limit")).toBe("25");
  expect(url.searchParams.get("offset")).toBe("0");
  expect(seen[0].cache).toBe("no-store");
  expect(seen[0].headers.get("X-Tenant-Id")).toBe(state.scope.tenant);
  expect(seen[0].headers.get("X-Session-Generation")).toBe(
    state.scope.sessionGeneration,
  );
  expect(screen.getByText(/Account ownership stays unchanged/)).toBeVisible();
  expect(
    screen.queryByRole("button", { name: /Invite|Delete|Remove|Create/ }),
  ).not.toBeInTheDocument();
  expect(localStorage.length).toBe(0);
});

it("withholds the directory and requests for an ordinary member", () => {
  state.role = "tenant_user";
  const fetch = vi.fn();
  vi.stubGlobal("fetch", fetch);
  render(<TenantMembers />);
  expect(
    screen.getByText(/available to active organization administrators/),
  ).toBeVisible();
  expect(fetch).not.toHaveBeenCalled();
});

it("withholds the directory until organization access is verified", () => {
  state.status = "unverified";
  const fetch = vi.fn();
  vi.stubGlobal("fetch", fetch);
  render(<TenantMembers />);
  expect(screen.getByRole("status")).toHaveTextContent(
    /Verify organization access/,
  );
  expect(fetch).not.toHaveBeenCalled();
});

it("uses a fresh detail version, explicit confirmation and one CSRF-bound idempotent command", async () => {
  const posts: Request[] = [];
  const invalid = vi.fn();
  const recheck = vi.fn();
  window.addEventListener(SESSION_INVALID, invalid);
  window.addEventListener(SESSION_RECHECK, recheck);
  vi.stubGlobal("fetch", async (request: Request) => {
    if (request.method === "POST") {
      posts.push(request);
      return json({ ...member(), role: "tenant_admin", version: 6 });
    }
    if (new URL(request.url).pathname.endsWith("/" + other))
      return json({ ...member(), version: 5 });
    return defaults(request);
  });
  render(<TenantMembers />);
  await edit();
  const save = screen.getByRole("button", { name: "Save membership change" });
  expect(save).toBeDisabled();
  await userEvent.selectOptions(
    screen.getByRole("combobox", { name: "Role" }),
    "tenant_admin",
  );
  expect(save).toBeDisabled();
  expect(posts).toHaveLength(0);
  await userEvent.click(screen.getByRole("checkbox", { name: /I confirm/ }));
  await userEvent.click(save);
  await waitFor(() => expect(controller.reload).toHaveBeenCalledTimes(1));
  expect(posts).toHaveLength(1);
  expect(posts[0].headers.get("X-CSRF-Token")).toBe("synthetic-csrf");
  expect(await posts[0].json()).toEqual({
    expected_version: 5,
    role: "tenant_admin",
    active: true,
    idempotency_key: expect.stringMatching(/^[a-f0-9-]{36}$/i),
  });
  expect(invalid).toHaveBeenCalledTimes(1);
  expect(recheck).toHaveBeenCalledTimes(1);
  expect(invalid.mock.invocationCallOrder[0]).toBeLessThan(
    recheck.mock.invocationCallOrder[0],
  );
  expect(screen.queryByText(other)).not.toBeInTheDocument();
  window.removeEventListener(SESSION_INVALID, invalid);
  window.removeEventListener(SESSION_RECHECK, recheck);
});

it("clears confirmation when the proposed role or status changes", async () => {
  vi.stubGlobal("fetch", async (request: Request) => defaults(request));
  render(<TenantMembers />);
  await prepare();
  expect(
    screen.getByRole("button", { name: "Save membership change" }),
  ).toBeEnabled();
  await userEvent.selectOptions(
    screen.getByRole("combobox", { name: "Status" }),
    "inactive",
  );
  expect(screen.getByRole("checkbox", { name: /I confirm/ })).not.toBeChecked();
  expect(
    screen.getByRole("button", { name: "Save membership change" }),
  ).toBeDisabled();
  await userEvent.click(screen.getByRole("button", { name: "Cancel" }));
  expect(
    screen.queryByRole("group", { name: "Edit participant" }),
  ).not.toBeInTheDocument();
  expect(
    screen.getByRole("button", { name: `Edit participant ${other}` }),
  ).toHaveFocus();
});

it.each([
  [403, "The change could not be confirmed."],
  [404, "The change could not be confirmed."],
  [409, "This participant or your access changed."],
  [422, "The organization must keep an active administrator."],
  [503, "The change could not be confirmed."],
])(
  "discards an uncertain or rejected write (%s) without replaying or rendering its private body",
  async (status, message) => {
    const posts = vi.fn();
    const dispatched = vi.spyOn(window, "dispatchEvent");
    vi.stubGlobal("fetch", async (request: Request) => {
      if (request.method === "POST") {
        posts();
        return json(
          {
            private: "private-user@example.invalid",
            detail: "opaque-private-token",
          },
          status as number,
        );
      }
      return defaults(request);
    });
    render(<TenantMembers />);
    await prepare();
    await userEvent.click(
      screen.getByRole("button", { name: "Save membership change" }),
    );
    expect(await screen.findByRole("alert")).toHaveTextContent(
      message as string,
    );
    expect(posts).toHaveBeenCalledTimes(1);
    expect(controller.reload).toHaveBeenCalledTimes(1);
    expect(
      dispatched.mock.calls
        .map(([event]) => event.type)
        .filter((type) => type === SESSION_INVALID || type === SESSION_RECHECK),
    ).toEqual(status === 422 ? [] : [SESSION_INVALID, SESSION_RECHECK]);
    expect(screen.queryByText(other)).not.toBeInTheDocument();
    expect(
      screen.queryByRole("group", { name: "Edit participant" }),
    ).not.toBeInTheDocument();
    expect(
      screen.queryByText(/private-user|opaque-private-token/),
    ).not.toBeInTheDocument();
  },
);

it("does not restore a late directory response after tenant or role change", async () => {
  let finish!: (response: Response) => void;
  vi.stubGlobal(
    "fetch",
    async () =>
      new Promise<Response>((resolve) => {
        finish = resolve;
      }),
  );
  const { rerender } = render(<TenantMembers />);
  await waitFor(() => expect(finish).toBeTypeOf("function"));
  const oldPage = page();
  state.scope = { ...state.scope, tenant: foreign, generation: 2 };
  state.role = "tenant_user";
  rerender(<TenantMembers />);
  await act(async () => finish(json(oldPage)));
  expect(screen.queryByText(other)).not.toBeInTheDocument();
  expect(
    screen.getByText(/available to active organization administrators/),
  ).toBeVisible();
});

it("rejects foreign detail before exposing an editor", async () => {
  vi.stubGlobal("fetch", async (request: Request) =>
    new URL(request.url).pathname.endsWith("/" + other)
      ? json({ ...member(), tenant_id: foreign })
      : defaults(request),
  );
  render(<TenantMembers />);
  await screen.findByText(other);
  await userEvent.click(
    screen.getByRole("button", { name: `Edit participant ${other}` }),
  );
  expect(await screen.findByRole("alert")).toHaveTextContent(
    /could not be verified/,
  );
  expect(
    screen.queryByRole("group", { name: "Edit participant" }),
  ).not.toBeInTheDocument();
});

it("paginates a bounded directory without accumulating a stale prior page", async () => {
  const offsets: number[] = [];
  vi.stubGlobal("fetch", async (request: Request) => {
    const url = new URL(request.url);
    const offset = Number(url.searchParams.get("offset"));
    offsets.push(offset);
    return json({
      ...page(),
      offset,
      items:
        offset === 0
          ? Array.from({ length: 25 }, (_, index) =>
              member(
                `55555555-5555-4555-8555-${String(index + 1).padStart(12, "0")}`,
              ),
            )
          : [member()],
      has_more: offset === 0,
    });
  });
  render(<TenantMembers />);
  await screen.findByRole("button", { name: "Next participants" });
  await userEvent.click(
    screen.getByRole("button", { name: "Next participants" }),
  );
  expect(await screen.findByText(other)).toBeVisible();
  expect(
    screen.queryByText("55555555-5555-4555-8555-000000000001"),
  ).not.toBeInTheDocument();
  expect(offsets).toEqual([0, 25]);
});

it("rejects a malformed or foreign list instead of treating it as an empty directory", async () => {
  vi.stubGlobal("fetch", async () => json({ ...page(), tenant_id: foreign }));
  render(<TenantMembers />);
  expect(await screen.findByRole("alert")).toHaveTextContent(
    /Participants could not be verified/,
  );
  expect(
    screen.queryByText(/No participants are available/),
  ).not.toBeInTheDocument();
});

it("warns before self-deactivation and refreshes current scope after the command", async () => {
  const self = () => ({
    ...member(state.scope.actor),
    role: "tenant_admin" as const,
  });
  vi.stubGlobal("fetch", async (request: Request) => {
    const path = new URL(request.url).pathname;
    if (path.endsWith("/session")) return json(session());
    if (request.method === "POST")
      return json({ ...self(), active: false, version: 4 });
    return path.endsWith("/members") ? json(page([self()])) : json(self());
  });
  render(<TenantMembers />);
  await edit(state.scope.actor);
  expect(
    screen.getByText(/Your own role or status change may end access/),
  ).toBeVisible();
  await userEvent.selectOptions(
    screen.getByRole("combobox", { name: "Status" }),
    "inactive",
  );
  await userEvent.click(screen.getByRole("checkbox", { name: /I confirm/ }));
  await userEvent.click(
    screen.getByRole("button", { name: "Save membership change" }),
  );
  await waitFor(() => expect(controller.reload).toHaveBeenCalledTimes(1));
  expect(screen.queryByText(state.scope.actor)).not.toBeInTheDocument();
});

it("rejects response substitution and stale CSRF proof before sending a write", async () => {
  const posts = vi.fn();
  vi.stubGlobal("fetch", async (request: Request) => {
    if (request.method === "POST") {
      posts();
      return json(member(foreign));
    }
    return json({ ...session(), session_generation: "b".repeat(64) });
  });
  await expect(
    updateTenantMember(state.scope, member(), "tenant_admin", true),
  ).rejects.toMatchObject({ status: 409 });
  expect(posts).not.toHaveBeenCalled();
  vi.stubGlobal("fetch", async (request: Request) =>
    request.method === "POST"
      ? json({ ...member(foreign), role: "tenant_admin", version: 4 })
      : json(session()),
  );
  await expect(
    updateTenantMember(state.scope, member(), "tenant_admin", true),
  ).rejects.toMatchObject({ status: 409 });
});

it("rejects duplicate IDs and mismatched object IDs in the client boundary", async () => {
  vi.stubGlobal("fetch", async () => json(page([member(), member()])));
  await expect(
    tenantMembers(state.scope, new AbortController().signal),
  ).rejects.toMatchObject({ status: 404 });
  vi.stubGlobal("fetch", async () => json(member(foreign)));
  await expect(
    tenantMember(state.scope, other, new AbortController().signal),
  ).rejects.toMatchObject({ status: 404 });
});
