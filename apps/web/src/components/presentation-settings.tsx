"use client";

import { useEffect, useRef, useState } from "react";
import { Button } from "@fincopilot/ui";
import {
  presentationGateway,
  type PresentationChoice,
  type PresentationGateway,
  type PresentationPreference,
} from "@/lib/presentation";
import { SESSION_INVALID, SESSION_VERIFIED } from "@/lib/session-events";
import { subscribeTenantReset } from "@/lib/tenant-events";
import {
  useOptionalPresentation,
  usePresentation,
} from "./presentation-provider";

/** Only the existing settings route exposes the editor. P2-27 owns rendering
 * MODERN and the shell switch; changing metadata never simulates that feature. */
export function PresentationSettings({
  gateway,
}: {
  gateway?: PresentationGateway;
}) {
  const global = useOptionalPresentation();
  return global && !gateway ? (
    <GlobalPresentationSettings
      key={global.preference?.principal_id ?? "unverified"}
    />
  ) : (
    <StandalonePresentationSettings gateway={gateway ?? presentationGateway} />
  );
}

function GlobalPresentationSettings() {
  const global = usePresentation();
  const [edit, setEdit] = useState<{
    choice: PresentationChoice;
    revision: number;
  } | null>(null);
  const [notice, setNotice] = useState("");
  const current = global.preference;
  return (
    <section
      className="panel settings-form"
      aria-labelledby="presentation-title"
      aria-busy={global.busy}
    >
      <h2 id="presentation-title">Presentation</h2>
      <p>
        Your presentation choice applies across your organizations and devices.
        It does not change access to financial data.
      </p>
      {!current ? (
        <p role="status">
          {global.status === "loading"
            ? "Loading presentation preference…"
            : "Presentation preference is unavailable."}
        </p>
      ) : (
        <>
          <p>
            Current presentation: <strong>{current.effective_mode}</strong>
          </p>
          {current.fallback_reason && (
            <p role="status">
              MODERN is unavailable. CLASSIC is shown; your saved choice is
              retained.
            </p>
          )}
          {!current.modern_available && (
            <p>MODERN is not available in this release.</p>
          )}
          <label htmlFor="presentation-choice">Preferred presentation</label>{" "}
          <select
            id="presentation-choice"
            value={(edit ? edit.choice : current.choice) ?? "default"}
            disabled={global.busy}
            onChange={(event) => {
              setEdit({
                choice:
                  event.target.value === "default"
                    ? null
                    : (event.target.value as PresentationChoice),
                revision: edit?.revision ?? current.revision,
              });
              setNotice("");
            }}
          >
            <option value="default">
              Use account default ({current.default_mode})
            </option>
            <option value="CLASSIC">CLASSIC</option>
            <option value="MODERN" disabled={!current.modern_available}>
              MODERN{!current.modern_available ? " — unavailable" : ""}
            </option>
          </select>
          {edit && (
            <div className="presentation-draft-actions">
              <Button
                type="button"
                disabled={global.busy || global.status !== "ready"}
                onClick={async () => {
                  if (await global.choose(edit.choice, edit.revision)) {
                    setEdit(null);
                    setNotice("Presentation preference saved.");
                  }
                }}
              >
                Save presentation
              </Button>
              <Button
                type="button"
                variant="outline"
                disabled={global.busy}
                onClick={() => {
                  setEdit(null);
                  setNotice("Unsaved presentation choice discarded.");
                }}
              >
                Discard changes
              </Button>
              <Button
                type="button"
                variant="ghost"
                disabled={global.busy}
                onClick={() => {
                  setEdit(null);
                  setNotice("Presentation change cancelled.");
                }}
              >
                Cancel
              </Button>
            </div>
          )}
        </>
      )}
      {global.error && <p role="alert">{global.error}</p>}
      {global.status === "error" && !global.busy && (
        <Button
          type="button"
          variant="outline"
          onClick={() => {
            setEdit(null);
            void global.reload();
          }}
        >
          Reload presentation preference
        </Button>
      )}
      {notice && <p role="status">{notice}</p>}
    </section>
  );
}

