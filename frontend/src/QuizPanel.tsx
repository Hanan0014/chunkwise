import { useState } from "react";

import { request } from "./api";

type Question = {
  question: string;
  options: string[];
  correct_option: number;
  explanation: string;
  source_page: number;
};
type Quiz = { id: number; level: string; questions: Question[] };

const LETTERS = ["A", "B", "C", "D"];

// Plain display of a generated quiz; taking it with scoring comes in ticket 12.
export default function QuizPanel({ documentId, token }: { documentId: number; token: string }) {
  const [quiz, setQuiz] = useState<Quiz | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function generate() {
    setBusy(true);
    setError(null);
    const result = await request<Quiz>(`/documents/${documentId}/quizzes`, { method: "POST", token });
    setBusy(false);
    if (result.ok) setQuiz(result.data);
    else setError(result.message);
  }

  return (
    <div className="quiz">
      <button className="library-link" type="button" onClick={generate} disabled={busy}>
        {busy ? "Writing 10 questions… (about 10–30 seconds)" : quiz ? "Generate another quiz" : "Generate quiz"}
      </button>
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
