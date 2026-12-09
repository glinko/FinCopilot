import { act, render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import { PresentationSettings } from "@/components/presentation-settings";
import {
  changePresentation,
  presentationGateway,
  presentationLabel,
  validatePreference,
  type PresentationDraft,
  type PresentationPreference,
} from "@/lib/presentation";
import { SESSION_INVALID, SESSION_VERIFIED } from "@/lib/session-events";

const principal = "11111111-1111-4111-8111-111111111111";
const state: PresentationPreference = {
  principal_id: principal,
  choice: null,
  revision: 0,
  updated_at: null,
  default_mode: "CLASSIC",
  effective_mode: "CLASSIC",
  modern_available: false,
  fallback_reason: null,
  rollout_revision: 1,
  contract_version: "presentation-v1",
};
const draft = (): PresentationDraft => ({
  dirty: () => false,
  decide: async () => "cancel",
  save: async () => true,
  discard: vi.fn(),
});
const response = (data: unknown, status = 200) =>
  new Response(JSON.stringify(data), {
    status,
    headers: { "Content-Type": "application/json" },
  });

describe("presentation contract", () => {
  it("rejects a financial revision changed while a draft was saved", async () => {
    const view = {
      authorityKey: "a",
      dataRevision: "1",
      href: "/review",
      data: null,
    };
    let revision = "1";
    const pending = draft();
    pending.dirty = () => true;
    pending.decide = async () => "save";
    pending.save = async () => {
      revision = "2";
      return true;
    };
    const persist = vi.fn();
    expect(
      await changePresentation(
        view,
        () => ({ authorityKey: "a", dataRevision: revision }),
        pending,
        persist,
      ),
    ).toBeNull();
    expect(persist).not.toHaveBeenCalled();
  });
  it("preserves exact shared DTO, deep link, period and currency without financial calculation", async () => {
    const data = {
      amount_minor: "9007199254740993",
      currency: "USD",
      currency_exponent: 2,
      id: "canonical",
      revision: 7,
    };
    const view = {
      authorityKey: "tenant/principal/source/consent-r2",
      dataRevision: "7",
      href: "/transactions/canonical?period=2026-12&currency=USD#details",
      data,
    };
    const result = await changePresentation(
      view,
      () => view,
      draft(),
      async () => state,
    );
    expect(result?.view).toBe(view);
    expect(result?.view.data).toBe(data);
    expect(presentationLabel("today", "MODERN")).toBe("Present");
    expect(presentationLabel("transactions", "MODERN")).toBe("Past");
  });
  it("cancels switching and preserves a dirty draft", async () => {
    const persist = vi.fn();
    const pending = draft();
    pending.dirty = () => true;
    expect(
      await changePresentation(
        { authorityKey: "a", dataRevision: "1", href: "/review", data: null },
        () => ({ authorityKey: "a", dataRevision: "1" }),
        pending,
        persist,
      ),
    ).toBeNull();
    expect(persist).not.toHaveBeenCalled();
    expect(pending.discard).not.toHaveBeenCalled();
  });
  it("does not switch on failed draft save or revoked authority", async () => {
    const persist = vi.fn();
    const pending = draft();
    pending.dirty = () => true;
    pending.decide = async () => "save";
    pending.save = async () => false;
    const view = {
      authorityKey: "a",
      dataRevision: "1",
      href: "/review",
      data: null,
    };
    expect(
      await changePresentation(view, () => view, pending, persist),
    ).toBeNull();
    expect(
      await changePresentation(view, () => null, draft(), persist),
    ).toBeNull();
    expect(persist).not.toHaveBeenCalled();
  });
  it("saves or discards before switching and rechecks authority after a late write", async () => {
    let key: string | null = "a";
    const pending = draft();
    pending.dirty = () => true;
    pending.decide = async () => "discard";
    const persist = vi.fn(async () => {
      key = null;
      return state;
    });
    expect(
      await changePresentation(
        { authorityKey: "a", dataRevision: "1", href: "/future", data: null },
        () => (key ? { authorityKey: key, dataRevision: "1" } : null),
        pending,
        persist,
      ),
    ).toBeNull();
    expect(pending.discard).toHaveBeenCalledOnce();
    expect(persist).toHaveBeenCalledOnce();
  });
  it("rejects foreign principals and inconsistent unavailable values", () => {
    expect(() => validatePreference(state, "foreign")).toThrow();
    expect(() =>
      validatePreference({ ...state, effective_mode: "MODERN" }, principal),
    ).toThrow();
    expect(
      validatePreference(
        { ...state, choice: "MODERN", fallback_reason: "modern_unavailable" },
        principal,
      ).choice,
    ).toBe("MODERN");
  });
  it("uses generated authenticated routes with CSRF, CAS and principal binding", async () => {
    const identity = {
      user: { id: principal },
      session_generation: "a".repeat(64),
      active_tenant: null,
      csrf_token: "b".repeat(64),
    };
    const next = {
      ...state,
      choice: "CLASSIC",
      revision: 1,
      updated_at: "2026-12-09T00:00:00Z",
    };
    const fetcher = vi
      .fn()
      .mockResolvedValueOnce(response(identity))
      .mockResolvedValueOnce(response(next));
    vi.stubGlobal("fetch", fetcher);
    expect(
      (
        await presentationGateway.write(
          state,
          "CLASSIC",
          new AbortController().signal,
        )
      ).revision,
    ).toBe(1);
    const request = fetcher.mock.calls[1][0] as Request;
    expect(request.method).toBe("PATCH");
    expect(request.headers.get("X-Preference-Principal")).toBe(principal);
    expect(request.headers.get("X-CSRF-Token")).toBe(identity.csrf_token);
    expect(await request.json()).toEqual({
      choice: "CLASSIC",
      expected_revision: 0,
    });
  });
});

describe("presentation settings", () => {
  it("requires reload when another device changes the revision during editing", async () => {
    const read = vi
      .fn()
      .mockResolvedValueOnce(state)
      .mockResolvedValue({
        ...state,
        revision: 1,
        choice: "CLASSIC",
        updated_at: "2026-12-09T00:00:00Z",
      });
    const write = vi.fn();
    render(<PresentationSettings gateway={{ read, write }} />);
    await userEvent.selectOptions(
      await screen.findByLabelText("Preferred presentation"),
      "CLASSIC",
    );
    await act(async () => {
      window.dispatchEvent(new Event(SESSION_VERIFIED));
    });
    expect(
      await screen.findByText(
        "Presentation changed on the server. Reload before saving your draft.",
      ),
    ).toBeVisible();
    expect(
      screen.getByRole("button", { name: "Save presentation" }),
    ).toBeDisabled();
    expect(write).not.toHaveBeenCalled();
  });
  it("shows honest availability and saves only after confirmation", async () => {
    const write = vi.fn(async () => ({
      ...state,
      choice: "CLASSIC" as const,
      revision: 1,
      updated_at: "2026-12-09T00:00:00Z",
    }));
    render(
      <PresentationSettings gateway={{ read: async () => state, write }} />,
    );
    const control = await screen.findByLabelText("Preferred presentation");
    expect(screen.getByRole("option", { name: /MODERN/ })).toBeDisabled();
    await userEvent.selectOptions(control, "CLASSIC");
    expect(write).not.toHaveBeenCalled();
    await userEvent.click(
      screen.getByRole("button", { name: "Save presentation" }),
    );
    expect(
      await screen.findByText("Presentation preference saved."),
    ).toBeVisible();
    expect(write).toHaveBeenCalledWith(
      state,
      "CLASSIC",
      expect.any(AbortSignal),
    );
  });
  it("unchanged revalidation preserves the editor and selected unsaved value", async () => {
    render(
      <PresentationSettings
        gateway={{ read: async () => state, write: vi.fn() }}
      />,
    );
    const control = await screen.findByLabelText("Preferred presentation");
    await userEvent.selectOptions(control, "CLASSIC");
    await act(async () => {
      window.dispatchEvent(new Event(SESSION_VERIFIED));
    });
    expect(screen.getByLabelText("Preferred presentation")).toBe(control);
    expect(control).toHaveValue("CLASSIC");
    expect(
      screen.getByRole("button", { name: "Save presentation" }),
    ).toBeVisible();
  });
  it("failed persistence retains stored choice and reports a safe error", async () => {
    render(
      <PresentationSettings
        gateway={{
          read: async () => state,
          write: async () => {
            throw new Error("private-response");
          },
        }}
      />,
    );
    await userEvent.selectOptions(
      await screen.findByLabelText("Preferred presentation"),
      "CLASSIC",
    );
    await userEvent.click(
      screen.getByRole("button", { name: "Save presentation" }),
    );
    expect(await screen.findByRole("alert")).toBeVisible();
    expect(screen.getByText("Current presentation:")).toHaveTextContent(
      "CLASSIC",
    );
    expect(screen.queryByText("private-response")).not.toBeInTheDocument();
  });
  it("session invalidation rejects a late successful write", async () => {
    let finish!: (p: PresentationPreference) => void;
    render(
      <PresentationSettings
        gateway={{
          read: async () => state,
          write: () =>
            new Promise((resolve) => {
              finish = resolve;
            }),
        }}
      />,
    );
    await userEvent.selectOptions(
      await screen.findByLabelText("Preferred presentation"),
      "CLASSIC",
    );
    await userEvent.click(
      screen.getByRole("button", { name: "Save presentation" }),
    );
    act(() => {
      window.dispatchEvent(new Event(SESSION_INVALID));
    });
    await act(async () => {
      finish({ ...state, revision: 1, choice: "CLASSIC" });
    });
    expect(
      screen.queryByLabelText("Preferred presentation"),
    ).not.toBeInTheDocument();
    expect(
      screen.queryByText("Presentation preference saved."),
    ).not.toBeInTheDocument();
  });
  it("discards and cancels without writing and can reload unavailable metadata", async () => {
    const read = vi
      .fn()
      .mockRejectedValueOnce(new Error())
      .mockResolvedValue(state);
    const write = vi.fn();
    render(<PresentationSettings gateway={{ read, write }} />);
    await userEvent.click(
      await screen.findByRole("button", {
        name: "Reload presentation preference",
      }),
    );
    const control = await screen.findByLabelText("Preferred presentation");
    for (const label of ["Discard changes", "Cancel"]) {
      await userEvent.selectOptions(control, "CLASSIC");
      await userEvent.click(screen.getByRole("button", { name: label }));
      expect(control).toHaveValue("default");
    }
    expect(write).not.toHaveBeenCalled();
    await waitFor(() => expect(read).toHaveBeenCalledTimes(2));
  });
});
