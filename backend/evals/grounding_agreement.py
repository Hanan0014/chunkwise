"""How often the grounding check agrees with the owner's hand labels (T13).

uv run python evals/grounding_agreement.py

Reads evals/grounding_labels.json (questions with the owner's supported: true/false), runs the
same check as quiz generation in groups of five, each question against its page's text, and
prints both verdicts. Needs GROQ_API_KEY and the PDFs in evals/golden/.
"""

import json
import sys
from pathlib import Path

from pypdf import PdfReader

from app import quiz, retrieval
from app.adapters.llm import GroqClient
from app.config import get_settings

EVALS = Path(__file__).parent


def main() -> None:
    settings = get_settings()
    if not settings.groq_api_key:
        sys.exit("Set GROQ_API_KEY in backend/.env")
    items = json.loads((EVALS / "grounding_labels.json").read_text())
    if any(item["supported"] is None for item in items):
        sys.exit("Some items have no hand label yet (supported: null)")
    llm = GroqClient(
        settings.groq_api_key, settings.groq_model, reasoning_effort=settings.groq_reasoning_effort
    )
    pages = {}
    for item in items:
        if item["pdf"] not in pages:
            reader = PdfReader(EVALS / "golden" / item["pdf"])
            pages[item["pdf"]] = [page.extract_text().strip() for page in reader.pages]

    agree = 0
    usage = quiz._Usage()
    for start in range(0, len(items), quiz.QUESTIONS_PER_CALL):
        batch = items[start : start + quiz.QUESTIONS_PER_CALL]
        questions = [
            quiz.Question(
                item["question"],
                tuple(item["options"]),
                item["correct_option"],
                item["explanation"],
                item["source_page"],
                item["level"],
            )
            for item in batch
        ]
        chunks = [
            retrieval.RetrievedChunk(q.source_page, pages[i["pdf"]][q.source_page - 1], 0.0)
            for q, i in zip(questions, batch, strict=True)
        ]
        kept = quiz._supported(chunks, questions, llm, lambda _: None, usage)
        for item, q in zip(batch, questions, strict=True):
            check = q in kept
            agree += check == item["supported"]
            owner = "yes" if item["supported"] else "no"
            mark = "" if check == item["supported"] else "DISAGREE"
            print(
                f"{item['id']:>2} {item['level']:<6} owner={owner:<3} "
                f"check={'yes' if check else 'no':<3} {mark:<8} {item['question'][:70]}"
            )
    print(
        f"\nagreement {agree}/{len(items)} = {agree / len(items):.0%}; check tokens "
        f"{usage.prompt_tokens}+{usage.completion_tokens} in {usage.calls} calls"
    )


if __name__ == "__main__":
    main()
