import { useEffect, useState } from "react";

import { API_URL } from "./api";
import AuthPanel from "./AuthPanel";

type Health = { api: string; database: string };

export default function App() {
  const [health, setHealth] = useState<Health | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    fetch(`${API_URL}/health`)
      .then((response) => {
        if (!response.ok) throw new Error(`API returned ${response.status}`);
        return response.json() as Promise<Health>;
      })
      .then(setHealth)
      .catch(() => setError("Could not reach the API or its database."));
  }, []);

  return (
    <main className="page-shell font-sans">
      <section className="status-card" aria-labelledby="page-title">
        <div className="eyebrow">
          <span className="eyebrow-dot" /> WALKING SKELETON
        </div>
        <h1 id="page-title">
          Your study space,
          <br />
          <span>coming together.</span>
        </h1>
        <p className="intro">
          This first thin path checks that the page can reach the API and the
          API can reach its database.
        </p>
        <div className="status-list" aria-live="polite">
          <StatusRow label="API" value={health?.api} error={error} />
          <StatusRow label="Database" value={health?.database} error={error} />
        </div>
        {error && (
          <p className="error-message">
            {error} Make sure the backend is running.
          </p>
        )}
        <p className="intro">
          First load can take a minute while the free server wakes up.
        </p>
        <AuthPanel />
        <div className="card-footer">
          <span>CHUNKWISE</span>
          <span>ONE STEP AT A TIME</span>
        </div>
      </section>
      <aside className="side-note">
        <div className="note-mark">01</div>
        <p>Every useful system starts with a connection that works.</p>
        <span>API → DATABASE → YOU</span>
      </aside>
    </main>
  );
}

function StatusRow({
  label,
  value,
  error,
}: {
  label: string;
  value?: string;
  error: string | null;
}) {
  const state = value === "ok" ? "ready" : error ? "error" : "checking";
  const text =
    value === "ok" ? `${label} ok` : error ? "Unavailable" : "Checking…";

  return (
    <div className="status-row">
      <div className="status-label">
        <span className={`status-indicator ${state}`} />
        {label}
      </div>
      <span className={`status-value ${state}`}>{text}</span>
    </div>
  );
}
