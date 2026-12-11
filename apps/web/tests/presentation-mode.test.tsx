import { act, render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { useState } from "react";
import { expect, it, vi } from "vitest";
import {
  PresentationProvider,
  PresentationSwitcher,
  usePresentation,
  usePresentationDraft,
  usePresentationProof,
} from "@/components/presentation-provider";
import { PresentationSettings } from "@/components/presentation-settings";
import { ModernNavigation } from "@/components/modern-navigation";
import { usePresentationForm } from "@/components/presentation-form";
import type {
  PresentationChoice,
  PresentationPreference,
} from "@/lib/presentation";
import { SESSION_INVALID, SESSION_VERIFIED } from "@/lib/session-events";
import {
  beginVerification,
  getVerificationMasked,
  sessionFetch,
} from "@/lib/session-fetch";

vi.mock("next/navigation", () => ({
  usePathname: () => "/transactions/canonical-record",
}));
const initial: PresentationPreference = {
  principal_id: "11111111-1111-4111-8111-111111111111",
  choice: null,
  revision: 0,
  updated_at: null,
  default_mode: "CLASSIC",
  effective_mode: "CLASSIC",
  modern_available: true,
  fallback_reason: null,
  rollout_revision: 1,
  contract_version: "presentation-v1",
};
function gateway(start = initial) {
  let state = { ...start };
  return {
    read: vi.fn(async (signal: AbortSignal) => {
      signal.throwIfAborted();
      return state;
    }),
    write: vi.fn(
      async (current: PresentationPreference, choice: PresentationChoice) => {
        expect(current.revision).toBe(state.revision);
        state = {
          ...state,
          choice,
          revision: state.revision + 1,
          effective_mode: choice ?? state.default_mode,
          updated_at: "2026-12-10T20:00:00Z",
        };
        return state;
      },
    ),
    set: (next: PresentationPreference) => {
      state = next;
    },
  };
}
function Mode() {
  const state = usePresentation();
  return (
    <output aria-label="Confirmed mode">
      {state.mode}:{state.preference?.revision ?? "unverified"}
    </output>
  );
}
function Editor({
  save = async () => true,
  changeProof = false,
}: {
  save?: () => Promise<boolean>;
  changeProof?: boolean;
}) {
  const [text, setText] = useState("original");
  const [proof, setProof] = useState("authority-data-1");
  usePresentationProof(proof);
  usePresentationDraft({
    label: "Transaction category",
    dirty: () => text !== "original",
    save: async () => {
      const success = await save();
      if (success && changeProof) {
        setProof("authority-data-2");
        await new Promise((resolve) => setTimeout(resolve, 0));
      }
      return success;
    },
    discard: () => setText("original"),
    proof: () => proof,
  });
  return (
    <input
      aria-label="Financial draft"
      value={text}
      onChange={(event) => setText(event.target.value)}
    />
  );
}
async function mounted(
  options: {
    start?: PresentationPreference;
    editor?: boolean;
    save?: () => Promise<boolean>;
    changeProof?: boolean;
  } = {},
) {
  const api = gateway(options.start);
  render(
    <PresentationProvider gateway={api}>
      <PresentationSwitcher />
      <Mode />
      {options.editor && (
        <Editor save={options.save} changeProof={options.changeProof} />
      )}
    </PresentationProvider>,
  );
  await waitFor(() => expect(screen.getByLabelText("View")).toBeEnabled());
  return api;
}

it.each(["CLASSIC", "MODERN"] as const)(
  "uses the verified server %s default without writing a preference",
  async (mode) => {
    const api = await mounted({
      start: { ...initial, default_mode: mode, effective_mode: mode },
    });
    expect(screen.getByLabelText("Confirmed mode")).toHaveTextContent(
      mode + ":0",
    );
    expect(api.write).not.toHaveBeenCalled();
  },
);
it("preserves canonical path, filters, fragment and mounted input when switching", async () => {
  window.history.replaceState(
    null,
    "",
    "/transactions/canonical-record?currency=USD#evidence",
  );
  const api = await mounted({ editor: true });
  const input = screen.getByLabelText("Financial draft");
  await userEvent.selectOptions(screen.getByLabelText("View"), "MODERN");
  await waitFor(() =>
    expect(screen.getByLabelText("Confirmed mode")).toHaveTextContent(
      "MODERN:1",
    ),
  );
  expect(screen.getByLabelText("Financial draft")).toBe(input);
  expect(
    window.location.pathname + window.location.search + window.location.hash,
  ).toBe("/transactions/canonical-record?currency=USD#evidence");
  expect(api.write).toHaveBeenCalledTimes(1);
});
it("cancels a dirty switch without persisting or dropping edits", async () => {
  const api = await mounted({ editor: true });
  const input = screen.getByLabelText("Financial draft");
  await userEvent.clear(input);
  await userEvent.type(input, "draft");
  await userEvent.selectOptions(screen.getByLabelText("View"), "MODERN");
  await screen.findByRole("dialog", { name: "Keep your current edits" });
  await userEvent.click(
    screen.getByRole("button", { name: "Cancel switching" }),
  );
  expect(input).toHaveValue("draft");
  expect(screen.getByLabelText("Confirmed mode")).toHaveTextContent(
    "CLASSIC:0",
  );
  expect(api.write).not.toHaveBeenCalled();
  await waitFor(() => expect(screen.getByLabelText("View")).toHaveFocus());
});
it("discards only local edits on explicit confirmation and keeps the same form DOM", async () => {
  const save = vi.fn(async () => true);
  const api = await mounted({ editor: true, save });
  const input = screen.getByLabelText("Financial draft");
  await userEvent.type(input, " changed");
  await userEvent.selectOptions(screen.getByLabelText("View"), "MODERN");
  await userEvent.click(
    await screen.findByRole("button", { name: "Discard edits and switch" }),
  );
  await waitFor(() =>
    expect(screen.getByLabelText("Confirmed mode")).toHaveTextContent(
      "MODERN:1",
    ),
  );
  expect(screen.getByLabelText("Financial draft")).toBe(input);
  expect(input).toHaveValue("original");
  expect(save).not.toHaveBeenCalled();
  expect(api.write).toHaveBeenCalledTimes(1);
});
it.each([false, true])(
  "rejects a switch when saving fails or changes data proof (%s)",
  async (changes) => {
    const api = await mounted({
      editor: true,
      save: async () => changes,
      changeProof: changes,
    });
    await userEvent.type(screen.getByLabelText("Financial draft"), " changed");
    await userEvent.selectOptions(screen.getByLabelText("View"), "MODERN");
    await userEvent.click(
      await screen.findByRole("button", { name: "Save edits first" }),
    );
    await screen.findByRole("alert");
    expect(screen.getByLabelText("Confirmed mode")).toHaveTextContent(
      "CLASSIC:0",
    );
    expect(api.write).not.toHaveBeenCalled();
  },
);
it("waits for an immediate saved form revision before considering a presentation write", async () => {
  const api = gateway();
  const save = vi.fn();
  function Form() {
    const [proof, setProof] = useState("financial-revision-1");
    usePresentationProof(proof);
    const { bindForm, complete: completeDraft } = usePresentationForm({
      label: "Financial edit",
      proof: () => proof,
    });
    return (
      <form
        ref={bindForm}
        onSubmit={(event) => {
          event.preventDefault();
          save();
          // Real handlers can resolve the save before scheduling new evidence.
          completeDraft(true);
          setProof("financial-revision-2");
        }}
      >
        <label>
          Immediate financial edit
          <input defaultValue="original" />
        </label>
        <button type="submit">Save edit</button>
        <output>{proof}</output>
      </form>
    );
  }
  render(
    <PresentationProvider gateway={api}>
      <PresentationSwitcher />
      <Mode />
      <Form />
    </PresentationProvider>,
  );
  await waitFor(() => expect(screen.getByLabelText("View")).toBeEnabled());
  const input = screen.getByLabelText("Immediate financial edit");
  await userEvent.type(input, " saved");
  await userEvent.selectOptions(screen.getByLabelText("View"), "MODERN");
  await userEvent.click(
    await screen.findByRole("button", { name: "Save edits first" }),
  );
  expect(await screen.findByRole("alert")).toHaveTextContent(
    "A saved edit changed the evidence",
  );
  expect(screen.getByText("financial-revision-2")).toBeVisible();
  expect(screen.getByLabelText("Immediate financial edit")).toBe(input);
  expect(input).toHaveValue("original saved");
  expect(save).toHaveBeenCalledTimes(1);
  expect(api.write).not.toHaveBeenCalled();
  expect(screen.getByLabelText("Confirmed mode")).toHaveTextContent(
    "CLASSIC:0",
  );
});
it("does not optimistically replace a layout or replay an unconfirmed preference write", async () => {
  const api = await mounted();
  api.write.mockRejectedValue(new Error("unavailable"));
  await userEvent.selectOptions(screen.getByLabelText("View"), "MODERN");
  await screen.findByRole("alert");
  expect(screen.getByLabelText("Confirmed mode")).toHaveTextContent(
    "CLASSIC:0",
  );
  expect(screen.getByLabelText("View")).toBeDisabled();
  expect(api.write).toHaveBeenCalledTimes(1);
  api.set({
    ...initial,
    choice: "MODERN",
    effective_mode: "MODERN",
    revision: 1,
  });
  await userEvent.click(
    screen.getByRole("button", { name: "Reload presentation" }),
  );
  await waitFor(() =>
    expect(screen.getByLabelText("Confirmed mode")).toHaveTextContent(
      "MODERN:1",
    ),
  );
  expect(api.write).toHaveBeenCalledTimes(1);
});
it("ignores a late preference reply after session invalidation", async () => {
  const api = await mounted();
  let finish!: (value: PresentationPreference) => void;
  api.write.mockImplementation(
    () =>
      new Promise((resolve) => {
        finish = resolve;
      }),
  );
  await userEvent.selectOptions(screen.getByLabelText("View"), "MODERN");
  await waitFor(() => expect(api.write).toHaveBeenCalledTimes(1));
  await act(async () => window.dispatchEvent(new Event(SESSION_INVALID)));
  await act(async () =>
    finish({
      ...initial,
      choice: "MODERN",
      effective_mode: "MODERN",
      revision: 1,
    }),
  );
  expect(screen.getByLabelText("Confirmed mode")).toHaveTextContent(
    "CLASSIC:unverified",
  );
});
it("cancels a pending dirty switch when verification is masked without losing the confirmed layout or draft", async () => {
  const api = await mounted({
    start: { ...initial, choice: "MODERN", effective_mode: "MODERN" },
    editor: true,
  });
  const draft = screen.getByLabelText("Financial draft");
  await userEvent.type(draft, " changed");
  await userEvent.selectOptions(screen.getByLabelText("View"), "CLASSIC");
  await screen.findByRole("dialog", { name: "Keep your current edits" });
  vi.useFakeTimers();
  const verification = beginVerification(new AbortController().signal);
  try {
    await verification.ready;
    await act(async () => vi.advanceTimersByTime(4000));
    expect(getVerificationMasked()).toBe(true);
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
    expect(screen.getByLabelText("Confirmed mode")).toHaveTextContent(
      "MODERN:0",
    );
    expect(draft).toHaveValue("original changed");
    expect(screen.getByLabelText("View")).toBeDisabled();
    expect(api.write).not.toHaveBeenCalled();
  } finally {
    await act(async () => verification.release());
    vi.useRealTimers();
  }
  await waitFor(() => expect(screen.getByLabelText("View")).toBeEnabled());
  expect(getVerificationMasked()).toBe(false);
  expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
  expect(screen.getByLabelText("Confirmed mode")).toHaveTextContent("MODERN:0");
  expect(draft).toHaveValue("original changed");
  expect(api.write).not.toHaveBeenCalled();
});
it("retains a metadata reload through its own admission mask and starts the read deadline after queued financial work", async () => {
  const api = await mounted({
    start: { ...initial, choice: "MODERN", effective_mode: "MODERN" },
    editor: true,
  });
  const draft = screen.getByLabelText("Financial draft");
  await userEvent.type(draft, " retained");
  let finish!: (response: Response) => void;
  vi.stubGlobal(
    "fetch",
    vi.fn(
      () =>
        new Promise<Response>((resolve) => {
          finish = resolve;
        }),
    ),
  );
  vi.useFakeTimers();
  const financial = sessionFetch("/synthetic-financial-work");
  try {
    await act(async () => window.dispatchEvent(new Event(SESSION_VERIFIED)));
    await act(async () => vi.advanceTimersByTime(4500));
    expect(getVerificationMasked()).toBe(true);
    expect(api.read).toHaveBeenCalledTimes(1);
    expect(screen.getByLabelText("Confirmed mode")).toHaveTextContent(
      "MODERN:0",
    );
    expect(draft).toHaveValue("original retained");
    await act(async () => {
      finish(new Response("{}"));
      await financial;
    });
    expect(api.read).toHaveBeenCalledTimes(2);
    expect(api.read.mock.calls[1][0].aborted).toBe(false);
    expect(getVerificationMasked()).toBe(false);
    expect(screen.getByLabelText("View")).toBeEnabled();
    expect(draft).toHaveValue("original retained");
    expect(api.write).not.toHaveBeenCalled();
  } finally {
    finish(new Response("{}"));
    await financial;
    vi.useRealTimers();
    vi.unstubAllGlobals();
  }
});
it("settles a pending custom save after provider unmount without awaiting another commit", async () => {
  const api = gateway();
  let finish!: (success: boolean) => void;
  const save = vi.fn(
    () =>
      new Promise<boolean>((resolve) => {
        finish = resolve;
      }),
  );
  let switching: Promise<boolean> | undefined;
  function StartSwitch() {
    const { choose, status } = usePresentation();
    return (
      <button
        disabled={status !== "ready"}
        onClick={() => {
          switching = choose("MODERN");
        }}
      >
        Start pending switch
      </button>
    );
  }
  const view = render(
    <PresentationProvider gateway={api}>
      <StartSwitch />
      <Editor save={save} />
    </PresentationProvider>,
  );
  await waitFor(() =>
    expect(
      screen.getByRole("button", { name: "Start pending switch" }),
    ).toBeEnabled(),
  );
  await userEvent.type(screen.getByLabelText("Financial draft"), " saved");
  await userEvent.click(
    screen.getByRole("button", { name: "Start pending switch" }),
  );
  await userEvent.click(
    await screen.findByRole("button", { name: "Save edits first" }),
  );
  await waitFor(() => expect(save).toHaveBeenCalledTimes(1));
  view.unmount();
  await act(async () => finish(true));
  await expect(switching).resolves.toBe(false);
  expect(api.write).not.toHaveBeenCalled();
});
it("keeps saved Modern choice while the server explicitly requires Classic fallback", async () => {
  const api = await mounted({
    start: {
      ...initial,
      choice: "MODERN",
      modern_available: false,
      effective_mode: "CLASSIC",
      fallback_reason: "modern_unavailable",
    },
  });
  expect(
    screen.getByRole("option", { name: "Modern — unavailable" }),
  ).toBeDisabled();
  expect(
    screen.getByText(/Classic is shown; your saved choice is retained/),
  ).toBeVisible();
  expect(api.write).not.toHaveBeenCalled();
});
it("does not apply a remote mode update over dirty financial edits", async () => {
  const api = await mounted({ editor: true });
  const input = screen.getByLabelText("Financial draft");
  await userEvent.type(input, " draft");
  api.set({
    ...initial,
    choice: "MODERN",
    effective_mode: "MODERN",
    revision: 1,
  });
  await act(async () => window.dispatchEvent(new Event(SESSION_VERIFIED)));
  await screen.findByRole("alert");
  expect(input).toHaveValue("original draft");
  expect(screen.getByLabelText("Confirmed mode")).toHaveTextContent(
    "CLASSIC:0",
  );
  expect(api.write).not.toHaveBeenCalled();
});
it("shares confirmed settings writes with the same global presentation", async () => {
  const api = gateway();
  render(
    <PresentationProvider gateway={api}>
      <Mode />
      <PresentationSettings />
    </PresentationProvider>,
  );
  await screen.findByLabelText("Preferred presentation");
  await userEvent.selectOptions(
    screen.getByLabelText("Preferred presentation"),
    "MODERN",
  );
  await userEvent.click(
    screen.getByRole("button", { name: "Save presentation" }),
  );
  await screen.findByText("Presentation preference saved.");
  expect(screen.getByLabelText("Confirmed mode")).toHaveTextContent("MODERN:1");
  expect(api.write).toHaveBeenCalledTimes(1);
});
it("uses canonical Modern links for history, reports and the baseline plan", () => {
  render(<ModernNavigation />);
  expect(screen.getByRole("link", { name: "Past" })).toHaveAttribute(
    "href",
    "/transactions",
  );
  expect(screen.getByRole("link", { name: "Past" })).toHaveAttribute(
    "aria-current",
    "page",
  );
  expect(screen.getByRole("link", { name: "Present" })).toHaveAttribute(
    "href",
    "/today",
  );
  expect(screen.getByRole("link", { name: "Future" })).toHaveAttribute(
    "href",
    "/future",
  );
  expect(screen.getByRole("link", { name: "Understand" })).toHaveAttribute(
    "href",
    "/understand",
  );
});
it("preserves the edited settings revision across a remote update and refuses a stale save", async () => {
  const api = gateway();
  render(
    <PresentationProvider gateway={api}>
      <Mode />
      <PresentationSettings />
    </PresentationProvider>,
  );
  const choice = await screen.findByLabelText("Preferred presentation");
  await userEvent.selectOptions(choice, "MODERN");
  api.set({ ...initial, choice: "CLASSIC", revision: 1 });
  await act(async () => window.dispatchEvent(new Event(SESSION_VERIFIED)));
  await waitFor(() =>
    expect(screen.getByLabelText("Confirmed mode")).toHaveTextContent(
      "CLASSIC:1",
    ),
  );
  expect(choice).toHaveValue("MODERN");
  await userEvent.click(
    screen.getByRole("button", { name: "Save presentation" }),
  );
  await screen.findByText(
    "Presentation changed on the server. Reload before saving your draft.",
  );
  expect(api.write).not.toHaveBeenCalled();
  expect(choice).toHaveValue("MODERN");
});
it("coordinates an uncontrolled form draft through its existing confirmed submit handler", async () => {
  const api = gateway();
  const save = vi.fn();
  function Form() {
    const { bindForm, complete: completeDraft } = usePresentationForm({
      label: "History filters",
      proof: () => "current",
    });
    return (
      <form
        ref={bindForm}
        onSubmit={(event) => {
          event.preventDefault();
          save();
          completeDraft(true);
        }}
      >
        <label>
          Query
          <input defaultValue="original" />
        </label>
        <button type="submit">Apply</button>
      </form>
    );
  }
  render(
    <PresentationProvider gateway={api}>
      <PresentationSwitcher />
      <Mode />
      <Form />
    </PresentationProvider>,
  );
  await waitFor(() => expect(screen.getByLabelText("View")).toBeEnabled());
  await userEvent.type(screen.getByLabelText("Query"), " updated");
  await userEvent.selectOptions(screen.getByLabelText("View"), "MODERN");
  await userEvent.click(
    await screen.findByRole("button", { name: "Save edits first" }),
  );
  await waitFor(() =>
    expect(screen.getByLabelText("Confirmed mode")).toHaveTextContent(
      "MODERN:1",
    ),
  );
  expect(save).toHaveBeenCalledTimes(1);
  expect(screen.getByLabelText("Query")).toHaveValue("original updated");
});
