import { act, render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, expect, it, vi } from "vitest";
import { BusinessShares } from "@/components/business-shares";
import { SESSION_VERIFIED } from "@/lib/session-events";
import { shareReference, verifiedProjection } from "@/lib/business-shares";

const f = vi.hoisted(() => ({
  get: vi.fn(),
  post: vi.fn(),
  push: vi.fn(),
  tenant: "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa",
  actor: "recipient",
}));
const scope = () => ({
  tenant: f.tenant,
  actor: f.actor,
  tenantVersion: 1,
  membershipVersion: 1,
  settingsVersion: 1,
  generation: 1,
  instance: "test",
  sessionGeneration: "a".repeat(64),
});
const controller = { getSnapshot: () => ({ status: "ready", scope: scope() }) };
vi.mock("@/components/tenant-provider", () => ({
  useTenant: () => ({ status: "ready", scope: scope(), controller }),
}));
vi.mock("@/components/workspace-provider", () => ({
  useWorkspaces: () => {
    throw new Error("Recipient must not require Owner workspaces");
  },
}));
vi.mock("@/lib/workspaces", async (original) => ({
  ...(await original<typeof import("@/lib/workspaces")>()),
  workspaceApi: () => ({ GET: f.get, POST: f.post }),
  csrfHeaders: async () => ({}),
  checkResponse: () => {
    throw new Error("unavailable");
  },
}));
vi.mock("next/navigation", () => ({ useRouter: () => ({ push: f.push }) }));
const id = "11111111-1111-4111-8111-111111111111",
  business = "22222222-2222-4222-8222-222222222222";
const row = () => ({
  id,
  business_id: business,
  amount_minor: "-9007199254740993",
  currency: "USD" as const,
  currency_exponent: 2 as const,
  date: "2026-12-08",
  merchant: "Synthetic shared merchant",
  purpose: "business" as const,
});
const ok = (data: unknown) => ({ data, response: { status: 200 } });
beforeEach(() => {
  f.get.mockReset();
  f.post.mockReset().mockResolvedValue({ response: { status: 503 } });
  f.push.mockReset();
  f.tenant = "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa";
  f.actor = "recipient";
  f.get.mockResolvedValue(ok(row()));
});

it("shows only the granted business portion without requiring Owner workspaces", async () => {
  render(<BusinessShares projectionId={id} />);
  expect(await screen.findByText("−90071992547409.93 USD")).toBeVisible();
  expect(
    screen.getByRole("heading", { name: "Synthetic shared merchant" }),
  ).toBeVisible();
  expect(
    screen.getByRole("link", {
      name: "View permitted entries for this business",
    }),
  ).toHaveAttribute("href", "/business-shares?business=" + business);
  expect(f.get).toHaveBeenCalledTimes(1);
  expect(f.get.mock.calls[0][0]).toBe(
    "/api/v1/business-projections/{projection_id}",
  );
  expect(
    screen.queryByRole("button", { name: /Save|Edit|Export|Connect/ }),
  ).not.toBeInTheDocument();
});

it("rejects extra source fields rather than rendering or retaining them", async () => {
  f.get.mockResolvedValue(
    ok({ ...row(), account_name: "private-source-sentinel" }),
  );
  render(<BusinessShares projectionId={id} />);
  expect(await screen.findByRole("alert")).toHaveTextContent("unavailable");
  expect(screen.queryByText("private-source-sentinel")).not.toBeInTheDocument();
  expect(screen.queryByRole("article")).not.toBeInTheDocument();
});

it("rechecks the grant on verified session and removes previously allowed data on denial", async () => {
  render(<BusinessShares projectionId={id} />);
  await screen.findByText("Synthetic shared merchant");
  f.get.mockResolvedValue({ response: { status: 404 } });
  act(() => window.dispatchEvent(new Event(SESSION_VERIFIED)));
  expect(await screen.findByRole("alert")).toHaveTextContent("unavailable");
  expect(
    screen.queryByText("Synthetic shared merchant"),
  ).not.toBeInTheDocument();
});

