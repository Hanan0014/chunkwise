import { ChangeEvent, FormEvent, useEffect, useState } from "react";

import { request } from "./api";
import DocumentSearch from "./DocumentSearch";
import History from "./History";
import Notice from "./Notice";
import QuizPanel, { Level } from "./QuizPanel";

type Document = {
  id: number;
  filename: string;
  page_count: number;
  status: "queued" | "processing" | "ready" | "failed";
  error: string | null;
  course_id: number | null;
  created_at: string;
};

type Module = { id: number; name: string; document_count: number };

type Allowance = { used: number; per_day: number; left: number; class_has_budget: boolean };

const POLL_MS = 3000;
const LEVELS: { value: Level; label: string; hint: string }[] = [
  { value: "easy", label: "Easy", hint: "recall facts and terms" },
  { value: "medium", label: "Medium", hint: "understand and apply ideas" },
  { value: "hard", label: "Hard", hint: "analyse and compare" },
];
const STATUS: Record<Document["status"], { label: string; icon: string; tone: string }> = {
  ready: { label: "Ready", icon: "✓", tone: "chip-ready" },
  queued: { label: "Waiting", icon: "…", tone: "chip-busy" },
  processing: { label: "Reading", icon: "↻", tone: "chip-busy" },
  failed: { label: "Failed", icon: "!", tone: "chip-failed" },
};

