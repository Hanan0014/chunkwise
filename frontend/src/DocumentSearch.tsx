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
    <div className="search">
      <form className="search-form" onSubmit={search}>
        <input
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder="Ask a question about this PDF"
          required
          maxLength={500}
        />
        <button className="auth-button" type="submit" disabled={busy}>
          {busy ? "…" : "Search"}
        </button>
      </form>
      {error && <p className="error-message">{error}</p>}
      {results && (
        <ol className="search-results">
          {results.map((chunk, index) => (
            <li key={index}>
              <span className="library-meta">
                Page {chunk.page_number} · score {chunk.score.toFixed(2)}
              </span>
              <p>{chunk.text}</p>
            </li>
          ))}
        </ol>
      )}
    </div>
  );
}
