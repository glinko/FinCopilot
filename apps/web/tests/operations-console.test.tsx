import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import { describe, it, expect, vi } from "vitest";
import { OperationsConsole } from "@/app/operations/console";
import { IncidentPanel } from "@/app/operations/incident";
import { snapshot, submitIncident, type Queue } from "@/app/operations/client";

const id = "00000000-0000-4000-8000-000000000001";
const proof = "a".repeat(64);
const item = {
  code: "restore_review" as const,
  severity: "critical" as const,
  state: "open" as const,
  source: "failing" as const,
  revision: 4,
  proof,
  assignee_id: null,
  reassign: false,
  due_at: null,
  history: [],
};
const queue: Queue = {
  items: [item],
  can_write: true,
  responders: [{ id, me: true }],
  server_now: "2026-12-16T00:00:00Z",
};
function fixture() {
  const calls: Request[] = [];
  const scenario = {
    status: 200,
    incidents: 200,
    write: 200,
    tenant: 200,
    queue,
    generation: "one",
  };
  vi.stubGlobal("fetch", async (input: Request) => {
    const request = input instanceof Request ? input : new Request(input);
    calls.push(request);
    const url = new URL(request.url);
    const reply = (value: unknown, status = 200) =>
      Response.json(
        status === 200 ? value : { details: "do not render private response" },
        { status },
      );
    if (url.pathname === "/api/auth/session")
      return reply({
        user: { id },
        session_generation: scenario.generation,
        csrf_token: "synthetic-proof",
      });
    if (request.headers.get("X-Session-Generation") !== scenario.generation)
      return reply({}, 409);
    if (url.pathname === "/api/v1/operations/status")
      return reply(
        {
          environment: "development",
          service: "api",
          database: "ready",
          cache: "stale",
          privacy: "unknown",
          identity: "unavailable",
          worker: "unknown",
          broker: "unknown",
          process_budget_denials: "observed",
        },
        scenario.status,
      );
    if (url.pathname === "/api/v1/operations/incidents")
      return reply(
        request.method === "POST"
          ? { ...item, revision: 5, state: "acknowledged" }
          : scenario.queue,
        request.method === "POST" ? scenario.write : scenario.incidents,
      );
    if (
      url.pathname === "/api/v1/operations/tenant" &&
      url.searchParams.get("tenant_id") === id
    )
      return reply(
        {
          display_name: "Estuary",
          status: "active",
          technical_condition: "unknown",
        },
        scenario.tenant,
      );
    return reply({}, 404);
  });
  return { scenario, calls };
}
describe("System operations", () => {
  it("renders qualified readiness and distinct budget evidence without financial or repair controls", async () => {
    const { calls } = fixture();
    render(<OperationsConsole />);
    expect(screen.queryByText("Restore review")).toBeNull();
    expect(await screen.findByText("Stale")).toBeVisible();
    expect(screen.getByText("Unavailable")).toBeVisible();
    expect(screen.getAllByText("Unknown")).toHaveLength(3);
    expect(screen.getByText(/blocked at least one/)).toBeVisible();
    expect(
      screen.queryByRole("button", {
        name: /repair|export|grant|replay|restart|resolve/i,
      }),
    ).toBeNull();
    expect(
      calls.every(
        (r) => !r.headers.has("X-Tenant-Id") && !r.url.includes("/metrics"),
      ),
    ).toBe(true);
    expect(document.body.textContent).not.toContain(proof);
  });
  it("removes the previous snapshot after revocation and keeps faults separate from denial", async () => {
    const { scenario } = fixture();
    render(<OperationsConsole />);
    await screen.findByText("Restore review");
    scenario.status = 503;
    scenario.incidents = 404;
    fireEvent.click(screen.getByRole("button", { name: "Refresh status" }));
    expect(
      await screen.findByText("Incident access is unavailable."),
    ).toBeVisible();
    expect(
      screen.getByText("Service health could not be verified."),
    ).toBeVisible();
    expect(screen.queryByText("Restore review")).toBeNull();
    expect(document.body.textContent).not.toContain("private response");
  });
  it("never interprets an empty queue as proof of health", async () => {
    const { scenario } = fixture();
    scenario.status = 404;
    scenario.queue = { ...queue, items: [], can_write: false };
    render(<OperationsConsole />);
    expect(await screen.findByText(/No restore review incident/)).toBeVisible();
    expect(screen.queryByText("Ready")).toBeNull();
    expect(screen.queryByText("Usage")).toBeNull();
  });
  it("scopes tenant lookups independently and clears denied results", async () => {
    const { scenario } = fixture();
    render(<OperationsConsole />);
    fireEvent.change(await screen.findByLabelText("Organization reference"), {
      target: { value: id },
    });
    fireEvent.click(screen.getByRole("button", { name: "Check organization" }));
    expect(await screen.findByText("Estuary")).toBeVisible();
    scenario.tenant = 404;
    fireEvent.click(screen.getByRole("button", { name: "Refresh status" }));
    expect(
      await screen.findByText("Organization access is unavailable."),
    ).toBeVisible();
    expect(screen.queryByText("Estuary")).toBeNull();
    expect(screen.getByText("Restore review")).toBeVisible();
  });
  it.each([
    [409, "The incident changed"],
    [503, "Update unconfirmed"],
  ] as const)(
    "never automatically repeats a write after status %s",
    async (code, notice) => {
      const { calls, scenario } = fixture();
      scenario.write = code;
      render(<OperationsConsole />);
      fireEvent.click(
        await screen.findByRole("button", { name: "Acknowledge" }),
      );
      expect(await screen.findByRole("alert")).toHaveTextContent(notice);
      fireEvent.click(screen.getByRole("button", { name: "Refresh status" }));
      await screen.findByText("Restore review");
      const posts = calls.filter((x) => x.method === "POST");
      expect(posts).toHaveLength(1);
      expect(posts[0].headers.get("X-CSRF-Token")).toBe("synthetic-proof");
      expect(await posts[0].json()).toEqual({
        code: "restore_review",
        tenant_id: null,
        action: "acknowledge",
        expected_revision: 4,
        proof,
      });
    },
  );
  it("blocks writes after identity change and ignores tenant incidents", async () => {
    const { scenario, calls } = fixture();
    const signal = new AbortController().signal;
    const { key } = await snapshot(signal);
    scenario.generation = "other";
    await expect(
      submitIncident(signal, key, {
        tenant_id: null,
        action: "assign",
        code: "restore_review",
        expected_revision: 4,
        proof,
        assignee_id: id,
      }),
    ).rejects.toThrow("changed");
    await expect(
      submitIncident(signal, key, {
        tenant_id: id,
        action: "acknowledge",
        code: "tenant_availability",
        expected_revision: 4,
        proof,
      }),
    ).rejects.toThrow("scope");
    expect(calls.some((x) => x.method === "POST")).toBe(false);
  });

  it("accepts a single incident receipt and rechecks the queue from the server", async () => {
    const { calls } = fixture();
    render(<OperationsConsole />);
    fireEvent.click(await screen.findByRole("button", { name: "Acknowledge" }));
    await screen.findByText("Incident updated.");
    const events = calls
      .filter((x) => x.url.endsWith("/operations/incidents"))
      .map((r) => r.method);
    expect(events).toEqual(["GET", "POST", "GET"]);
  });
  it("hides responder controls on read-only grants and offers resolution only with clean evidence", () => {
    const send = vi.fn();
    const view = render(
      <IncidentPanel queue={{ ...queue, can_write: false }} send={send} />,
    );
    expect(screen.queryByRole("button")).toBeNull();
    view.rerender(
      <IncidentPanel
        queue={{ ...queue, items: [{ ...item, source: "healthy" }] }}
        send={send}
      />,
    );
    fireEvent.click(screen.getByRole("button", { name: "Resolve incident" }));
    expect(send).toHaveBeenCalledWith(
      expect.objectContaining({ action: "resolve", expected_revision: 4 }),
    );
    view.rerender(
      <IncidentPanel
        queue={{ ...queue, items: [{ ...item, state: "resolved" }] }}
        send={send}
      />,
    );
    expect(
      screen.getByRole("button", { name: "Reopen incident" }),
    ).toBeVisible();
  });
  it("discards late results from a page that lost visibility", async () => {
    fixture();
    render(<OperationsConsole />);
    await screen.findByText("Restore review");
    vi.spyOn(document, "hidden", "get").mockReturnValue(true);
    fireEvent(document, new Event("visibilitychange"));
    await waitFor(() =>
      expect(screen.queryByText("Restore review")).toBeNull(),
    );
  });
});
