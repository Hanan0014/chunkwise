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

  return (
    <section className="card stack" aria-labelledby="history-title">
      <h2 id="history-title" className="card-title">
        Your results
      </h2>
      {error && <p className="message message-error">{error}</p>}
      {attempts === null ? (
        <p className="muted small">Loading…</p>
      ) : attempts.length === 0 ? (
        <p className="muted small">No quizzes taken yet. Your scores will appear here.</p>
      ) : (
        <ul className="history">
          {attempts.map((a) => (
            <li key={a.id} className="stack" style={{ gap: 8 }}>
              <button className="history-row" type="button" aria-expanded={open?.id === a.id} onClick={() => show(a.id)}>
                <span className="history-score">
                  {a.score}/{a.total}
                </span>
                <span>
                  <span className="history-title">{a.filename}</span>
                  <span className="muted small" style={{ display: "block" }}>
                    {a.level} · {new Date(a.created_at).toLocaleDateString()}
                  </span>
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
