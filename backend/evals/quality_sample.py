"""Quality gate (T15): generate the 50-question sample and a sheet for judging it by hand.

uv run python evals/quality_sample.py round1      # writes evals/output/quality_round1.md
uv run python evals/quality_score.py round1       # after filling in the verdicts

Levels: Easy 10, Medium 20, Hard 20 (decisions log). Each round has its own reply cache, so a new
round gets fresh questions. Needs GROQ_API_KEY, TEST_DATABASE_URL and the golden PDFs.
"""

import json
import random
import sys
from pathlib import Path

from llm_cache import CachingLLM
from pypdf import PdfReader
from sqlalchemy.orm import Session
from throwaway_db import throwaway_schema

from app import ingest, quiz
from app.accounts.models import User
from app.adapters.embedder import FastembedEmbedder
from app.adapters.llm import GroqClient
from app.config import get_settings

EVALS = Path(__file__).parent
OUTPUT = EVALS / "output"
SAMPLE_SIZE = 50
PLAN = [
    ("is2205-companion.pdf", "easy"),
    ("is2205-questions.pdf", "medium"),
    ("L9 -Usability Heuristics.pdf", "medium"),
    ("10-Evaluation.pdf", "hard"),
    ("07- PACT Analysis and Task Analysis.pdf", "hard"),
]
# Used only when the grounding check ships short quizzes, to reach 50.
TOP_UP = [("L9 -Usability Heuristics.pdf", "hard"), ("is2205-questions.pdf", "hard")]


def main(round_name: str) -> None:
    settings = get_settings()
    if not settings.groq_api_key:
        sys.exit("Set GROQ_API_KEY in backend/.env")
    groq = GroqClient(
        settings.groq_api_key, settings.groq_model, reasoning_effort=settings.groq_reasoning_effort
    )
    llm = CachingLLM(groq, OUTPUT / f"llm_cache_{round_name}.json")

    items = []
    with throwaway_schema() as engine, Session(engine) as session:
        user = User(email="eval@example.com", password_hash="not-used-here")
        session.add(user)
        session.commit()
        documents = {}
        for name in {name for name, _ in PLAN + TOP_UP}:
            document = ingest.add_document(
                session, user.id, name, (EVALS / "golden" / name).read_bytes()
            )
            ingest.process_document(session, document.id, FastembedEmbedder())
            if ingest.list_documents(session, user.id)[0].status != "ready":
                sys.exit(f"{name} did not process; see the log above")
            documents[name] = document.id
        for name, level in PLAN + TOP_UP:
            if len(items) >= SAMPLE_SIZE:
                break
            random.seed(f"{round_name}:{name}:{level}")
            made = quiz.generate_quiz(session, user.id, documents[name], llm, level)
            items += [{"pdf": name, **q.__dict__} for q in made.questions]
    items = items[:SAMPLE_SIZE]

    OUTPUT.mkdir(exist_ok=True)
    (OUTPUT / f"quality_{round_name}.json").write_text(json.dumps(items, indent=2))
    (OUTPUT / f"quality_{round_name}.md").write_text(_sheet(round_name, items))
    print(f"{len(items)} questions, {llm.spent_tokens} tokens spent")
    print(f"sheet: {OUTPUT / f'quality_{round_name}.md'}")


def _sheet(round_name: str, items: list[dict]) -> str:
    pages = {}
    lines = [
        f"# Quality review, {round_name}: {len(items)} questions",
        "",
        "For each question, replace each `?` on its Verdict line with `y` or `n`:",
        "",
        "- **correct**: the option marked correct really is right, and no other option is",
        "- **answerable**: a student could answer it from the cited page's text alone",
        "- **level**: it fits its level (docs/DIFFICULTY.md)",
        "- **note**: optional, a few words on what is wrong",
        "",
        "A question passes when correct and answerable are both `y`.",
        "",
    ]
    for number, item in enumerate(items, start=1):
        if item["pdf"] not in pages:
            reader = PdfReader(EVALS / "golden" / item["pdf"])
            pages[item["pdf"]] = [p.extract_text().strip() for p in reader.pages]
        page_text = pages[item["pdf"]][item["source_page"] - 1]
        lines += [
            f"## {number}. {item['level'].capitalize()} · {item['pdf']} "
            f"· page {item['source_page']}",
            "",
            f"**{item['question']}**",
            "",
        ]
        for i, option in enumerate(item["options"]):
            mark = "  ← marked correct" if i == item["correct_option"] else ""
            lines.append(f"- {'ABCD'[i]}. {option}{mark}")
        lines += [
            "",
            f"Explanation: {item['explanation']}",
            "",
            f"> Page {item['source_page']} text:",
            ">",
            *[f"> {line}" for line in page_text.splitlines()],
            "",
            "Verdict: correct=? answerable=? level=? note=",
            "",
        ]
    return "\n".join(lines)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "round1")
