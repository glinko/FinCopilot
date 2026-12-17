"use client";
import Link from "next/link";
import { useEffect, useRef, useState } from "react";
import {
  organization,
  read,
  write,
  validate,
  Unavailable,
  type Command,
  type Snapshot,
  type Source,
} from "./client";
import "./publication.css";

const modes = {
  closed: "Closed",
  invite_only: "By invitation",
  approval_required: "Requires approval",
  open_customer: "Open to customers",
};

type Preview = { snapshot: Snapshot; until: number };
type Loaded = { source: Source; preview?: Preview };
const limit = () => AbortSignal.timeout(15000);

export function Publication() {
  const [id, setId] = useState("");
  const [loaded, setLoaded] = useState<Loaded>();
  const [busy, setBusy] = useState(false);
  const [notice, setNotice] = useState("");
  const [error, setError] = useState("");
  const active = useRef<AbortController | null>(null);
  const heading = useRef<HTMLHeadingElement>(null);
  async function run(target: string, prior?: Source, command?: Command) {
    active.current?.abort();
    const controller = new AbortController();
    active.current = controller;
    const signal = AbortSignal.any([controller.signal, limit()]);
    setBusy(true);
    setNotice("");
    setError("");
    if (!command) setLoaded(undefined);
    try {
      let next: Loaded,
        message = "";
      if (prior && command) {
        const { current, data } = await write(prior, command, signal);
        next = { source: current };
        if (command.action === "preview") {
          const until = Date.parse(data.expires_at ?? "");
          if (!Number.isFinite(until) || until <= Date.now() || !data.preview)
            throw new Unavailable(409);
          next.preview = {
            snapshot: data.preview,
            until: Math.min(Date.now() + 300000, until),
          };
          message = "Preview validated.";
        } else
          message =
            command.action === "save"
              ? "Draft saved."
              : "Published revision " +
                current.value.publication_revision +
                ".";
      } else next = { source: await read(target, signal) };
      if (controller.signal.aborted) return;
      setLoaded(next);
      setNotice(message);
    } catch (e) {
      if (controller.signal.aborted) return;
      const code = e instanceof Unavailable ? e.status : 0;
      if (code !== 422) setLoaded(undefined);
      setError(
        code === 409
          ? "This version or your session changed. Open settings again before continuing."
          : code === 422
            ? "The server rejected these settings. Check the policy and colors."
            : code === 404
              ? "Settings unavailable. Check the organization and your publication grant."
              : command
                ? "Result unconfirmed. Reopen settings to check the current revision."
                : "Unable to verify publication access. Open settings again.",
      );
    } finally {
      if (!controller.signal.aborted) {
        setBusy(false);
        heading.current?.focus();
      }
    }
  }
  useEffect(() => {
    function clear() {
      active.current?.abort();
      setLoaded(undefined);
      setError("");
      setNotice("");
      setBusy(false);
    }
    function address() {
      clear();
      const target = location.hash.slice(1).toLowerCase();
      setId(organization.test(target) ? target : "");
      if (organization.test(target) && !document.hidden) void run(target);
    }
    function hide() {
      if (document.hidden) clear();
    }
    const timer = window.setTimeout(address, 0);
    window.addEventListener("hashchange", address);
    window.addEventListener("pagehide", clear);
    document.addEventListener("visibilitychange", hide);
    return () => {
      window.clearTimeout(timer);
      active.current?.abort();
      window.removeEventListener("hashchange", address);
      window.removeEventListener("pagehide", clear);
      document.removeEventListener("visibilitychange", hide);
    };
  }, []);
  useEffect(() => {
    if (!loaded || busy) return;
    const baseline = active.current;
    const controller = new AbortController();
    const { identity, value } = loaded.source;
    const timer = window.setInterval(async () => {
      try {
        const fresh = await read(
          value.tenant_id,
          AbortSignal.any([controller.signal, limit()]),
          identity,
        );
        if (fresh.value.proof === value.proof) return;
      } catch {
        /* Discard the previous view on unverifiable access. */
      }
      if (!controller.signal.aborted && baseline === active.current) {
        setLoaded(undefined);
        setNotice("");
        setError("Access or settings changed. Open settings again.");
      }
    }, 30000);
    return () => {
      controller.abort();
      window.clearInterval(timer);
    };
  }, [busy, loaded]);
  useEffect(() => {
    if (!loaded?.preview) return;
    const timer = window.setTimeout(
      () => {
        setLoaded((previous) =>
          previous === loaded ? { source: loaded.source } : previous,
        );
        setNotice("Preview expired. Validate again.");
      },
      Math.max(0, loaded.preview.until - Date.now()),
    );
    return () => window.clearTimeout(timer);
  }, [loaded]);

  return (
    <main className="pub-shell">
      <header>
        <Link href="/platform">Organization registry</Link>
        <span>Isolated test · Synthetic data</span>
      </header>
      <h1 tabIndex={-1} ref={heading}>
        Organization publication
      </h1>
      <p>Manage the entry page and registration rules for one organization.</p>
      <form
        className="pub-row"
        onSubmit={(e) => {
          e.preventDefault();
          void run(id);
        }}
      >
        <label>
          Organization ID
          <input
            value={id}
            required
            maxLength={36}
            autoComplete="off"
            pattern={organization.source}
            disabled={busy}
            onChange={(e) => {
              active.current?.abort();
              setId(e.target.value.trim().toLowerCase());
              setLoaded(undefined);
              setNotice("");
              setError("");
            }}
          />
        </label>
        <button disabled={busy}>
          {loaded ? "Reload settings" : "Open settings"}
        </button>
      </form>
      <div role="status">{busy ? "Checking settings…" : notice}</div>
      {error && <p role="alert">{error}</p>}
      {loaded && (
        <Editor
          key={loaded.source.value.proof}
          loaded={loaded}
          busy={busy}
          clearPreview={() => {
            setNotice("");
            setError("");
            if (loaded.preview) setLoaded({ source: loaded.source });
          }}
          commit={(command) => {
            if (!busy) void run(id, loaded.source, command);
          }}
        />
      )}
    </main>
  );
}

