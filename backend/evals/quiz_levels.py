"""One quiz at each level for one golden PDF, to compare by reading (T11).

uv run python evals/quiz_levels.py 10-Evaluation.pdf

Writes five questions per level to evals/output/levels_<pdf>.md (git-ignored). Every level is
built from the same chunks, so the levels differ only in how the questions are asked.
Needs GROQ_API_KEY, TEST_DATABASE_URL and the PDF in evals/golden/.
"""

import sys
from pathlib import Path

from sqlalchemy.orm import Session
from throwaway_db import throwaway_schema

from app import ingest, quiz
from app.accounts.models import User
from app.adapters.embedder import FastembedEmbedder
from app.adapters.llm import GroqClient
from app.config import get_settings

EVALS = Path(__file__).parent
SHOWN_PER_LEVEL = 5


def main(name: str) -> None:
    settings = get_settings()
    if not settings.groq_api_key:
        sys.exit("Set GROQ_API_KEY in backend/.env")
    llm = GroqClient(
        settings.groq_api_key, settings.groq_model, reasoning_effort=settings.groq_reasoning_effort
    )
    lines = [f"# {name}: five questions per level ({llm.model})", ""]

    with throwaway_schema() as engine, Session(engine) as session:
        user = User(email="eval@example.com", password_hash="not-used-here")
        session.add(user)
        session.commit()
        document = ingest.add_document(
            session, user.id, name, (EVALS / "golden" / name).read_bytes()
        )
        ingest.process_document(session, document.id, FastembedEmbedder())
        if ingest.list_documents(session, user.id)[0].status != "ready":
            sys.exit(f"{name} did not process; see the log above")

        for level in ("easy", "medium", "hard"):
            generated = quiz.generate_quiz(session, user.id, document.id, llm, level)
            print(
                f"{level}: {len(generated.questions)} valid, {generated.llm_calls} calls, "
                f"{generated.prompt_tokens}+{generated.completion_tokens} tokens"
            )
            lines += [f"## {level.capitalize()}", ""]
            for number, q in enumerate(generated.questions[:SHOWN_PER_LEVEL], start=1):
                lines.append(f"{number}. {q.question} (p{q.source_page})")
                for letter, option in zip("ABCD", q.options, strict=True):
                    mark = " **(correct)**" if option == q.options[q.correct_option] else ""
                    lines.append(f"   - {letter}. {option}{mark}")
                lines += [f"   - Why: {q.explanation}", ""]

    output = EVALS / "output" / f"levels_{Path(name).stem}.md"
    output.parent.mkdir(exist_ok=True)
    output.write_text("\n".join(lines))
    print(f"written to {output}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "10-Evaluation.pdf")
