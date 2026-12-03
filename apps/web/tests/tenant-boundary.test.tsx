import { useState } from "react";
import { act, render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { expect, it, vi } from "vitest";
import {
  TenantBoundary,
  TenantProvider,
  TenantSelector,
  TenantWorkspaceGate,
  useTenant,
} from "@/components/tenant-provider";
import { SessionGuard } from "@/components/session-guard";
import { TenantController } from "@/lib/tenant-controller";
import { A, B, gateway } from "./tenant-fixtures";

function PrivateDraft() {
  const [value, setValue] = useState("");
  const { scope } = useTenant();
  return (
    <>
      <label>
        Scoped draft
        <input value={value} onChange={(e) => setValue(e.target.value)} />
      </label>
      <p>Content for {scope!.tenant}</p>
    </>
  );
}
it("unmounts drafts and prior content when tenant/generation changes", async () => {
  const controller = new TenantController(gateway());
  render(
    <TenantProvider controller={controller}>
      <TenantSelector />
      <TenantBoundary>
        <PrivateDraft />
      </TenantBoundary>
    </TenantProvider>,
  );
  await screen.findByRole("option", { name: A.display_name });
  await userEvent.selectOptions(screen.getByRole("combobox"), A.id);
  await userEvent.type(
    await screen.findByLabelText("Scoped draft"),
    "synthetic prior draft",
  );
  await userEvent.selectOptions(screen.getByRole("combobox"), B.id);
  expect(await screen.findByLabelText("Scoped draft")).toHaveValue("");
  expect(screen.queryByText(`Content for ${A.id}`)).not.toBeInTheDocument();
  const wrapper = screen
    .getByLabelText("Scoped draft")
    .closest(".tenant-theme")!;
  expect(wrapper).toHaveStyle({ "--blue": "#7a3f18" });
  act(() => controller.clear());
  expect(screen.queryByLabelText("Scoped draft")).not.toBeInTheDocument();
  expect(wrapper.getAttribute("style")).not.toContain("#7a3f18");
  expect(localStorage.length).toBe(0);
});
it("never mounts legacy workspace actions even if feature metadata is true", async () => {
  const effect = vi.fn();
  function Forbidden() {
    effect();
    return <p>Forbidden form</p>;
  }
  const controller = new TenantController(gateway());
  render(
    <TenantProvider controller={controller}>
      <TenantSelector />
      <TenantBoundary>
        <TenantWorkspaceGate>
          <Forbidden />
        </TenantWorkspaceGate>
      </TenantBoundary>
    </TenantProvider>,
  );
  await screen.findByRole("option", { name: A.display_name });
  await userEvent.selectOptions(screen.getByRole("combobox"), A.id);
  await screen.findByRole("heading", { name: "Workspaces unavailable" });
  expect(
    controller.getSnapshot().configuration?.features.workspace_management,
  ).toBe(true);
  expect(effect).not.toHaveBeenCalled();
});
it("clears mounted content on session re-verification instead of retaining hidden drafts", async () => {
  let resolve!: (response: Response) => void;
  let slow = false;
  vi.stubGlobal("fetch", () =>
    slow
      ? new Promise<Response>((done) => {
          resolve = done;
        })
      : Promise.resolve(new Response("{}", { status: 200 })),
  );
  function Draft() {
    const [v, set] = useState("");
    return (
      <input
        aria-label="Session draft"
        value={v}
        onChange={(e) => set(e.target.value)}
      />
    );
  }
  render(
    <SessionGuard clearOnUnverified>
      <Draft />
    </SessionGuard>,
  );
  await userEvent.type(
    await screen.findByLabelText("Session draft"),
    "synthetic",
  );
  slow = true;
  act(() => window.dispatchEvent(new Event("focus")));
  expect(screen.queryByLabelText("Session draft")).not.toBeInTheDocument();
  await act(async () => resolve(new Response("{}", { status: 200 })));
  expect(await screen.findByLabelText("Session draft")).toHaveValue("");
});