function initial(source: Source): Snapshot {
  const c = source.value;
  const previous = c.draft ?? c.current;
  const brand = previous?.brand;
  return {
    brand: {
      display_name: brand?.display_name ?? "",
      accent_color: brand?.accent_color ?? "#245cbd",
      canvas_color: brand?.canvas_color ?? "#f6f8fb",
      text_color: brand?.text_color ?? "#16283f",
      logo_asset: "orbit",
      logo_revision: 1,
      terms_path: "/terms",
      privacy_path: "/privacy",
      support_path: "/support",
      enrollment_mode: brand?.enrollment_mode ?? "closed",
      allowed_methods: ["username_password"],
    },
    capabilities: previous?.capabilities ?? {
      customer_registration: false,
      dashboard_analytics: false,
    },
  };
}

function Editor({
  loaded,
  busy,
  clearPreview,
  commit,
}: {
  loaded: Loaded;
  busy: boolean;
  clearPreview: () => void;
  commit: (cmd: Command) => void;
}) {
  const c = loaded.source.value;
  const [edited, setEdited] = useState(() => initial(loaded.source));
  const [dirty, setDirty] = useState(false);
  const [reason, setReason] = useState<"branding" | "policy">("branding");
  const [invalid, setInvalid] = useState("");
  const b = edited.brand;
  const caps = edited.capabilities;
  function edit(patch: Partial<Snapshot["brand"]>, permissions = caps) {
    setEdited({ brand: { ...b, ...patch }, capabilities: permissions });
    setDirty(true);
    setInvalid("");
    clearPreview();
  }
  function check(action: "preview" | "save") {
    const issue = validate(edited);
    if (issue) {
      setInvalid(issue);
      return;
    }
    commit({ action, snapshot: edited, reason });
  }
  return (
    <fieldset disabled={busy} className="pub-editor">
      <legend>Publication settings</legend>
      <section aria-label="Current publication">
        <h2>{c.current?.brand.display_name ?? "Not published"}</h2>
        <p>
          Public revision {c.publication_revision} ·{" "}
          {c.draft ? "Draft " + c.draft_revision : "No saved draft"} · Catalog{" "}
          {c.catalog_version}
        </p>
        {c.current && (
          <p>Registration · {modes[c.current.brand.enrollment_mode]}</p>
        )}
      </section>
      <section>
        <h2>Private draft</h2>
        <label>
          Display name
          <input
            required
            maxLength={100}
            value={b.display_name}
            onChange={(e) => edit({ display_name: e.target.value })}
          />
        </label>
        <div className="pub-row">
          {(
            [
              ["accent_color", "Accent color"],
              ["canvas_color", "Page color"],
              ["text_color", "Text color"],
            ] as const
          ).map(([key, label]) => (
            <label key={key}>
              {label}
              <input
                value={b[key]}
                maxLength={7}
                spellCheck={false}
                onChange={(e) => edit({ [key]: e.target.value })}
              />
            </label>
          ))}
        </div>
        <p>
          Use #RRGGBB. Text and accent colors need at least 4.5 to 1 contrast
          against the page.
        </p>
        <h3>Access policy</h3>
        <label className="pub-option">
          <input
            type="checkbox"
            disabled={!c.ceiling.customer_registration}
            checked={caps.customer_registration}
            onChange={(e) =>
              edit(e.target.checked ? {} : { enrollment_mode: "closed" }, {
                ...caps,
                customer_registration: e.target.checked,
              })
            }
          />
          Customer registration
        </label>
        <label>
          Registration policy
          <select
            disabled={
              !caps.customer_registration || !c.ceiling.customer_registration
            }
            value={b.enrollment_mode}
            onChange={(e) =>
              edit({
                enrollment_mode: e.target.value as typeof b.enrollment_mode,
              })
            }
          >
            {Object.entries(modes).map(([value, name]) => (
              <option value={value} key={value}>
                {name}
              </option>
            ))}
          </select>
        </label>
        <label className="pub-option">
          <input
            type="checkbox"
            disabled={!c.ceiling.dashboard_analytics}
            checked={caps.dashboard_analytics}
            onChange={(e) =>
              edit({}, { ...caps, dashboard_analytics: e.target.checked })
            }
          />
          Dashboard analytics
        </label>
        <p>
          Platform limits control which options are available. Each person still
          needs permission to see financial data.
        </p>
        <p>Approved logo · Orbit v1. Sign-in · Username and password only.</p>
        <details>
          <summary>Registration agreements</summary>
          <p>Publishing does not record customer acceptance.</p>
          {[c.documents.terms, c.documents.privacy].map((doc) => (
            <div key={doc.kind}>
              <h3>
                {doc.kind === "terms" ? "Terms" : "Privacy"} · Version{" "}
                {doc.version}
              </h3>
              <p>{doc.content}</p>
            </div>
          ))}
        </details>
        <label>
          Reason for change
          <select
            value={reason}
            onChange={(e) =>
              setReason(e.target.value === "policy" ? "policy" : "branding")
            }
          >
            <option value="branding">Branding</option>
            <option value="policy">Policy</option>
          </select>
        </label>
        {invalid && <p role="alert">{invalid}</p>}
        {dirty && <p>Unsaved changes. Save the draft before publishing.</p>}
        <div className="pub-row">
          <button onClick={() => check("preview")}>Validate and preview</button>
          <button onClick={() => check("save")}>Save draft</button>
          <button
            className="pub-primary"
            disabled={!c.draft || dirty}
            onClick={() => {
              if (
                c.draft &&
                !dirty &&
                window.confirm(
                  "Publish the saved draft for " +
                    c.draft.brand.display_name +
                    " to organization " +
                    c.tenant_id +
                    "? Existing registration attempts may need to restart.",
                )
              )
                commit({ action: "publish", reason });
            }}
          >
            Publish draft
          </button>
        </div>
      </section>
      {loaded.preview && <PreviewCard preview={loaded.preview} />}
      <section>
        <h2>Publication history</h2>
        {!c.history.length && <p>No publication history yet.</p>}
        {c.history.map((row) => (
          <article key={row.revision}>
            <h3>
              Revision {row.revision} · {row.snapshot.brand.display_name}
            </h3>
            <p>
              {new Date(row.at).toUTCString()} · {row.reason} ·{" "}
              {row.published ? "Published" : "Withdrawn"}
            </p>
            <p>
              {modes[row.snapshot.brand.enrollment_mode]} · Dashboard analytics{" "}
              {row.snapshot.capabilities.dashboard_analytics
                ? "allowed"
                : "off"}
            </p>
            {row.published && row.revision !== c.publication_revision && (
              <button
                disabled={!!validate(row.snapshot) || dirty}
                onClick={() => {
                  if (
                    window.confirm(
                      "Restore revision " +
                        row.revision +
                        " for organization " +
                        c.tenant_id +
                        " as a new publication? Current policy limits still apply.",
                    )
                  )
                    commit({
                      action: "restore",
                      reason: "recovery",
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

function PreviewCard({ preview }: { preview: Preview }) {
  const b = preview.snapshot.brand;
  return (
    <section aria-label="Private preview">
      <h2>Private preview</h2>
      <p>Synthetic sign-in · Expires {new Date(preview.until).toUTCString()}</p>
      <div
        className="pub-example"
        style={{ backgroundColor: b.canvas_color, color: b.text_color }}
      >
        {/* eslint-disable-next-line @next/next/no-img-element */}
        <img src="/brand/orbit-v1.svg" width={36} height={36} alt="" />
        <h3>{b.display_name}</h3>
        <p>Sign in with your username and password</p>
        <strong style={{ color: b.accent_color }}>
          Registration · {modes[b.enrollment_mode]}
        </strong>
        <p>Terms · Privacy · Support</p>
      </div>
    </section>
  );
}
