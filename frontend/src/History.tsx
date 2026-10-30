import { useEffect, useState } from "react";

import { request } from "./api";
import AttemptResult, { Attempt, AttemptSummary } from "./AttemptResult";

// The student's past attempts, newest first; open one to see its results again.
export default function History({ token, refreshKey }: { token: string; refreshKey: number }) {
  const [attempts, setAttempts] = useState<AttemptSummary[] | null>(null);
  const [open, setOpen] = useState<Attempt | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    request<AttemptSummary[]>("/attempts", { token }).then((result) => {
      if (result.ok) setAttempts(result.data);
      else setError(result.message);
    });
  }, [token, refreshKey]);

  async function show(id: number) {
    if (open?.id === id) return setOpen(null);
    const result = await request<Attempt>(`/attempts/${id}`, { token });
    if (result.ok) setOpen(result.data);
    else setError(result.message);
  }

  if (attempts === null) return null;
  return (
    <section className="library" aria-labelledby="history-title">
      <h2 id="history-title">Your results</h2>
      {error && <p className="error-message">{error}</p>}
      {attempts.length === 0 ? (
        <p className="library-empty">No quizzes taken yet.</p>
      ) : (
        <ul className="library-list">
          {attempts.map((a) => (
            <li className="library-item" key={a.id}>
              <button className="history-row" type="button" onClick={() => show(a.id)}>
                <span className="library-name">{a.filename}</span>
                <span className="library-meta">
                  {a.score}/{a.total} · {a.level} · {new Date(a.created_at).toLocaleDateString()}
                </span>
              </button>
              {open?.id === a.id && <AttemptResult attempt={open} />}
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