export default function Library({ token, onUnauthorised }: { token: string; onUnauthorised: () => void }) {
  const [documents, setDocuments] = useState<Document[] | null>(null);
  const [modules, setModules] = useState<Module[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [searching, setSearching] = useState<number | null>(null);
  const [uploadInto, setUploadInto] = useState<number | null>(null);
  const [newModule, setNewModule] = useState("");
  const [addingModule, setAddingModule] = useState(false);
  const [level, setLevel] = useState<Level>("medium");
  const [submitted, setSubmitted] = useState(0); // refreshes the history after each quiz
  const [generated, setGenerated] = useState(0); // refreshes the allowance after each quiz
  const [allowance, setAllowance] = useState<Allowance | null>(null);

  useEffect(() => {
    request<Allowance>("/quiz-allowance", { token }).then((result) => {
      if (result.ok) setAllowance(result.data);
    });
  }, [token, generated]);

  function load() {
    request<Document[]>("/documents", { token }).then((result) => {
      if (result.ok) setDocuments(result.data);
      else if (result.status === 401) onUnauthorised();
      else setError(result.message);
    });
    request<Module[]>("/modules", { token }).then((result) => {
      if (result.ok) setModules(result.data);
    });
  }

  useEffect(load, [token]); // not onUnauthorised: it is a new function on every render

  // While anything is waiting or being processed, check again every few seconds.
  const pending = documents?.some((d) => d.status === "queued" || d.status === "processing");
  useEffect(() => {
    if (!pending) return;
    const timer = setInterval(load, POLL_MS);
    return () => clearInterval(timer);
  }, [pending, token]);

  async function upload(event: ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0];
    event.target.value = ""; // lets the same file be picked again after a rejection
    if (!file) return;
    const body = new FormData();
    body.append("file", file);
    if (uploadInto !== null) body.append("course_id", String(uploadInto));
    setBusy(true);
    setError(null);
    const result = await request<Document>("/documents", { method: "POST", body, token });
    setBusy(false);
    if (result.ok) load();
    else if (result.status === 401) onUnauthorised();
    else setError(result.message);
  }

  async function createModule(event: FormEvent) {
    event.preventDefault();
    setError(null);
    const result = await request<Module>("/modules", { method: "POST", body: { name: newModule }, token });
    if (!result.ok) return setError(result.message);
    setNewModule("");
    setAddingModule(false);
    setUploadInto(result.data.id);
    load();
  }

  async function move(documentId: number, courseId: number | null) {
    setError(null);
    const result = await request<Document>(`/documents/${documentId}/module`, {
      method: "PUT",
      body: { course_id: courseId },
      token,
    });
    if (result.ok) load();
    else setError(result.message);
  }

  const quizCallbacks = {
    token,
    level,
    onGenerated: () => setGenerated((n) => n + 1),
    onSubmitted: () => setSubmitted((n) => n + 1),
  };

  function card(document: Document) {
    const status = STATUS[document.status];
    return (
      <li className="card doc" key={document.id}>
        <div className="doc-head">
          <span className="doc-icon" aria-hidden="true">
            ▤
          </span>
          <div>
            <p className="doc-name">{document.filename}</p>
            <div className="doc-meta">
              <span className={`chip ${status.tone}`}>
                <span aria-hidden="true">{status.icon}</span> {status.label}
              </span>
              <span className="chip">{document.page_count} pages</span>
            </div>
          </div>
        </div>
        {document.status === "failed" && document.error && (
          <p className="message message-error">{document.error}</p>
        )}
        {(document.status === "queued" || document.status === "processing") && (
          <p className="muted small row">
            <span className="spinner" aria-hidden="true" />
            Reading and indexing the slides. This page updates on its own.
          </p>
        )}
        <div className="doc-actions">
          {document.status === "ready" && (
            <button
              className="btn btn-ghost"
              type="button"
              aria-expanded={searching === document.id}
              onClick={() => setSearching(searching === document.id ? null : document.id)}
            >
              {searching === document.id ? "Close search" : "Search"}
            </button>
          )}
          {modules.length > 0 && (
            <label className="row muted small">
              Module
              <select
                className="select select-inline"
                value={document.course_id ?? ""}
                onChange={(e) => move(document.id, e.target.value ? Number(e.target.value) : null)}
              >
                <option value="">None</option>
                {modules.map((m) => (
                  <option key={m.id} value={m.id}>
                    {m.name}
                  </option>
                ))}
              </select>
            </label>
          )}
        </div>
        {searching === document.id && <DocumentSearch documentId={document.id} token={token} />}
        {document.status === "ready" && (
          <QuizPanel generateUrl={`/documents/${document.id}/quizzes`} {...quizCallbacks} />
        )}
      </li>
    );
  }

  // On phones "Today" sits above the library, next to the quiz buttons; on wide screens, in the sidebar.
  function today(placement: string) {
    if (!allowance) return null;
    return (
      <section className={`card stack ${placement}`} aria-label="Quizzes left today">
        <h2 className="card-title">Today</h2>
        {allowance.class_has_budget ? (
          <>
            <p>
              <strong>
                {allowance.left} of {allowance.per_day}
              </strong>{" "}
              quizzes left
            </p>
            <div
              className="meter"
              role="meter"
              aria-valuemin={0}
              aria-valuemax={allowance.per_day}
              aria-valuenow={allowance.left}
              aria-label="Quizzes left today"
            >
              <div className="meter-fill" style={{ width: `${(allowance.left / allowance.per_day) * 100}%` }} />
            </div>
            <p className="muted small">Resets at 5:30 am Sri Lanka time.</p>
          </>
        ) : (
          <p className="message message-error">
            The class has used today's free AI allowance. Please come back tomorrow (it resets at 5:30 am
            Sri Lanka time).
          </p>
        )}
      </section>
    );
  }

  const usable = documents?.filter((d) => d.status !== "failed") ?? [];
  const failed = documents?.filter((d) => d.status === "failed") ?? [];
  const loose = usable.filter((d) => d.course_id === null);

  return (
    <div className="dashboard">
      <div className="stack">
        <section className="card stack" aria-labelledby="add-title">
          <h1 id="add-title" className="card-title">
            Add lecture slides
          </h1>
          <label className="dropzone">
            {busy ? (
              <span className="row">
                <span className="spinner" aria-hidden="true" /> Uploading…
              </span>
            ) : (
              <>
                <span className="dropzone-title">Choose a PDF</span>
                <span className="muted small">Text-based, up to 150 pages and 10 MB</span>
              </>
            )}
            <input type="file" accept="application/pdf,.pdf" onChange={upload} disabled={busy} />
          </label>
          <div className="spread">
            {modules.length > 0 ? (
              <label className="row muted small">
                Upload into
                <select
                  className="select select-inline"
                  value={uploadInto ?? ""}
                  onChange={(e) => setUploadInto(e.target.value ? Number(e.target.value) : null)}
                >
                  <option value="">No module</option>
                  {modules.map((m) => (
                    <option key={m.id} value={m.id}>
                      {m.name}
                    </option>
                  ))}
                </select>
              </label>
            ) : (
              <span className="muted small">Group a course's lectures into a module to quiz them together.</span>
            )}
            {!addingModule && (
              <button className="btn btn-ghost" type="button" onClick={() => setAddingModule(true)}>
                + New module
              </button>
            )}
          </div>
          {addingModule && (
            <form className="row" onSubmit={createModule}>
              <label className="visually-hidden" htmlFor="module-name">
                Module name
              </label>
              <input
                id="module-name"
                className="input"
                style={{ flex: 1, minWidth: 0 }}
                value={newModule}
                onChange={(e) => setNewModule(e.target.value)}
                placeholder="Module name, e.g. HCI"
                maxLength={100}
                required
                autoFocus
              />
              <button className="btn btn-primary" type="submit">
                Create
              </button>
              <button className="btn btn-secondary" type="button" onClick={() => setAddingModule(false)}>
                Cancel
              </button>
            </form>
          )}
          <Notice />
          {error && (
            <p className="message message-error" role="alert">
              {error}
            </p>
          )}
        </section>

        {today("only-narrow")}
        <div className="section-head">
          <h2 className="section-title">Your library</h2>
          <div className="stack" style={{ gap: 4 }}>
            <div className="segmented" role="group" aria-label="Quiz difficulty">
              {LEVELS.map((l) => (
                <button key={l.value} type="button" aria-pressed={level === l.value} onClick={() => setLevel(l.value)}>
                  {l.label}
                </button>
              ))}
            </div>
            <span className="muted small">{LEVELS.find((l) => l.value === level)?.hint}</span>
          </div>
        </div>

        {documents === null ? (
          !error && (
            <p className="muted row">
              <span className="spinner" aria-hidden="true" /> Loading your library…
            </p>
          )
        ) : documents.length === 0 && modules.length === 0 ? (
          <p className="card muted">No lecture slides yet. Add your first PDF above to make a quiz.</p>
        ) : (
          <>
            {modules.map((m) => {
              const inModule = usable.filter((d) => d.course_id === m.id);
              const ready = inModule.filter((d) => d.status === "ready").length;
              return (
                <section className="module-group" key={m.id} aria-label={`Module ${m.name}`}>
                  <div className="module-head">
                    <div>
                      <p className="module-kicker">Module</p>
                      <h3 className="module-name">{m.name}</h3>
                      <p className="muted small">
                        {inModule.length} PDFs · {ready} ready
                      </p>
                    </div>
                  </div>
                  {ready > 0 ? (
                    <QuizPanel
                      generateUrl={`/modules/${m.id}/quizzes`}
                      label="Quiz me on the whole module"
                      {...quizCallbacks}
                    />
                  ) : (
                    <p className="muted small">Add PDFs to this module to quiz on all of them at once.</p>
                  )}
                  {inModule.length > 0 && <ul className="doc-list">{inModule.map(card)}</ul>}
                </section>
              );
            })}
            {loose.length > 0 && (
              <section className="module-block" aria-label="PDFs not in a module">
                {modules.length > 0 && <h3 className="module-name">Not in a module</h3>}
                <ul className="doc-list">{loose.map(card)}</ul>
              </section>
            )}
            {failed.length > 0 && (
              <details className="attention">
                <summary>Needs attention ({failed.length})</summary>
                <ul className="doc-list">{failed.map(card)}</ul>
              </details>
            )}
          </>
        )}
      </div>

      <aside className="dashboard-side">
        {today("only-wide")}
        <History token={token} refreshKey={submitted} />
      </aside>
    </div>
  );
}
