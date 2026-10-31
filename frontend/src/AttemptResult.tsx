export type QuestionResult = {
  question: string;
  options: string[];
  chosen: number | null;
  correct_option: number;
  is_correct: boolean;
  explanation: string;
  source_page: number;
  source_name: string | null;
};

export type AttemptSummary = {
  id: number;
  quiz_id: number;
  filename: string;
  level: string;
  score: number;
  total: number;
  created_at: string;
};

export type Attempt = AttemptSummary & { results: QuestionResult[] };

const LETTERS = ["A", "B", "C", "D"];

// Score, then every question with the student's answer, the right one, why, and where.
export default function AttemptResult({ attempt }: { attempt: Attempt }) {
  return (
    <div className="result">
      <p className="result-score">
        {attempt.score} / {attempt.total} correct
        <span className="library-meta">
          {" "}
          · {attempt.filename} · {attempt.level}
        </span>
      </p>
      <ol className="quiz-questions">
        {attempt.results.map((r, index) => (
          <li key={index} className={r.is_correct ? "result-right" : "result-wrong"}>
            <p className="quiz-question">{r.question}</p>
            <ul className="quiz-options">
              {r.options.map((option, i) => (
                <li key={i} className={i === r.correct_option ? "option-correct" : i === r.chosen ? "option-chosen" : ""}>
                  <strong>{LETTERS[i]}.</strong> {option}
                  {i === r.correct_option && " ✓ correct answer"}
                  {i === r.chosen && i !== r.correct_option && " ✗ your answer"}
                </li>
              ))}
            </ul>
            {r.chosen === null && <p className="library-hint">You left this one blank.</p>}
            <p className="result-why">
              {r.explanation}{" "}
              <span className="library-meta">
                ({r.source_name ? `${r.source_name}, ` : ""}page {r.source_page})
              </span>
            </p>
          </li>
        ))}
      </ol>
    </div>
  );
}
