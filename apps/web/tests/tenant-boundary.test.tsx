import { useState } from "react";
import { act, render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, expect, it, vi } from "vitest";
import {
  TenantBoundary,
  TenantProvider,
  TenantSelector,
  TenantWorkspaceGate,
  useTenant,
} from "@/components/tenant-provider";
import { SessionGuard } from "@/components/session-guard";
import { TenantController } from "@/lib/tenant-controller";
import { A, B, ACTOR, deferred, gateway } from "./tenant-fixtures";
import { SESSION_INVALID, SESSION_RECHECK } from "@/lib/session-events";

afterEach(() => vi.useRealTimers());
const session = (actor = ACTOR) =>
  new Response(
    JSON.stringify({
      user: { id: actor },
      session_generation: "a".repeat(64),
      active_tenant: null,
    }),
    { status: 200 },
  );
function SessionDraft() {
  const [value, setValue] = useState("");
  return (
    <input
      aria-label="Session draft"
      value={value}
      onChange={(e) => setValue(e.target.value)}
    />
  );
}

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
it("preserves the same DOM and draft during healthy focus and pageshow verification", async () => {
  const late = deferred<Response>();
  const fetcher = vi
    .fn()
    .mockResolvedValueOnce(session())
    .mockReturnValueOnce(late.promise)
    .mockImplementation(async () => session());
  vi.stubGlobal("fetch", fetcher);
  render(
    <SessionGuard clearOnUnverified>
      <SessionDraft />
    </SessionGuard>,
  );
  const input = await screen.findByLabelText("Session draft");
  await userEvent.type(input, "synthetic draft");
  act(() => window.dispatchEvent(new Event("focus")));
  expect(screen.getByLabelText("Session draft")).toBe(input);
  expect(input).toHaveValue("synthetic draft");
  await act(async () => late.resolve(session()));
  await act(async () => window.dispatchEvent(new Event("pageshow")));
  await act(async () => window.dispatchEvent(new Event("focus")));
  expect(screen.getByLabelText("Session draft")).toBe(input);
  expect(input).toHaveValue("synthetic draft");
});

it("purges drafts when a verified response changes principal", async () => {
  let actor = ACTOR;
  vi.stubGlobal("fetch", async () => session(actor));
  render(
    <SessionGuard clearOnUnverified>
      <SessionDraft />
    </SessionGuard>,
  );
  const input = await screen.findByLabelText("Session draft");
  await userEvent.type(input, "old principal");
  actor = "22222222-2222-4222-8222-222222222222";
  await act(async () => window.dispatchEvent(new Event("focus")));
  expect(screen.getByLabelText("Session draft")).not.toBe(input);
  expect(screen.getByLabelText("Session draft")).toHaveValue("");
});

it.each(["denied", "malformed", "network"])(
  "purges protected content on %s verification",
  async (failure) => {
    const fetcher = vi
      .fn()
      .mockResolvedValueOnce(session())
      .mockImplementation(async () => {
        if (failure === "network") throw Error("offline");
        return new Response("{}", { status: failure === "denied" ? 403 : 200 });
      });
    vi.stubGlobal("fetch", fetcher);
    render(
      <SessionGuard clearOnUnverified>
        <SessionDraft />
      </SessionGuard>,
    );
    await screen.findByLabelText("Session draft");
    await act(async () => window.dispatchEvent(new Event("focus")));
    expect(screen.queryByLabelText("Session draft")).toBeNull();
    expect(screen.getByText("Verifying your session")).toBeInTheDocument();
  },
);

it.each(["timeout", "logout"])(
  "cannot restore a draft from a late response after %s",
  async (reason) => {
    const late = deferred<Response>();
    vi.stubGlobal(
      "fetch",
      vi.fn().mockResolvedValueOnce(session()).mockReturnValue(late.promise),
    );
    render(
      <SessionGuard clearOnUnverified>
        <SessionDraft />
      </SessionGuard>,
    );
    await userEvent.type(
      await screen.findByLabelText("Session draft"),
      "private",
    );
    vi.useFakeTimers();
    act(() => window.dispatchEvent(new Event("focus")));
    if (reason === "timeout")
      await act(async () => vi.advanceTimersByTimeAsync(4001));
    else act(() => window.dispatchEvent(new Event(SESSION_INVALID)));
    expect(screen.queryByLabelText("Session draft")).toBeNull();
    await act(async () => late.resolve(session()));
    expect(screen.queryByLabelText("Session draft")).toBeNull();
  },
);

it("recovers after an explicit recheck only when a fresh server response verifies the session", async () => {
  const fresh = deferred<Response>();
  const fetcher = vi
    .fn()
    .mockResolvedValueOnce(session())
    .mockReturnValueOnce(fresh.promise);
  vi.stubGlobal("fetch", fetcher);
  render(
    <SessionGuard clearOnUnverified>
      <SessionDraft />
    </SessionGuard>,
  );
  const before = await screen.findByLabelText("Session draft");
  await userEvent.type(before, "membership draft before change");
  act(() => window.dispatchEvent(new Event(SESSION_INVALID)));
  expect(screen.queryByLabelText("Session draft")).not.toBeInTheDocument();
  expect(fetcher).toHaveBeenCalledTimes(1);

  act(() => window.dispatchEvent(new Event(SESSION_RECHECK)));
  await waitFor(() => expect(fetcher).toHaveBeenCalledTimes(2));
  expect(fetcher.mock.calls[1][0]).toBe("/api/auth/session");
  expect(fetcher.mock.calls[1][1]).toMatchObject({ cache: "no-store" });
  expect(screen.queryByLabelText("Session draft")).not.toBeInTheDocument();
  expect(screen.getByText("Verifying your session")).toBeVisible();
  await act(async () => fresh.resolve(session()));
  const after = await screen.findByLabelText("Session draft");
  expect(after).not.toBe(before);
  expect(after).toHaveValue("");
});

it("an explicit recheck aborts prior verification and a stale response cannot unmask protected content", async () => {
  const prior = deferred<Response>(),
    fresh = deferred<Response>();
  const fetcher = vi
    .fn()
    .mockResolvedValueOnce(session())
    .mockReturnValueOnce(prior.promise)
    .mockReturnValueOnce(fresh.promise);
  vi.stubGlobal("fetch", fetcher);
  const { unmount } = render(
    <SessionGuard clearOnUnverified>
      <SessionDraft />
    </SessionGuard>,
  );
  await screen.findByLabelText("Session draft");
  act(() => window.dispatchEvent(new Event("focus")));
  await waitFor(() => expect(fetcher).toHaveBeenCalledTimes(2));
  const priorSignal = fetcher.mock.calls[1][1].signal as AbortSignal;
  act(() => window.dispatchEvent(new Event(SESSION_RECHECK)));
  await waitFor(() => expect(fetcher).toHaveBeenCalledTimes(3));
  expect(priorSignal.aborted).toBe(true);
  await act(async () => prior.resolve(session()));
  expect(screen.queryByLabelText("Session draft")).not.toBeInTheDocument();
  expect(screen.getByText("Verifying your session")).toBeVisible();
  await act(async () => fresh.resolve(session()));
  expect(await screen.findByLabelText("Session draft")).toHaveValue("");
  unmount();
  act(() => window.dispatchEvent(new Event(SESSION_RECHECK)));
  expect(fetcher).toHaveBeenCalledTimes(3);
});
