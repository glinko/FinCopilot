import { act, render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, expect, it, vi } from "vitest";
import { PlatformObserver } from "@/components/platform-observer";
import { componentState, components, taskState } from "@/lib/observer";
import type { PortalData, Task } from "@/lib/portal";
import { readFileSync } from "node:fs";
import path from "node:path";
const { call } = vi.hoisted(() => ({ call: vi.fn() }));
vi.mock("@/lib/portal", () => ({ portalApi: call }));
let data: PortalData;
const task = (id: string, state = "pending", accepted = false): Task => ({
  id,
  title: `Function ${id}`,
  description: `Evidence for ${id}`,
  status: state,
  acceptance: accepted ? { accepted: true } : null,
  dependencies: [],
  tests: [],
  limitations: [],
  blockers: [],
  changes: [],
  report_summary: "",
  last_updated: null,
});
beforeEach(() => {
  vi.stubGlobal(
    "ResizeObserver",
    class {
      observe() {}
      disconnect() {}
    },
  );
  data = {
    role: "reviewer",
    actor_id: "synthetic",
    stale: false,
    release: {
      release_id: "older-review",
      source_commit: "b".repeat(40),
      released_at: "2026-12-08T00:00:00Z",
    },
    snapshot: {
      project: "Financial Copilot",
      current_phase: 2,
      checkpoint: "P2-05",
      source_commit: "a".repeat(40),
      source_content_digest: "c".repeat(64),
      generated_at: "2026-12-09T12:00:00Z",
      changes: [],
      changelog: [],
      phases: [
        {
          id: 2,
          title: "Analytics",
          description: "Financial analytics",
          outcome: "Scope-safe metrics",
          documentation: "pack",
          status: "in_progress",
          dependencies: [],
          accepted: 1,
          mandatory: null,
          progress: null,
          last_updated: null,
          tasks: [
            task("P2-25"),
            task("P2-16", "completed", true),
            task("P2-17", "in_progress"),
            task("P2-27"),
          ],
        },
        {
          id: 4,
          title: "Predictive intelligence",
          description: "Future forecasts",
          outcome: "Scenarios",
          documentation: "concept",
          status: "not_started",
          dependencies: [2],
          accepted: 0,
          mandatory: null,
          progress: null,
          last_updated: null,
          tasks: [],
        },
      ],
    },
  };
  call.mockReset();
  call.mockImplementation(async (p: string) =>
    p === "/projects"
      ? [{ id: "owned", name: "Financial Copilot" }]
      : structuredClone(data),
  );
});
it("maps every current phase 0–2 task without inventing IDs", () => {
  const expected = ["00", "01", "02"].flatMap((p) =>
    [
      ...readFileSync(
        path.resolve(
          import.meta.dirname,
          `../../../docs/implementation/phase-${p}/implementation.yaml`,
        ),
        "utf8",
      ).matchAll(/^- id: (P\d+-\d+)/gm),
    ].map((m) => m[1]),
  );
  expect([...new Set(components.flatMap((n) => n.tasks))].sort()).toEqual(
    expected.sort(),
  );
  expect(expected).toHaveLength(94);
});
it("does not promote missing or unaccepted evidence to verified completion", () => {
  const plaid = components.find((c) => c.id === "plaid")!;
  expect(componentState(plaid, null)).toBe("unknown");
  expect(taskState(task("P2-25", "completed"))).toBe("unknown");
  expect(
    componentState(
      components.find((c) => c.id === "tenancy")!,
      data,
    ),
  ).toBe("unknown");
  expect(componentState(plaid, data)).toBe("planned");
});
it("searches IDs, filters phases and inspects the matching component", async () => {
  const user = userEvent.setup();
  render(<PlatformObserver />);
  await screen.findByText("Validated roadmap snapshot");
  await user.type(
    screen.getByRole("textbox", { name: "Search components and steps" }),
    "P2-25",
  );
  const map = screen.getByRole("region", { name: /Scrollable architecture/ });
  expect(
    within(map).queryByRole("button", { name: /Canonical financial store/ }),
  ).not.toBeInTheDocument();
  await user.click(within(map).getByRole("button", { name: /Plaid Sandbox/ }));
  expect(
    within(screen.getByRole("complementary")).getByRole("heading", {
      name: "Plaid Sandbox",
    }),
  ).toBeInTheDocument();
  await user.click(screen.getByRole("button", { name: "All steps" }));
  expect(
    screen.getByRole("button", { name: /P2-25 Function P2-25/ }),
  ).toBeInTheDocument();
  await user.selectOptions(
    screen.getByRole("combobox", { name: "Filter by phase" }),
    "0",
  );
  expect(screen.getByText("No steps match these filters.")).toBeInTheDocument();
});
it("preserves future phases and separates runtime from roadmap source", async () => {
  const user = userEvent.setup();
  data.stale = true;
  render(<PlatformObserver />);
  await screen.findByText(/Snapshot is stale/);
  expect(
    screen.getByText("a".repeat(10), { selector: "code" }),
  ).toBeInTheDocument();
  expect(
    screen.getByText("b".repeat(10), { selector: "code" }),
  ).toBeInTheDocument();
  await user.click(screen.getByRole("button", { name: "All steps" }));
  await user.selectOptions(
    screen.getByRole("combobox", { name: "Filter by phase" }),
    "4",
  );
  expect(
    screen.getByText(/Future direction · no detailed published task pack/),
  ).toBeInTheDocument();
});
it("fences an in-flight result after project access invalidation", async () => {
  let complete: (data: PortalData) => void = () => {};
  call.mockImplementation((p: string) =>
    p === "/projects"
      ? Promise.resolve([{ id: "owned", name: "Financial Copilot" }])
      : new Promise((resolve) => {
          complete = resolve;
        }),
  );
  render(<PlatformObserver />);
  await waitFor(() => expect(call).toHaveBeenCalledTimes(2));
  act(() => window.dispatchEvent(new Event("portal-access-invalid")));
  await act(async () => complete(data));
  expect(screen.getByRole("alert")).toHaveTextContent("Project access changed");
  expect(screen.getByText("Awaiting verified snapshot")).toBeInTheDocument();
});
it("does not select an unrelated project", async () => {
  call.mockResolvedValue([{ id: "foreign", name: "Another project" }]);
  render(<PlatformObserver />);
  expect(await screen.findByRole("alert")).toHaveTextContent(
    "Financial Copilot project access is unavailable",
  );
  expect(call).toHaveBeenCalledTimes(1);
});
