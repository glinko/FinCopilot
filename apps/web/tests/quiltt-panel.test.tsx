import { act, render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, expect, it, vi } from "vitest";
import { QuilttPanel } from "@/components/quiltt-panel";
import { QuilttEmbeddedContextError } from "@/lib/quiltt-sdk";
import * as connectors from "@/lib/connectors";

const f = vi.hoisted(() => ({
  post: vi.fn(),
  load: vi.fn(),
  open: vi.fn(),
  clear: vi.fn(),
  get: vi.fn(),
  csrf: vi.fn(),
  enabled: true,
  origin: "MOCK" as unknown,
  scope: {
    tenant: "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa",
    sessionGeneration: "a".repeat(64),
  },
}));
const workspace = "bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb";
const current = () => true;
vi.mock("@/components/workspace-provider", () => ({
  useWorkspaces: () => ({
    tenantScope: f.scope,
    isCurrent: current,
    selection: workspace,
    items: [{ id: workspace, name: "Synthetic home", role: "Owner" }],
  }),
}));
vi.mock("@/lib/workspaces", () => ({
  workspaceApi: () => ({
    GET: f.get,
    POST: f.post,
  }),
  csrfHeaders: f.csrf,
  checkResponse: () => {
    throw new Error("unavailable");
  },
}));
vi.mock("@/lib/quiltt-sdk", async (importOriginal) => ({
  ...(await importOriginal<typeof import("@/lib/quiltt-sdk")>()),
  loadPinnedQuiltt: f.load,
  openQuiltt: f.open,
}));
const result = (origin: "MOCK" | "PLAID" | "MX" | "FINICITY" = "MOCK") => ({
  id: "cccccccc-cccc-4ccc-8ccc-cccccccccccc",
  workspace_id: workspace,
  issuer: "quiltt",
  environment: "sandbox",
  expected_connectivity_origin: origin,
  state: "issued",
  expires_at: new Date(Date.now() + 300000).toISOString(),
  accounts: [],
  connector_id: "syntheticfixture",
  profile_id: "p_Synthetic",
  session_token: "synthetic-browser-canary",
});
beforeEach(() => {
  f.scope = {
    tenant: "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa",
    sessionGeneration: "a".repeat(64),
  };
  f.enabled = true;
  f.origin = "MOCK";
  f.get.mockReset().mockImplementation(async () => ({
    data: { enabled: f.enabled, expected_connectivity_origin: f.origin },
  }));
  f.load.mockReset().mockResolvedValue({});
  f.open.mockReset().mockReturnValue(f.clear);
  f.clear.mockReset();
  f.post.mockReset();
  f.csrf.mockReset().mockResolvedValue({ "X-CSRF-Token": "synthetic" });
});
async function start() {
  const user = userEvent.setup();
  await user.click(await screen.findByRole("checkbox"));
  await user.click(screen.getByRole("button", { name: "Open Quiltt Sandbox" }));
  return user;
}

it("stays unavailable by default without fetching SDK or issuing a session", async () => {
  f.enabled = false;
  const view = render(<QuilttPanel />);
  await act(async () => {});
  expect(view.container).toBeEmptyDOMElement();
  expect(f.load).not.toHaveBeenCalled();
  expect(f.post).not.toHaveBeenCalled();
});

it("requires explicit Sandbox consent and submits only the bound callback hint", async () => {
  f.post.mockImplementation(async (path: string) => ({
    data: path.endsWith("/complete")
      ? {
          ...result(),
          state: "verified",
          accounts: [{ id: "1", kind: "DEPOSITORY", currency: null }],
        }
      : result(),
    response: { status: 200 },
  }));
  render(<QuilttPanel />);
  expect(
    await screen.findByRole("button", { name: "Open Quiltt Sandbox" }),
  ).toBeDisabled();
  await start();
  await screen.findByText(/Quiltt Sandbox is open/);
  const launchBody = f.post.mock.calls[0][1].body;
  expect(launchBody).toMatchObject({
    confirmed: true,
    consent_version: "sandbox-connect-v1",
    workspace_id: workspace,
    expected_connectivity_origin: "MOCK",
  });
  await act(async () => {
    f.open.mock.calls[0][2]("conn_Synthetic");
  });
  await screen.findByText(/1 Quiltt Sandbox account identities verified/);
  expect(f.post.mock.calls[1][1].body).toEqual({
    nonce: launchBody.nonce,
    issuer: "quiltt",
    connector_id: "syntheticfixture",
    profile_id: "p_Synthetic",
    connection_id: "conn_Synthetic",
  });
  expect(f.clear).toHaveBeenCalled();
  expect(localStorage.length + sessionStorage.length).toBe(0);
});

it("SDK load/integrity failure prevents token issuance", async () => {
  f.load.mockRejectedValue(new Error("integrity"));
  render(<QuilttPanel />);
  await start();
  expect(await screen.findByRole("alert")).toHaveTextContent(
    "Sandbox result is unconfirmed. Retry the same request, check status or cancel. No success is assumed.",
  );
  expect(f.post).not.toHaveBeenCalled();
  expect(f.open).not.toHaveBeenCalled();
});

it("explains the full-browser requirement before intent, CSRF or session issuance", async () => {
  f.load.mockRejectedValue(new QuilttEmbeddedContextError());
  const createIntent = vi.spyOn(connectors, "newConnectorIntent");
  const openWindow = vi.spyOn(window, "open");
  try {
    const view = render(<QuilttPanel />);
    await start();
    expect(await screen.findByRole("alert")).toHaveTextContent(
      "Open this page in a full browser such as Chrome to connect through Quiltt.",
    );
    expect(screen.queryByText(/result is unconfirmed/)).not.toBeInTheDocument();
    expect(f.load).toHaveBeenCalledOnce();
    expect(f.get).toHaveBeenCalledOnce();
    expect(createIntent).not.toHaveBeenCalled();
    expect(f.csrf).not.toHaveBeenCalled();
    expect(f.post).not.toHaveBeenCalled();
    expect(f.open).not.toHaveBeenCalled();
    expect(openWindow).not.toHaveBeenCalled();
    expect(
      screen.getByRole("button", { name: "Open Quiltt Sandbox" }),
    ).toBeEnabled();
    view.unmount();
    expect(f.post).not.toHaveBeenCalled();
  } finally {
    createIntent.mockRestore();
    openWindow.mockRestore();
  }
});

