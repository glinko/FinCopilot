import { act, render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { useMemo } from "react";
import { beforeEach, expect, it, vi } from "vitest";
import { DataAndAccess } from "@/components/data-and-access";
import {
  analysisAccess,
  analysisAudit,
  withdrawAnalysis,
  type AnalysisAgreement,
  type AnalysisDocument,
} from "@/lib/data-and-access";
import { SESSION_INVALID } from "@/lib/session-events";

const { state } = vi.hoisted(() => ({
  state: {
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
  },
}));
const initial = { ...state.scope };
const workspace = "33333333-3333-4333-8333-333333333333",
  foreign = "55555555-5555-4555-8555-555555555555";
vi.mock("@/components/workspace-provider", () => ({
  useWorkspaces: () => {
    const scope = state.scope;
    const isCurrent = useMemo(() => () => state.scope === scope, [scope]);
    return { tenantScope: scope, isCurrent };
  },
}));
const json = (value: unknown, status = 200) =>
  new Response(JSON.stringify(value), {
    status,
    headers: { "Content-Type": "application/json" },
  });
const document = (): AnalysisDocument => ({
  tenant_id: state.scope.tenant,
  document_id: "sandbox-human-review-v1",
  document_version: 1,
  document_digest: "d".repeat(64),
  purpose: "customer_financial_analysis",
  content: "Synthetic identified human review terms.",
});
const agreement = (): AnalysisAgreement => ({
  customer_id: state.scope.actor,
  revision: 3,
  state: "accepted",
  workspace_ids: [workspace],
  account_ids: [],
  fields: ["merchant", "currency"],
  start: "2026-01-01",
  end_exclusive: "2027-01-01",
  later_sources: false,
  document_id: document().document_id,
  document_version: 1,
  document_digest: "d".repeat(64),
  recorded_at: "2026-12-11T00:00:00Z",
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
const event = (id: string, customer = state.scope.actor) => ({
  id,
  actor_id: foreign,
  customer_id: customer,
  action: "read.accounts",
  outcome: "allowed",
  revision: 3,
  recorded_at: "2026-12-11T00:00:00Z",
});
const defaults = (
  request: Request,
  current: AnalysisAgreement | null = agreement(),
) => {
  const path = new URL(request.url).pathname;
  if (path.endsWith("/session")) return json(session());
  if (path.endsWith("/document")) return json(document());
  if (path.endsWith("/authority"))
    return json({ agreement: current, source_rights: null });
  if (path.endsWith("/audit")) return json({ items: [], next_offset: null });
  throw new Error("Unexpected request");
};
beforeEach(() => {
  state.scope = { ...initial };
});

it("shows actual scope and human reader conditions without granting roles or source rights", async () => {
  vi.stubGlobal("fetch", async (request: Request) => defaults(request));
  render(<DataAndAccess />);
  expect(
    await screen.findByText("Human review permission: Accepted"),
  ).toBeVisible();
  expect(
    screen.getByText(/Tenant administrators and authorized Account Reviewers/),
  ).toBeVisible();
  expect(
    screen.getByText("No synthetic source review rights are recorded."),
  ).toBeVisible();
  expect(
    screen.getByText(/Bank connection approval, marketing preferences/),
  ).toBeVisible();
  expect(
    screen.getByRole("button", { name: "Withdraw human review permission" }),
  ).toBeDisabled();
  expect(screen.getByRole("link", { name: "Connections" })).toHaveAttribute(
    "href",
    "/connections",
  );
  expect(
    screen.getByRole("button", {
      name: "Accept selected human review permission",
    }),
  ).toBeDisabled();
  expect(
    screen.getByRole("button", {
      name: "Refuse selected human review permission",
    }),
  ).toBeDisabled();
  expect(localStorage.length).toBe(0);
});

it.each(["refused", "withdrawn", "quarantined"] as const)(
  "keeps %s authority distinct and offers no repeated withdrawal or implicit acceptance",
  async (value) => {
    vi.stubGlobal("fetch", async (request: Request) =>
      defaults(request, { ...agreement(), state: value }),
    );
    render(<DataAndAccess />);
    await screen.findByRole("heading", { name: "Source review rights" });
    expect(
      screen.queryByRole("button", {
        name: "Withdraw human review permission",
      }),
    ).not.toBeInTheDocument();
    if (value === "withdrawn")
      expect(screen.getByRole("status")).toHaveTextContent(
        "Human review permission withdrawn",
      );
  },
);

it("uses current principal identity for audit filtering even without an agreement", async () => {
  vi.stubGlobal("fetch", async (request: Request) =>
    request.url.includes("/audit")
      ? json({
          items: [
            event("own"),
            { ...event("foreign", foreign), actor_id: state.scope.actor },
          ],
          next_offset: null,
        })
      : defaults(request, null),
  );
  render(<DataAndAccess />);
  expect(
    await screen.findByText(/No human review agreement is recorded/),
  ).toBeVisible();
  expect(screen.getAllByText("Account review")).toHaveLength(1);
  expect(
    screen.queryByRole("button", { name: "Withdraw human review permission" }),
  ).not.toBeInTheDocument();
});

it("paginates the server audit without presenting actor-only records as customer reads", async () => {
  const offsets: string[] = [];
  vi.stubGlobal("fetch", async (request: Request) => {
    const url = new URL(request.url);
    if (url.pathname.endsWith("/audit")) {
      offsets.push(url.searchParams.get("offset")!);
      return json(
        url.searchParams.get("offset") === "0"
          ? { items: [event("foreign", foreign)], next_offset: 25 }
          : { items: [event("own")], next_offset: null },
      );
    }
    return defaults(request);
  });
  render(<DataAndAccess />);
  expect(
    await screen.findByText(/No activity concerning your data on this page/),
  ).toBeVisible();
  await userEvent.click(
    screen.getByRole("button", { name: "Next activity page" }),
  );
  expect(await screen.findByText("Account review")).toBeVisible();
  expect(offsets).toEqual(["0", "25"]);
  expect(
    screen.queryByRole("button", { name: "Next activity page" }),
  ).not.toBeInTheDocument();
});

it("withdraws only the exact accepted scope using current CAS, document and CSRF, then reads actual committed state", async () => {
  const requests: Request[] = [],
    invalid = vi.fn();
  let withdrawn = false;
  window.addEventListener(SESSION_INVALID, invalid);
  vi.stubGlobal("fetch", async (request: Request) => {
    requests.push(request);
    if (request.method === "POST") {
      withdrawn = true;
      return json({ ...agreement(), state: "withdrawn", revision: 4 });
    }
    return defaults(
      request,
      withdrawn
        ? { ...agreement(), state: "withdrawn", revision: 4 }
        : agreement(),
    );
  });
  try {
    render(<DataAndAccess />);
    const button = await screen.findByRole("button", {
      name: "Withdraw human review permission",
    });
    await userEvent.click(
      screen.getByRole("checkbox", { name: /I confirm withdrawal/ }),
    );
    await userEvent.click(button);
    expect(
      await screen.findByText(
        /Human review permission withdrawn\. Financial data/,
      ),
    ).toBeVisible();
    const mutation = requests.find((request) => request.method === "POST")!;
    const body = await mutation.json();
    expect(body).toEqual({
      action: "withdraw",
      expected_revision: 3,
      document_id: document().document_id,
      document_version: 1,
      document_digest: "d".repeat(64),
      workspace_ids: [workspace],
      fields: ["merchant", "currency"],
      start: "2026-01-01",
      end_exclusive: "2027-01-01",
      later_sources: false,
      request_id: expect.any(String),
    });
    expect(mutation.headers.get("X-CSRF-Token")).toBe("synthetic-csrf");
    expect(mutation.headers.get("X-Tenant-Id")).toBe(initial.tenant);
    expect(mutation.headers.get("X-Session-Generation")).toBe(
      initial.sessionGeneration,
    );
    expect(invalid).toHaveBeenCalled();
    expect(localStorage.length).toBe(0);
  } finally {
    window.removeEventListener(SESSION_INVALID, invalid);
  }
});

it("clears details and invalidates protected views on an uncertain withdrawal without claiming success", async () => {
  const invalid = vi.fn();
  window.addEventListener(SESSION_INVALID, invalid);
  vi.stubGlobal("fetch", async (request: Request) =>
    request.method === "POST"
      ? json({ error: { message: "private-synthetic-token" } }, 503)
      : defaults(request),
  );
  try {
    render(<DataAndAccess />);
    await screen.findByRole("button", {
      name: "Withdraw human review permission",
    });
    await userEvent.click(
      screen.getByRole("checkbox", { name: /I confirm withdrawal/ }),
    );
    await userEvent.click(
      screen.getByRole("button", { name: "Withdraw human review permission" }),
    );
    expect(await screen.findByRole("alert")).toHaveTextContent(
      "Withdrawal could not be confirmed",
    );
    expect(
      screen.queryByText(/Human review permission: Accepted/),
    ).not.toBeInTheDocument();
    expect(
      screen.queryByText(/private-synthetic-token/),
    ).not.toBeInTheDocument();
    expect(
      screen.queryByRole("button", {
        name: "Withdraw human review permission",
      }),
    ).not.toBeInTheDocument();
    expect(invalid).toHaveBeenCalled();
  } finally {
    window.removeEventListener(SESSION_INVALID, invalid);
  }
});

it.each(["tenant", "customer", "rights"])(
  "fails closed on a mismatched %s instead of displaying foreign authority",
  async (kind) => {
    vi.stubGlobal("fetch", async (request: Request) => {
      if (kind === "tenant" && request.url.endsWith("/document"))
        return json({ ...document(), tenant_id: foreign });
      if (request.url.endsWith("/authority"))
        return json({
          agreement: {
            ...agreement(),
            customer_id: kind === "customer" ? foreign : state.scope.actor,
          },
          source_rights: kind === "rights" ? { customer_id: foreign } : null,
        });
      return defaults(request);
    });
    render(<DataAndAccess />);
    expect(await screen.findByRole("alert")).toHaveTextContent(
      "Access information unavailable",
    );
    expect(
      screen.queryByText(/Human review permission: Accepted/),
    ).not.toBeInTheDocument();
  },
);

it("drops a late prior-tenant response after session generation changes", async () => {
  let release!: (value: Response) => void,
    started = false;
  const delayed = new Promise<Response>((resolve) => {
    release = resolve;
  });
  const priorAgreement = agreement();
  vi.stubGlobal("fetch", async (request: Request) => {
    if (
      request.url.endsWith("/authority") &&
      request.headers.get("X-Tenant-Id") === initial.tenant
    ) {
      started = true;
      return delayed;
    }
    return defaults(request, null);
  });
  const view = render(<DataAndAccess />);
  await waitFor(() => expect(started).toBe(true));
  state.scope = {
    ...state.scope,
    tenant: foreign,
    sessionGeneration: "b".repeat(64),
    generation: 2,
  };
  view.rerender(<DataAndAccess />);
  expect(
    await screen.findByText(/No human review agreement is recorded/),
  ).toBeVisible();
  await act(async () =>
    release(json({ agreement: priorAgreement, source_rights: null })),
  );
  expect(
    screen.queryByText(/Human review permission: Accepted/),
  ).not.toBeInTheDocument();
});

it("clears existing authority while refreshing and rejects unsafe audit pagination", async () => {
  let bad = false;
  vi.stubGlobal("fetch", async (request: Request) =>
    bad && request.url.includes("/audit")
      ? json({ items: [], next_offset: 0 })
      : defaults(request),
  );
  render(<DataAndAccess />);
  await screen.findByText("Human review permission: Accepted");
  bad = true;
  await userEvent.click(
    screen.getByRole("button", { name: "Refresh access information" }),
  );
  expect(await screen.findByRole("alert")).toBeVisible();
  expect(
    screen.queryByText("Human review permission: Accepted"),
  ).not.toBeInTheDocument();
});

it("refuses a withdrawal when the current session actor changed before obtaining CSRF", async () => {
  const mutations: Request[] = [];
  vi.stubGlobal("fetch", async (request: Request) => {
    if (request.method === "POST") mutations.push(request);
    return json({ ...session(), user: { id: foreign } });
  });
  await expect(
    withdrawAnalysis(state.scope, document(), agreement()),
  ).rejects.toThrow();
  expect(mutations).toHaveLength(0);
});

it("uses no-store for scoped authority and audit reads and suppresses backend errors", async () => {
  const requests: Request[] = [];
  vi.stubGlobal("fetch", async (request: Request) => {
    requests.push(request);
    return defaults(request);
  });
  await analysisAccess(state.scope, new AbortController().signal);
  await analysisAudit(state.scope, new AbortController().signal);
  expect(requests).toHaveLength(3);
  for (const request of requests) {
    expect(request.cache).toBe("no-store");
    expect(request.headers.get("X-Tenant-Id")).toBe(initial.tenant);
  }
});
