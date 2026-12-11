"use client";

import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useId,
  useLayoutEffect,
  useRef,
  useState,
  type ReactNode,
} from "react";
import {
  presentationGateway,
  type PresentationChoice,
  type PresentationGateway,
  type PresentationMode,
  type PresentationPreference,
} from "@/lib/presentation";
import { SESSION_INVALID, SESSION_VERIFIED } from "@/lib/session-events";
import { subscribeTenantReset } from "@/lib/tenant-events";
import {
  beginVerification,
  getVerificationMasked,
  subscribeVerificationMask,
} from "@/lib/session-fetch";
import "./modern-presentation.css";

export type PresentationEditor = {
  label: string;
  dirty: () => boolean;
  save?: () => Promise<boolean>;
  discard: () => void;
  proof: () => string | null;
};
type Decision = "save" | "discard" | "cancel";
type State = {
  mode: PresentationMode;
  preference: PresentationPreference | null;
  status: "loading" | "ready" | "error";
  busy: boolean;
  error: string;
  choose: (
    choice: PresentationChoice,
    expectedRevision?: number,
  ) => Promise<boolean>;
  reload: () => Promise<void>;
  registerDraft: (key: string, editor: PresentationEditor) => () => void;
  registerProof: (key: string, proof: () => string | null) => () => void;
};
const Context = createContext<State | null>(null);
export function useOptionalPresentation() {
  return useContext(Context);
}
export function usePresentation() {
  const state = useOptionalPresentation();
  if (!state) throw new Error("Presentation provider is required");
  return state;
}

export function usePresentationDraft(editor: PresentationEditor) {
  const state = useOptionalPresentation();
  const register = state?.registerDraft;
  const key = useId();
  const latest = useRef(editor);
  const label = editor.label;
  const canSave = !!editor.save;
  useLayoutEffect(() => {
    latest.current = editor;
  });
  useLayoutEffect(
    () =>
      register?.(key, {
        label,
        dirty: () => latest.current.dirty(),
        save: canSave
          ? () => latest.current.save?.() ?? Promise.resolve(false)
          : undefined,
        discard: () => latest.current.discard(),
        proof: () => latest.current.proof(),
      }),
    [register, key, label, canSave],
  );
}
export function usePresentationProof(
  proof: string | null | (() => string | null),
) {
  const state = useOptionalPresentation();
  const register = state?.registerProof;
  const key = useId();
  const latest = useRef(proof);
  useLayoutEffect(() => {
    latest.current = proof;
  });
  useLayoutEffect(
    () =>
      register?.(key, () =>
        typeof latest.current === "function"
          ? latest.current()
          : latest.current,
      ),
    [register, key],
  );
}

