"use client";
import { useCallback, useEffect, useRef, useState } from "react";
import { ArrowDown, ArrowUp } from "lucide-react";
import { isolatedCatalog } from "@/lib/dashboard-catalog";
import { useTenant } from "@/components/tenant-provider";
import { usePresentationDraft } from "@/components/presentation-provider";
import {
  tenantQueryKey,
  type TenantScope,
  type TenantController,
} from "@/lib/tenant-controller";
import { WorkspaceError } from "@/lib/workspaces";
import {
  change,
  labels,
  layout,
  read,
  templates,
  type Command,
  type Settings,
  type Preset,
  type Widget,
} from "./catalog";
import "./editor.css";

type Preview = { preset: Preset; until: number };
const descriptions: Record<Widget, string> = {
  financial_metrics:
    "Cash, debt and coverage · Income, spending and cash movement",
  safe_to_spend: "Available spending after known obligations",
  insights: "Insights and items awaiting review",
};

export function DashboardPresets() {
  const { scope, controller, items, status, configuration } = useTenant();
  if (status !== "ready" || !scope || !configuration)
    return <p role="status">Verify your organization to continue.</p>;
  if (!isolatedCatalog()) return <p>Dashboard presets are unavailable here.</p>;
  if (items.find((i) => i.id === scope.tenant)?.role !== "tenant_admin")
    return <p>Dashboard presets require an organization administrator.</p>;
  return (
    <SettingsPage
      key={JSON.stringify(tenantQueryKey(scope, "presets"))}
      scope={scope}
      controller={controller}
      name={configuration.brand.display_name}
    />
  );
}
type Props = { scope: TenantScope; controller: TenantController; name: string };
function SettingsPage({ scope, controller, name }: Props) {
  const [data, setData] = useState<Settings>();
  const [preview, setPreview] = useState<Preview | null>(null);
  const [busy, setBusy] = useState(true);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const heading = useRef<HTMLHeadingElement>(null);
  const pending = useRef<AbortController | null>(null);
  const clear = useCallback(() => {
    setError("");
    setPreview(null);
    setMessage("");
  }, []);
  const load = useCallback(
    async (command?: Command, prior?: Settings) => {
      pending.current?.abort();
      const abort = new AbortController();
      pending.current = abort;
      const current = () => !abort.signal.aborted && controller.accepts(scope);
      if (!current()) return;
      clear();
      setBusy(true);
      if (!command) setData(undefined);
      try {
        const signal = AbortSignal.any([
          AbortSignal.timeout(15000),
          abort.signal,
        ]);
        const result =
          command && prior
            ? await change(scope, signal, prior, command)
            : { next: await read(scope, signal), preview: null };
        if (!current()) return;
        setData(result.next);
        setPreview(result.preview);
        if (command)
          setMessage(
            command.action === "preview"
              ? "Preview validated."
              : command.action === "save"
                ? "Draft saved."
                : "Published revision " + result.next.revision + ".",
          );
      } catch (e) {
        if (!current()) return;
        setData(undefined);
        setError(
          e instanceof WorkspaceError && e.status === 409
            ? "The preset or your access changed. Reload to see the current revision."
            : command
              ? "We could not confirm the result. Reload before trying again."
              : "Unable to verify preset access. Check your organization and permissions.",
        );
      } finally {
        if (current()) {
          setBusy(false);
          if (command) heading.current?.focus();
        }
      }
    },
    [scope, controller, clear],
  );
  useEffect(() => {
    function reload() {
      if (!document.hidden) void load();
    }
    function hide() {
      pending.current?.abort();
      setData(undefined);
      clear();
      setBusy(true);
    }
    function visible() {
      if (document.hidden) hide();
      else reload();
    }
    const start = window.setTimeout(reload, 0);
    document.addEventListener("visibilitychange", visible);
    window.addEventListener("pagehide", hide);
    window.addEventListener("pageshow", reload);
    return () => {
      clearTimeout(start);
      pending.current?.abort();
      document.removeEventListener("visibilitychange", visible);
      window.removeEventListener("pagehide", hide);
      window.removeEventListener("pageshow", reload);
    };
  }, [clear, load]);
  useEffect(() => {
    if (!data || busy) return;
    const baseline = pending.current;
    const abort = new AbortController();
    const timer = window.setInterval(async () => {
      try {
        const next = await read(
          scope,
          AbortSignal.any([abort.signal, AbortSignal.timeout(10000)]),
        );
        if (
          controller.accepts(scope) &&
          next.proof === data.proof &&
          next.can_edit === data.can_edit &&
          next.analytics_enabled === data.analytics_enabled
        )
          return;
      } catch {
        /* Hide private state when access cannot be verified. */
      }
      if (!abort.signal.aborted && baseline === pending.current) {
        clear();
        setData(undefined);
        setError("Access or preset settings changed. Reload to continue.");
      }
    }, 30000);
    return () => {
      window.clearInterval(timer);
      abort.abort();
    };
  }, [busy, controller, scope, data, clear]);
  useEffect(() => {
    if (!preview) return;
    const timer = window.setTimeout(
      () => {
        setPreview(null);
        setMessage("Preview expired. Validate the layout again.");
      },
      Math.max(0, preview.until - Date.now()),
    );
    return () => window.clearTimeout(timer);
  }, [preview]);

  return (
    <div className="preset-page">
      <h1 tabIndex={-1} ref={heading}>
        Dashboard presets
      </h1>
      <p>{name} · Organization administrator</p>
      <div role="status">{busy ? "Checking preset settings…" : message}</div>
      {error && (
        <div role="alert">
          <p>{error}</p>
          <button onClick={() => void load()}>Reload presets</button>
        </div>
      )}
      {data &&
        (!data.analytics_enabled ? (
          <p>Dashboard analytics is unavailable for this organization.</p>
        ) : !data.can_edit ? (
          <p>Dashboard presets require an organization administrator.</p>
        ) : (
          <Editor
            key={data.proof}
            name={name}
            data={data}
            busy={busy}
            preview={preview}
            clear={clear}
            commit={(cmd) => {
              if (!busy) void load(cmd, data);
            }}
          />
        ))}
    </div>
  );
}

