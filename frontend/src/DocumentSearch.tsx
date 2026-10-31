import { FormEvent, useState } from "react";

import { request } from "./api";

type Chunk = { page_number: number; text: string; score: number };

// Debug view for retrieval: shows which chunks a question would be answered from.
export default function DocumentSearch({ documentId, token }: { documentId: number; token: string }) {
  const [query, setQuery] = useState("");
  const [results, setResults] = useState<Chunk[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function search(event: FormEvent) {
    event.preventDefault();
    setBusy(true);
    setError(null);
    const path = `/documents/${documentId}/search?q=${encodeURIComponent(query)}`;
    const result = await request<Chunk[]>(path, { token });
    setBusy(false);
    if (result.ok) setResults(result.data);
    else setError(result.message);
  }

  return (
    <div className="stack">
      <form className="row" onSubmit={search}>
        <label className="visually-hidden" htmlFor={`search-${documentId}`}>
          Search this PDF
        </label>
        <input
          id={`search-${documentId}`}
          className="input"
          style={{ flex: 1, minWidth: 0 }}
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder="Ask a question about this PDF"
          required
          maxLength={500}
        />
        <button className="btn btn-secondary" type="submit" disabled={busy}>
          {busy && <span className="spinner" aria-hidden="true" />}
          Search
        </button>
      </form>
      {error && <p className="message message-error">{error}</p>}
      {results && (
        <ol className="search-results">
          {results.map((chunk, index) => (
            <li key={index} className="stack" style={{ gap: 6 }}>
              <span className="row">
                <span className="chip chip-ready">Page {chunk.page_number}</span>
                <span className="muted small">match {Math.round(chunk.score * 100)}%</span>
              </span>
              <p>{chunk.text}</p>
            </li>
          ))}
        </ol>
      )}
    </div>
  );
}