export function PresentationProvider({
  children,
  gateway = presentationGateway,
}: {
  children: ReactNode;
  gateway?: PresentationGateway;
}) {
  const [preference, setPreference] = useState<PresentationPreference | null>(
    null,
  );
  const [status, setStatus] = useState<State["status"]>("loading");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [question, setQuestion] = useState<{
    labels: string[];
    canSave: boolean;
  } | null>(null);
  const current = useRef<PresentationPreference | null>(null);
  const editors = useRef(new Map<string, PresentationEditor>());
  const proofs = useRef(new Map<string, () => string | null>());
  const request = useRef<AbortController | null>(null);
  const epoch = useRef(0);
  const writing = useRef(false);
  const mustReload = useRef(false);
  const reading = useRef<Promise<void> | null>(null);
  const decide = useRef<((value: Decision) => void) | null>(null);
  const dialog = useRef<HTMLDialogElement | null>(null);
  const returnFocus = useRef<HTMLElement | null>(null);
  const [commitVersion, setCommitVersion] = useState(0);
  const afterCommit = useRef<(() => void) | null>(null);
  const waitForCommit = useCallback(
    () =>
      new Promise<void>((resolve) => {
        afterCommit.current = resolve;
        setCommitVersion((value) => value + 1);
      }),
    [],
  );
  useLayoutEffect(() => {
    const resolve = afterCommit.current;
    afterCommit.current = null;
    resolve?.();
  }, [commitVersion]);
  const registerDraft = useCallback(
    (key: string, value: PresentationEditor) => {
      editors.current.set(key, value);
      return () => {
        if (editors.current.get(key) === value) editors.current.delete(key);
      };
    },
    [],
  );
  const registerProof = useCallback(
    (key: string, value: () => string | null) => {
      proofs.current.set(key, value);
      return () => {
        if (proofs.current.get(key) === value) proofs.current.delete(key);
      };
    },
    [],
  );
  const signature = useCallback(() => {
    const values = [...proofs.current].map(
      ([key, value]) => [key, value()] as const,
    );
    const drafts = [...editors.current].map(
      ([key, value]) =>
        [key, value.proof() ?? (value.dirty() ? null : "inactive")] as const,
    );
    return [...values, ...drafts].some(([, value]) => value === null)
      ? null
      : JSON.stringify([...values, ...drafts]);
  }, []);
  const answer = useCallback((value: Decision) => {
    const resolve = decide.current;
    decide.current = null;
    setQuestion(null);
    resolve?.(value);
  }, []);
  const invalidate = useCallback(() => {
    ++epoch.current;
    request.current?.abort();
    request.current = null;
    writing.current = false;
    afterCommit.current?.();
    afterCommit.current = null;
    reading.current = null;
    current.current = null;
    mustReload.current = true;
    answer("cancel");
    setPreference(null);
    setBusy(false);
    setStatus("error");
    setError("Presentation must be verified for the current account.");
  }, [answer]);
  const reload = useCallback(() => {
    if (writing.current) return Promise.resolve();
    if (reading.current) return reading.current;
    const version = ++epoch.current;
    request.current?.abort();
    const abort = new AbortController();
    request.current = abort;
    const task = (async () => {
      const admission = beginVerification(abort.signal);
      try {
        await admission.ready;
        const next = await gateway.read(
          AbortSignal.any([abort.signal, AbortSignal.timeout(4000)]),
        );
        if (version !== epoch.current || abort.signal.aborted) return;
        const old = current.current;
        if (old && old.principal_id !== next.principal_id) {
          window.dispatchEvent(new Event(SESSION_INVALID));
          return;
        }
        // A remote preference update cannot discard a local financial draft.
        if (
          old &&
          old.effective_mode !== next.effective_mode &&
          next.modern_available &&
          [...editors.current.values()].some((item) => item.dirty())
        ) {
          setError(
            "Presentation changed on another device. Save or discard local edits before reloading it.",
          );
          setStatus("error");
          return;
        }
        current.current = next;
        mustReload.current = false;
        setPreference(next);
        setStatus("ready");
        setError("");
      } catch {
        if (version === epoch.current && !abort.signal.aborted) {
          setStatus("error");
          setError(
            "Presentation could not be verified. The last confirmed layout is retained; reload before changing it.",
          );
        }
      } finally {
        admission.release();
      }
    })();
    reading.current = task;
    void task.finally(() => {
      if (reading.current === task) reading.current = null;
    });
    return task;
  }, [gateway]);
  const choose = useCallback(
    async (choice: PresentationChoice, expectedRevision?: number) => {
      const initial = current.current;
      if (
        !initial ||
        getVerificationMasked() ||
        writing.current ||
        mustReload.current ||
        (choice === "MODERN" && !initial.modern_available)
      )
        return false;
      if (
        expectedRevision !== undefined &&
        expectedRevision !== initial.revision
      ) {
        mustReload.current = true;
        setStatus("error");
        setError(
          "Presentation changed on the server. Reload before saving your draft.",
        );
        return false;
      }
      const originalProof = signature();
      if (originalProof === null) {
        setError(
          "Wait for the current financial scope and evidence before switching.",
        );
        return false;
      }
      const version = ++epoch.current;
      request.current?.abort();
      const abort = new AbortController();
      request.current = abort;
      writing.current = true;
      returnFocus.current = document.activeElement as HTMLElement | null;
      setBusy(true);
      setError("");
      const valid = () =>
        version === epoch.current &&
        !getVerificationMasked() &&
        !abort.signal.aborted &&
        current.current?.principal_id === initial.principal_id &&
        signature() === originalProof;
      try {
        const dirty = [...editors.current.values()].filter((item) =>
          item.dirty(),
        );
        if (dirty.length) {
          const decision = await new Promise<Decision>((resolve) => {
            decide.current = resolve;
            setQuestion({
              labels: dirty.map((item) => item.label),
              canSave: dirty.every((item) => !!item.save),
            });
          });
          if (!valid() || decision === "cancel") return false;
          if (decision === "save") {
            for (const editor of dirty) {
              if (!(await editor.save?.())) {
                setError(
                  "Some edits could not be saved. Your presentation was not changed.",
                );
                return false;
              }
              if (version !== epoch.current || abort.signal.aborted)
                return false;
              // Commit this provider and its financial children together. A
              // frame callback can run before React commits a queued save.
              await waitForCommit();
              if (!valid()) {
                setError(
                  "A saved edit changed the evidence. Verify refreshed data and any remaining edits before switching.",
                );
                return false;
              }
            }
          } else {
            dirty.forEach((editor) => editor.discard());
            if (version !== epoch.current || abort.signal.aborted) return false;
            await waitForCommit();
          }
        }
        if (!valid()) {
          setError(
            "Financial scope or evidence changed. Reload it before switching presentation.",
          );
          return false;
        }
        const next = await gateway.write(
          initial,
          choice,
          AbortSignal.any([abort.signal, AbortSignal.timeout(4000)]),
        );
        if (!valid() || next.principal_id !== initial.principal_id) {
          if (version === epoch.current) {
            mustReload.current = true;
            setStatus("error");
            setError(
              "The account or financial context changed. Reload the saved preference before continuing.",
            );
          }
          return false;
        }
        current.current = next;
        setPreference(next);
        setStatus("ready");
        setError("");
        return true;
      } catch {
        if (version === epoch.current && !abort.signal.aborted) {
          mustReload.current = true;
          setStatus("error");
          setError(
            "Presentation save is unconfirmed. The last confirmed layout is retained; reload before retrying.",
          );
        }
        return false;
      } finally {
        if (version === epoch.current) {
          writing.current = false;
          setBusy(false);
        }
      }
    },
    [gateway, signature, waitForCommit],
  );
  useEffect(() => {
    const generation = epoch;
    const timer = window.setTimeout(() => void reload(), 0);
    const wake = () => void reload();
    window.addEventListener(SESSION_INVALID, invalidate);
    window.addEventListener(SESSION_VERIFIED, wake);
    const unsubscribe = subscribeTenantReset(invalidate);
    const unsubscribeMask = subscribeVerificationMask(() => {
      if (!getVerificationMasked()) {
        void reload();
        return;
      }
      // Cancel a mutation attempt permanently. A metadata reload must keep its
      // admission lease while its own queue wait is temporarily masking access.
      if (writing.current) {
        ++generation.current;
        request.current?.abort();
        request.current = null;
        writing.current = false;
        reading.current = null;
        afterCommit.current?.();
        afterCommit.current = null;
        answer("cancel");
      }
      mustReload.current = true;
      setBusy(false);
      setStatus("error");
      setError(
        "Access is being verified. Your last confirmed presentation and edits are retained.",
      );
    });
    return () => {
      window.clearTimeout(timer);
      ++generation.current;
      afterCommit.current?.();
      afterCommit.current = null;
      request.current?.abort();
      decide.current?.("cancel");
      decide.current = null;
      window.removeEventListener(SESSION_INVALID, invalidate);
      window.removeEventListener(SESSION_VERIFIED, wake);
      unsubscribe();
      unsubscribeMask();
    };
  }, [answer, invalidate, reload]);
  useEffect(() => {
    if (!question || !dialog.current) return;
    const element = dialog.current;
    if (typeof element.showModal === "function" && !element.open)
      element.showModal();
    element.querySelector<HTMLButtonElement>("button")?.focus();
    return () => {
      if (element.open && typeof element.close === "function") element.close();
    };
  }, [question]);
  useEffect(() => {
    if (busy || question || !returnFocus.current) return;
    const target = returnFocus.current;
    returnFocus.current = null;
    if (target.isConnected && !(target as HTMLButtonElement).disabled)
      target.focus();
    else
      (
        document.getElementById("confirmed-presentation") ??
        document.getElementById("presentation-choice")
      )?.focus();
  }, [busy, question]);
  return (
    <Context.Provider
      value={{
        preference,
        mode: preference?.effective_mode ?? "CLASSIC",
        status,
        busy,
        error,
        choose,
        reload,
        registerDraft,
        registerProof,
      }}
    >
      {children}
      {question && (
        <dialog
          ref={dialog}
          open={
            typeof HTMLDialogElement === "undefined" ||
            !HTMLDialogElement.prototype.showModal
              ? true
              : undefined
          }
          className="presentation-draft-dialog"
          aria-labelledby="presentation-draft-title"
          aria-describedby="presentation-draft-description"
          onCancel={(event) => {
            event.preventDefault();
            answer("cancel");
          }}
        >
          <h2 id="presentation-draft-title">Keep your current edits</h2>
          <p id="presentation-draft-description">
            Choose what to do before changing presentation. Your financial
            context and route stay the same. If saving changes the evidence,
            verify the refreshed data before switching.
          </p>
          <ul>
            {question.labels.map((label, index) => (
              <li key={index}>{label}</li>
            ))}
          </ul>
          <div className="presentation-draft-actions">
            <button type="button" onClick={() => answer("cancel")}>
              Cancel switching
            </button>
            <button type="button" onClick={() => answer("discard")}>
              Discard edits and switch
            </button>
            {question.canSave && (
              <button type="button" onClick={() => answer("save")}>
                Save edits first
              </button>
            )}
          </div>
        </dialog>
      )}
    </Context.Provider>
  );
}

export function PresentationSwitcher() {
  const state = usePresentation();
  return (
    <div className="presentation-switcher">
      <label htmlFor="confirmed-presentation">View</label>
      <select
        id="confirmed-presentation"
        value={state.mode}
        disabled={state.busy || state.status !== "ready"}
        onChange={(event) =>
          void state.choose(event.target.value as PresentationMode)
        }
      >
        <option value="CLASSIC">Classic</option>
        <option value="MODERN" disabled={!state.preference?.modern_available}>
          Modern{!state.preference?.modern_available ? " — unavailable" : ""}
        </option>
      </select>
      {state.preference?.fallback_reason && (
        <p role="status">
          Modern is unavailable. Classic is shown; your saved choice is
          retained.
        </p>
      )}
      {state.error && <p role="alert">{state.error}</p>}
      {state.status === "error" && !state.busy && (
        <button type="button" onClick={() => void state.reload()}>
          Reload presentation
        </button>
      )}
    </div>
  );
}
