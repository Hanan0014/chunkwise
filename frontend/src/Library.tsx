import { ChangeEvent, useEffect, useState } from "react";

import { request } from "./api";
import DocumentSearch from "./DocumentSearch";
import History from "./History";
import QuizPanel from "./QuizPanel";

type Document = {
  id: number;
  filename: string;
  page_count: number;
  status: "queued" | "processing" | "ready" | "failed";
  error: string | null;
  created_at: string;
};

const POLL_MS = 3000;

export default function Library({ token, onUnauthorised }: { token: string; onUnauthorised: () => void }) {
  const [documents, setDocuments] = useState<Document[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [searching, setSearching] = useState<number | null>(null);
  const [submitted, setSubmitted] = useState(0); // refreshes the history after each quiz

  function load() {
    request<Document[]>("/documents", { token }).then((result) => {
      if (result.ok) setDocuments(result.data);
      else if (result.status === 401) onUnauthorised();
      else setError(result.message);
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
    setBusy(true);
    setError(null);
    const result = await request<Document>("/documents", { method: "POST", body, token });
    setBusy(false);
    if (result.ok) setDocuments((current) => [result.data, ...(current ?? [])]);
    else if (result.status === 401) onUnauthorised();
    else setError(result.message);
  }

  return (
    <>
    <section className="library" aria-labelledby="library-title">
      <h2 id="library-title">Your library</h2>
      <p className="library-hint">Text-based PDFs only, up to 150 pages and 10 MB.</p>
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
      ) : documents.length === 0 ? (
        <p className="library-empty">No documents yet. Upload your first PDF.</p>
      ) : (
        <ul className="library-list">
          {documents.map((document) => (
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
              {document.status === "ready" && (
                <button
                  className="library-link"
                  type="button"
                  onClick={() => setSearching(searching === document.id ? null : document.id)}
                >
                  {searching === document.id ? "Close search" : "Search"}
                </button>
              )}
              {searching === document.id && <DocumentSearch documentId={document.id} token={token} />}
              {document.status === "ready" && (
                <QuizPanel
                  documentId={document.id}
                  token={token}
                  onSubmitted={() => setSubmitted((n) => n + 1)}
                />
              )}
            </li>
          ))}
        </ul>
      )}
    </section>
    <History token={token} refreshKey={submitted} />
    </>
  );
}
