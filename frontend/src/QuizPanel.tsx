import { FormEvent, MouseEvent, ReactNode, useState } from "react";

import { request } from "./api";
import AttemptResult, { Attempt } from "./AttemptResult";

export type Level = "easy" | "medium" | "hard";

// While taking the quiz the server sends no answers; they arrive with the results.
type Question = { question: string; options: string[]; level: string; source_name: string | null };
type Quiz = { id: number; level: Level; course_id: number | null; questions: Question[] };

const LETTERS = ["A", "B", "C", "D"];
const LEVEL_NAMES: Record<Level, string> = { easy: "Easy", medium: "Medium", hard: "Hard" };

// One PDF's quiz or a whole module's: the caller says which endpoint generates it.
export default function QuizPanel({
  generateUrl,
  label = "Quiz me",
  beside,
  level,
  token,
  onGenerated,
  onSubmitted,
}: {
  generateUrl: string;
  label?: string;
  beside?: ReactNode; // another action shown next to the start button
  level: Level;
  token: string;
  onGenerated: () => void;
  onSubmitted: () => void;
}) {
  const [quiz, setQuiz] = useState<Quiz | null>(null);
  const [answers, setAnswers] = useState<(number | null)[]>([]);
  const [attempt, setAttempt] = useState<Attempt | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [generating, setGenerating] = useState(false);
  const [submitting, setSubmitting] = useState(false);

  async function generate() {
    setGenerating(true);
    setError(null);
    const result = await request<Quiz>(generateUrl, { method: "POST", body: { level }, token });
    setGenerating(false);
    if (!result.ok) return setError(result.message);
    onGenerated();
    setQuiz(result.data);
    setAnswers(result.data.questions.map(() => null));
    setAttempt(null);
  }

  async function submit(event: FormEvent) {
    event.preventDefault();
    if (!quiz) return;
    setSubmitting(true);
    setError(null);
    const result = await request<Attempt>(`/quizzes/${quiz.id}/attempts`, {
      method: "POST",
      body: { answers },
      token,
    });
    setSubmitting(false);
    if (!result.ok) return setError(result.message);
    setAttempt(result.data);
    onSubmitted();
  }

  function close() {
    setQuiz(null);
    setAttempt(null);
    setError(null);
  }

  function choose(question: number, option: number) {
    setAnswers((current) => current.map((a, i) => (i === question ? option : a)));
  }

  // A mouse or touch choice leaves focus on the hidden radio, so a later ↑ or ↓ (pressed to
  // scroll) would silently change the answer. Keyboard choices (detail 0) keep native arrows.
  function releaseFocus(event: MouseEvent<HTMLLabelElement>) {
    if (event.detail === 0) return;
    const input = event.currentTarget.querySelector("input");
    requestAnimationFrame(() => input?.blur());
  }

  const answered = answers.filter((a) => a !== null).length;

  if (!quiz) {
    return (
      <div className="stack">
        <div className="row">
          <button className="btn btn-primary quiz-start" type="button" onClick={generate} disabled={generating}>
            {generating && <span className="spinner" aria-hidden="true" />}
            {generating ? "Writing and checking your questions…" : label}
          </button>
          {beside}
        </div>
        {generating && (
          <p className="muted small" role="status">
            This usually takes 10–40 seconds. Every question is checked against your slides.
          </p>
        )}
        {error && (
          <p className="message message-error" role="alert">
            {error}
          </p>
        )}
      </div>
    );
  }

  return (
    <div className="quiz-sheet">
      <div className="spread">
        <div className="row">
          <span className="chip chip-ready">{LEVEL_NAMES[quiz.level]}</span>
          <span className="muted small">{quiz.questions.length} questions</span>
        </div>
        <button className="btn btn-ghost" type="button" onClick={close}>
          Close
        </button>
      </div>
      {quiz.questions.length < 10 && (
        <p className="message message-info">
          This quiz has {quiz.questions.length} questions: the others were removed because the slides did
          not support their answers.
        </p>
      )}

      {attempt ? (
        <>
          <AttemptResult attempt={attempt} />
          <button className="btn btn-primary" type="button" onClick={generate} disabled={generating}>
            {generating && <span className="spinner" aria-hidden="true" />}
            {generating ? "Writing a new quiz…" : "Try another quiz"}
          </button>
          {error && (
            <p className="message message-error" role="alert">
              {error}
            </p>
          )}
        </>
      ) : (
        <form className="stack" onSubmit={submit}>
          <div
            className="progress"
            role="progressbar"
            aria-label="Questions answered"
            aria-valuemin={0}
            aria-valuemax={quiz.questions.length}
            aria-valuenow={answered}
          >
            <div className="progress-fill" style={{ width: `${(answered / quiz.questions.length) * 100}%` }} />
          </div>
          {quiz.questions.map((q, index) => (
            <fieldset className="question" key={`${quiz.id}-${index}`}>
              <legend className="visually-hidden">Question {index + 1}</legend>
              <p className="question-number">
                Question {index + 1} of {quiz.questions.length}
                {quiz.course_id !== null && q.source_name && ` · from ${q.source_name}`}
              </p>
              <p className="question-text">{q.question}</p>
              <div className="options">
                {q.options.map((option, i) => (
                  <label
                    key={i}
                    className={`option${answers[index] === i ? " option-selected" : ""}`}
                    onClick={releaseFocus}
                  >
                    <input
                      type="radio"
                      name={`quiz-${quiz.id}-q${index}`}
                      checked={answers[index] === i}
                      onChange={() => choose(index, i)}
                    />
                    <span className="option-letter" aria-hidden="true">
                      {LETTERS[i]}
                    </span>
                    <span>{option}</span>
                  </label>
                ))}
              </div>
            </fieldset>
          ))}
          {error && (
            <p className="message message-error" role="alert">
              {error}
            </p>
          )}
          <div className="submit-bar">
            <span className="muted small">
              {answered} of {quiz.questions.length} answered
              {answered < quiz.questions.length && " · blanks count as wrong"}
            </span>
            <button className="btn btn-primary" type="submit" disabled={submitting}>
              {submitting && <span className="spinner" aria-hidden="true" />}
              {submitting ? "Marking…" : "Submit answers"}
            </button>
          </div>
        </form>
      )}
    </div>
  );
}
