import { useEffect, useState } from "react";

import { request } from "./api";

type Section = { title: string; points: string[]; pages: number[] };
type Summary = { document_id: number; sections: Section[] };

// The PDF's main sections. Made once on the server; opening it again is instant.
export default function SummaryPanel({ documentId, filename, token }: { documentId: number; filename: string; token: string }) {
  const [summary, setSummary] = useState<Summary | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    let current = true;
    setError(null);
    request<Summary>(`/documents/${documentId}/summary`, { method: "POST", token }).then((result) => {
      if (!current) return;
      if (result.ok) setSummary(result.data);
      else setError(result.message);
    });
    return () => {
      current = false;
    };
  }, [documentId, token, attempt]);

  if (error) {
    return (
      <div className="message message-error spread" role="alert">
        <span>{error}</span>
        <button className="btn btn-secondary" type="button" onClick={() => setAttempt((n) => n + 1)}>
          Try again
        </button>
      </div>
    );
  }
  if (!summary) {
    return (
      <p className="muted small row" role="status">
        <span className="spinner" aria-hidden="true" />
        Picking out the main sections. Long PDFs can take up to a minute.
      </p>
    );
  }
  return (
    <section className="summary" aria-label={`Summary of ${filename}`}>
      {summary.sections.map((section) => (
        <div className="summary-section" key={section.title}>
          <h3 className="summary-title">{section.title}</h3>
          <ul className="summary-points">
            {section.points.map((point) => (
              <li key={point}>{point}</li>
            ))}
          </ul>
          <p className="muted small">
            {section.pages.length > 1 ? "Pages" : "Page"} {ranges(section.pages)}
          </p>
        </div>
      ))}
    </section>
  );
}

// [3, 4, 5, 9] -> "3–5, 9"
function ranges(pages: number[]): string {
  const parts: string[] = [];
  let start = pages[0];
  pages.forEach((page, i) => {
    if (pages[i + 1] === page + 1) return;
    parts.push(start === page ? `${page}` : `${start}–${page}`);
    start = pages[i + 1];
  });
  return parts.join(", ");
}
