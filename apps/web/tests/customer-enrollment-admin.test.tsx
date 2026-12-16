import { act, render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, expect, it, vi } from "vitest";
import { CustomerEnrollmentAdmin } from "@/components/customer-enrollment-admin";
import {
  customerEnrollmentRequests,
  type EnrollmentReviewItem,
} from "@/lib/customer-enrollment-admin";

const { state, controller } = vi.hoisted(() => {
  const state = {
    status: "ready",
    role: "tenant_admin",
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
  };
  const controller = {
    accepts: (scope: unknown) =>
      state.status === "ready" && scope === state.scope,
    reload: vi.fn(async () => {}),
  };
  return { state, controller };
});
const original = { ...state.scope },
  customer = "33333333-3333-4333-8333-333333333333",
  requestId = "44444444-4444-4444-8444-444444444444",
  invitationId = "55555555-5555-4555-8555-555555555555";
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
const item = (
  changes: Partial<EnrollmentReviewItem> = {},
): EnrollmentReviewItem => ({
  user_id: customer,
  request_id: requestId,
  revision: 2,
  tenant_id: state.scope.tenant,
  policy_revision: 1,
  workspace_id: null,
  expires_at: "2030-12-15T12:00:00Z",
  state: "pending",
  ...changes,
});
const page = (items = [item()], offset = 0, has_more = false) => ({
  items,
  offset,
  limit: 25,
  has_more,
});
const invitation = (changes = {}) => ({
  invitation_id: invitationId,
  revision: 1,
  state: "pending",
  delivery_state: "pending",
  expires_at: "2030-12-15T12:00:00Z",
  ...changes,
});
const session = () => ({
  user: { id: state.scope.actor },
  session_generation: state.scope.sessionGeneration,
  active_tenant: {
    tenant_id: state.scope.tenant,
    tenant_version: state.scope.tenantVersion,
    membership_version: state.scope.membershipVersion,
  },
  csrf_token: "synthetic-csrf",
});
const defaults = (request: Request) => {
  const path = new URL(request.url).pathname;
  if (path.endsWith("/auth/session")) return json(session());
  if (path.endsWith("/customer-enrollment/requests")) return json(page());
  throw new Error("Unexpected request");
};
beforeEach(() => {
  state.scope = { ...original };
  state.status = "ready";
  state.role = "tenant_admin";
  controller.reload.mockClear();
});

it("reads bounded customer requests with selected organization, current generation and CSRF", async () => {
  const requests: Request[] = [];
  vi.stubGlobal("fetch", async (request: Request) => {
    requests.push(request);
    return defaults(request);
  });
  render(<CustomerEnrollmentAdmin />);
  expect(await screen.findByText(customer)).toBeVisible();
  const request = requests.find((value) =>
    value.url.includes("customer-enrollment/requests"),
  )!;
  expect(request.method).toBe("GET");
  expect(request.headers.get("X-CSRF-Token")).toBe("synthetic-csrf");
  expect(request.headers.get("X-Tenant-Id")).toBe(state.scope.tenant);
  expect(request.headers.get("X-Session-Generation")).toBe(
    state.scope.sessionGeneration,
  );
  expect(new URL(request.url).searchParams.get("offset")).toBe("0");
  expect(request.cache).toBe("no-store");
  expect(
    screen.getByText(/Enrollment grants customer membership only/),
  ).toBeVisible();
  expect(
    screen.queryByRole("combobox", { name: /Role/ }),
  ).not.toBeInTheDocument();
});

it.each(["unverified", "member"])(
  "withholds protected enrollment for %s state",
  (mode) => {
    if (mode === "member") state.role = "tenant_user";
    else state.status = "unverified";
    const fetch = vi.fn();
    vi.stubGlobal("fetch", fetch);
    render(<CustomerEnrollmentAdmin />);
    expect(
      screen.queryByRole("button", { name: "Create invitation" }),
    ).not.toBeInTheDocument();
    expect(fetch).not.toHaveBeenCalled();
  },
);