it("discards late responses after a tenant and actor change despite no tenant field in the DTO", async () => {
  let resolve: (value: unknown) => void = () => {};
  f.get.mockImplementationOnce(
    () =>
      new Promise((done) => {
        resolve = done;
      }),
  );
  const view = render(<BusinessShares projectionId={id} />);
  await waitFor(() => expect(f.get).toHaveBeenCalledOnce());
  f.actor = "other";
  f.tenant = "bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb";
  f.get.mockResolvedValue({ response: { status: 404 } });
  view.rerender(<BusinessShares projectionId={id} />);
  await screen.findByRole("alert");
  await act(async () => resolve(ok(row())));
  expect(
    screen.queryByText("Synthetic shared merchant"),
  ).not.toBeInTheDocument();
});

it("paginates only permitted business entries without a hidden total", async () => {
  f.get.mockImplementation(
    async (_path: string, options: { params: { query: { offset: number } } }) =>
      ok({
        items: options.params.query.offset ? [] : [row()],
        next_offset: options.params.query.offset ? null : 25,
      }),
  );
  const user = userEvent.setup();
  render(<BusinessShares businessId={business} />);
  await screen.findByText("Synthetic shared merchant");
  await user.click(
    screen.getByRole("button", { name: "Next permitted window" }),
  );
  expect(
    await screen.findByText("No currently permitted entries in this window."),
  ).toBeVisible();
  expect(f.get.mock.calls[1][1].params.query).toEqual({
    business_id: business,
    limit: 25,
    offset: 25,
  });
});

it("a denied summary invalidates an older successful list refresh", async () => {
  const page = { items: [row()], next_offset: null };
  const proof = "a".repeat(64);
  f.get.mockResolvedValue(ok(page));
  f.post.mockResolvedValue(
    ok({
      data: {
        status: "ready",
        reason: null,
        metric: "granted_business_expenses_v1",
        coverage: "selected_grants_only",
        items: [row()],
        totals: [
          {
            business_id: business,
            amount_minor: "9007199254740993",
            currency: "USD",
            currency_exponent: 2,
            count: 1,
          },
        ],
        groups: [],
        revision: proof,
      },
      evidence: [
        { kind: "recipient", object_id: id, scope_key: proof, revision: proof },
      ],
      scope_key: proof,
      cache_key: proof,
    }),
  );
  render(<BusinessShares businessId={business} />);
  expect(await screen.findByText("90071992547409.93 USD")).toBeVisible();
  await screen.findByRole("heading", { name: "Synthetic shared merchant" });

  let release!: (value: unknown) => void;
  f.get.mockImplementationOnce(
    () =>
      new Promise((resolve) => {
        release = resolve;
      }),
  );
  f.post.mockResolvedValue({ response: { status: 404 } });
  act(() => window.dispatchEvent(new Event("focus")));
  await waitFor(() => expect(f.get).toHaveBeenCalledTimes(2));
  await screen.findByRole("alert");
  expect(
    screen.queryByText("Synthetic shared merchant"),
  ).not.toBeInTheDocument();
  expect(screen.queryByText("90071992547409.93 USD")).not.toBeInTheDocument();

  // A second denial must not hide a transient restoration of the old list.
  f.post.mockImplementation(() => new Promise(() => {}));
  // The transport ignores its aborted signal and delivers the earlier success.
  await act(async () => release(ok(page)));
  expect(
    screen.queryByRole("article", { name: "Shared business portion" }),
  ).not.toBeInTheDocument();
  expect(screen.queryByText("90071992547409.93 USD")).not.toBeInTheDocument();
  expect(screen.getByRole("alert")).toHaveTextContent(
    "Shared entry unavailable",
  );
});

it("opens only same-site opaque references and does not read financial data on the landing page", async () => {
  const user = userEvent.setup();
  render(<BusinessShares />);
  await user.type(screen.getByLabelText("Shared entry link or reference"), id);
  await user.click(screen.getByRole("button", { name: "Open shared entry" }));
  expect(f.push).toHaveBeenCalledWith("/business-shares/" + id);
  expect(f.get).not.toHaveBeenCalled();
  expect(
    shareReference(
      "https://example.invalid/business-shares/" + id,
      "https://example.invalid",
    ),
  ).toBe(id);
  expect(() =>
    shareReference(
      "https://evil.invalid/business-shares/" + id,
      "https://example.invalid",
    ),
  ).toThrow();
  expect(() =>
    verifiedProjection({ ...row(), purpose: "personal" } as never),
  ).toThrow();
});
