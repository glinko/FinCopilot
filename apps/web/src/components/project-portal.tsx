"use client";
import Link from "next/link";
import { useEffect, useRef, useState } from "react";
import { ArrowUpRight, Check, ChevronRight, RefreshCw } from "lucide-react";
import { SignOut } from "@/components/session-guard";
import { PortalNotes } from "@/components/portal-notes";
import { portalApi as api, label, date, type PortalData } from "@/lib/portal";
import { SESSION_VERIFIED } from "@/lib/session-events";
import "./project-portal.css";
export function Badge({ value }: { value: string }) {
  return (
    <span className={"pp-badge pp-" + value}>
      {value === "completed" && <Check size={12} />} {label(value)}
    </span>
  );
}
export function ProjectPortal() {
  const accessEpoch = useRef(0);
  const [projects, setProjects] = useState<{ id: string; name: string }[]>([]),
    [project, setProject] = useState("");
  const [data, setData] = useState<PortalData | null>(null),
    [error, setError] = useState(""),
    [refresh, setRefresh] = useState(0);
  const [projectsLoaded, setProjectsLoaded] = useState(false);
  const [phase, setPhase] = useState<number | null | undefined>(undefined),
    [task, setTask] = useState<string | null>(null),
    [target, setTarget] = useState("project");
  useEffect(() => {
    const c = new AbortController();
    void api<{ id: string; name: string }[]>("/projects", { signal: c.signal })
      .then((items) => {
        if (c.signal.aborted) return;
        setProjects(items);
        setProject(items[0]?.id ?? "");
        setProjectsLoaded(true);
      })
      .catch((e) => {
        if (!c.signal.aborted) setError(e.message);
      });
    return () => c.abort();
  }, []);
  useEffect(() => {
    if (!project) return;
    const epoch = accessEpoch.current;
    const c = new AbortController();
    void api<PortalData>("/projects/" + project + "/progress", {
      signal: AbortSignal.any([c.signal, AbortSignal.timeout(4000)]),
    })
      .then((value) => {
        if (!c.signal.aborted && epoch === accessEpoch.current) {
          setError("");
          setData(value);
        }
      })
      .catch((e) => {
        if (!c.signal.aborted) {
          setData(null);
          setError(e.message);
        }
      });
    return () => c.abort();
  }, [project, refresh]);
  useEffect(() => {
    const verify = () => setRefresh((value) => value + 1);
    window.addEventListener(SESSION_VERIFIED, verify);
    return () => window.removeEventListener(SESSION_VERIFIED, verify);
  }, []);
  useEffect(() => {
    const clear = () => {
      ++accessEpoch.current;
      setData(null);
      setError("Project access changed. Refresh to verify your permissions.");
    };
    window.addEventListener("portal-access-invalid", clear);
    return () => window.removeEventListener("portal-access-invalid", clear);
  }, []);
  const current = data?.snapshot.phases.find(
    (p) => p.id === data.snapshot.current_phase,
  );
  const expandedPhase =
    phase === undefined ? data?.snapshot.current_phase : phase;
  return (
    <div className="pp-shell">
      <a className="pp-skip" href="#project-main">
        Skip to project progress
      </a>
      <aside className="pp-sidebar">
        <Link className="pp-brand" href="/">
          <span className="pp-mark">F</span>
          <span>
            Financial Copilot<small>PROJECT DEVELOPMENT</small>
          </span>
        </Link>
        <p className="pp-nav-label">PROJECT WORKSPACE</p>
        <a className="pp-nav-active" href="#project-main">
          ◈ &nbsp; Development roadmap
        </a>
        <a href="#discussion">Notes & discussion</a>
        <Link href="/observer">
          Platform observer <ArrowUpRight size={14} />
        </Link>
        <Link href="/">
          Product demo <ArrowUpRight size={14} />
        </Link>
        <p className="pp-nav-label">PHASES</p>
        <nav aria-label="Development phases">
          {data?.snapshot.phases.map((p) => (
            <a
              key={p.id}
              href={"#phase-" + p.id}
              onClick={() => setPhase(p.id)}
            >
              <span className="pp-mini-number">
                {String(p.id).padStart(2, "0")}
              </span>
              {p.title}
            </a>
          ))}
        </nav>
        <p className="pp-side-bottom">
          Review environment<small>Synthetic data only</small>
        </p>
      </aside>
      <div className="pp-content">
        <header className="pp-topbar">
          <span>
            Project workspace <ChevronRight size={13} /> Roadmap
          </span>
          <div>
            <Link href="/">
              Open product <ArrowUpRight size={14} />
            </Link>
            <SignOut />
          </div>
        </header>
        <main id="project-main" className="pp-main">
          <div className="pp-eyebrow">● &nbsp; NONPRODUCTION REVIEW</div>
          <div className="pp-heading">
            <div>
              <h1>Building Financial Copilot</h1>
              <p>
                A shared view of what we’re building, what’s accepted, and what
                comes next.
              </p>
            </div>
            <button
              className="pp-button"
              onClick={() => {
                setData(null);
                setTarget("project");
                setError("");
                setRefresh((n) => n + 1);
              }}
            >
              <RefreshCw size={14} />
              Refresh
            </button>
          </div>
          {error && (
            <div className="pp-alert" role="alert">
              {error}
            </div>
          )}
          {!projects.length && !projectsLoaded && !error && (
            <p role="status">
              Loading your authorized projects. Project membership grants no
              financial access.
            </p>
          )}
          {projectsLoaded && !projects.length && !error && (
            <p role="status">
              No projects are assigned to your account. Ask a project
              administrator for an individual invitation. Financial workspace
              access does not grant project access.
            </p>
          )}
          {projects.length > 1 && (
            <label>
              Project{" "}
              <select
                value={project}
                onChange={(e) => {
                  setData(null);
                  setPhase(undefined);
                  setTask(null);
                  setTarget("project");
                  setProject(e.target.value);
                }}
              >
                {projects.map((p) => (
                  <option key={p.id} value={p.id}>
                    {p.name}
                  </option>
                ))}
              </select>
            </label>
          )}
          {data && (
            <>
              {data.stale && (
                <div className="pp-alert" role="status">
                  Project data is stale or the latest synchronization failed.
                  Showing the last validated snapshot.
                </div>
              )}
              <div className="pp-stats">
                <div>
                  <span>Current phase</span>
                  <strong>
                    {String(data.snapshot.current_phase).padStart(2, "0")}
                    <small>{current?.title}</small>
                  </strong>
                </div>
                <div>
                  <span>Current phase acceptance</span>
                  <strong>
                    {current?.progress ?? "—"}
                    <em>{current?.progress !== null ? "%" : ""}</em>
                    <small>
                      {current?.mandatory
                        ? `${current.accepted} of ${current.mandatory} mandatory tasks accepted`
                        : current?.tasks.length
                          ? `${current.accepted} steps completed · phase total awaits approval`
                          : "Phase total awaits approval"}
                    </small>
                  </strong>
                </div>
                <div>
                  <span>Accepted checkpoint</span>
                  <strong>
                    {data.snapshot.checkpoint}
                    <small>
                      {data.snapshot.phases.length} phases planned · overall
                      progress not yet defined
                    </small>
                  </strong>
                </div>
                <div>
                  <span>Review deployment</span>
                  <strong className="pp-release-name">
                    {data.release?.release_id ?? "Not published"}
                    <small>
                      {data.release
                        ? date(data.release.released_at)
                        : "Source acceptance is separate from deployment"}
                    </small>
                  </strong>
                </div>
              </div>
              <div className="pp-section-heading">
                {data.deployment && (
                  <p role="status">
                    Running{" "}
                    {data.deployment.status === "candidate"
                      ? "private candidate — independent acceptance pending"
                      : "validated release"}
                    : {data.deployment.release_id} · commit{" "}
                    {data.deployment.source_commit.slice(0, 12)} · started{" "}
                    {date(data.deployment.started_at)}
                  </p>
                )}
                <div>
                  <h2>Development roadmap</h2>
                  <p>
                    Expand a phase to explore deliverables and independent
                    acceptance.
                  </p>
                </div>
                <span className="pp-sync">
                  Synced {date(data.snapshot.generated_at)}
                </span>
              </div>
              <div className="pp-phases">
                {data.snapshot.phases.map((p) => (
                  <section
                    className={
                      "pp-phase " +
                      (expandedPhase === p.id ? "pp-expanded" : "")
                    }
                    id={"phase-" + p.id}
                    key={p.id}
                  >
                    <button
                      className="pp-phase-toggle"
                      aria-label={`${String(p.id).padStart(2, "0")} ${p.title} — ${label(p.status)}`}
                      aria-expanded={expandedPhase === p.id}
                      aria-controls={"phase-body-" + p.id}
                      onClick={() => {
                        setPhase(expandedPhase === p.id ? null : p.id);
                        setTarget("phase:" + p.id);
                      }}
                    >
                      <span className="pp-phase-number">
                        {String(p.id).padStart(2, "0")}
                      </span>
                      <span className="pp-phase-title">
                        <strong>{p.title}</strong>
                        <small>{p.description}</small>
                      </span>
                      <span className="pp-phase-status">
                        <Badge value={p.status} />
                        <small>
                          {p.mandatory
                            ? p.accepted + "/" + p.mandatory + " accepted"
                            : p.tasks.length
                              ? p.accepted +
                                " steps completed · total awaits approval"
                              : "Detailed tasks not yet defined"}
                        </small>
                      </span>
                      <ChevronRight className="pp-chevron" size={17} />
                    </button>
                    {expandedPhase === p.id && (
                      <div id={"phase-body-" + p.id} className="pp-phase-body">
                        <p>
                          <strong>Expected outcome</strong> · {p.outcome}
                        </p>
                        <div className="pp-phase-meta">
                          <span>Documentation: {label(p.documentation)}</span>
                          <span>
                            Depends on:{" "}
                            {p.dependency_summary ||
                              (p.dependencies.length
                                ? p.dependencies
                                    .map((n) => "Phase " + n)
                                    .join(", ")
                                : "None")}
                          </span>
                          <span>Updated: {date(p.last_updated)}</span>
                        </div>
                        {p.progress !== null && (
                          <progress
                            max={100}
                            value={p.progress}
                            aria-label={
                              "Phase " + p.id + " accepted task progress"
                            }
                          />
                        )}
                        {!p.tasks.length && (
                          <p className="pp-empty">
                            No approved implementation pack exists for this
                            phase. No completion percentage is claimed.
                          </p>
                        )}
                        {!!p.tasks.length && p.mandatory === null && (
                          <p className="pp-empty">
                            Listed steps show the current plan and verified
                            completions. The phase total awaits approval; no
                            completion percentage is claimed.
                          </p>
                        )}
                        {p.tasks.map((t) => (
                          <div className="pp-task" key={t.id}>
                            <button
                              className="pp-task-toggle"
                              aria-label={`${t.id} ${t.title} ${label(t.status)}`}
                              aria-expanded={task === t.id}
                              onClick={() => {
                                setTask(task === t.id ? null : t.id);
                                setTarget(t.id);
                              }}
                            >
                              <span
                                className={
                                  "pp-task-check " +
                                  (t.status === "completed" &&
                                  t.acceptance?.accepted
                                    ? "pp-check-done"
                                    : "")
                                }
                              >
                                {t.status === "completed" &&
                                  t.acceptance?.accepted && <Check size={12} />}
                              </span>
                              <code>{t.id}</code>
                              <strong>{t.title}</strong>
                              <Badge value={t.status} />
                              <ChevronRight size={14} />
                            </button>
                            {task === t.id && (
                              <div className="pp-task-body">
                                <p>{t.description}</p>
                                <dl>
                                  <div>
                                    <dt>Dependencies</dt>
                                    <dd>
                                      {t.dependencies.join(", ") || "None"}
                                    </dd>
                                  </div>
                                  <div>
                                    <dt>Acceptance</dt>
                                    <dd>
                                      {t.acceptance?.accepted
                                        ? t.acceptance.evidence?.startsWith(
                                            "implementer-verified-",
                                          )
                                          ? "Verified step completion"
                                          : t.acceptance.evidence?.startsWith(
                                                "maintainer-",
                                              )
                                            ? "Maintainer accepted"
                                            : "Verified completion"
                                        : "Not accepted"}
                                    </dd>
                                  </div>
                                  <div>
                                    <dt>Last updated</dt>
                                    <dd>{date(t.last_updated)}</dd>
                                  </div>
                                </dl>
                                <p>{t.report_summary}</p>
                                <ul>
                                  {[
                                    ...t.tests,
                                    ...t.limitations,
                                    ...t.blockers,
                                  ].map((x, i) => (
                                    <li key={i}>{x}</li>
                                  ))}
                                </ul>
                                <p>
                                  Change requests:{" "}
                                  {t.changes.join(", ") || "None"}
                                </p>
                                <a
                                  href="#discussion"
                                  onClick={() => setTarget(t.id)}
                                >
                                  Discuss {t.id}
                                </a>
                              </div>
                            )}
                          </div>
                        ))}
                        <a
                          className="pp-phase-discuss"
                          href="#discussion"
                          onClick={() => setTarget("phase:" + p.id)}
                        >
                          Notes & attachments for this phase{" "}
                          <ArrowUpRight size={14} />
                        </a>
                      </div>
                    )}
                  </section>
                ))}
              </div>
              <div className="pp-changes">
                <h2>Approved changes & project history</h2>
                {data.snapshot.changes.map((c) => (
                  <article key={c.id}>
                    <Badge value={c.status} />
                    <button onClick={() => setTarget(c.id)}>
                      {c.id} · {c.title}
                    </button>
                    <p>{c.summary}</p>
                  </article>
                ))}
                <ul>
                  {data.snapshot.changelog.map((x, i) => (
                    <li key={i}>{x}</li>
                  ))}
                </ul>
              </div>
              <PortalNotes
                key={
                  project + ":" + target + ":" + data.actor_id + ":" + data.role
                }
                project={project}
                data={data}
                target={target}
                onTarget={setTarget}
              />
              <footer className="pp-footer">
                <span>
                  Repository source{" "}
                  <code>{data.snapshot.source_commit.slice(0, 12)}</code> ·
                  snapshot{" "}
                  <code>
                    {data.snapshot.source_content_digest.slice(0, 12)}
                  </code>
                </span>
                <span>
                  Review release:{" "}
                  {data.release?.source_commit.slice(0, 12) ?? "not published"}{" "}
                  · Synthetic financial data only
                </span>
              </footer>
            </>
          )}
        </main>
      </div>
    </div>
  );
}
