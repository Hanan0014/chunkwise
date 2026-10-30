import { useState } from "react";

import { request } from "./api";

type Question = {
  question: string;
  options: string[];
  correct_option: number;
  explanation: string;
  source_page: number;
};
type Level = "easy" | "medium" | "hard";
type Quiz = { id: number; level: Level; questions: Question[] };

const LETTERS = ["A", "B", "C", "D"];
const LEVELS: { value: Level; label: string }[] = [
  { value: "easy", label: "Easy: recall" },
  { value: "medium", label: "Medium: understand and apply" },
  { value: "hard", label: "Hard: analyze and evaluate" },
];

// Plain display of a generated quiz; taking it with scoring comes in ticket 12.
export default function QuizPanel({ documentId, token }: { documentId: number; token: string }) {
  const [quiz, setQuiz] = useState<Quiz | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [level, setLevel] = useState<Level>("medium");

  async function generate() {
    setBusy(true);
    setError(null);
    const result = await request<Quiz>(`/documents/${documentId}/quizzes`, {
      method: "POST",
      body: { level },
      token,
    });
    setBusy(false);
    if (result.ok) setQuiz(result.data);
    else setError(result.message);
  }

  return (
    <div className="quiz">
      <div className="quiz-controls">
        <select
          aria-label="Difficulty"
          value={level}
          onChange={(e) => setLevel(e.target.value as Level)}
          disabled={busy}
        >
          {LEVELS.map((l) => (
            <option key={l.value} value={l.value}>
              {l.label}
            </option>
          ))}
        </select>
        <button className="library-link" type="button" onClick={generate} disabled={busy}>
          {busy ? "Writing 10 questions… (about 10–30 seconds)" : quiz ? "Generate another quiz" : "Generate quiz"}
        </button>
      </div>
      {quiz && <p className="library-meta">Level: {quiz.level}</p>}
      {quiz && quiz.questions.length < 10 && (
        <p className="library-hint">
          This quiz has {quiz.questions.length} questions: the others were removed because the slides
          did not support their answers.
        </p>
      )}
      {error && <p className="error-message">{error}</p>}
      {quiz && (
        <ol className="quiz-questions">
          {quiz.questions.map((q, index) => (
            <li key={index}>
              <p className="quiz-question">{q.question}</p>
              <ul className="quiz-options">
                {q.options.map((option, i) => (
                  <li key={i}>
                    <strong>{LETTERS[i]}.</strong> {option}
                  </li>
                ))}
              </ul>
              <details className="quiz-answer">
                <summary>Show answer</summary>
                <p>
                  <strong>{LETTERS[q.correct_option]}</strong> · {q.explanation}{" "}
                  <span className="library-meta">(page {q.source_page})</span>
                </p>
              </details>
            </li>
          ))}
        </ol>
      )}
    </div>
  );
}