it.each(["approve", "reject", "revoke"] as const)(
  "requires explicit confirmation for %s and sends only the customer decision",
  async (decision) => {
    const selected = item({
      state: decision === "revoke" ? "approved" : "pending",
    });
    const posts: Request[] = [];
    vi.stubGlobal("fetch", async (request: Request) => {
      if (request.method === "POST") {
        posts.push(request);
        return json({
          ...selected,
          state: { approve: "approved", reject: "rejected", revoke: "revoked" }[
            decision
          ],
          revision: 3,
        });
      }
      return new URL(request.url).pathname.endsWith("/requests")
        ? json(page([selected]))
        : defaults(request);
    });
    render(<CustomerEnrollmentAdmin />);
    await screen.findByText(customer);
    const label =
      decision === "approve"
        ? "Approve request"
        : decision === "reject"
          ? "Reject request"
          : "Revoke approval";
    await userEvent.click(
      screen.getByRole("button", { name: `${label} for ${customer}` }),
    );
    const confirm = screen.getByRole("button", { name: label });
    expect(confirm).toBeDisabled();
    expect(posts).toHaveLength(0);
    await userEvent.click(
      screen.getByRole("checkbox", {
        name: "I confirm this enrollment action.",
      }),
    );
    await userEvent.click(confirm);
    await waitFor(() => expect(controller.reload).toHaveBeenCalledTimes(1));
    expect(posts).toHaveLength(1);
    expect(posts[0].headers.get("X-CSRF-Token")).toBe("synthetic-csrf");
    expect(await posts[0].json()).toEqual({
      request_id: expect.stringMatching(/^[a-f0-9-]{36}$/),
      expected_revision: 2,
      decision,
    });
  },
);

it("clears confirmation when switching or canceling a decision", async () => {
  vi.stubGlobal("fetch", async (request: Request) => defaults(request));
  render(<CustomerEnrollmentAdmin />);
  await screen.findByText(customer);
  await userEvent.click(
    screen.getByRole("button", { name: `Approve request for ${customer}` }),
  );
  await userEvent.click(
    screen.getByRole("checkbox", { name: "I confirm this enrollment action." }),
  );
  expect(screen.getByRole("button", { name: "Approve request" })).toBeEnabled();
  await userEvent.click(
    screen.getByRole("button", { name: `Reject request for ${customer}` }),
  );
  expect(
    screen.getByRole("checkbox", { name: "I confirm this enrollment action." }),
  ).not.toBeChecked();
  await userEvent.click(screen.getByRole("button", { name: "Cancel" }));
  expect(
    screen.queryByRole("group", { name: "Confirm enrollment action" }),
  ).not.toBeInTheDocument();
  expect(
    screen.getByRole("button", { name: `Reject request for ${customer}` }),
  ).toHaveFocus();
});

it("clears invitation recipient on submission and displays only metadata with truthful capture state", async () => {
  const posts: Request[] = [];
  let complete!: (response: Response) => void;
  vi.stubGlobal("fetch", async (request: Request) => {
    if (request.method === "POST") {
      posts.push(request);
      return new Promise<Response>((resolve) => {
        complete = resolve;
      });
    }
    return defaults(request);
  });
  render(<CustomerEnrollmentAdmin />);
  await screen.findByText(customer);
  const input = screen.getByRole("textbox", {
    name: "Recipient email address",
  });
  await userEvent.type(input, "synthetic-invite@example.invalid");
  await userEvent.click(
    screen.getByRole("checkbox", {
      name: "I confirm this customer-only invitation.",
    }),
  );
  await userEvent.click(
    screen.getByRole("button", { name: "Create invitation" }),
  );
  await waitFor(() => expect(posts).toHaveLength(1));
  expect(input).toHaveValue("");
  await act(async () => complete(json(invitation())));
  expect(
    await screen.findByText(`Invitation ID: ${invitationId}`),
  ).toBeVisible();
  expect(
    screen.getByText(/Pending acceptance · Awaiting internal capture/),
  ).toBeVisible();
  expect(document.body.textContent).not.toContain(
    "synthetic-invite@example.invalid",
  );
  expect(
    screen.queryByRole("link", { name: /Invitation|Open|Copy/ }),
  ).not.toBeInTheDocument();
  expect(await posts[0].json()).toEqual({
    request_id: expect.stringMatching(/^[a-f0-9-]{36}$/),
    recipient: "synthetic-invite@example.invalid",
  });
});

