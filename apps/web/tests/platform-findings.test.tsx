import { fireEvent, render, screen } from "@testing-library/react";
import { expect, it, vi } from "vitest";
import type { IncidentQueue } from "@/app/platform/client";
import { Findings } from "@/app/platform/findings";

const tenant = "10000000-0000-4000-8000-000000000001";
const self = "20000000-0000-4000-8000-000000000002";
const colleague = "30000000-0000-4000-8000-000000000003";
const base = {
  tenant_id: tenant,
  code: "tenant_availability" as const,
  expected_revision: 8,
  proof: "a".repeat(64),
};
const due = "2026-12-17T00:30:00.000Z";
type Finding = IncidentQueue["items"][number];
function queue(changes: Partial<Finding> = {}): IncidentQueue {
  return {
    server_now: "2026-12-16T23:30:00.000Z",
    can_write: true,
    responders: [
      { id: self, me: true },
      { id: colleague, me: false },
    ],
    items: [
      {
        code: base.code,
        revision: base.expected_revision,
        proof: base.proof,
        source: "failing",
        severity: "warning",
        state: "open",
        assignee_id: null,
        reassign: false,
        due_at: null,
        history: [],
        ...changes,
      },
    ],
  };
}
function show(initial: IncidentQueue | "denied" = queue()) {
  const handlers = { submit: vi.fn(), refresh: vi.fn(), tenant };
  const view = (value: IncidentQueue | "denied") => (
    <Findings queue={value} {...handlers} />
  );
  const { rerender } = render(view(initial));
  return {
    ...handlers,
    update: (value: IncidentQueue | "denied") => rerender(view(value)),
  };
}
function button(name: string) {
  return screen.getByRole("button", { name });
}
it("clears prior facts and controls when authority is lost, leaving only a fresh read", () => {
  const { refresh, submit, update } = show(
    queue({ assignee_id: self, due_at: due }),
  );
  expect(screen.getByText("Assigned to you")).toBeVisible();
  update("denied");
  expect(screen.getByText(/A separate incident grant/)).toBeVisible();
  expect(screen.queryByText("Assigned to you")).toBeNull();
  expect(screen.queryByText(/Remind at/)).toBeNull();
  expect(screen.getAllByRole("button")).toHaveLength(1);
  fireEvent.click(button("Check again"));
  expect(refresh).toHaveBeenCalledOnce();
  expect(submit).not.toHaveBeenCalled();
});
it("distinguishes a verified empty queue from a read-only finding with no responders", () => {
  const { update } = show({ ...queue(), items: [] });
  expect(screen.getByText(/No current availability issue/)).toBeVisible();
  update({ ...queue({ reassign: true }), can_write: false, responders: [] });
  expect(screen.getByText("Reassignment required")).toBeVisible();
  expect(screen.getAllByRole("button")).toEqual([button("Check again")]);
  expect(screen.queryByLabelText("Team note")).toBeNull();
});
it("keeps critical findings visible despite a personal reminder and blocks new deferrals", () => {
  show(queue({ severity: "critical", due_at: due }));
  expect(screen.getByText("Critical")).toBeVisible();
  expect(screen.getByText(/shared queue/)).toBeVisible();
  expect(screen.queryByText(/Remind at/)).toBeNull();
  expect(screen.queryByText("Personal reminder")).toBeNull();
  expect(screen.queryByRole("button", { name: /remind/i })).toBeNull();
});
it("starts work only after the server confirms assignment and uses its new revision and proof", () => {
  const { submit, update } = show();
  fireEvent.click(button("Assign to me"));
  expect(submit).toHaveBeenCalledWith({
    ...base,
    action: "assign",
    assignee_id: self,
  });
  expect(screen.queryByText("Start work")).toBeNull();
  const proof = "b".repeat(64);
  update(queue({ revision: 9, proof, assignee_id: self }));
  fireEvent.click(button("Start work"));
  expect(submit).toHaveBeenLastCalledWith({
    ...base,
    action: "start",
    proof,
    expected_revision: 9,
  });
  update(queue({ assignee_id: self, state: "in_progress" }));
  expect(screen.getByText("In progress")).toBeVisible();
  expect(screen.queryByText("Start work")).toBeNull();
  expect(button("Resolve")).toBeDisabled();
});
it("limits assignment and notes to the supplied roster and fixed vocabulary", () => {
  const { submit } = show();
  fireEvent.change(screen.getByLabelText(/Eligible responder/), {
    target: { value: colleague },
  });
  fireEvent.click(button("Assign"));
  expect(submit).toHaveBeenCalledWith({
    ...base,
    action: "assign",
    assignee_id: colleague,
  });
  fireEvent.change(screen.getByLabelText(/Team note/), {
    target: { value: "investigating" },
  });
  fireEvent.click(button("Add note"));
  expect(submit).toHaveBeenLastCalledWith({
    ...base,
    action: "note",
    note: "investigating",
  });
});
it("computes reminder presets from the server clock across UTC midnight and supports edits and cancellation", () => {
  const { submit, update } = show();
  fireEvent.click(button("Remind in one hour"));
  expect(submit).toHaveBeenCalledWith({
    ...base,
    action: "remind",
    due_at: due,
  });
  update(queue({ due_at: due }));
  expect(
    screen.getByText(/Remind at 2026-12-17 00:30 UTC.*visible to the team/),
  ).toBeVisible();
  fireEvent.click(button("Remind tomorrow"));
  expect(submit).toHaveBeenLastCalledWith({
    ...base,
    action: "remind",
    due_at: "2026-12-17T23:30:00.000Z",
  });
  fireEvent.change(screen.getByLabelText("Reminder time (UTC)"), {
    target: { value: "2026-12-22T14:05" },
  });
  fireEvent.click(button("Change reminder"));
  expect(submit).toHaveBeenLastCalledWith({
    ...base,
    action: "remind",
    due_at: "2026-12-22T14:05:00.000Z",
  });
  fireEvent.click(button("Cancel reminder"));
  expect(submit).toHaveBeenLastCalledWith({ ...base, action: "cancel" });
});
it("requires current positive health before resolution and shows a later recurrence", () => {
  const { submit, update } = show(queue({ source: "unknown" }));
  expect(button("Resolve")).toBeDisabled();
  fireEvent.click(button("Resolve"));
  expect(submit).not.toHaveBeenCalled();
  update(queue({ source: "healthy", assignee_id: self }));
  fireEvent.click(button("Resolve"));
  expect(submit).toHaveBeenCalledWith({ ...base, action: "resolve" });
  expect(screen.queryByText("Resolved")).toBeNull();
  update(queue({ source: "healthy", state: "resolved", due_at: due }));
  expect(screen.getByText("Resolved")).toBeVisible();
  expect(screen.getAllByRole("button")).toEqual([button("Check again")]);
  expect(screen.queryByText(/Remind at/)).toBeNull();
  update(queue({ severity: "critical" }));
  expect(screen.getByText("Needs attention")).toBeVisible();
  expect(screen.queryByText("Resolved")).toBeNull();
});
