import { ChangeEvent, KeyboardEvent, PointerEvent, useEffect, useState } from "react";

import { request } from "./api";
import DocumentSearch from "./DocumentSearch";
import History from "./History";
import Notice from "./Notice";
import QuizPanel, { Level } from "./QuizPanel";
import ThemeToggle from "./ThemeToggle";

type Document = {
  id: number;
  filename: string;
  page_count: number;
  status: "queued" | "processing" | "ready" | "failed";
  error: string | null;
  course_id: number | null;
  position: number;
  created_at: string;
};
type Module = { id: number; name: string; document_count: number };
type Allowance = { used: number; per_day: number; left: number; class_has_budget: boolean };
// What the main area shows: one module, the "new module" start page, unsorted PDFs, or results.
type View = { kind: "module"; id: number } | { kind: "new" } | { kind: "unsorted" } | { kind: "results" };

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

// "07- PACT Analysis.pdf" -> "PACT Analysis": a module named after its first lecture.
function nameFromFile(filename: string): string {
  const base = filename
    .replace(/\.pdf$/i, "")
    .replace(/^[\s\dLl]*[-–_.)\s]+/, "") // leading lecture numbers: "07- ", "L9 -"
    .replace(/[-_\s]+(final|draft)$/i, "") // trailing "-Final", "_draft"
    .replace(/_+/g, " ")
    .trim();
  return (base || filename).slice(0, 100);
}