it("an uncertain invitation is not blindly retried after refreshing requests", async () => {
  const posts: Request[] = [];
  vi.stubGlobal("fetch", async (request: Request) => {
    if (request.method === "POST") {
      posts.push(request);
      throw new DOMException("Private fixture", "TimeoutError");
    }
    return defaults(request);
  });
  render(<CustomerEnrollmentAdmin />);
  await screen.findByText(customer);
  await userEvent.type(
    screen.getByRole("textbox", { name: "Recipient email address" }),
    "synthetic@example.invalid",
  );
  await userEvent.click(
    screen.getByRole("checkbox", {
      name: "I confirm this customer-only invitation.",
    }),
  );
  await userEvent.click(
    screen.getByRole("button", { name: "Create invitation" }),
  );
  expect(await screen.findByRole("alert")).toHaveTextContent(
    /Do not create it again/,
  );
  await userEvent.click(
    screen.getByRole("button", { name: "Refresh requests" }),
  );
  await screen.findByText(customer);
  expect(
    screen.getByRole("button", { name: "Create invitation" }),
  ).toBeDisabled();
  expect(
    screen.getByRole("textbox", { name: "Recipient email address" }),
  ).toHaveValue("");
  expect(posts).toHaveLength(1);
  expect(document.body.textContent).not.toContain("Private fixture");
});

it("requires a new confirmation to revoke an invitation and never returns its capability", async () => {
  const posts: Request[] = [];
  vi.stubGlobal("fetch", async (request: Request) => {
    if (request.method === "POST") {
      posts.push(request);
      return json(
        invitation(
          request.url.endsWith("/revoke")
            ? { state: "revoked", revision: 2 }
            : {},
        ),
      );
    }
    return defaults(request);
  });
  render(<CustomerEnrollmentAdmin />);
  await screen.findByText(customer);
  await userEvent.type(
    screen.getByRole("textbox", { name: "Recipient email address" }),
    "synthetic@example.invalid",
  );
  await userEvent.click(
    screen.getByRole("checkbox", {
      name: "I confirm this customer-only invitation.",
    }),
  );
  await userEvent.click(
    screen.getByRole("button", { name: "Create invitation" }),
  );
  await screen.findByText(`Invitation ID: ${invitationId}`);
  await userEvent.click(
    screen.getByRole("button", { name: "Revoke invitation" }),
  );
  const confirmation = screen
    .getAllByRole("button", { name: "Revoke invitation" })
    .find((button) => button.hasAttribute("disabled"))!;
  expect(confirmation).toBeDisabled();
  await userEvent.click(
    screen.getByRole("checkbox", { name: "I confirm this enrollment action." }),
  );
  await userEvent.click(confirmation);
  await waitFor(() => expect(posts).toHaveLength(2));
  expect(await posts[1].json()).toEqual({
    request_id: expect.any(String),
    expected_revision: 1,
  });
  await screen.findByText(/Revoked · Awaiting internal capture/);
});

it("uses real next and previous offsets without pretending the first page is complete", async () => {
  const offsets: number[] = [];
  const first = Array.from({ length: 25 }, (_, index) =>
    item({
      user_id: `00000000-0000-4000-8000-${String(index + 1).padStart(12, "0")}`,
    }),
  );
  vi.stubGlobal("fetch", async (request: Request) => {
    const url = new URL(request.url);
    if (url.pathname.endsWith("/requests")) {
      const offset = Number(url.searchParams.get("offset"));
      offsets.push(offset);
      return json(offset === 0 ? page(first, 0, true) : page([item()], 25));
    }
    return defaults(request);
  });
  render(<CustomerEnrollmentAdmin />);
  await userEvent.click(
    await screen.findByRole("button", { name: "Next requests" }),
  );
  await screen.findByText(customer);
  expect(screen.queryByText(first[0].user_id)).not.toBeInTheDocument();
  await userEvent.click(
    screen.getByRole("button", { name: "Previous requests" }),
  );
  await screen.findByText(first[0].user_id);
  expect(offsets).toEqual([0, 25, 0]);
});

it("hides a late response after organization or generation invalidation", async () => {
  let complete!: (response: Response) => void;
  vi.stubGlobal("fetch", async (request: Request) =>
    request.url.includes("customer-enrollment/requests")
      ? new Promise<Response>((resolve) => {
          complete = resolve;
        })
      : defaults(request),
  );
  const view = render(<CustomerEnrollmentAdmin />);
  await waitFor(() => expect(complete).toBeTypeOf("function"));
  state.status = "unverified";
  view.rerender(<CustomerEnrollmentAdmin />);
  await act(async () => complete(json(page())));
  expect(screen.queryByText(customer)).not.toBeInTheDocument();
  expect(
    screen.queryByRole("textbox", { name: "Recipient email address" }),
  ).not.toBeInTheDocument();
});