function Editor({
  name,
  data,
  busy,
  preview,
  clear,
  commit,
}: {
  name: string;
  data: Settings;
  busy: boolean;
  preview: Preview | null;
  clear: () => void;
  commit: (command: Command) => void;
}) {
  const initial =
    data.draft ?? data.effective ?? layout("overview", "standard");
  const [value, setValue] = useState(initial);
  const [dirty, setDirty] = useState(false);
  const [feedback, setFeedback] = useState("");
  function edit(next: Preset, text = "") {
    setValue(next);
    setDirty(true);
    clear();
    setFeedback(text);
  }
  usePresentationDraft({
    label: "Dashboard preset",
    dirty: () => dirty,
    proof: () => data.proof,
    discard: () => {
      setDirty(false);
      setValue(initial);
      clear();
      setFeedback("");
    },
  });
  function move(index: number, step: number) {
    const widgets = [...value.widgets];
    const [item] = widgets.splice(index, 1);
    widgets.splice(index + step, 0, item);
    edit(
      { ...value, template: "custom", widgets },
      labels[item.key] + " moved to position " + (index + step + 1) + ".",
    );
  }
  const empty = !value.widgets.some((w) => w.visible);
  const confirm = (message: string) =>
    window.confirm(message + " for " + name + " (" + data.tenant_id + ")?");
  return (
    <fieldset disabled={busy}>
      <legend>Customer dashboard</legend>
      <p>
        These settings control the order and visibility of sections in Classic
        and Modern. They leave personal display preferences and financial
        permissions unchanged.
      </p>
      <p>
        Published revision {data.revision} ·{" "}
        {data.draft ? "Draft " + data.draft_revision : "No saved draft"}
      </p>
      {data.fallback && (
        <p role="alert">
          The published layout is unavailable. The approved fallback applies.
        </p>
      )}
      <section>
        <h2>Private draft</h2>
        <div className="preset-options">
          <label>
            Template
            <select
              value={value.template}
              onChange={(e) => {
                const template = e.target.value as Preset["template"];
                edit(
                  template === "custom"
                    ? { ...value, template }
                    : layout(template, value.density),
                );
              }}
            >
              {Object.entries(templates).map(([key, text]) => (
                <option key={key} value={key}>
                  {text}
                </option>
              ))}
            </select>
          </label>
          <label>
            Density
            <select
              value={value.density}
              onChange={(e) =>
                edit({
                  ...value,
                  density:
                    e.target.value === "compact" ? "compact" : "standard",
                })
              }
            >
              <option value="standard">Standard</option>
              <option value="compact">Compact</option>
            </select>
          </label>
        </div>
        <h3>Visible sections</h3>
        <p>
          Use the arrow buttons to reorder sections. Editing the list creates a
          custom layout.
        </p>
        <ol aria-label="Widget order">
          {value.widgets.map((widget, i) => {
            const title = labels[widget.key];
            return (
              <li key={widget.key} className="preset-line">
                <label>
                  <input
                    type="checkbox"
                    checked={widget.visible}
                    onChange={() =>
                      edit({
                        ...value,
                        template: "custom",
                        widgets: value.widgets.map((w) =>
                          w.key === widget.key
                            ? { ...w, visible: !w.visible }
                            : w,
                        ),
                      })
                    }
                  />
                  {title}
                </label>
                <button
                  aria-label={"Move " + title + " up"}
                  disabled={!i}
                  onClick={() => move(i, -1)}
                >
                  <ArrowUp size={18} aria-hidden="true" />
                </button>
                <button
                  aria-label={"Move " + title + " down"}
                  disabled={i === value.widgets.length - 1}
                  onClick={() => move(i, 1)}
                >
                  <ArrowDown size={18} aria-hidden="true" />
                </button>
              </li>
            );
          })}
        </ol>
        <div aria-live="polite">{feedback}</div>
        {empty ? (
          <p role="alert">Keep at least one section visible.</p>
        ) : (
          dirty && <p>Unsaved changes. Save your draft before publishing.</p>
        )}
        <div className="preset-actions">
          <button
            disabled={empty}
            onClick={() => commit({ action: "preview", preset: value })}
          >
            Validate and preview
          </button>
          <button
            disabled={empty}
            onClick={() => commit({ action: "save", preset: value })}
          >
            Save draft
          </button>
          <button
            className="preset-publish"
            disabled={!data.draft || dirty}
            onClick={() => {
              if (confirm("Publish the saved dashboard draft"))
                commit({ action: "publish" });
            }}
          >
            Publish draft
          </button>
        </div>
      </section>
      {preview && (
        <section aria-label="Synthetic preview">
          <h2>Synthetic preview</h2>
          <p>
            Layout only · No customer data · Expires{" "}
            {new Date(preview.until).toUTCString()}
          </p>
          <ol className={"preset-example " + preview.preset.density}>
            {preview.preset.widgets
              .filter((w) => w.visible)
              .map((w) => (
                <li key={w.key}>
                  <strong>{labels[w.key]}</strong>
                  <p>{descriptions[w.key]}</p>
                </li>
              ))}
          </ol>
        </section>
      )}
      <section>
        <h2>Publication history</h2>
        {!data.history.length && <p>No previous publications.</p>}
        {data.history.map((row) => (
          <article key={row.revision}>
            <h3>
              Revision {row.revision} · {templates[row.preset.template]}
            </h3>
            <p>
              {new Date(row.at).toUTCString()} · {row.preset.density}
            </p>
            <p>
              {row.preset.widgets
                .filter((w) => w.visible)
                .map((w) => labels[w.key])
                .join(" · ")}
            </p>
            {row.revision !== data.revision && (
              <button
                disabled={dirty}
                onClick={() => {
                  if (
                    confirm(
                      "Restore revision " +
                        row.revision +
                        " as a new publication",
                    )
                  )
                    commit({
                      action: "restore",
                      restore_revision: row.revision,
                    });
                }}
              >
                Restore revision {row.revision}
              </button>
            )}
          </article>
        ))}
      </section>
    </fieldset>
  );
}