export default function Workspace({
  token,
  email,
  onLogOut,
}: {
  token: string;
  email: string | null;
  onLogOut: () => void;
}) {
  const [documents, setDocuments] = useState<Document[] | null>(null);
  const [modules, setModules] = useState<Module[]>([]);
  const [view, setView] = useState<View | null>(null);
  const [drawer, setDrawer] = useState(false);
  const [level, setLevel] = useState<Level>("medium");
  const [allowance, setAllowance] = useState<Allowance | null>(null);
  const [generated, setGenerated] = useState(0); // refreshes the allowance after each quiz
  const [submitted, setSubmitted] = useState(0); // refreshes the results after each quiz

  useEffect(() => {
    request<Allowance>("/quiz-allowance", { token }).then((result) => {
      if (result.ok) setAllowance(result.data);
    });
  }, [token, generated]);

  async function load(): Promise<Module[]> {
    const [docs, mods] = await Promise.all([
      request<Document[]>("/documents", { token }),
      request<Module[]>("/modules", { token }),
    ]);
    if (!docs.ok && docs.status === 401) onLogOut();
    if (docs.ok) setDocuments(docs.data);
    const list = mods.ok ? mods.data : [];
    setModules(list);
    return list;
  }

  useEffect(() => {
    load().then((list) => setView((v) => v ?? (list.length ? { kind: "module", id: list[0].id } : { kind: "new" })));
  }, [token]); // not load: it is a new function on every render

  // While anything is waiting or being processed, check again every few seconds.
  const pending = documents?.some((d) => d.status === "queued" || d.status === "processing");
  useEffect(() => {
    if (!pending) return;
    const timer = setInterval(load, POLL_MS);
    return () => clearInterval(timer);
  }, [pending, token]);

  function go(next: View) {
    setView(next);
    setDrawer(false);
  }

  const unsorted = documents?.filter((d) => d.course_id === null) ?? [];
  const current = view?.kind === "module" ? modules.find((m) => m.id === view.id) : undefined;
  const title =
    view?.kind === "module" ? current?.name ?? "Module" : view?.kind === "results" ? "Your results" : view?.kind === "unsorted" ? "Unsorted" : "New module";
  const quizProps = {
    token,
    level,
    onGenerated: () => setGenerated((n) => n + 1),
    onSubmitted: () => setSubmitted((n) => n + 1),
  };

  return (
    <div className={`workspace${drawer ? " sidebar-open" : ""}`}>
      <nav className="sidebar" aria-label="Modules">
        <div className="side-head">
          <div className="brand">
            <span className="brand-mark" aria-hidden="true">
              ✦
            </span>
            Chunkwise
          </div>
          <button className="icon-btn mobile-only" type="button" aria-label="Close menu" onClick={() => setDrawer(false)}>
            ×
          </button>
        </div>
        <button className="btn btn-primary btn-block" type="button" onClick={() => go({ kind: "new" })}>
          + New module
        </button>
        <p className="side-label">Your modules</p>
        {modules.length === 0 ? (
          <p className="muted small" style={{ padding: "0 8px" }}>
            None yet. Upload a lecture PDF to start one.
          </p>
        ) : (
          <ul className="side-list">
            {modules.map((m) => (
              <li key={m.id}>
                <button
                  className="side-item"
                  type="button"
                  aria-current={view?.kind === "module" && view.id === m.id ? "page" : undefined}
                  onClick={() => go({ kind: "module", id: m.id })}
                >
                  <span className="side-item-name">{m.name}</span>
                  <span className="side-count" aria-label={`${m.document_count} PDFs`}>
                    {m.document_count}
                  </span>
                </button>
              </li>
            ))}
            {unsorted.length > 0 && (
              <li>
                <button
                  className="side-item"
                  type="button"
                  aria-current={view?.kind === "unsorted" ? "page" : undefined}
                  onClick={() => go({ kind: "unsorted" })}
                >
                  <span className="side-item-name">Unsorted</span>
                  <span className="side-count">{unsorted.length}</span>
                </button>
              </li>
            )}
          </ul>
        )}
        <p className="side-label">Practice</p>
        <ul className="side-list">
          <li>
            <button
              className="side-item"
              type="button"
              aria-current={view?.kind === "results" ? "page" : undefined}
              onClick={() => go({ kind: "results" })}
            >
              <span className="side-item-name">Your results</span>
            </button>
          </li>
        </ul>
        <div className="side-foot">
          {allowance &&
            (allowance.class_has_budget ? (
              <div className="stack" style={{ gap: 6 }}>
                <p className="small">
                  <strong>
                    {allowance.left} of {allowance.per_day}
                  </strong>{" "}
                  quizzes left today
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
              </div>
            ) : (
              <p className="message message-error small">
                The class has used today's free AI allowance. Please come back tomorrow (5:30 am).
              </p>
            ))}
          {email && <p className="side-email">{email}</p>}
          <ThemeToggle className="btn btn-secondary btn-block" />
          <button className="btn btn-secondary btn-block" type="button" onClick={onLogOut}>
            Log out
          </button>
        </div>
      </nav>
      {drawer && <button className="scrim" type="button" aria-label="Close menu" onClick={() => setDrawer(false)} />}

      <div className="main">
        <div className="mobile-bar">
          <button className="icon-btn" type="button" aria-label="Open modules menu" aria-expanded={drawer} onClick={() => setDrawer(true)}>
            ☰
          </button>
          <span className="mobile-title">{title}</span>
        </div>
        <main className="main-inner">
          {view === null || documents === null ? (
            <p className="muted row">
              <span className="spinner" aria-hidden="true" /> Loading your modules…
            </p>
          ) : view.kind === "new" ? (
            <StartModule
              token={token}
              modules={modules}
              onCreated={async (id) => {
                await load();
                go({ kind: "module", id });
              }}
            />
          ) : view.kind === "results" ? (
            <>
              <div className="page-head">
                <h1 className="page-title">Your results</h1>
              </div>
              <History token={token} refreshKey={submitted} />
            </>
          ) : (
            <ModuleView
              key={view.kind === "module" ? view.id : "unsorted"}
              token={token}
              module={current ?? null}
              documents={view.kind === "module" ? documents.filter((d) => d.course_id === view.id) : unsorted}
              level={level}
              onLevel={setLevel}
              quizProps={quizProps}
              onChanged={load}
            />
          )}
        </main>
      </div>
    </div>
  );
}