function StandalonePresentationSettings({
  gateway,
}: {
  gateway: PresentationGateway;
}) {
  const [state, setState] = useState<PresentationPreference | null>(null);
  const [draft, setDraft] = useState<PresentationChoice>(null);
  const [editing, setEditing] = useState(false);
  const [busy, setBusy] = useState(true);
  const [error, setError] = useState(false);
  const [notice, setNotice] = useState("");
  const epoch = useRef(0);
  const pending = useRef<AbortController | null>(null);
  const writing = useRef(false);
  const latest = useRef<PresentationPreference | null>(null);
  const dirty = useRef(false);

  function cancelRequests() {
    ++epoch.current;
    pending.current?.abort();
  }

  function invalidate() {
    ++epoch.current;
    pending.current?.abort();
    pending.current = null;
    writing.current = false;
    latest.current = null;
    dirty.current = false;
    setState(null);
    setEditing(false);
    setDraft(null);
    setBusy(false);
    setNotice("");
    setError(true);
  }
  async function load() {
    if (writing.current) return;
    const version = ++epoch.current;
    pending.current?.abort();
    const abort = new AbortController();
    pending.current = abort;
    setBusy(true);
    try {
      const next = await gateway.read(abort.signal);
      if (version !== epoch.current) return;
      const old = latest.current;
      if (old && old.principal_id !== next.principal_id) {
        dirty.current = false;
        setEditing(false);
        setDraft(null);
        setNotice("");
      } else if (
        dirty.current &&
        old &&
        (old.revision !== next.revision ||
          old.rollout_revision !== next.rollout_revision)
      ) {
        setError(true);
        setNotice(
          "Presentation changed on the server. Reload before saving your draft.",
        );
        return;
      }
      latest.current = next;
      setState(next);
      setError(false);
    } catch {
      if (version === epoch.current) {
        setState(null);
        latest.current = null;
        dirty.current = false;
        setEditing(false);
        setDraft(null);
        setError(true);
      }
    } finally {
      if (version === epoch.current) setBusy(false);
    }
  }
  useEffect(() => {
    const start = window.setTimeout(() => void load(), 0);
    const refresh = () => {
      void load();
    };
    window.addEventListener(SESSION_INVALID, invalidate);
    window.addEventListener(SESSION_VERIFIED, refresh);
    const unsubscribe = subscribeTenantReset(invalidate);
    return () => {
      window.clearTimeout(start);
      cancelRequests();
      window.removeEventListener(SESSION_INVALID, invalidate);
      window.removeEventListener(SESSION_VERIFIED, refresh);
      unsubscribe();
    };
    // gateway is a stable dependency; requests own abort/generation checks.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [gateway]);

  async function save() {
    if (!state || writing.current || !editing) return;
    const version = ++epoch.current;
    pending.current?.abort();
    const abort = new AbortController();
    pending.current = abort;
    writing.current = true;
    setBusy(true);
    setError(false);
    setNotice("");
    try {
      const next = await gateway.write(state, draft, abort.signal);
      if (version !== epoch.current) return;
      setState(next);
      latest.current = next;
      dirty.current = false;
      setEditing(false);
      setNotice("Presentation preference saved.");
    } catch {
      if (version === epoch.current) {
        setError(true);
        setNotice(
          "Your saved choice was not replaced locally. Reload to verify the current server revision before retrying.",
        );
      }
    } finally {
      if (version === epoch.current) {
        writing.current = false;
        setBusy(false);
      }
    }
  }

  return (
    <section
      className="panel settings-form"
      aria-labelledby="presentation-title"
      aria-busy={busy}
    >
      <h2 id="presentation-title">Presentation</h2>
      <p>
        Your presentation choice applies across your organizations and devices.
        It does not change access to financial data.
      </p>
      {!state ? (
        <p role="status">
          {busy
            ? "Loading presentation preference…"
            : "Presentation preference is unavailable."}
        </p>
      ) : (
        <>
          <p>
            Current presentation: <strong>{state.effective_mode}</strong>
          </p>
          {state.fallback_reason && (
            <p role="status">
              MODERN is unavailable. CLASSIC is shown; your saved choice is
              retained.
            </p>
          )}
          {!state.modern_available && (
            <p>MODERN is not available in this release.</p>
          )}
          <label htmlFor="presentation-choice">Preferred presentation</label>{" "}
          <select
            id="presentation-choice"
            value={(editing ? draft : state.choice) ?? "default"}
            disabled={busy}
            onChange={(event) => {
              dirty.current = true;
              setDraft(
                event.target.value === "default"
                  ? null
                  : (event.target.value as PresentationChoice),
              );
              setEditing(true);
              setNotice("");
            }}
          >
            <option value="default">
              Use account default ({state.default_mode})
            </option>
            <option value="CLASSIC">CLASSIC</option>
            <option value="MODERN" disabled={!state.modern_available}>
              MODERN{!state.modern_available ? " — unavailable" : ""}
            </option>
          </select>
          {editing && (
            <div className="mt-4 flex flex-wrap gap-2">
              <Button
                type="button"
                disabled={busy || error}
                onClick={() => void save()}
              >
                Save presentation
              </Button>
              <Button
                variant="outline"
                type="button"
                disabled={busy}
                onClick={() => {
                  setEditing(false);
                  setDraft(null);
                  setNotice("Unsaved presentation choice discarded.");
                  dirty.current = false;
                }}
              >
                Discard changes
              </Button>
              <Button
                variant="ghost"
                type="button"
                disabled={busy}
                onClick={() => {
                  setEditing(false);
                  setDraft(null);
                  setNotice("Presentation change cancelled.");
                  dirty.current = false;
                }}
              >
                Cancel
              </Button>
            </div>
          )}
        </>
      )}
      {error && (
        <p role="alert">
          Couldn’t verify or save your presentation preference.
        </p>
      )}
      {(error || !state) && !busy && (
        <Button
          variant="outline"
          type="button"
          onClick={() => {
            setEditing(false);
            setDraft(null);
            dirty.current = false;
            void load();
          }}
        >
          Reload presentation preference
        </Button>
      )}
      {notice && <p role="status">{notice}</p>}
    </section>
  );
}