it("ignores a token response from a superseded BFF generation", async () => {
  let resolve!: (value: unknown) => void;
  f.post.mockImplementation(
    () =>
      new Promise((done) => {
        resolve = done;
      }),
  );
  const view = render(<QuilttPanel />);
  await start();
  await waitFor(() => expect(f.post).toHaveBeenCalled());
  f.scope = { ...f.scope, sessionGeneration: "b".repeat(64) };
  view.rerender(<QuilttPanel />);
  await act(async () => {
    resolve({ data: result(), response: { status: 200 } });
  });
  expect(f.open).not.toHaveBeenCalled();
  expect(await screen.findByRole("checkbox")).not.toBeChecked();
});

it.each([
  ["MOCK", "Mock"],
  ["PLAID", "Plaid"],
  ["MX", "MX"],
  ["FINICITY", "Finicity"],
])(
  "shows the server-selected %s provider before consent or token issuance",
  async (origin, label) => {
    f.origin = origin;
    render(<QuilttPanel />);
    const provider = await screen.findByText(
      `Provider: ${label} via Quiltt. Sandbox synthetic data only.`,
    );
    const consent = screen.getByRole("checkbox", {
      name: `I authorize this ${label} Sandbox attempt through Quiltt (sandbox-connect-v1).`,
    });
    expect(
      provider.compareDocumentPosition(consent) &
        Node.DOCUMENT_POSITION_FOLLOWING,
    ).toBeTruthy();
    expect(consent).not.toBeChecked();
    expect(
      screen.getByRole("button", { name: "Open Quiltt Sandbox" }),
    ).toBeDisabled();
    expect(f.load).not.toHaveBeenCalled();
    expect(f.post).not.toHaveBeenCalled();
  },
);

it.each([
  undefined,
  null,
  "UNKNOWN",
  "plaid",
  "finicity",
  "toString",
  ["MX"],
  { private: "canary" },
])(
  "cannot issue a session when the availability origin is missing or unknown (%j)",
  async (origin) => {
    f.origin = origin;
    const view = render(<QuilttPanel />);
    await act(async () => {});
    expect(view.container).toBeEmptyDOMElement();
    expect(f.load).not.toHaveBeenCalled();
    expect(f.post).not.toHaveBeenCalled();
  },
);

it.each([
  ["PLAID", "Plaid"],
  ["MX", "MX"],
  ["FINICITY", "Finicity"],
] as const)(
  "pins the displayed %s route in consent without exposing a token",
  async (origin, label) => {
    f.origin = origin;
    f.post.mockResolvedValue({
      data: result(origin),
      response: { status: 200 },
    });
    render(<QuilttPanel />);
    await start();
    await screen.findByText(
      `Quiltt Sandbox is open. Use synthetic ${label} data only.`,
    );
    expect(f.post.mock.calls[0][1].body).toMatchObject({
      expected_connectivity_origin: origin,
      consent_version: "sandbox-connect-v1",
      workspace_id: workspace,
    });
    expect(
      screen.queryByText(/synthetic-browser-canary/),
    ).not.toBeInTheDocument();
    expect(localStorage.length + sessionStorage.length).toBe(0);
  },
);

it("rejects and clears a returned session for a different origin before opening the SDK", async () => {
  f.origin = "PLAID";
  const launch = result("MOCK");
  f.post.mockResolvedValue({ data: launch, response: { status: 200 } });
  render(<QuilttPanel />);
  await start();
  await screen.findByRole("alert");
  expect(launch.session_token).toBe("");
  expect(f.open).not.toHaveBeenCalled();
  expect(screen.queryByText(/identities verified/)).not.toBeInTheDocument();
});

it("does not treat a status response for another origin as account verification", async () => {
  f.origin = "PLAID";
  f.post.mockImplementation(async (path: string) => ({
    data: path.endsWith("/complete")
      ? { ...result("MOCK"), state: "verified", accounts: [] }
      : result("PLAID"),
    response: { status: 200 },
  }));
  render(<QuilttPanel />);
  await start();
  await screen.findByText(/Quiltt Sandbox is open/);
  await act(async () => {
    f.open.mock.calls[0][2]("conn_Synthetic");
  });
  await screen.findByRole("alert");
  expect(screen.queryByText(/identities verified/)).not.toBeInTheDocument();
  expect(
    screen.queryByRole("button", { name: "Set up verified accounts" }),
  ).not.toBeInTheDocument();
});

it("hides the previous provider and consent while a new tenant generation is checking availability", async () => {
  const view = render(<QuilttPanel />);
  await screen.findByText(
    "Provider: Mock via Quiltt. Sandbox synthetic data only.",
  );
  f.get.mockImplementation(() => new Promise(() => {}));
  f.scope = { ...f.scope, sessionGeneration: "c".repeat(64) };
  view.rerender(<QuilttPanel />);
  expect(
    screen.queryByText(/Provider: Mock via Quiltt/),
  ).not.toBeInTheDocument();
  expect(screen.queryByRole("checkbox")).not.toBeInTheDocument();
  expect(f.load).not.toHaveBeenCalled();
  expect(f.post).not.toHaveBeenCalled();
});
