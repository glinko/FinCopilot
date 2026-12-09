"use client";

import Link from "next/link";
import { useEffect, useLayoutEffect, useRef, useState } from "react";
import {
  ArrowUpRight,
  Check,
  ChevronRight,
  Layers,
  List,
  Maximize2,
  Minus,
  Plus,
  RefreshCw,
  Search,
  ShieldCheck,
  Waypoints,
} from "lucide-react";
import { portalApi, type PortalData, type Task } from "@/lib/portal";
import {
  observerComponents,
  componentState,
  componentTasks,
  layers,
  stateLabels,
  taskState,
  type Component,
} from "@/lib/observer";
import { SESSION_VERIFIED } from "@/lib/session-events";
import "./platform-observer.css";

const short = (sha?: string) => (sha ? sha.slice(0, 10) : "Not recorded");
function Status({ state }: { state: string }) {
  return (
    <span className={`ob-status ob-${state}`}>
      <i />
      {stateLabels[state] ?? state}
    </span>
  );
}

export function PlatformObserver() {
  const [data, setData] = useState<PortalData | null>(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);
  const [refresh, setRefresh] = useState(0);
  const [query, setQuery] = useState("");
  const [phase, setPhase] = useState("all");
  const [status, setStatus] = useState("all");
  const [view, setView] = useState<"map" | "steps">("map");
  const [selection, setSelection] = useState("tenancy");
  const [zoom, setZoom] = useState(0.8);
  const [paths, setPaths] = useState<{ id: string; d: string }[]>([]);
  const [height, setHeight] = useState(1600);
  const canvas = useRef<HTMLDivElement>(null);
  const epoch = useRef(0);

  useEffect(() => {
    const requestEpoch = ++epoch.current;
    const controller = new AbortController();
    const signal = AbortSignal.any([
      controller.signal,
      AbortSignal.timeout(10000),
    ]);
    async function load() {
      try {
        const projects = await portalApi<{ id: string; name: string }[]>(
          "/projects",
          { signal },
        );
        const project = projects.find((p) => p.name === "Financial Copilot");
        if (!project)
          throw Error("Financial Copilot project access is unavailable.");
        const result = await portalApi<PortalData>(
          `/projects/${encodeURIComponent(project.id)}/progress`,
          { signal },
        );
        if (result.snapshot.project !== "Financial Copilot")
          throw Error(
            "The project snapshot does not match this component catalogue.",
          );
        if (!signal.aborted && epoch.current === requestEpoch) {
          setData(result);
          setError("");
        }
      } catch (e) {
        if (!controller.signal.aborted && epoch.current === requestEpoch) {
          setData(null);
          setError(e instanceof Error ? e.message : "Snapshot unavailable.");
        }
      } finally {
        if (!controller.signal.aborted && epoch.current === requestEpoch)
          setLoading(false);
      }
    }
    void load();
    return () => controller.abort();
  }, [refresh]);
  useEffect(() => {
    const clear = () => {
      ++epoch.current;
      setData(null);
      setLoading(false);
      setError("Project access changed. Refresh to verify your permissions.");
    };
    const verify = () => {
      setLoading(true);
      setRefresh((n) => n + 1);
    };
    window.addEventListener("portal-access-invalid", clear);
    window.addEventListener(SESSION_VERIFIED, verify);
    return () => {
      window.removeEventListener("portal-access-invalid", clear);
      window.removeEventListener(SESSION_VERIFIED, verify);
    };
  }, []);

  const tasks = data?.snapshot.phases.flatMap((p) => p.tasks) ?? [];
  const components = observerComponents(data);
  const term = query.trim().toLowerCase();
  function matches(task: Task) {
    return (
      (phase === "all" || task.id.startsWith(`P${phase}-`)) &&
      (status === "all" || taskState(task) === status) &&
      (!term ||
        `${task.id} ${task.title} ${task.description}`
          .toLowerCase()
          .includes(term))
    );
  }
  const visible = components.filter((node) => {
    const own = componentTasks(node, data);
    const componentMatch = `${node.title} ${node.summary} ${node.boundary}`
      .toLowerCase()
      .includes(term);
    if (!node.tasks.length)
      return (
        (phase === "all" || node.phases?.includes(Number(phase))) &&
        (status === "all" || status === "planned") &&
        (!term || componentMatch)
      );
    if (!data)
      return phase === "all" && status === "all" && (!term || componentMatch);
    return own.some(
      (t) =>
        (phase === "all" || t.id.startsWith(`P${phase}-`)) &&
        (status === "all" || taskState(t) === status) &&
        (!term ||
          componentMatch ||
          `${t.id} ${t.title} ${t.description}`.toLowerCase().includes(term)),
    );
  });
  const visibleKey = visible.map((n) => n.id).join("|");
  const selected = components.find((n) => n.id === selection) ?? components[0];
  const selectedTasks = componentTasks(selected, data);
  const selectedVisible = visible.some((n) => n.id === selection);
  const neighbors = new Set([
    selection,
    ...selected.related,
    ...components.filter((n) => n.related.includes(selection)).map((n) => n.id),
  ]);

  useLayoutEffect(() => {
    if (view !== "map" || !canvas.current) return;
    const root = canvas.current;
    const measure = () => {
      const base = root.getBoundingClientRect();
      setHeight(root.offsetHeight);
      const next: { id: string; d: string }[] = [];
      for (const node of visible) {
        for (const to of node.related) {
          if (node.id !== selection && to !== selection) continue;
          const a = root.querySelector<HTMLElement>(`[data-node="${node.id}"]`);
          const b = root.querySelector<HTMLElement>(`[data-node="${to}"]`);
          if (!a || !b) continue;
          const ar = a.getBoundingClientRect(),
            br = b.getBoundingClientRect();
          const x1 = (ar.left + ar.width / 2 - base.left) / zoom;
          const y1 = (ar.bottom - base.top) / zoom;
          const x2 = (br.left + br.width / 2 - base.left) / zoom;
          const y2 = (br.top - base.top) / zoom;
          const mid = (y1 + y2) / 2;
          next.push({
            id: `${node.id}-${to}`,
            d: `M ${x1} ${y1} C ${x1} ${mid}, ${x2} ${mid}, ${x2} ${y2}`,
          });
        }
      }
      setPaths(next);
    };
    measure();
    const observer = new ResizeObserver(measure);
    observer.observe(root);
    return () => observer.disconnect();
    // Geometry follows the visible node IDs, selection and scale, not data identity.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [visibleKey, selection, zoom, view]);

  function nodeButton(node: Component) {
    const own = componentTasks(node, data);
    const done = own.filter((t) => taskState(t) === "completed").length;
    return (
      <button
        key={node.id}
        data-node={node.id}
        className={`ob-node ${selection === node.id ? "ob-selected" : ""} ${selectedVisible && !neighbors.has(node.id) ? "ob-dimmed" : ""}`}
        aria-pressed={selection === node.id}
        onClick={() => setSelection(node.id)}
      >
        <span className="ob-node-top">
          <span>
            {node.phases
              ? `PHASE ${node.phases.join(" / ")}`
              : [...new Set(node.tasks.map((t) => t.split("-")[0].slice(1)))]
                  .map((p) => `P${p}`)
                  .join(" · ")}
          </span>
          <ChevronRight size={14} />
        </span>
        <strong>{node.title}</strong>
        <Status state={componentState(node, data)} />
        <span className="ob-node-foot">
          {node.tasks.length
            ? `${done} verified · ${node.tasks.length} linked steps`
            : "Future direction · no detailed pack"}
        </span>
      </button>
    );
  }

  return (
    <div className="ob-shell">
      <a className="ob-skip" href="#observer-main">
        Skip to platform map
      </a>
      <nav className="ob-rail" aria-label="Project navigation">
        <Link
          className="ob-logo"
          href="/roadmap/"
          aria-label="Financial Copilot roadmap"
        >
          F<span>·</span>
        </Link>
        <Link href="/roadmap/" title="Roadmap" aria-label="Roadmap">
          <List size={20} />
        </Link>
        <Link
          href="/observer"
          aria-current="page"
          title="Platform observer"
          aria-label="Platform observer"
        >
          <Waypoints size={21} />
        </Link>
        <span className="ob-rail-bottom">FC</span>
      </nav>
      <div className="ob-workspace">
        <header className="ob-header">
          <div>
            <span className="ob-eyebrow">
              FINANCIAL COPILOT / PROJECT INTELLIGENCE
            </span>
            <h1>
              Platform observer<span className="ob-beta">READ ONLY</span>
            </h1>
          </div>
          <Link className="ob-roadmap" href="/roadmap/">
            Open roadmap <ArrowUpRight size={15} />
          </Link>
        </header>
        <main id="observer-main">
          <section className="ob-intro">
            <div>
              <span className="ob-kicker">THE BIG PICTURE</span>
              <h2>One platform. Every moving part.</h2>
              <p>
                Explore how sources, financial intelligence, organizations and
                user experiences fit together.
              </p>
            </div>
            <div className="ob-source">
              <span className="ob-source-label">ROADMAP CHECKPOINT</span>
              <strong>
                {data?.snapshot.checkpoint ?? "Awaiting verified snapshot"}
              </strong>
              <span>
                {data
                  ? `Source ${short(data.snapshot.source_commit)}`
                  : "No completion claims without evidence"}
              </span>
            </div>
          </section>
          <div className="ob-health" aria-live="polite">
            {error ? (
              <span role="alert">{error}</span>
            ) : loading && !data ? (
              <span>Verifying project access and roadmap evidence…</span>
            ) : data?.stale ? (
              <span className="ob-warning">
                Snapshot is stale. Showing the last validated evidence; current
                progress may differ.
              </span>
            ) : (
              <span>
                <i />{" "}
                {data ? "Validated roadmap snapshot" : "Component catalogue"}
              </span>
            )}
            <button
              onClick={() => {
                setLoading(true);
                setRefresh((n) => n + 1);
              }}
              disabled={loading}
              aria-label="Refresh roadmap evidence"
            >
              <RefreshCw size={13} className={loading ? "ob-spin" : ""} />{" "}
              Refresh
            </button>
          </div>
          <section className="ob-toolbar" aria-label="Map controls">
            <div className="ob-switch">
              <button
                aria-pressed={view === "map"}
                onClick={() => setView("map")}
              >
                <Layers size={15} /> Architecture
              </button>
              <button
                aria-pressed={view === "steps"}
                onClick={() => setView("steps")}
              >
                <List size={15} /> All steps
              </button>
            </div>
            <label className="ob-search">
              <Search size={15} />
              <input
                aria-label="Search components and steps"
                placeholder="Search functions, components, P2-16…"
                value={query}
                onChange={(e) => setQuery(e.target.value)}
              />
            </label>
            <label className="ob-select">
              <span className="ob-sr">Phase</span>
              <select
                aria-label="Filter by phase"
                value={phase}
                onChange={(e) => setPhase(e.target.value)}
              >
                <option value="all">All phases</option>
                {Array.from({ length: 9 }, (_, i) => (
                  <option key={i} value={String(i)}>
                    Phase {String(i).padStart(2, "0")}
                  </option>
                ))}
              </select>
            </label>
            <label className="ob-select">
              <span className="ob-sr">Status</span>
              <select
                aria-label="Filter by status"
                value={status}
                onChange={(e) => setStatus(e.target.value)}
              >
                <option value="all">All statuses</option>
                {[
                  "completed",
                  "in_progress",
                  "planned",
                  "blocked",
                  "unknown",
                ].map((s) => (
                  <option key={s} value={s}>
                    {stateLabels[s]}
                  </option>
                ))}
              </select>
            </label>
          </section>
          <div className="ob-body">
            <section
              className="ob-map-area"
              aria-label={
                view === "map"
                  ? "Interactive component map"
                  : "Published roadmap inventory"
              }
            >
              <div className="ob-map-caption">
                <span>
                  {view === "map"
                    ? `${visible.length} components · select a block to trace its connections`
                    : `${tasks.filter(matches).length} matching published steps`}
                </span>
                {view === "map" && (
                  <div className="ob-zoom">
                    <button
                      aria-label="Zoom out"
                      disabled={zoom <= 0.5}
                      onClick={() => setZoom((z) => Math.max(0.5, z - 0.1))}
                    >
                      <Minus size={14} />
                    </button>
                    <output>{Math.round(zoom * 100)}%</output>
                    <button
                      aria-label="Zoom in"
                      disabled={zoom >= 1.3}
                      onClick={() => setZoom((z) => Math.min(1.3, z + 0.1))}
                    >
                      <Plus size={14} />
                    </button>
                    <button
                      aria-label="Reset map zoom"
                      onClick={() => setZoom(0.8)}
                    >
                      <Maximize2 size={14} />
                    </button>
                  </div>
                )}
              </div>
              {view === "map" ? (
                <div
                  className="ob-map-scroll"
                  role="region"
                  aria-label="Scrollable architecture map. All steps provides a text alternative."
                >
                  <div
                    className="ob-map-size"
                    style={{ width: 1300 * zoom, height: height * zoom }}
                  >
                    <div
                      ref={canvas}
                      className="ob-canvas"
                      style={{ transform: `scale(${zoom})` }}
                    >
                      <svg
                        className="ob-edges"
                        width="1300"
                        height={height}
                        aria-hidden="true"
                      >
                        <defs>
                          <marker
                            id="ob-arrow"
                            viewBox="0 0 8 8"
                            refX="7"
                            refY="4"
                            markerWidth="6"
                            markerHeight="6"
                            orient="auto-start-reverse"
                          >
                            <path d="M 0 0 L 8 4 L 0 8 z" />
                          </marker>
                        </defs>
                        {paths.map((p) => (
                          <path key={p.id} d={p.d} markerEnd="url(#ob-arrow)" />
                        ))}
                      </svg>
                      {layers.map((layer, index) => {
                        const nodes = visible.filter((n) => n.layer === index);
                        return nodes.length ? (
                          <section className="ob-layer" key={layer}>
                            <div className="ob-layer-heading">
                              <span>0{index + 1}</span>
                              <h3>{layer}</h3>
                              <small>{nodes.length} COMPONENTS</small>
                            </div>
                            <div className="ob-node-grid">
                              {nodes.map(nodeButton)}
                            </div>
                            {index === 2 && (
                              <>
                                <div
                                  className="ob-tenant-examples"
                                  aria-label="Illustrative tenant scopes, not live organizations"
                                >
                                  {["A", "B", "N"].map((letter) => (
                                    <article key={letter}>
                                      <span className="ob-example-label">
                                        ILLUSTRATIVE ORGANIZATION
                                      </span>
                                      <h4>
                                        Tenant {letter}{" "}
                                        <span>Isolated scope</span>
                                      </h4>
                                      <button
                                        onClick={() => setSelection("platform")}
                                      >
                                        Brand · capabilities · presets{" "}
                                        <ChevronRight size={12} />
                                      </button>
                                      <button
                                        onClick={() => setSelection("members")}
                                      >
                                        Tenant admin · members · invitations{" "}
                                        <ChevronRight size={12} />
                                      </button>
                                      <button
                                        onClick={() => setSelection("personal")}
                                      >
                                        Authorized users → financial workspaces{" "}
                                        <ChevronRight size={12} />
                                      </button>
                                      <small>
                                        Personal / Household / Business /
                                        Unified
                                      </small>
                                    </article>
                                  ))}
                                </div>
                                <p className="ob-isolation">
                                  <ShieldCheck size={14} /> Tenant A / Tenant B
                                  / Tenant N are isolated organization scopes.
                                  Membership ≠ financial access. Arrows describe
                                  relationships, not access grants.
                                </p>
                              </>
                            )}
                          </section>
                        ) : null;
                      })}
                      {!visible.length && (
                        <p className="ob-empty">
                          No components match these filters.
                        </p>
                      )}
                    </div>
                  </div>
                </div>
              ) : (
                <div className="ob-step-list">
                  {data?.snapshot.phases
                    .filter((p) => phase === "all" || p.id === Number(phase))
                    .map((p) => {
                      const own = p.tasks.filter(matches);
                      if (
                        !own.length &&
                        (p.tasks.length ||
                          (status !== "all" && status !== "planned") ||
                          (term &&
                            !`${p.title} ${p.description}`
                              .toLowerCase()
                              .includes(term)))
                      )
                        return null;
                      return (
                        <section key={p.id}>
                          <h3>
                            Phase {String(p.id).padStart(2, "0")} · {p.title}
                          </h3>
                          {!p.tasks.length && (
                            <p className="ob-concept">
                              Future direction · no detailed published task
                              pack. {p.description}
                            </p>
                          )}
                          {own.map((t) => (
                            <button
                              key={t.id}
                              className="ob-step-row"
                              aria-label={`${t.id} ${t.title} — ${stateLabels[taskState(t)]}`}
                              onClick={() => {
                                const n = components.find((c) =>
                                  c.tasks.includes(t.id),
                                );
                                if (n) setSelection(n.id);
                              }}
                            >
                              <code>{t.id}</code>
                              <span>{t.title}</span>
                              <Status state={taskState(t)} />
                            </button>
                          ))}
                        </section>
                      );
                    })}
                  {!data && (
                    <p className="ob-empty">
                      Step evidence is unavailable. Refresh after your project
                      access is verified.
                    </p>
                  )}
                  {data &&
                    !tasks.some(matches) &&
                    !data.snapshot.phases.some(
                      (p) =>
                        !p.tasks.length &&
                        (phase === "all" || p.id === Number(phase)) &&
                        (status === "all" || status === "planned") &&
                        (!term ||
                          `${p.title} ${p.description}`
                            .toLowerCase()
                            .includes(term)),
                    ) && (
                      <p className="ob-empty">No steps match these filters.</p>
                    )}
                </div>
              )}
              <div className="ob-legend" aria-label="Status legend">
                {[
                  "completed",
                  "mixed",
                  "in_progress",
                  "planned",
                  "blocked",
                  "unknown",
                ].map((s) => (
                  <Status key={s} state={s} />
                ))}
              </div>
            </section>
                <aside
              className="ob-detail"
              aria-label="Selected component details"
              aria-live="polite"
            >
              <span className="ob-kicker">COMPONENT INSPECTOR</span>
              <h2>{selected.title}</h2>
              <Status state={componentState(selected, data)} />
              {!selectedVisible && (
                <p className="ob-filter-note">
                  Selected component is outside the current map filters.
                </p>
              )}
              <p>{selected.summary}</p>
              <div className="ob-boundary">
                <ShieldCheck size={17} />
                <div>
                  <strong>Authority & scope boundary</strong>
                  <p>{selected.boundary}</p>
                </div>
              </div>
              <h3>
                Roadmap evidence <span>{selectedTasks.length} steps</span>
              </h3>
              <p className="ob-small">
                All linked steps are shown here, including steps outside the
                current filters. A verified step covers its recorded scope, not
                every possible capability.
              </p>
              {selected.tasks.length && !data ? (
                <p>Live evidence unavailable. No status is inferred.</p>
              ) : null}
              {selectedTasks.map((t) => (
                <details className="ob-task" key={t.id}>
                  <summary>
                    <code>{t.id}</code>
                    <span>{t.title}</span>
                    <Status state={taskState(t)} />
                  </summary>
                  <div>
                    <p>{t.description}</p>
                    {t.report_summary && <p>{t.report_summary}</p>}
                    <p>
                      <strong>Recorded state:</strong>{" "}
                      {t.status.replaceAll("_", " ")} ·{" "}
                      {t.acceptance?.accepted
                        ? "Closure evidence recorded"
                        : "No accepted closure recorded"}
                    </p>
                    {t.dependencies.length > 0 && (
                      <p>
                        <strong>Recommended predecessors:</strong>{" "}
                        {t.dependencies.join(", ")}. Actual technical and
                        authority gates still apply.
                      </p>
                    )}
                    {t.tests.length > 0 && (
                      <p>
                        <strong>Recorded checks:</strong> {t.tests.join(" · ")}
                      </p>
                    )}
                    {[...t.blockers, ...t.limitations].map((x, i) => (
                      <p key={i} className="ob-warning">
                        {x}
                      </p>
                    ))}
                    <Link
                      href={`/roadmap/#phase-${Number(t.id.split("-")[0].slice(1))}`}
                    >
                      Open phase in roadmap <ArrowUpRight size={12} />
                    </Link>
                  </div>
                </details>
              ))}
              {!selected.tasks.length && (
                <p className="ob-concept">
                  Phase {selected.phases?.join(" / ")} direction only. Detailed
                  task IDs and implementation evidence are not invented.
                </p>
              )}
              {selected.tasks.some(
                (id) => !selectedTasks.some((t) => t.id === id),
              ) &&
                data && (
                  <p className="ob-warning">
                    Some linked steps are absent from this authorized snapshot.
                    Component completion cannot be established.
                  </p>
                )}
              <h3>Related components</h3>
              <div className="ob-related">
                {components
                  .filter((n) => n.id !== selection && neighbors.has(n.id))
                  .map((n) => (
                    <button key={n.id} onClick={() => setSelection(n.id)}>
                      {n.title}
                      <ChevronRight size={13} />
                    </button>
                  ))}
                {neighbors.size === 1 && (
                  <p className="ob-small">No direct connection in this view.</p>
                )}
              </div>
              <div className="ob-runtime">
                <span className="ob-kicker">PUBLICATION IS SEPARATE</span>
                <p>
                  <strong>Roadmap source</strong>
                  <code>{short(data?.snapshot.source_commit)}</code>
                </p>
                <p>
                  <strong>Published runtime source</strong>
                  <code>{short(data?.release?.source_commit)}</code>
                </p>
                <p className="ob-small">
                  {data?.release
                    ? `Release: ${data.release.release_id}. `
                    : "No runtime receipt is available. "}
                  A completed step is not automatically deployed. This map does
                  not infer per-feature availability from Git ancestry.
                </p>
                {data?.deployment?.status === "candidate" && (
                  <p className="ob-warning">
                    A candidate deployment is under verification; it is not a
                    healthy publication receipt.
                  </p>
                )}
              </div>
            </aside>
          </div>
          <footer className="ob-footer">
            <span>
              <Check size={13} /> Architecture and plans only · no customer
              records
            </span>
            <span>
              {data
                ? `Snapshot ${new Date(data.snapshot.generated_at).toLocaleString("en-US")} · ${tasks.length} published steps`
                : "Awaiting authorized project evidence"}
            </span>
          </footer>
        </main>
      </div>
    </div>
  );
}