it("rejects foreign scope, duplicate rows, wrong paging and private unexpected response fields", async () => {
  const invalid = [
    page([item({ tenant_id: invitationId })]),
    page([item(), item()]),
    { ...page(), offset: 25 },
    { ...page(), has_more: true },
    { ...page(), recipient: "private-contact@example.invalid" },
    page([{ ...item(), ...{ invitation_token: "private-token" } }]),
  ];
  for (const value of invalid) {
    vi.stubGlobal("fetch", async (request: Request) =>
      request.url.includes("customer-enrollment/requests")
        ? json(value)
        : defaults(request),
    );
    await expect(
      customerEnrollmentRequests(state.scope, new AbortController().signal),
    ).rejects.toThrow("Workspace request failed");
  }
});

it("does not display a late mutation receipt after access is invalidated", async () => {
  let complete!: (response: Response) => void;
  const posts: Request[] = [];
  vi.stubGlobal("fetch", async (request: Request) => {
    if (request.method === "POST") {
      posts.push(request);
      return new Promise<Response>((resolve) => {
        complete = resolve;
      });
    }
    return defaults(request);
  });
  const view = render(<CustomerEnrollmentAdmin />);
  await screen.findByText(customer);
  await userEvent.type(
    screen.getByRole("textbox", { name: "Recipient email address" }),
    "synthetic@example.invalid",
  );
  await userEvent.click(
    screen.getByRole("checkbox", {
      name: "I confirm this customer-only invitation.",
    }),
  );
  await userEvent.click(
    screen.getByRole("button", { name: "Create invitation" }),
  );
  await waitFor(() => expect(posts).toHaveLength(1));
  state.status = "unverified";
  view.rerender(<CustomerEnrollmentAdmin />);
  await act(async () => complete(json(invitation())));
  expect(
    screen.queryByText(`Invitation ID: ${invitationId}`),
  ).not.toBeInTheDocument();
  expect(
    screen.queryByRole("textbox", { name: "Recipient email address" }),
  ).not.toBeInTheDocument();
});

it("unknown review results clear the queue and require an explicit read before another action", async () => {
  const posts: Request[] = [];
  vi.stubGlobal("fetch", async (request: Request) => {
    if (request.method === "POST") {
      posts.push(request);
      throw new DOMException("private-error", "TimeoutError");
    }
    return defaults(request);
  });
  render(<CustomerEnrollmentAdmin />);
  await screen.findByText(customer);
  await userEvent.click(
    screen.getByRole("button", { name: `Approve request for ${customer}` }),
  );
  await userEvent.click(
    screen.getByRole("checkbox", { name: "I confirm this enrollment action." }),
  );
  await userEvent.click(
    screen.getByRole("button", { name: "Approve request" }),
  );
  expect(await screen.findByRole("alert")).toHaveTextContent(
    /Refresh requests before taking another action/,
  );
  expect(screen.queryByText(customer)).not.toBeInTheDocument();
  expect(posts).toHaveLength(1);
  await userEvent.click(
    screen.getByRole("button", { name: "Refresh requests" }),
  );
  await screen.findByText(customer);
  expect(
    screen.queryByRole("checkbox", {
      name: "I confirm this enrollment action.",
    }),
  ).not.toBeInTheDocument();
  expect(posts).toHaveLength(1);
});

it("does not render a raw contact, action URL or token supplied in an unexpected invitation response", async () => {
  vi.stubGlobal("fetch", async (request: Request) =>
    request.method === "POST"
      ? json({
          ...invitation(),
          recipient: "private-contact@example.invalid",
          action_url: "https://private.invalid/?token=private-token",
        })
      : defaults(request),
  );
  render(<CustomerEnrollmentAdmin />);
  await screen.findByText(customer);
  await userEvent.type(
    screen.getByRole("textbox", { name: "Recipient email address" }),
    "synthetic@example.invalid",
  );
  await userEvent.click(
    screen.getByRole("checkbox", {
      name: "I confirm this customer-only invitation.",
    }),
  );
  await userEvent.click(
    screen.getByRole("button", { name: "Create invitation" }),
  );
  await screen.findByRole("alert");
  expect(document.body.textContent).not.toContain("private-contact");
  expect(document.body.textContent).not.toContain("private-token");
  expect(
    screen.queryByText(`Invitation ID: ${invitationId}`),
  ).not.toBeInTheDocument();
});
