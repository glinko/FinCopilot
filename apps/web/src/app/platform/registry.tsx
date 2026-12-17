"use client";
import Link from "next/link";
import { useState, useRef, useEffect, type FormEvent } from "react";
import { Pin, PinOff, ArrowUp, ArrowDown } from "lucide-react";
import {
  execute,
  loadRegistry,
  type Command,
  type View,
  type Tenant,
  type Query,
  type Preferences,
} from "./client";
import { Findings } from "./findings";
import { Statistics } from "./statistics";
import "./registry.css";

const initial: Query = { q: "", status: "all", sort: "name", offset: 0 };
type Data = Awaited<ReturnType<typeof loadRegistry>>;
function fields(event: FormEvent<HTMLFormElement>) {
  event.preventDefault();
  const data = new FormData(event.currentTarget);
  return (field: string) => String(data.get(field) ?? "").trim();
}
export function Registry() {
  const [data, setData] = useState<Data>();
  const [query, setQuery] = useState(initial);
  const [message, setMessage] = useState("");
  const [failed, setFailed] = useState(false);
  const current = useRef<AbortController | null>(null);
  const title = useRef<HTMLHeadingElement>(null);
  const registry = data?.registry;
  const prefs = registry?.preferences;
  const selected = registry?.selected;
  async function reload(
    next = initial,
    id?: string,
    key?: string,
    command?: Command,
  ) {
    current.current?.abort();
    const controller = new AbortController();
    current.current = controller;
    const signal = AbortSignal.any([
      controller.signal,
      AbortSignal.timeout(30000),
    ]);
    setData(undefined);
    setFailed(false);
    setMessage(command ? "Saving…" : "Checking access…");
    try {
      let notice = "";
      if (command && key) {
        const result = await execute(signal, key, command);
        if ("code" in result) {
          notice = "Issue updated.";
        } else if ("tenant_id" in result) {
          if (command.kind !== "accept") id = result.tenant_id;
          notice =
            result.display_name +
            " · " +
            result.status +
            " · revision " +
            result.revision;
        } else notice = "Preferences saved.";
      }
      const fresh = await loadRegistry(signal, next, id, key);
      if (controller.signal.aborted) return;
      setData(fresh);
      setQuery(next);
      setMessage(notice);
    } catch (e) {
      if (controller.signal.aborted) return;
      setFailed(true);
      setMessage(
        e instanceof Error && e.message === "409"
          ? "The session or record changed. Refresh before continuing."
          : command
            ? "Result unconfirmed. Refresh and check the current record before trying again."
            : "Access unavailable. Check your sign-in and permissions.",
      );
    }
    if (!controller.signal.aborted) title.current?.focus();
  }
  useEffect(() => {
    function refresh() {
      void reload();
    }
    function hide() {
      current.current?.abort();
      setData(undefined);
      setMessage("");
    }
    function change() {
      if (document.hidden) hide();
      else refresh();
    }
    const starter = setTimeout(refresh, 0);
    document.addEventListener("visibilitychange", change);
    window.addEventListener("pagehide", hide);
    window.addEventListener("pageshow", refresh);
    return () => {
      clearTimeout(starter);
      current.current?.abort();
      document.removeEventListener("visibilitychange", change);
      window.removeEventListener("pagehide", hide);
      window.removeEventListener("pageshow", refresh);
    };
  }, []);
  useEffect(() => {
    if (!data) return;
    const controller = new AbortController();
    const before = current.current;
    // A polling read can only invalidate this snapshot, never replace drafts or replay writes.
    const timer = setInterval(async () => {
      if (
        document.hidden ||
        before !== current.current ||
        controller.signal.aborted
      )
        return;
      try {
        const latest = await loadRegistry(
          AbortSignal.any([controller.signal, AbortSignal.timeout(10000)]),
          query,
          selected?.tenant_id,
          data.key,
        );
        // A server clock tick alone must not discard an edit. Only auto-refresh
        // findings after verifying that every other access boundary is unchanged.
        const withoutQueue = (key: string, value: unknown) =>
          key === "findings" ? null : value;
        if (
          JSON.stringify(latest, withoutQueue) ===
          JSON.stringify(data, withoutQueue)
        ) {
          if (
            !controller.signal.aborted &&
            before === current.current &&
            latest.registry?.findings
          )
            setData(latest);
          return;
        }
      } catch {
        /* A failed recheck must also hide prior information. */
      }
      if (!controller.signal.aborted && before === current.current) {
        setData(undefined);
        setMessage("Access or records changed. Refresh before continuing.");
        setFailed(true);
      }
    }, 30000);
    return () => {
      controller.abort();
      clearInterval(timer);
    };
  }, [data, query, selected]);
  function open(next: Query, id?: string) {
    void reload(next, id, data?.key);
  }
  function commit(command: Command) {
    if (data) void reload(query, selected?.tenant_id, data.key, command);
  }
  function save(changes: Partial<Preferences>) {
    if (prefs && !prefs.incompatible_views)
      commit({ kind: "save", preferences: { ...prefs, ...changes } });
  }
  function pin(t: Tenant) {
    if (!prefs || t.status !== "active") return null;
    const ids = prefs.pinned_tenant_ids,
      pinned = ids.includes(t.tenant_id);
    return (
      <button
        type="button"
        aria-label={(pinned ? "Unpin " : "Pin ") + t.display_name}
        aria-pressed={pinned}
        disabled={!!prefs.incompatible_views || (!pinned && ids.length >= 20)}
        onClick={() =>
          save({
            pinned_tenant_ids: pinned
              ? ids.filter((x) => x !== t.tenant_id)
              : [...ids, t.tenant_id],
          })
        }
      >
        {pinned ? <PinOff size={17} /> : <Pin size={17} />}
      </button>
    );
  }
  function move(i: number, by: number) {
    if (!prefs) return;
    const ids = [...prefs.pinned_tenant_ids];
    [ids[i], ids[i + by]] = [ids[i + by], ids[i]];
    save({ pinned_tenant_ids: ids });
  }
  return (
    <main className="org-registry">
      <header>
        <Link href="/">FinCopilot</Link>
        <span>Isolated test · Synthetic data</span>
      </header>
      <h1 ref={title} tabIndex={-1}>
        {selected?.display_name ??
          (registry ? "Organizations" : "Organization access")}
      </h1>
      <div role={failed ? "alert" : "status"}>{message}</div>
      {failed && <button onClick={() => void reload()}>Refresh access</button>}
      {data && !selected && (
        <section>
          <h2>First administrator invitations</h2>
          {!data.inbox.items.length && <p>No pending invitations.</p>}
          {data.inbox.items.map((i) => (
            <div key={i.invitation_id}>
              <strong>{i.display_name}</strong>
              <p>
                Expires {new Date(i.expires_at).toLocaleString()}. This role
                grants no access to financial records.
              </p>
              <button
                onClick={() => {
                  if (
                    window.confirm(
                      "Accept administrator access for " + i.display_name + "?",
                    )
                  )
                    commit({ kind: "accept", invitation_id: i.invitation_id });
                }}
              >
                Accept invitation
              </button>
            </div>
          ))}
        </section>
      )}
      {registry && prefs && !selected && (
        <>
          {!!prefs.incompatible_views && (
            <p role="alert">
              An older saved filter cannot be applied. Preference editing is
              disabled.
            </p>
          )}
          {registry.pins.length > 0 && (
            <section>
              <h2>Pinned</h2>
              {registry.pins.map((t, i) => (
                <div className="org-line" key={t.tenant_id}>
                  <button
                    className="org-link"
                    onClick={() => open(query, t.tenant_id)}
                  >
                    {t.display_name}
                  </button>
                  <button
                    aria-label={"Move up " + t.display_name}
                    disabled={i === 0 || !!prefs.incompatible_views}
                    onClick={() => move(i, -1)}
                  >
                    <ArrowUp size={17} />
                  </button>
                  <button
                    aria-label={"Move down " + t.display_name}
                    disabled={
                      i === registry.pins.length - 1 ||
                      !!prefs.incompatible_views
                    }
                    onClick={() => move(i, 1)}
                  >
                    <ArrowDown size={17} />
                  </button>
                  {pin(t)}
                </div>
              ))}
            </section>
          )}
          <section>
            <h2>Registry</h2>
            <form
              onSubmit={(e) => {
                const f = fields(e);
                open({
                  q: f("q"),
                  status: f("status") as Query["status"],
                  sort: f("sort") as Query["sort"],
                  offset: 0,
                });
              }}
            >
              <label>
                Name or slug
                <input name="q" maxLength={64} defaultValue={query.q} />
              </label>
              <label>
                Status
                <select name="status" defaultValue={query.status}>
                  {["all", "draft", "active", "suspended", "archived"].map(
                    (s) => (
                      <option key={s}>{s}</option>
                    ),
                  )}
                </select>
              </label>
              <label>
                Sort
                <select name="sort" defaultValue={query.sort}>
                  <option value="name">Name</option>
                  <option value="newest">Newest</option>
                </select>
              </label>
              <button className="org-primary">Apply filters</button>
            </form>
            {prefs.saved_views.map((v) => (
              <div className="org-line" key={v.name}>
                <button
                  className="org-link"
                  onClick={() =>
                    open({ q: v.q, status: v.status, sort: v.sort, offset: 0 })
                  }
                >
                  {v.name}
                </button>
                <button
                  disabled={!!prefs.incompatible_views}
                  onClick={() =>
                    save({
                      saved_views: prefs.saved_views.filter(
                        (x) => x.name !== v.name,
                      ),
                    })
                  }
                >
                  Remove filter
                </button>
              </div>
            ))}
            {!prefs.incompatible_views && prefs.saved_views.length < 10 && (
              <form
                onSubmit={(e) => {
                  const name = fields(e)("name");
                  const v: View = {
                    q: query.q,
                    status: query.status,
                    sort: query.sort,
                    name,
                    schema_version: 1,
                  };
                  save({ saved_views: [...prefs.saved_views, v] });
                }}
              >
                <label>
                  Personal filter name
                  <input required name="name" maxLength={40} />
                </label>
                <button>Save applied filters</button>
              </form>
            )}
            <p>
              Showing {registry.page.items.length}{" "}
              {registry.page.items.length === 1
                ? "organization"
                : "organizations"}{" "}
              · Page {1 + query.offset / 25}
              {query.offset === 10000 && registry.page.items.length === 25
                ? " · Refine your filters to see more results."
                : ""}
            </p>
            {registry.page.items.map((t) => (
              <div key={t.tenant_id} className="org-line">
                <button
                  className="org-link"
                  onClick={() => open(query, t.tenant_id)}
                >
                  {t.display_name}
                  <small>{t.slug}</small>
                </button>
                <span>{t.status}</span>
                {pin(t)}
              </div>
            ))}
            <nav aria-label="Registry pages">
              <button
                disabled={!query.offset}
                onClick={() => open({ ...query, offset: query.offset - 25 })}
              >
                Previous
              </button>{" "}
              <button
                disabled={!registry.page.next_offset}
                onClick={() =>
                  open({ ...query, offset: registry.page.next_offset ?? 0 })
                }
              >
                Next
              </button>
            </nav>
          </section>
          {registry.lifecycle && (
            <section>
              <h2>New organization</h2>
              <p>Drafts are unpublished and closed to registration.</p>
              <form
                onSubmit={(e) => {
                  const f = fields(e);
                  commit({
                    kind: "create",
                    display_name: f("name"),
                    slug: f("slug"),
                  });
                }}
              >
                <label>
                  Display name
                  <input required name="name" maxLength={80} />
                </label>
                <label>
                  Slug
                  <input
                    required
                    name="slug"
                    maxLength={63}
                    pattern="[a-z][a-z0-9\-]{0,62}"
                  />
                </label>
                <button>Create draft</button>
              </form>
            </section>
          )}
        </>
      )}
      {selected && registry && (
        <>
          <button onClick={() => open(query)}>Back to registry</button>
          <section>
            <h2>{selected.slug}</h2>
            <div className="org-line">
              <span>
                {selected.status} · revision {selected.revision}
              </span>
              {pin(selected)}
            </div>
            <p>
              {selected.has_admin
                ? "Administrator assigned"
                : "No active administrator"}
            </p>
            {registry.bootstrap &&
              selected.status === "draft" &&
              (selected.bootstrap_id ? (
                <>
                  <p>
                    Invitation expires{" "}
                    {new Date(selected.bootstrap_expires_at!).toLocaleString()}
                  </p>
                  <button
                    onClick={() =>
                      commit({
                        kind: "revoke",
                        tenant: selected,
                        invitation_id: selected.bootstrap_id!,
                      })
                    }
                  >
                    Revoke invitation
                  </button>
                </>
              ) : (
                <form
                  onSubmit={(e) => {
                    const recipient_subject = fields(e)("subject");
                    if (
                      window.confirm(
                        "Invite this verified identity to administer " +
                          selected.display_name +
                          "?",
                      )
                    )
                      commit({
                        kind: "issue",
                        tenant: selected,
                        recipient_subject,
                      });
                  }}
                >
                  <label>
                    Verified identity subject
                    <input
                      required
                      maxLength={255}
                      autoComplete="off"
                      name="subject"
                    />
                  </label>
                  <button>Invite for 24 hours</button>
                </form>
              ))}
          </section>
          {registry.findings && (
            <Findings
              queue={registry.findings}
              tenant={selected.tenant_id}
              refresh={() => open(query, selected.tenant_id)}
              submit={(change) => commit({ kind: "incident", change })}
            />
          )}
          {registry.statistics && <Statistics snapshot={registry.statistics} />}
          {registry.lifecycle && (
            <Lifecycle tenant={selected} commit={commit} />
          )}
        </>
      )}
    </main>
  );
}
function Lifecycle({
  tenant: t,
  commit,
}: {
  tenant: Tenant;
  commit: (c: Command) => void;
}) {
  type Change = Extract<Command, { kind: "lifecycle" }>;
  const actions: Change["action"][] = [];
  if (t.status === "active") actions.push("suspend");
  if (t.status !== "archived") actions.push("archive");
  if (t.has_admin && (t.status === "suspended" || t.status === "archived"))
    actions.push("reactivate");
  if (!actions.length) return null;
  return (
    <section>
      <h2>Change status</h2>
      <p>
        Suspending or archiving removes availability. Records are preserved.
        Reactivation does not resume previous sessions or publish the
        organization.
      </p>
      <form
        onSubmit={(e) => {
          const f = fields(e);
          const action = f("action") as Change["action"];
          if (
            window.confirm(action + " " + t.display_name + " (" + t.slug + ")?")
          )
            commit({
              kind: "lifecycle",
              tenant: t,
              action,
              reason: f("reason") as Change["reason"],
            });
        }}
      >
        <label>
          Action
          <select name="action">
            {actions.map((a) => (
              <option key={a}>{a}</option>
            ))}
          </select>
        </label>
        <label>
          Reason
          <select name="reason" required defaultValue="">
            <option value="">Choose a reason</option>
            <option value="security">Security</option>
            <option value="maintenance">Maintenance</option>
            <option value="customer_request">Customer request</option>
            <option value="recovery">Recovery</option>
          </select>
        </label>
        <button>Review change</button>
      </form>
    </section>
  );
}
