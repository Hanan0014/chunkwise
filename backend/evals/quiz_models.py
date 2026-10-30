"""Quiz generation on the three T07 test PDFs with one or more Groq models (T10).

uv run python evals/quiz_models.py llama-3.3-70b-versatile openai/gpt-oss-20b

Per model and PDF: valid questions, LLM calls, tokens (total and the largest call), seconds and
distinct cited pages. Every question is written to evals/output/ (git-ignored) to read by hand.
Needs GROQ_API_KEY, TEST_DATABASE_URL and the private PDFs in evals/golden/.
"""

import json
import sys
import time
from pathlib import Path

from sqlalchemy.orm import Session
from throwaway_db import throwaway_schema

from app import ingest, quiz
from app.accounts.models import User
from app.adapters.embedder import FastembedEmbedder
from app.adapters.llm import GroqClient, LLMReply
from app.config import get_settings

EVALS = Path(__file__).parent
PDFS = ["is2205-questions.pdf", "is2205-companion.pdf", "10-Evaluation.pdf"]


class _Recorder:
    """Wraps the real client to note the size of every call that returns."""

    def __init__(self, llm: GroqClient) -> None:
        self.model = llm.model
        self._llm = llm
        self.call_tokens: list[int] = []

    def complete_json(self, system: str, user: str) -> LLMReply:
        reply = self._llm.complete_json(system, user)
        self.call_tokens.append(reply.prompt_tokens + reply.completion_tokens)
        return reply


def main(models: list[str]) -> None:
    api_key = get_settings().groq_api_key
    if not api_key:
        sys.exit("Set GROQ_API_KEY in backend/.env")
    (EVALS / "output").mkdir(exist_ok=True)

    with throwaway_schema() as engine, Session(engine) as session:
        user = User(email="eval@example.com", password_hash="not-used-here")
        session.add(user)
        session.commit()
        documents = {}
        embedder = FastembedEmbedder()
        for name in PDFS:
            document = ingest.add_document(
                session, user.id, name, (EVALS / "golden" / name).read_bytes()
            )
            ingest.process_document(session, document.id, embedder)
            if ingest.list_documents(session, user.id)[0].status != "ready":
                sys.exit(f"{name} did not process; see the log above")
            documents[name] = document.id

        for model in models:
            saved = {}
            print(f"\n== {model}")
            for name, document_id in documents.items():
                llm = _Recorder(
                    GroqClient(
                        api_key, model, reasoning_effort=get_settings().groq_reasoning_effort
                    )
                )
                started = time.perf_counter()
                try:
                    generated = quiz.generate_quiz(session, user.id, document_id, llm)
                except quiz.QuizGenerationFailed as exc:
                    print(f"{name}: FAILED after {len(llm.call_tokens)} answered calls: {exc}")
                    continue
                seconds = time.perf_counter() - started
                pages = {q.source_page for q in generated.questions}
                print(
                    f"{name}: {len(generated.questions)} valid, {generated.llm_calls} calls, "
                    f"{generated.prompt_tokens}+{generated.completion_tokens} tokens, "
                    f"largest call {max(llm.call_tokens)}, {seconds:.1f} s, {len(pages)} pages"
                )
                saved[name] = [q.__dict__ for q in generated.questions]
            output = EVALS / "output" / f"quiz_{model.replace('/', '_')}.json"
            output.write_text(json.dumps(saved, indent=2))
            print(f"questions written to {output}")


if __name__ == "__main__":
    main(sys.argv[1:] or [get_settings().groq_model])
