"""Retrieval hit rate (T09): how often an expected page is among the pages of the top 5 chunks.

uv run python evals/retrieval_hit_rate.py            # the production chunk settings
uv run python evals/retrieval_hit_rate.py 100 20     # other settings: words per chunk, overlap

Needs the private PDFs in evals/golden/, the embedding model (downloaded on first use) and
TEST_DATABASE_URL (search uses pgvector). Works in a throwaway schema that is dropped at the end.
"""

import json
import secrets
import sys
from pathlib import Path

from sqlalchemy import Engine, create_engine, text
from sqlalchemy.orm import Session
from sqlalchemy.pool import NullPool

from app import ingest, retrieval
from app.accounts.models import User
from app.adapters.embedder import FastembedEmbedder
from app.config import get_settings
from app.db.base import Base
from app.db.session import sqlalchemy_url

EVALS = Path(__file__).parent
K = 5


def main(max_words: int, overlap_words: int) -> None:
    url = get_settings().test_database_url
    if not url:
        sys.exit("Set TEST_DATABASE_URL (a Neon test branch): search needs pgvector.")
    schema = f"eval_{secrets.token_hex(6)}"
    # Every statement names the schema itself, so nothing touches the real tables.
    engine = create_engine(sqlalchemy_url(url), poolclass=NullPool).execution_options(
        schema_translate_map={None: schema}
    )
    with engine.begin() as connection:
        connection.execute(text(f"CREATE SCHEMA {schema}"))
    try:
        Base.metadata.create_all(engine)
        _measure(engine, max_words, overlap_words)
    finally:
        with engine.begin() as connection:
            connection.execute(text(f"DROP SCHEMA {schema} CASCADE"))


def _measure(engine: Engine, max_words: int, overlap_words: int) -> None:
    questions = json.loads((EVALS / "retrieval_questions.json").read_text())
    embedder = FastembedEmbedder()
    with Session(engine) as session:
        user = User(email="eval@example.com", password_hash="not-used-here")
        session.add(user)
        session.commit()
        documents = {}
        for name in sorted({q["pdf"] for q in questions}):
            pdf = (EVALS / "golden" / name).read_bytes()
            document = ingest.add_document(session, user.id, name, pdf)
            ingest.process_document(session, document.id, embedder, max_words, overlap_words)
            if ingest.list_documents(session, user.id)[0].status != "ready":
                sys.exit(f"{name} did not process; see the log above")
            documents[name] = document.id

        hits = 0
        for q in questions:
            results = retrieval.search(
                session, user.id, documents[q["pdf"]], q["question"], embedder, k=K
            )
            pages = [r.page_number for r in results]
            hit = any(page in q["pages"] for page in pages)
            hits += hit
            print(
                f"{'HIT ' if hit else 'MISS'}  expected {q['pages']}, got {pages}  {q['question']}"
            )

    rate = hits / len(questions)
    print(
        f"\n{max_words} words, {overlap_words} overlap: top-{K} hit rate {hits}/{len(questions)}"
        f" = {rate:.0%}"
    )


if __name__ == "__main__":
    if len(sys.argv) == 3:
        main(int(sys.argv[1]), int(sys.argv[2]))
    else:
        main(ingest.CHUNK_WORDS, ingest.OVERLAP_WORDS)
