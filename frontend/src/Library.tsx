import { ChangeEvent, FormEvent, useEffect, useState } from "react";

import { request } from "./api";
import DocumentSearch from "./DocumentSearch";
import History from "./History";
import Notice from "./Notice";
import QuizPanel from "./QuizPanel";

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

export default function Library({ token, onUnauthorised }: { token: string; onUnauthorised: () => void }) {
  const [documents, setDocuments] = useState<Document[] | null>(null);
  const [modules, setModules] = useState<Module[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [searching, setSearching] = useState<number | null>(null);
  const [uploadInto, setUploadInto] = useState<number | null>(null);
  const [newModule, setNewModule] = useState("");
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

  function item(document: Document) {
    return (
      <li className="library-item" key={document.id}>
        <div className="library-row">
          <span className="library-name" title={document.filename}>
            {document.filename}
          </span>
          <span className={`library-meta ${document.status}`}>
            {document.page_count} pages · {document.status}
          </span>
        </div>
        {document.status === "failed" && document.error && (
          <p className="error-message library-error">{document.error}</p>
        )}
        <div className="library-actions">
          {document.status === "ready" && (
            <button
              className="library-link"
              type="button"
              onClick={() => setSearching(searching === document.id ? null : document.id)}
            >
              {searching === document.id ? "Close search" : "Search"}
            </button>
          )}
          {modules.length > 0 && (
            <select
              aria-label={`Module for ${document.filename}`}
              value={document.course_id ?? ""}
              onChange={(e) => move(document.id, e.target.value ? Number(e.target.value) : null)}
            >
              <option value="">No module</option>
              {modules.map((m) => (
                <option key={m.id} value={m.id}>
                  Module: {m.name}
                </option>
              ))}
            </select>
          )}
        </div>
        {searching === document.id && <DocumentSearch documentId={document.id} token={token} />}
        {document.status === "ready" && (
          <QuizPanel
            generateUrl={`/documents/${document.id}/quizzes`}
            token={token}
            onGenerated={() => setGenerated((n) => n + 1)}
            onSubmitted={() => setSubmitted((n) => n + 1)}
          />
        )}
      </li>
    );
  }

  const loose = documents?.filter((d) => d.course_id === null) ?? [];

  return (
    <>
      <section className="library" aria-labelledby="library-title">
        <h2 id="library-title">Your library</h2>
        <p className="library-hint">Text-based PDFs only, up to 150 pages and 10 MB.</p>
        <Notice />
        {allowance &&
          (allowance.class_has_budget ? (
            <p className="library-meta">
              Quizzes left today: {allowance.left} of {allowance.per_day}
            </p>
          ) : (
            <p className="error-message">
              The class has used today's free AI allowance. Please come back tomorrow (it resets at 5:30
              am Sri Lanka time).
            </p>
          ))}
        <form className="module-form" onSubmit={createModule}>
          <input
            value={newModule}
            onChange={(e) => setNewModule(e.target.value)}
            placeholder="New module, e.g. HCI"
            maxLength={100}
            required
          />
          <button className="library-link" type="submit">
            Create module
          </button>
        </form>
        {modules.length > 0 && (
          <label className="library-hint">
            Upload into{" "}
            <select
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
        )}
        <label className="auth-button library-upload">
          {busy ? "Uploading…" : "Upload a PDF"}
          <input type="file" accept="application/pdf,.pdf" onChange={upload} disabled={busy} />
        </label>
        {error && (
          <p className="error-message" role="alert">
            {error}
          </p>
        )}
        {documents === null ? (
          !error && <p className="library-empty">Loading your documents…</p>
        ) : documents.length === 0 && modules.length === 0 ? (
          <p className="library-empty">No documents yet. Upload your first PDF.</p>
        ) : (
          <>
            {modules.map((m) => {
              const inModule = documents.filter((d) => d.course_id === m.id);
              const ready = inModule.filter((d) => d.status === "ready").length;
              return (
                <div className="module" key={m.id}>
                  <h3 className="module-title">
                    Module: {m.name}
                    <span className="library-meta">
                      {" "}
                      · {inModule.length} PDFs, {ready} ready
                    </span>
                  </h3>
                  {ready > 0 && (
                    <QuizPanel
                      generateUrl={`/modules/${m.id}/quizzes`}
                      label="Quiz on the whole module"
                      token={token}
                      onGenerated={() => setGenerated((n) => n + 1)}
                      onSubmitted={() => setSubmitted((n) => n + 1)}
                    />
                  )}
                  {inModule.length === 0 ? (
                    <p className="library-empty">No PDFs yet: choose this module under "Upload into".</p>
                  ) : (
                    <ul className="library-list">{inModule.map(item)}</ul>
                  )}
                </div>
              );
            })}
            {loose.length > 0 && (
              <div className="module">
                {modules.length > 0 && <h3 className="module-title">Not in a module</h3>}
                <ul className="library-list">{loose.map(item)}</ul>
              </div>
            )}
          </>
        )}
      </section>
      <History token={token} refreshKey={submitted} />
    </>
  );
}
