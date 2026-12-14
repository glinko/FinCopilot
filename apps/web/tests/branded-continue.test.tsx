import { StrictMode } from "react";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, expect, it, vi } from "vitest";
import { BrandedContinue } from "@/components/branded-continue";

const mocks = vi.hoisted(() => ({ request: vi.fn(), push: vi.fn() }));
vi.mock("@/lib/verification-fetch", () => ({
  verificationFetch: mocks.request,
}));
vi.mock("next/navigation", () => ({ useRouter: () => ({ push: mocks.push }) }));
const tenant = "14000000-0000-4000-8000-000000000001";
const actor = "14000000-0000-4000-8000-000000000002";
const generation = "a".repeat(64);
const priorRequest = "14000000-0000-4000-8000-000000000003";
const brand = {
  slug: "harbor",
  revision: 1,
  policy_revision: 1,
  display_name: "Harbor",
  logo_asset: "orbit",
  logo_revision: 1,
  accent_color: "#245cbd",
  canvas_color: "#f6f8fb",
  text_color: "#16283f",
  terms_path: "/terms",
  privacy_path: "/privacy",
  support_path: "/support",
  enrollment_mode: "open_customer",
  methods: [{ method: "username_password", level: "L1", state: "verified" }],
};
const documents = {
  terms: {
    kind: "terms",
    version: 2,
    digest: "d".repeat(64),
    content: "Synthetic preview terms",
  },
  privacy: {
    kind: "privacy",
    version: 2,
    digest: "e".repeat(64),
    content: "Synthetic preview privacy",
  },
};
afterEach(() => {
  mocks.request.mockReset();
  mocks.push.mockReset();
  window.history.replaceState(null, "", "/");
});

function fixture({
  verified = true,
  member = false,
  stale = false,
  invite = false,
  pending = false,
  enrollmentState = "",
  policyRevision = 1,
  publicationRevision = 1,
  joinFailure = false,
  documentVersion = 2 as unknown,
} = {}) {
  const writes: { path: string; body: Record<string, unknown> }[] = [];
  const calls: { path: string; headers: Headers }[] = [];
  mocks.request.mockImplementation(
    async (input: RequestInfo, init?: RequestInit) => {
      const request =
        input instanceof Request
          ? input
          : new Request(new URL(String(input), window.location.origin), init);
      const path = new URL(request.url).pathname;
      calls.push({ path, headers: request.headers });
      const reply = (value: unknown, status = 200) =>
        new Response(JSON.stringify(value), {
          status,
          headers: { "Content-Type": "application/json" },
        });
      if (path === "/api/auth/entry")
        return reply({
          brand: {
            ...brand,
            revision: publicationRevision,
            policy_revision: publicationRevision,
            enrollment_mode: invite ? "invite_only" : "open_customer",
          },
          tenant: member
            ? { tenant_id: tenant, tenant_version: 1, membership_version: 1 }
            : null,
          contact_verified: verified,
          session_generation: generation,
        });
      if (path === "/api/auth/session")
        return reply({
          user: { id: actor, email: null },
          csrf_token: "c".repeat(64),
          expires_at: "2099-01-01T00:00:00Z",
          active_tenant: null,
          session_generation: stale ? "b".repeat(64) : generation,
        });
      if (path.endsWith("/documents"))
        return reply({
          terms: { ...documents.terms, version: documentVersion },
          privacy: { ...documents.privacy, version: documentVersion },
        });
      if (path.endsWith("/status"))
        return reply(
          pending || enrollmentState
            ? {
                request_id: priorRequest,
                revision: 7,
                policy_revision: policyRevision,
                state: enrollmentState || "pending",
                workspace_id: null,
              }
            : null,
        );
      if (request.method === "POST") {
        const body = await request.json();
        writes.push({ path, body });
        if (joinFailure && path.endsWith("/join")) return reply({}, 409);
        if (path === "/api/auth/tenant")
          return reply({
            user: { id: actor, email: null },
            session_generation: "f".repeat(64),
            active_tenant: {
              tenant_id: tenant,
              tenant_version: 1,
              membership_version: 1,
            },
          });
        return reply({ state: "completed" });
      }
      return reply({}, 404);
    },
  );
  return { writes, calls };
}

