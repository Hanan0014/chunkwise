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

function verdict(percent: number): string {
  if (percent >= 80) return "Great work: you know this material well.";
  if (percent >= 50) return "Good effort: reread the pages below for the ones you missed.";
  return "Keep going: the explanations and pages below show where to look.";
}

// Score first, then every question with the student's answer, the right one, why, and where.
export default function AttemptResult({ attempt }: { attempt: Attempt }) {
  const percent = Math.round((attempt.score / attempt.total) * 100);
  return (
    <div className="stack">
      <div className="score">
        <div className="score-ring" style={{ ["--pct" as string]: percent }} aria-hidden="true">
          <span>{percent}%</span>
        </div>
        <div>
          <p className="card-title">
            {attempt.score} of {attempt.total} correct
          </p>
          <p className="muted">{verdict(percent)}</p>
          <p className="muted small">
            {attempt.filename} · {attempt.level}
          </p>
        </div>
      </div>
      <ol className="stack" style={{ margin: 0, padding: 0, listStyle: "none" }}>
        {attempt.results.map((r, index) => (
          <li key={index} className="question">
            <p className={`result-tag ${r.is_correct ? "result-right" : "result-wrong"}`}>
              {r.is_correct ? "✓ Correct" : r.chosen === null ? "– Left blank" : "✗ Incorrect"}
              <span className="question-number">· Question {index + 1}</span>
            </p>
            <p className="question-text">{r.question}</p>
            <div className="options">
              {r.options.map((option, i) => {
                const correct = i === r.correct_option;
                const chosenWrong = i === r.chosen && !correct;
                return (
                  <div
                    key={i}
                    className={`answer${correct ? " answer-correct" : chosenWrong ? " answer-chosen" : ""}`}
                  >
                    <span className="option-letter" aria-hidden="true">
                      {LETTERS[i]}
                    </span>
                    <span>{option}</span>
                    {correct && <span className="answer-label result-right">Correct answer</span>}
                    {chosenWrong && <span className="answer-label result-wrong">Your answer</span>}
                  </div>
                );
              })}
            </div>
            <p className="why">
              {r.explanation}{" "}
              <strong>
                ({r.source_name ? `${r.source_name}, ` : ""}page {r.source_page})
              </strong>
            </p>
          </li>
        ))}
      </ol>
    </div>
  );
}
