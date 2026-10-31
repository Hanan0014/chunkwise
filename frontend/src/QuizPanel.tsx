import { FormEvent, useState } from "react";

import { request } from "./api";
import AttemptResult, { Attempt } from "./AttemptResult";

// While taking the quiz the server sends no answers; they arrive with the results.
type Question = { question: string; options: string[]; level: string; source_name: string | null };
type Level = "easy" | "medium" | "hard";
type Quiz = { id: number; level: Level; course_id: number | null; questions: Question[] };

const LETTERS = ["A", "B", "C", "D"];
const LEVELS: { value: Level; label: string }[] = [
  { value: "easy", label: "Easy: recall" },
  { value: "medium", label: "Medium: understand and apply" },
  { value: "hard", label: "Hard: analyze and evaluate" },
];

// One PDF's quiz or a whole module's: the caller says which endpoint generates it.
export default function QuizPanel({
  generateUrl,
  label = "Generate quiz",
  token,
  onGenerated,
  onSubmitted,
}: {
  generateUrl: string;
  label?: string;
  token: string;
  onGenerated: () => void;
  onSubmitted: () => void;
}) {
  const [quiz, setQuiz] = useState<Quiz | null>(null);
  const [answers, setAnswers] = useState<(number | null)[]>([]);
  const [attempt, setAttempt] = useState<Attempt | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [level, setLevel] = useState<Level>("medium");

  async function generate() {
    setBusy(true);
    setError(null);
    const result = await request<Quiz>(generateUrl, {
      method: "POST",
      body: { level },
      token,
    });
    setBusy(false);
    if (!result.ok) return setError(result.message);
    onGenerated();
    setQuiz(result.data);
    setAnswers(result.data.questions.map(() => null));
    setAttempt(null);
  }

  async function submit(event: FormEvent) {
    event.preventDefault();
    if (!quiz) return;
    setBusy(true);
    setError(null);
    const result = await request<Attempt>(`/quizzes/${quiz.id}/attempts`, {
      method: "POST",
      body: { answers },
      token,
    });
    setBusy(false);
    if (!result.ok) return setError(result.message);
    setAttempt(result.data);
    onSubmitted();
  }

  function choose(question: number, option: number) {
    setAnswers((current) => current.map((a, i) => (i === question ? option : a)));
  }

  const blank = answers.filter((a) => a === null).length;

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
          {busy && !quiz ? "Writing questions… (about 10–40 seconds)" : quiz ? "Generate another quiz" : label}
        </button>
      </div>
      {error && <p className="error-message">{error}</p>}
      {quiz && <p className="library-meta">Level: {quiz.level}</p>}
      {quiz && quiz.questions.length < 10 && (
        <p className="library-hint">
          This quiz has {quiz.questions.length} questions: the others were removed because the slides
          did not support their answers.
        </p>
      )}
      {attempt ? (
        <AttemptResult attempt={attempt} />
      ) : (
        quiz && (
          <form onSubmit={submit}>
            <ol className="quiz-questions">
              {quiz.questions.map((q, index) => (
                <li key={`${quiz.id}-${index}`}>
                  <p className="quiz-question">{q.question}</p>
                  {quiz.course_id !== null && q.source_name && (
                    <p className="library-meta">From {q.source_name}</p>
                  )}
                  <div className="quiz-options">
                    {q.options.map((option, i) => (
                      <label key={i} className="quiz-choice">
                        <input
                          type="radio"
                          name={`quiz-${quiz.id}-q${index}`}
                          checked={answers[index] === i}
                          onChange={() => choose(index, i)}
                        />
                        <strong>{LETTERS[i]}.</strong> {option}
                      </label>
                    ))}
                  </div>
                </li>
              ))}
            </ol>
            {blank > 0 && (
              <p className="library-hint">
                {blank} of {quiz.questions.length} unanswered: blanks count as wrong.
              </p>
            )}
            <button className="auth-button" type="submit" disabled={busy}>
              {busy ? "Checking…" : "Submit answers"}
            </button>
          </form>
        )
      )}
    </div>
  );
}