it("does not join on GET or without explicit terms confirmation; status is generation-bound", async () => {
  const { writes, calls } = fixture();
  render(<BrandedContinue slug="harbor" />);
  const join = await screen.findByRole("button", { name: "Join organization" });
  expect(join).toBeDisabled();
  expect(writes).toHaveLength(0);
  expect(
    calls
      .find((c) => c.path.endsWith("/status"))
      ?.headers.get("X-Session-Generation"),
  ).toBe(generation);
  fireEvent.click(screen.getByRole("checkbox"));
  fireEvent.click(join);
  await waitFor(() => expect(writes).toHaveLength(1));
  expect(writes[0].path).toBe("/api/v1/customer-enrollment/join");
  expect(writes[0].body).toMatchObject({
    confirmed: true,
    terms: { kind: "terms", version: 2, digest: documents.terms.digest },
    privacy: { kind: "privacy", version: 2, digest: documents.privacy.digest },
  });
  expect(writes[0].body).not.toHaveProperty("tenant_id");
});

it("fresh unverified contact offers verification and never requests joining", async () => {
  const { writes, calls } = fixture({ verified: false });
  render(<BrandedContinue slug="harbor" />);
  expect(
    await screen.findByRole("link", { name: "Email verification" }),
  ).toHaveAttribute("href", "/t/harbor/verify");
  expect(writes).toHaveLength(0);
  expect(calls.some((c) => c.path.endsWith("/status"))).toBe(false);
});

it.each([1, 3, true, "2"])(
  "noncurrent or malformed document version %s cannot authorize joining",
  async (documentVersion) => {
    const { writes } = fixture({ documentVersion });
    render(<BrandedContinue slug="harbor" />);
    await screen.findByText(/We couldn’t verify this entry/);
    expect(
      screen.queryByRole("button", { name: "Join organization" }),
    ).not.toBeInTheDocument();
    expect(screen.queryByRole("checkbox")).not.toBeInTheDocument();
    expect(writes).toHaveLength(0);
  },
);

it("a stale browser generation cannot join", async () => {
  const { writes } = fixture({ stale: true });
  render(<BrandedContinue slug="harbor" />);
  const join = await screen.findByRole("button", { name: "Join organization" });
  fireEvent.click(screen.getByRole("checkbox"));
  fireEvent.click(join);
  await screen.findByRole("alert");
  expect(writes).toHaveLength(0);
});

it("existing membership is selected only after a deliberate action", async () => {
  const { writes } = fixture({ member: true });
  render(<BrandedContinue slug="harbor" />);
  const button = await screen.findByRole("button", {
    name: "Continue to Today",
  });
  expect(writes).toHaveLength(0);
  fireEvent.click(button);
  await waitFor(() => expect(mocks.push).toHaveBeenCalledWith("/today"));
  expect(writes).toHaveLength(1);
  expect(writes[0]).toMatchObject({
    path: "/api/auth/tenant",
    body: { tenant_id: tenant, session_generation: generation },
  });
});

it("an invitation stays in memory through effect replay and is never sent by GET", async () => {
  const token = "9".repeat(64);
  window.history.replaceState(null, "", "/join/harbor#invitation=" + token);
  const { writes, calls } = fixture({ invite: true });
  render(
    <StrictMode>
      <BrandedContinue slug="harbor" />
    </StrictMode>,
  );
  const join = await screen.findByRole("button", { name: "Join organization" });
  expect(window.location.hash).toBe("");
  expect(writes).toHaveLength(0);
  expect(calls.every((c) => !c.path.includes(token))).toBe(true);
  fireEvent.click(screen.getByRole("checkbox"));
  fireEvent.click(join);
  await waitFor(() => expect(writes).toHaveLength(1));
  expect(writes[0].body.invitation_token).toBe(token);
});

it("waiting for approval has a reachable refresh and no automatic retry", async () => {
  const { writes } = fixture({ pending: true });
  render(<BrandedContinue slug="harbor" />);
  expect(
    await screen.findByText(
      "Your request is waiting for organization approval.",
    ),
  ).toBeInTheDocument();
  expect(screen.getByRole("button", { name: "Refresh access" })).toBeEnabled();
  expect(
    screen.queryByRole("button", { name: "Join organization" }),
  ).not.toBeInTheDocument();
  expect(writes).toHaveLength(0);
});

