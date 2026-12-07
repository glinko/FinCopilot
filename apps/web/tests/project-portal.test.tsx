// Synthetic UI transport only. Actual PostgreSQL/OIDC evidence is recorded separately.
import { act, render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, expect, it, vi } from "vitest";
import { ProjectPortal } from "@/components/project-portal";
import type { PortalData, Note, Task } from "@/lib/portal";
import { SESSION_VERIFIED } from "@/lib/session-events";
const { call } = vi.hoisted(() => ({ call: vi.fn() }));
vi.mock("@/components/session-guard", () => ({
  SignOut: () => <button>Sign out</button>,
}));
vi.mock("@/lib/portal", async (original) => {
  const actual = await original<typeof import("@/lib/portal")>();
  return { ...actual, portalApi: call };
});
let data: PortalData, notes: Note[];
beforeEach(() => {
  const tasks: Task[] = Array.from({ length: 16 }, (_, i) => ({
    id: "P0-" + String(i + 1).padStart(2, "0"),
    title: i === 6 ? "Financial Domain Model" : "Synthetic task " + (i + 1),
    description: "Customer-safe synthetic summary",
    status: i < 7 ? "completed" : "pending",
    dependencies: [],
    acceptance: i < 7 ? { accepted: true } : null,
    report_summary: "Synthetic report summary",
    tests: [],
    limitations: [],
    blockers: [],
    changes: ["CR-0001"],
    last_updated: null,
  }));
  data = {
    role: "reviewer",
    actor_id: "synthetic-actor",
    stale: false,
    release: null,
    snapshot: {
      project: "Financial Copilot",
      current_phase: 0,
      checkpoint: "P0-07",
      source_commit: "a".repeat(40),
      source_content_digest: "b".repeat(64),
      generated_at: "2026-12-03T00:00:00Z",
      phases: Array.from({ length: 9 }, (_, i) => ({
        id: i,
        title: i ? "Future phase " + i : "Foundation",
        description: "Synthetic phase description",
        outcome: "Customer outcome",
        documentation: i ? "concept" : "task_pack_ready",
        status: i ? "not_started" : "in_progress",
        dependencies: i ? [i - 1] : [],
        tasks: i ? [] : tasks,
        accepted: i ? 0 : 7,
        mandatory: i ? null : 16,
        progress: i ? null : 43.75,
        last_updated: null,
      })),
      changes: [
        {
          id: "CR-0001",
          title: "Tenant isolation",
          status: "closed",
          summary: "Foundational gate closed",
        },
      ],
      changelog: [],
    },
  };
  notes = [];
  call.mockReset();
  call.mockImplementation(async (path: string, options: RequestInit = {}) => {
    if (path === "/projects")
      return [
        { id: "project-a", name: "Authorized project A" },
        { id: "project-b", name: "Authorized project B" },
      ];
    if (path.endsWith("/progress")) return structuredClone(data);
    if (options.method === "POST" && path.endsWith("/notes")) {
      const body = JSON.parse(String(options.body));
      const note = {
        ...body,
        id: "saved-note",
        author_id: data.actor_id,
        version: 1,
        status: "new",
        created_at: "2026-12-03T00:00:00Z",
        updated_at: "2026-12-03T00:00:00Z",
        attachments: [],
      };
      notes.push(note);
      return { id: note.id, version: 1 };
    }
    if (path.includes("/notes?")) return structuredClone(notes);
    return [];
  });
});

it("renders the nine supplied phases, accepted checkpoint and separate unpublished release", async () => {
  render(<ProjectPortal />);
  await screen.findByText("43.75");
  expect(
    screen.getByText("7 of 16 mandatory tasks accepted"),
  ).toBeInTheDocument();
  expect(screen.getByText("Not published")).toBeInTheDocument();
  expect(screen.getAllByText("Future phase 8").length).toBeGreaterThan(0);
  expect(screen.getByText("P0-07", { selector: "strong" })).toBeInTheDocument();
});

it("opens the current phase checklist without inventing a percentage or independent acceptance", async () => {
  const user = userEvent.setup();
  data.snapshot.current_phase = 1;
  const phase = data.snapshot.phases[1];
  phase.status = "in_progress";
  phase.tasks = data.snapshot.phases[0].tasks.slice(0, 3).map((task, i) => ({
    ...task,
    id: "P1-0" + (i + 1),
    status: i < 2 ? "completed" : "in_progress",
    acceptance:
      i < 2
        ? { accepted: true, evidence: "implementer-verified-P1-0" + (i + 1) }
        : null,
  }));
  phase.accepted = 2;
  render(<ProjectPortal />);
  const completed = await screen.findByRole("button", { name: /P1-01/ });
  const pending = screen.getByRole("button", { name: /P1-03/ });
  expect(completed.querySelector(".pp-check-done")).not.toBeNull();
  expect(pending.querySelector(".pp-check-done")).toBeNull();
  expect(screen.queryByRole("progressbar")).toBeNull();
  expect(
    screen.getByText("2 steps completed · phase total awaits approval"),
  ).toBeInTheDocument();
  expect(
    screen.getByText(/Listed steps show the current plan/),
  ).toBeInTheDocument();
  await user.click(completed);
  expect(screen.getByText("Verified step completion")).toBeInTheDocument();
  expect(screen.queryByText("Independently accepted")).toBeNull();
  const foundation = screen.getByRole("button", { name: /00 Foundation/ });
  await user.click(foundation);
  await act(async () => window.dispatchEvent(new Event(SESSION_VERIFIED)));
  await waitFor(() =>
    expect(foundation).toHaveAttribute("aria-expanded", "true"),
  );
  expect(screen.queryByRole("button", { name: /P1-01/ })).toBeNull();
});