// The empty page behind "+ New module": the first upload names and creates the module.
function StartModule({
  token,
  modules,
  onCreated,
}: {
  token: string;
  modules: Module[];
  onCreated: (id: number) => void;
}) {
  const [name, setName] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function upload(event: ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0];
    event.target.value = "";
    if (!file) return;
    setBusy(true);
    setError(null);
    // Upload first: a rejected PDF (scanned, too long) leaves no empty module behind.
    const body = new FormData();
    body.append("file", file);
    const uploaded = await request<Document>("/documents", { method: "POST", body, token });
    if (!uploaded.ok) {
      setBusy(false);
      return setError(uploaded.message);
    }
    const wanted = name.trim() || nameFromFile(file.name);
    const taken = new Set(modules.map((m) => m.name.toLowerCase()));
    let candidate = wanted;
    for (let n = 2; taken.has(candidate.toLowerCase()); n++) candidate = `${wanted} ${n}`;
    const created = await request<Module>("/modules", { method: "POST", body: { name: candidate }, token });
    if (!created.ok) {
      setBusy(false);
      return setError(created.message);
    }
    await request(`/documents/${uploaded.data.id}/module`, {
      method: "PUT",
      body: { course_id: created.data.id },
      token,
    });
    setBusy(false);
    onCreated(created.data.id);
  }

  return (
    <section className="start" aria-labelledby="start-title">
      <h1 id="start-title" className="page-title">
        Start a new module
      </h1>
      <p className="muted">
        Upload your first lecture PDF. The module is named after it, and you can add the rest of the course's
        lectures afterwards.
      </p>
      <label className="field" style={{ textAlign: "left" }}>
        Module name (optional)
        <input
          className="input"
          value={name}
          onChange={(e) => setName(e.target.value)}
          placeholder="Leave empty to use the PDF's name"
          maxLength={100}
        />
      </label>
      <label className="dropzone">
        {busy ? (
          <span className="row">
            <span className="spinner" aria-hidden="true" /> Uploading and creating your module…
          </span>
        ) : (
          <>
            <span className="dropzone-title">Choose a lecture PDF</span>
            <span className="muted small">Text-based, up to 150 pages and 10 MB</span>
          </>
        )}
        <input type="file" accept="application/pdf,.pdf" onChange={upload} disabled={busy} />
      </label>
      <Notice />
      {error && (
        <p className="message message-error" role="alert">
          {error}
        </p>
      )}
    </section>
  );
}