it.each(["expired", "rejected"])(
  "%s requests renew only after current confirmation with a fresh id and prior CAS",
  async (enrollmentState) => {
    const { writes } = fixture({ enrollmentState });
    render(<BrandedContinue slug="harbor" />);
    const renew = await screen.findByRole("button", {
      name: "Submit a new request",
    });
    expect(renew).toBeDisabled();
    expect(writes).toHaveLength(0);
    fireEvent.click(screen.getByRole("checkbox"));
    fireEvent.click(renew);
    await waitFor(() => expect(writes).toHaveLength(1));
    expect(writes[0].body).toMatchObject({
      expected_revision: 7,
      confirmed: true,
      terms: { digest: documents.terms.digest },
      privacy: { digest: documents.privacy.digest },
    });
    expect(writes[0].body.request_id).not.toBe(priorRequest);
    expect(writes[0].body.request_id).toMatch(/^[a-f0-9-]{36}$/);
  },
);

it.each(["pending", "approved"])(
  "a %s request from a previous publication offers explicit renewal",
  async (enrollmentState) => {
    const { writes } = fixture({ enrollmentState, publicationRevision: 2 });
    render(<BrandedContinue slug="harbor" />);
    const renew = await screen.findByRole("button", {
      name: "Submit a new request",
    });
    expect(
      screen.getByText(/previous request is no longer current/),
    ).toBeInTheDocument();
    expect(writes).toHaveLength(0);
    fireEvent.click(screen.getByRole("checkbox"));
    fireEvent.click(renew);
    await waitFor(() => expect(writes).toHaveLength(1));
    expect(writes[0].body.expected_revision).toBe(7);
    expect(writes[0].body.request_id).not.toBe(priorRequest);
  },
);

it("an uncertain renewal keeps its id across manual refresh/reconfirmation without automatic retry", async () => {
  const { writes } = fixture({ enrollmentState: "expired", joinFailure: true });
  render(<BrandedContinue slug="harbor" />);
  const renew = await screen.findByRole("button", {
    name: "Submit a new request",
  });
  fireEvent.click(screen.getByRole("checkbox"));
  fireEvent.click(renew);
  await screen.findByRole("alert");
  expect(writes).toHaveLength(1);
  fireEvent.click(screen.getByRole("button", { name: "Refresh access" }));
  const retry = await screen.findByRole("button", {
    name: "Submit a new request",
  });
  expect(retry).toBeDisabled();
  expect(writes).toHaveLength(1);
  fireEvent.click(screen.getByRole("checkbox"));
  fireEvent.click(retry);
  await waitFor(() => expect(writes).toHaveLength(2));
  expect(writes[1].body).toEqual(writes[0].body);
});

it("current approval continues the same request rather than inventing a new approval", async () => {
  const { writes } = fixture({ enrollmentState: "approved" });
  render(<BrandedContinue slug="harbor" />);
  const join = await screen.findByRole("button", { name: "Join organization" });
  fireEvent.click(screen.getByRole("checkbox"));
  fireEvent.click(join);
  await waitFor(() => expect(writes).toHaveLength(1));
  expect(writes[0].body).toMatchObject({
    request_id: priorRequest,
    expected_revision: 7,
  });
});

it.each(["revoked", "completed", "joining"])(
  "%s cannot be revived by a new publication or a loaded invitation",
  async (enrollmentState) => {
    window.history.replaceState(
      null,
      "",
      "/join/harbor#invitation=" + "9".repeat(64),
    );
    const { writes } = fixture({
      enrollmentState,
      publicationRevision: 2,
      invite: true,
    });
    render(<BrandedContinue slug="harbor" />);
    await screen.findByRole("heading", { name: "Harbor" });
    expect(screen.queryByRole("checkbox")).not.toBeInTheDocument();
    expect(
      screen.queryByRole("button", { name: "Submit a new request" }),
    ).not.toBeInTheDocument();
    expect(writes).toHaveLength(0);
  },
);
