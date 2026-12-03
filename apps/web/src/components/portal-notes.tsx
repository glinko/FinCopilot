"use client";
import { useEffect, useState } from "react";
import Image from "next/image";
import { Paperclip } from "lucide-react";
import { Badge } from "@/components/project-portal";
import { SESSION_VERIFIED } from "@/lib/session-events";
import {
  portalApi as api,
  proof,
  label,
  date,
  kinds,
  statuses,
  type Note,
  type Attachment,
  type PortalData,
} from "@/lib/portal";
export function PortalNotes({
  project,
  data,
  target,
  onTarget,
}: {
  project: string;
  data: PortalData;
  target: string;
  onTarget: (s: string) => void;
}) {
  const [notes, setNotes] = useState<Note[]>([]),
    [kind, setKind] = useState(""),
    [status, setStatus] = useState(""),
    [mine, setMine] = useState(false),
    [refresh, setRefresh] = useState(0);
  const [title, setTitle] = useState(""),
    [body, setBody] = useState(""),
    [type, setType] = useState("customer_feedback"),
    [visibility, setVisibility] = useState("customer"),
    [files, setFiles] = useState<File[]>([]);
  const [reply, setReply] = useState<Note | null>(null),
    [edit, setEdit] = useState<Note | null>(null),
    [busy, setBusy] = useState(false),
    [notice, setNotice] = useState(""),
    [error, setError] = useState("");
  const triage = ["administrator", "developer", "owner"].includes(data.role),
    writable = data.role !== "viewer";
  useEffect(() => {
    const verify = () => setRefresh((value) => value + 1);
    window.addEventListener(SESSION_VERIFIED, verify);
    return () => window.removeEventListener(SESSION_VERIFIED, verify);
  }, []);
  useEffect(() => {
    const c = new AbortController();
    const q = new URLSearchParams({
      target,
      ...(kind ? { kind } : {}),
      ...(status ? { status } : {}),
      ...(mine ? { author: data.actor_id } : {}),
    });
    void api<Note[]>("/projects/" + project + "/notes?" + q, {
      signal: AbortSignal.any([c.signal, AbortSignal.timeout(4000)]),
    })
      .then((value) => {
        if (!c.signal.aborted) setNotes(value);
      })
      .catch((e) => {
        if (!c.signal.aborted) {
          setNotes([]);
          setError(e.message);
          window.dispatchEvent(new Event("portal-access-invalid"));
        }
      });
    return () => c.abort();
  }, [project, data.actor_id, target, kind, status, mine, refresh]);
  function addFiles(items: File[]) {
    const valid = items.filter(
      (f) =>
        f.size > 0 &&
        f.size <= 20_000_000 &&
        [
          "image/png",
          "image/jpeg",
          "image/webp",
          "application/pdf",
          "text/plain",
        ].includes(f.type),
    );
    if (valid.length !== items.length)
      setNotice("Only PNG, JPEG, WebP, PDF and TXT up to 20 MB are supported.");
    setFiles((old) => [...old, ...valid].slice(0, 5));
  }
  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError("");
    try {
      const path = "/projects/" + project + "/notes";
      const saved = await api<{ id: string }>(
        path + (edit ? "/" + edit.id : ""),
        {
          method: edit ? "PATCH" : "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(
            edit
              ? { version: edit.version, title, body }
              : {
                  target: reply?.target ?? target,
                  kind: type,
                  title,
                  body,
                  visibility: reply?.visibility ?? visibility,
                  parent_id: reply?.id ?? null,
                },
          ),
        },
      );
      for (const f of files)
        await api(path + "/" + saved.id + "/attachments", {
          method: "POST",
          headers: {
            "Content-Type": f.type,
            "X-Filename": encodeURIComponent(f.name),
          },
          body: f,
        });
      setTitle("");
      setBody("");
      setFiles([]);
      setReply(null);
      setEdit(null);
      setNotice(
        "Saved. Attachments remain quarantined until content checks and malware scanning pass.",
      );
      setRefresh((n) => n + 1);
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }
  async function changeStatus(n: Note, next: string) {
    try {
      await api("/projects/" + project + "/notes/" + n.id, {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ version: n.version, status: next }),
      });
      setRefresh((i) => i + 1);
    } catch (e) {
      setError((e as Error).message);
    }
  }
  return (
    <section id="discussion" className="pp-discussion">
      <div className="pp-section-heading">
        <div>
          <h2>Notes & discussion</h2>
          <p>Feedback is reviewed through the existing approval process.</p>
        </div>
        <Badge value={data.role} />
      </div>
      {error && (
        <div className="pp-alert" role="alert">
          {error}
        </div>
      )}
      <div className="pp-filters">
        <label>
          Related to
          <select value={target} onChange={(e) => onTarget(e.target.value)}>
            <option value="project">Overall project</option>
            {data.snapshot.phases.map((p) => (
              <optgroup key={p.id} label={"Phase " + p.id + " · " + p.title}>
                <option value={"phase:" + p.id}>Entire phase {p.id}</option>
                {p.tasks.map((t) => (
                  <option key={t.id} value={t.id}>
                    {t.id} · {t.title}
                  </option>
                ))}
              </optgroup>
            ))}
            {data.snapshot.changes.map((c) => (
              <option key={c.id} value={c.id}>
                {c.id}
              </option>
            ))}
          </select>
        </label>
        <label>
          Type
          <select
            value={kind}
            onChange={(e) => {
              setNotes([]);
              setKind(e.target.value);
            }}
          >
            <option value="">All types</option>
            {kinds.map((x) => (
              <option key={x} value={x}>
                {label(x)}
              </option>
            ))}
          </select>
        </label>
        <label>
          Resolution
          <select
            value={status}
            onChange={(e) => {
              setNotes([]);
              setStatus(e.target.value);
            }}
          >
            <option value="">All statuses</option>
            {statuses.map((x) => (
              <option key={x} value={x}>
                {label(x)}
              </option>
            ))}
          </select>
        </label>
        <label>
          Author
          <select
            value={mine ? "me" : "all"}
            onChange={(e) => {
              setNotes([]);
              setMine(e.target.value === "me");
            }}
          >
            <option value="all">All authors</option>
            <option value="me">My notes</option>
          </select>
        </label>
      </div>
      {!notes.length && (
        <p className="pp-empty">
          No visible notes for these filters. Start the conversation below.
        </p>
      )}
      {notes.map((n) => (
        <NoteCard
          key={n.id + ":" + n.version}
          note={n}
          project={project}
          mine={n.author_id === data.actor_id}
          triage={triage}
          writable={writable}
          administrator={data.role === "administrator"}
          onDeleted={() => setRefresh((n) => n + 1)}
          onError={setError}
          onReply={() => {
            setReply(n);
            setEdit(null);
            setTitle(("Re: " + n.title).slice(0, 160));
            setBody("");
            document.getElementById("note-composer")?.scrollIntoView();
          }}
          onEdit={() => {
            setEdit(n);
            setReply(null);
            setTitle(n.title);
            setBody(n.body);
            document.getElementById("note-composer")?.scrollIntoView();
          }}
          onStatus={(s) => void changeStatus(n, s)}
        />
      ))}
      {writable ? (
        <form
          id="note-composer"
          className="pp-composer"
          onSubmit={submit}
          onDragOver={(e) => e.preventDefault()}
          onDrop={(e) => {
            e.preventDefault();
            addFiles(Array.from(e.dataTransfer.files));
          }}
        >
          <h3>
            {edit
              ? "Edit your note"
              : reply
                ? "Reply to discussion"
                : "Add a note"}
          </h3>
          {reply && <p>Replying to {reply.title}</p>}
          <div className="pp-form-row">
            <label>
              Note type
              <select
                disabled={!!edit}
                value={type}
                onChange={(e) => setType(e.target.value)}
              >
                {kinds.map((x) => (
                  <option key={x} value={x}>
                    {label(x)}
                  </option>
                ))}
              </select>
            </label>
            {triage && !reply && !edit && (
              <label>
                Visibility
                <select
                  value={visibility}
                  onChange={(e) => setVisibility(e.target.value)}
                >
                  <option value="customer">Customer visible</option>
                  <option value="internal">Internal only</option>
                </select>
              </label>
            )}
          </div>
          <label>
            Title
            <input
              required
              maxLength={160}
              value={title}
              onChange={(e) => setTitle(e.target.value)}
            />
          </label>
          <label>
            Your note
            <textarea
              required
              rows={5}
              maxLength={20000}
              value={body}
              onChange={(e) => setBody(e.target.value)}
              onPaste={(e) => {
                const items = Array.from(e.clipboardData.files).filter((f) =>
                  f.type.startsWith("image/"),
                );
                if (items.length) {
                  e.preventDefault();
                  addFiles(items);
                }
              }}
              placeholder="Feedback, a question, or a proposed change…"
            />
          </label>
          <label className="pp-dropzone">
            <Paperclip size={16} />
            Attach files, drop them here, or paste an image into your note
            <input
              type="file"
              multiple
              accept="image/png,image/jpeg,image/webp,application/pdf,text/plain"
              onChange={(e) => {
                addFiles(Array.from(e.target.files ?? []));
                e.target.value = "";
              }}
            />
            <small>
              PNG, JPEG, WebP, PDF, TXT · 20 MB per file · quarantined until
              scanned
            </small>
          </label>
          {files.map((f, i) => (
            <button
              type="button"
              key={i}
              onClick={() => setFiles((old) => old.filter((_, n) => n !== i))}
            >
              {f.name} · Remove
            </button>
          ))}
          <p className="pp-feedback-rule">
            Feedback never automatically changes specifications, task status, or
            agent instructions.
          </p>
          <div className="pp-form-actions">
            <button className="pp-primary" disabled={busy}>
              {busy ? "Saving…" : edit ? "Save changes" : "Add note"}
            </button>
            {(reply || edit) && (
              <button
                type="button"
                onClick={() => {
                  setEdit(null);
                  setReply(null);
                  setTitle("");
                  setBody("");
                }}
              >
                Cancel
              </button>
            )}
            <span role="status">{notice}</span>
          </div>
        </form>
      ) : (
        <p className="pp-empty">
          Your viewer role permits reading. Ask the project administrator for
          feedback access.
        </p>
      )}
    </section>
  );
}
function NoteCard({
  note,
  project,
  mine,
  triage,
  writable,
  administrator,
  onDeleted,
  onReply,
  onEdit,
  onStatus,
  onError,
}: {
  note: Note;
  project: string;
  mine: boolean;
  triage: boolean;
  writable: boolean;
  administrator: boolean;
  onDeleted: () => void;
  onReply: () => void;
  onEdit: () => void;
  onStatus: (s: string) => void;
  onError: (s: string) => void;
}) {
  const [deleted, setDeleted] = useState<string[]>([]),
    [preview, setPreview] = useState<string | null>(null),
    [history, setHistory] = useState<string[]>([]);
  const files = (note.attachments ?? []).filter(
    (file) => !deleted.includes(file.id),
  );
  useEffect(
    () => () => {
      if (preview) URL.revokeObjectURL(preview);
    },
    [preview],
  );
  async function download(f: Attachment, image = false) {
    try {
      const s = await proof();
      const r = await fetch(
        "/api/v1/portal/projects/" + project + "/attachments/" + f.id,
        {
          headers: { "X-Session-Generation": s.session_generation },
          cache: "no-store",
          signal: AbortSignal.timeout(25000),
        },
      );
      if (!r.ok)
        throw Error(
          "Attachment unavailable or has not passed security checks.",
        );
      const url = URL.createObjectURL(await r.blob());
      if (image) setPreview(url);
      else {
        const link = document.createElement("a");
        link.href = url;
        link.download = f.name;
        link.click();
        setTimeout(() => URL.revokeObjectURL(url), 1000);
      }
    } catch (e) {
      onError((e as Error).message);
    }
  }
  return (
    <article className="pp-note">
      <div className="pp-note-head">
        <span className="pp-avatar">{mine ? "Y" : "P"}</span>
        <div>
          <strong>
            {mine ? "You" : "Project member · " + note.author_id.slice(0, 8)}
          </strong>
          <small>
            {date(note.created_at)}
            {note.updated_at !== note.created_at ? " · Edited" : ""}
          </small>
        </div>
        <Badge value={note.status} />
        {note.visibility === "internal" && <Badge value="internal" />}
      </div>
      <span className="pp-note-type">
        {label(note.kind)} · {note.target}
        {note.parent_id ? " · Reply" : ""}
      </span>
      <h3>{note.title}</h3>
      <p className="pp-note-text">{note.body}</p>
      {files.map((f) => (
        <div className="pp-attachment" key={f.id}>
          <Paperclip size={14} />
          <span>
            {f.name}
            <small>
              {(f.size / 1000).toFixed(0)} KB · {label(f.state)}
            </small>
          </span>
          {f.state === "clean" && (
            <>
              <button onClick={() => void download(f)}>Download</button>
              {f.media_type.startsWith("image/") && (
                <button onClick={() => void download(f, true)}>Preview</button>
              )}
            </>
          )}
          {mine && writable && f.state !== "deleted" && (
            <button
              onClick={async () => {
                try {
                  await api("/projects/" + project + "/attachments/" + f.id, {
                    method: "DELETE",
                  });
                  setDeleted((old) => [...old, f.id]);
                } catch (e) {
                  onError((e as Error).message);
                }
              }}
            >
              Delete
            </button>
          )}
        </div>
      ))}
      {preview && (
        <div className="pp-preview">
          <button onClick={() => setPreview(null)}>Close image preview</button>
          {/* Unoptimized blob previews never send private files to an image proxy. */}
          <Image
            unoptimized
            width={960}
            height={640}
            src={preview}
            alt="User-submitted attachment preview"
          />
        </div>
      )}
      <div className="pp-note-actions">
        {writable && !note.redacted && <button onClick={onReply}>Reply</button>}
        {mine && writable && !note.redacted && (
          <button onClick={onEdit}>Edit</button>
        )}
        {mine && writable && note.status !== "archived" && (
          <button onClick={() => onStatus("archived")}>Archive</button>
        )}
        {triage && !note.redacted && (
          <label>
            Resolution
            <select
              value={note.status}
              onChange={(e) => onStatus(e.target.value)}
            >
              {statuses.map((s) => (
                <option key={s} value={s}>
                  {label(s)}
                </option>
              ))}
            </select>
          </label>
        )}
        {administrator && !note.redacted && (
          <button
            onClick={async () => {
              if (
                !window.confirm(
                  "Remove this note and its attachments from customer view? Administrator audit and recovery history are retained.",
                )
              )
                return;
              try {
                await api(
                  "/projects/" +
                    project +
                    "/notes/" +
                    note.id +
                    "?version=" +
                    note.version,
                  { method: "DELETE" },
                );
                onDeleted();
              } catch (error) {
                onError((error as Error).message);
              }
            }}
          >
            Delete note
          </button>
        )}
        <button
          onClick={async () => {
            try {
              const items = await api<{ action: string; created_at: string }[]>(
                "/projects/" + project + "/notes/" + note.id + "/history",
              );
              setHistory(
                items.map(
                  (x) =>
                    date(x.created_at) + " · " + label(x.action.toLowerCase()),
                ),
              );
            } catch (e) {
              onError((e as Error).message);
            }
          }}
        >
          History
        </button>
      </div>
      {history.length > 0 && (
        <ul>
          {history.map((x, i) => (
            <li key={i}>{x}</li>
          ))}
        </ul>
      )}
    </article>
  );
}
