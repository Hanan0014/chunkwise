"""Eval harness (T14): run retrieval and quiz generation on a set of PDFs and measure them.

`run_eval` does the work through the app's own modules; `compare` checks a report against the
recorded baseline. evals/run.py is the command that wires them to the golden PDFs.
"""

import random

from sqlalchemy import Engine
from sqlalchemy.orm import Session

from app import ingest, quiz, retrieval
from app.accounts.models import User
from app.adapters.embedder import Embedder
from app.adapters.llm import LLMClient

LEVELS_IN_TURN = ("easy", "medium", "hard")
RATES = (
    "retrieval_hit_at_5",
    "retrieval_hit_at_1",
    "valid_rate",
    "grounded_rate",
    "level_tag_rate",
)


def run_eval(
    engine: Engine,
    pdfs: dict[str, bytes],
    pairs: list[dict],
    llm: LLMClient,
    embedder: Embedder,
) -> dict:
    """Ingest every PDF, search every question pair, and make one quiz per PDF, the levels in turn.

    The option shuffle is seeded per PDF and level, so an unchanged run sends identical prompts
    (and a cache can answer them).
    """
    with Session(engine) as session:
        user = User(email="eval@example.com", password_hash="not-used-here")
        session.add(user)
        session.commit()
        documents = {}
        for name, data in pdfs.items():
            document = ingest.add_document(session, user.id, name, data)
            ingest.process_document(session, document.id, embedder)
            documents[name] = document.id

        hits_at_5 = hits_at_1 = 0
        for pair in pairs:
            found = retrieval.search(
                session, user.id, documents[pair["pdf"]], pair["question"], embedder, k=5
            )
            pages = [chunk.page_number for chunk in found]
            hits_at_5 += any(page in pair["pages"] for page in pages)
            hits_at_1 += bool(pages) and pages[0] in pair["pages"]

        rows = []
        for turn, (name, document_id) in enumerate(documents.items()):
            level = LEVELS_IN_TURN[turn % len(LEVELS_IN_TURN)]
            random.seed(f"{name}:{level}")
            row = {"pdf": name, "level": level}
            try:
                made = quiz.generate_quiz(session, user.id, document_id, llm, level)
            except quiz.QuizGenerationFailed as exc:
                rows.append({**row, "failed": str(exc), "questions": 0})
                continue
            rows.append(
                {
                    **row,
                    "questions": len(made.questions),
                    "levels_right": sum(q.level == level for q in made.questions),
                    "proposed": made.proposed,
                    "valid": made.valid,
                    "checked": made.checked,
                    "supported": made.supported,
                    "llm_calls": made.llm_calls,
                    "tokens": made.prompt_tokens + made.completion_tokens,
                    "pages_cited": len({q.source_page for q in made.questions}),
                }
            )

    made_rows = [r for r in rows if "failed" not in r]
    questions = sum(r["questions"] for r in made_rows)
    metrics = {
        "retrieval_hit_at_5": _rate(hits_at_5, len(pairs)),
        "retrieval_hit_at_1": _rate(hits_at_1, len(pairs)),
        "valid_rate": _rate(
            sum(r["valid"] for r in made_rows), sum(r["proposed"] for r in made_rows)
        ),
        "grounded_rate": _rate(
            sum(r["supported"] for r in made_rows), sum(r["checked"] for r in made_rows)
        ),
        "level_tag_rate": _rate(sum(r["levels_right"] for r in made_rows), questions),
        "questions_per_quiz": round(questions / len(made_rows), 1) if made_rows else 0,
        "quizzes_failed": len(rows) - len(made_rows),
    }
    return {
        "metrics": metrics,
        "per_pdf": rows,
        "tokens": {"total": sum(r.get("tokens", 0) for r in rows)},
    }


def compare(metrics: dict, total_tokens: int, baseline: dict) -> list[str]:
    """Every way this run is worse than the baseline; empty when it passes."""
    failures = []
    tolerance = baseline["tolerance"]
    for name, floor in baseline["metrics"].items():
        if name == "quizzes_failed":
            if metrics[name] > floor:
                failures.append(f"quizzes_failed is {metrics[name]}, baseline {floor}")
        elif name in RATES and metrics[name] < floor - tolerance:
            failures.append(
                f"{name} is {metrics[name]:.2f}, below baseline {floor:.2f} - {tolerance}"
            )
    if total_tokens > baseline["max_tokens"]:
        failures.append(f"tokens for a full run are {total_tokens}, above {baseline['max_tokens']}")
    return failures


def _rate(part: int, whole: int) -> float:
    return round(part / whole, 3) if whole else 0.0