it("revalidates progress and notes while preserving expanded tasks, filters and drafts", async () => {
  const user = userEvent.setup();
  render(<ProjectPortal />);
  await screen.findByText("43.75");
  const task = screen.getByRole("button", {
    name: /P0-07 Financial Domain Model/,
  });
  await user.click(task);
  await user.selectOptions(screen.getByLabelText("Author"), "me");
  const input = screen.getByLabelText("Your note");
  await user.type(input, "Keep my draft");
  const before = call.mock.calls.length;
  await act(async () => window.dispatchEvent(new Event(SESSION_VERIFIED)));
  await waitFor(() =>
    expect(call.mock.calls.length).toBeGreaterThan(before + 1),
  );
  expect(screen.getByLabelText("Your note")).toBe(input);
  expect(input).toHaveValue("Keep my draft");
  expect(screen.getByLabelText("Author")).toHaveValue("me");
  expect(task).toHaveAttribute("aria-expanded", "true");
});

it("purges privileged drafts on a revalidated project-role change", async () => {
  data.role = "developer";
  render(<ProjectPortal />);
  await screen.findByText("43.75");
  await userEvent.type(screen.getByLabelText("Your note"), "Internal draft");
  data.role = "viewer";
  await act(async () => window.dispatchEvent(new Event(SESSION_VERIFIED)));
  await screen.findByText(/Your viewer role permits reading/);
  expect(screen.queryByDisplayValue("Internal draft")).toBeNull();
});

it.each(["progress", "notes"])(
  "clears protected content on a failed warm %s refresh",
  async (resource) => {
    render(<ProjectPortal />);
    await screen.findByText("43.75");
    await userEvent.type(screen.getByLabelText("Your note"), "Private draft");
    const implementation = call.getMockImplementation()!;
    call.mockImplementation(async (path: string, opts?: RequestInit) => {
      if (
        resource === "progress"
          ? path.endsWith("/progress")
          : path.includes("/notes?")
      )
        throw Error("Access cannot be verified");
      return implementation(path, opts);
    });
    await act(async () => window.dispatchEvent(new Event(SESSION_VERIFIED)));
    await waitFor(() =>
      expect(screen.queryByLabelText("Your note")).toBeNull(),
    );
    expect(screen.queryByDisplayValue("Private draft")).toBeNull();
  },
);

it("never invents a percentage or tasks for a future phase", async () => {
  const user = userEvent.setup();
  render(<ProjectPortal />);
  await screen.findByText("43.75");
  await user.click(screen.getByRole("button", { name: /01 Future phase 1/ }));
  const section = document.getElementById("phase-1")!;
  expect(
    within(section).getByText(/No approved implementation pack/),
  ).toBeInTheDocument();
  expect(section.querySelector("progress")).toBeNull();
});

it("shows reopened status and the reduced accepted progress from the snapshot", async () => {
  data.snapshot.phases[0].tasks[6].status = "reopened";
  data.snapshot.phases[0].tasks[6].acceptance = null;
  data.snapshot.phases[0].accepted = 6;
  data.snapshot.phases[0].progress = 37.5;
  render(<ProjectPortal />);
  await screen.findByText("37.5");
  const row = screen.getByRole("button", {
    name: /P0-07 Financial Domain Model reopened/,
  });
  expect(within(row).queryByText("completed")).toBeNull();
});

it("submits feedback as plain untrusted text and does not execute markup", async () => {
  const user = userEvent.setup();
  render(<ProjectPortal />);
  await screen.findByText("43.75");
  await user.type(screen.getByLabelText("Title"), "Review this idea");
  await user.type(
    screen.getByLabelText("Your note"),
    "<script>untrusted()</script>",
  );
  await user.click(screen.getByRole("button", { name: "Add note" }));
  await screen.findByRole("heading", { name: "Review this idea" });
  expect(screen.getByText("<script>untrusted()</script>")).toBeInTheDocument();
  expect(document.querySelector(".pp-note script")).toBeNull();
  expect(data.snapshot.phases[0].tasks[6].status).toBe("completed");
  const request = call.mock.calls.find(([, opts]) => opts?.method === "POST");
  expect(JSON.parse(request![1].body).kind).toBe("customer_feedback");
});

it("hides the composer for viewers and surfaces stale data explicitly", async () => {
  data.role = "viewer";
  data.stale = true;
  render(<ProjectPortal />);
  await screen.findByText(/Project data is stale/);
  expect(screen.queryByRole("button", { name: "Add note" })).toBeNull();
  expect(
    screen.getByText(/Your viewer role permits reading/),
  ).toBeInTheDocument();
});

it("clears protected project content and drafts when access is invalidated", async () => {
  const user = userEvent.setup();
  render(<ProjectPortal />);
  await screen.findByText("43.75");
  await user.type(screen.getByLabelText("Your note"), "Private draft sentinel");
  window.dispatchEvent(new Event("portal-access-invalid"));
  await waitFor(() =>
    expect(screen.queryByDisplayValue("Private draft sentinel")).toBeNull(),
  );
  expect(screen.getByRole("alert")).toHaveTextContent(/Project access changed/);
});

it("finishes loading without inventing a project grant when no project is assigned", async () => {
  call.mockResolvedValue([]);
  render(<ProjectPortal />);
  await screen.findByText(/No projects are assigned/);
  expect(screen.queryByText(/Loading your authorized projects/)).toBeNull();
  expect(screen.queryByLabelText("Your note")).toBeNull();
});