// One module (or the unsorted PDFs): its quiz, its upload and its PDFs.
function ModuleView({
  token,
  module,
  documents,
  level,
  onLevel,
  quizProps,
  onChanged,
}: {
  token: string;
  module: Module | null;
  documents: Document[];
  level: Level;
  onLevel: (level: Level) => void;
  quizProps: { token: string; level: Level; onGenerated: () => void; onSubmitted: () => void };
  onChanged: () => void;
}) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [searching, setSearching] = useState<number | null>(null);
  const [confirming, setConfirming] = useState<number | null>(null);
  const [deleting, setDeleting] = useState<number | null>(null);
  // The student's order: by saved position, then upload order. Kept locally while dragging.
  const sorted = [...documents].sort((a, b) => a.position - b.position || a.id - b.id);
  const [order, setOrder] = useState<number[]>(sorted.map((d) => d.id));
  const [dragging, setDragging] = useState<number | null>(null);
  const known = sorted.map((d) => d.id).join(",");
  useEffect(() => {
    if (dragging === null) setOrder(known ? known.split(",").map(Number) : []);
  }, [known]); // not dragging: a refresh mid-drag must not undo the move

  async function upload(event: ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0];
    event.target.value = "";
    if (!file) return;
    const body = new FormData();
    body.append("file", file);
    if (module) body.append("course_id", String(module.id));
    setBusy(true);
    setError(null);
    const result = await request<Document>("/documents", { method: "POST", body, token });
    setBusy(false);
    if (result.ok) onChanged();
    else setError(result.message);
  }

  async function remove(documentId: number) {
    setDeleting(documentId);
    setError(null);
    const result = await request(`/documents/${documentId}`, { method: "DELETE", token });
    setDeleting(null);
    setConfirming(null);
    if (result.ok || result.status === 204) onChanged();
    else setError(result.message);
  }

  async function saveOrder(ids: number[]) {
    const result = await request("/documents/order", { method: "PUT", body: { document_ids: ids }, token });
    if (!result.ok) setError(result.message);
    onChanged();
  }

  // Drag a card by its handle (mouse or touch): the card under the pointer swaps places.
  function startDrag(event: PointerEvent<HTMLButtonElement>, id: number) {
    event.preventDefault();
    event.currentTarget.setPointerCapture(event.pointerId);
    setDragging(id);
  }

  function dragOver(event: PointerEvent<HTMLButtonElement>) {
    if (dragging === null) return;
    const over = document
      .elementFromPoint(event.clientX, event.clientY)
      ?.closest("[data-doc-id]")
      ?.getAttribute("data-doc-id");
    if (!over || Number(over) === dragging) return;
    setOrder((current) => {
      const next = current.filter((id) => id !== dragging);
      next.splice(current.indexOf(Number(over)), 0, dragging);
      return next;
    });
  }

  function endDrag() {
    if (dragging === null) return;
    setDragging(null);
    saveOrder(order);
  }

  // Keyboard alternative: the handle moves its card with the arrow keys.
  function nudge(event: KeyboardEvent<HTMLButtonElement>, id: number) {
    const step = event.key === "ArrowUp" ? -1 : event.key === "ArrowDown" ? 1 : 0;
    if (!step) return;
    event.preventDefault();
    const from = order.indexOf(id);
    const to = from + step;
    if (to < 0 || to >= order.length) return;
    const next = [...order];
    [next[from], next[to]] = [next[to], next[from]];
    setOrder(next);
    saveOrder(next);
  }

  const byId = new Map(documents.map((d) => [d.id, d]));
  const ordered = order.map((id) => byId.get(id)).filter((d): d is Document => d !== undefined);
  const usable = ordered.filter((d) => d.status !== "failed");
  const failed = ordered.filter((d) => d.status === "failed");
  const ready = usable.filter((d) => d.status === "ready").length;

  function card(document: Document, index: number) {
    const status = STATUS[document.status];
    return (
      <li
        className={`card doc${dragging === document.id ? " doc-dragging" : ""}`}
        key={document.id}
        data-doc-id={document.status === "failed" ? undefined : document.id}
      >
        <div className="doc-head">
          {document.status !== "failed" && (
            <button
              className="drag-handle"
              type="button"
              aria-label={`Move ${document.filename}: drag, or use the up and down arrow keys`}
              onPointerDown={(e) => startDrag(e, document.id)}
              onPointerMove={dragOver}
              onPointerUp={endDrag}
              onPointerCancel={endDrag}
              onKeyDown={(e) => nudge(e, document.id)}
            >
              ⠿
            </button>
          )}
          <span className="doc-icon" aria-label={`PDF ${index + 1}`}>
            {index + 1}
          </span>
          <div className="doc-title">
            <p className="doc-name">{document.filename}</p>
            <div className="doc-meta">
              <span className={`chip ${status.tone}`}>
                <span aria-hidden="true">{status.icon}</span> {status.label}
              </span>
              <span className="chip">{document.page_count} pages</span>
            </div>
          </div>
          <div className="doc-tools">
            {document.status === "ready" && (
              <button
                className={`tool-btn${searching === document.id ? " tool-btn-on" : ""}`}
                type="button"
                aria-label={searching === document.id ? `Close search in ${document.filename}` : `Search ${document.filename}`}
                title={searching === document.id ? "Close search" : "Search this PDF"}
                aria-expanded={searching === document.id}
                onClick={() => setSearching(searching === document.id ? null : document.id)}
              >
                <SearchIcon />
              </button>
            )}
            <button
              className="tool-btn tool-btn-danger"
              type="button"
              aria-label={`Delete ${document.filename}`}
              title="Delete this PDF"
              aria-expanded={confirming === document.id}
              onClick={() => setConfirming(confirming === document.id ? null : document.id)}
            >
              <TrashIcon />
            </button>
          </div>
        </div>
        {document.status === "failed" && document.error && <p className="message message-error">{document.error}</p>}
        {(document.status === "queued" || document.status === "processing") && (
          <p className="muted small row">
            <span className="spinner" aria-hidden="true" />
            Reading and indexing the slides. This page updates on its own.
          </p>
        )}
        {confirming === document.id && (
          <div className="message message-error spread" role="alertdialog" aria-label="Confirm delete">
            <span>Delete this PDF? Its quizzes and results go too. This can't be undone.</span>
            <span className="row">
              <button className="btn btn-danger" type="button" onClick={() => remove(document.id)} disabled={deleting === document.id}>
                {deleting === document.id && <span className="spinner" aria-hidden="true" />}
                Delete
              </button>
              <button className="btn btn-secondary" type="button" onClick={() => setConfirming(null)}>
                Cancel
              </button>
            </span>
          </div>
        )}
        {searching === document.id && <DocumentSearch documentId={document.id} token={token} />}
        {document.status === "ready" && <QuizPanel generateUrl={`/documents/${document.id}/quizzes`} {...quizProps} />}
      </li>
    );
  }

  return (
    <>
      <div className="page-head">
        <div>
          <p className="module-kicker">{module ? "Module" : "Not in a module"}</p>
          <h1 className="page-title">{module ? module.name : "Unsorted"}</h1>
          <p className="muted">
            {usable.length} PDFs · {ready} ready
          </p>
        </div>
        <div className="stack" style={{ gap: 4 }}>
          <div className="segmented" role="group" aria-label="Quiz difficulty">
            {LEVELS.map((l) => (
              <button key={l.value} type="button" aria-pressed={level === l.value} onClick={() => onLevel(l.value)}>
                {l.label}
              </button>
            ))}
          </div>
          <span className="muted small">{LEVELS.find((l) => l.value === level)?.hint}</span>
        </div>
      </div>

      <div className="stack" style={{ gap: 16 }}>
        {module && ready > 0 && (
          <section className="card stack" aria-label="Quiz on the whole module">
            <h2 className="card-title">Test yourself on the whole module</h2>
            <p className="muted small">Questions are spread across every ready PDF in {module.name}.</p>
            <QuizPanel generateUrl={`/modules/${module.id}/quizzes`} label="Quiz me on the whole module" {...quizProps} />
          </section>
        )}

        {module && (
          <label className="dropzone" style={{ minHeight: 88 }}>
            {busy ? (
              <span className="row">
                <span className="spinner" aria-hidden="true" /> Uploading…
              </span>
            ) : (
              <>
                <span className="dropzone-title">+ Add a lecture PDF to {module.name}</span>
                <span className="muted small">Text-based, up to 150 pages and 10 MB</span>
              </>
            )}
            <input type="file" accept="application/pdf,.pdf" onChange={upload} disabled={busy} />
          </label>
        )}
        {error && (
          <p className="message message-error" role="alert">
            {error}
          </p>
        )}

        {usable.length === 0 && failed.length === 0 ? (
          <p className="card muted">No PDFs here yet.</p>
        ) : (
          <ul className="doc-list">{usable.map(card)}</ul>
        )}
        {failed.length > 0 && (
          <details className="attention">
            <summary>Needs attention ({failed.length})</summary>
            <ul className="doc-list">{failed.map(card)}</ul>
          </details>
        )}
      </div>
    </>
  );
}

// Small line icons; the buttons that use them carry the text label.
function SearchIcon() {
  return (
    <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" aria-hidden="true">
      <circle cx="11" cy="11" r="7" />
      <path d="m20 20-3.5-3.5" />
    </svg>
  );
}

function TrashIcon() {
  return (
    <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <path d="M4 7h16" />
      <path d="M10 11v6M14 11v6" />
      <path d="M6 7l1 12a2 2 0 0 0 2 2h6a2 2 0 0 0 2-2l1-12" />
      <path d="M9 7V4h6v3" />
    </svg>
  );
}
