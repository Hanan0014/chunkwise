"""Retrieval module: the chunks of a document closest to a query, or spread across the document.

Query embedding, the pgvector search, chunk selection and the ownership check are hidden in here.
"""

from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.adapters.embedder import Embedder
from app.ingest.models import Chunk, Document


class DocumentNotFound(Exception):
    pass


@dataclass(frozen=True)
class RetrievedChunk:
    page_number: int
    text: str
    score: float  # cosine similarity: 1 is the same meaning, 0 is unrelated


def search(
    session: Session, owner_id: int, document_id: int, query: str, embedder: Embedder, k: int = 5
) -> list[RetrievedChunk]:
    """The k chunks of one document closest in meaning to the query, best first.

    Postgres ranks every chunk of the document exactly and returns only the top k. There is no
    vector index on purpose: a filtered index search can return fewer than k chunks.
    Another user's document is reported as not found.
    """
    _check_owner(session, owner_id, document_id)
    distance = Chunk.embedding.cosine_distance(embedder.embed([query])[0])
    rows = session.execute(
        select(Chunk.page_number, Chunk.text, distance.label("distance"))
        .where(Chunk.document_id == document_id)
        .order_by(distance)
        .limit(k)
    )
    return [RetrievedChunk(row.page_number, row.text, 1 - row.distance) for row in rows]


def spread(
    session: Session, owner_id: int, document_id: int, n: int, min_words: int = 30
) -> list[RetrievedChunk]:
    """Up to n chunks evenly spaced from the first page to the last, so a quiz covers the whole
    document. Chunks under min_words (title slides) are skipped unless nothing else is left.
    The score is 0: these chunks are not ranked against a query.
    """
    _check_owner(session, owner_id, document_id)
    chunks = session.execute(
        select(Chunk.page_number, Chunk.text)
        .where(Chunk.document_id == document_id)
        .order_by(Chunk.page_number, Chunk.id)
    ).all()
    candidates = [c for c in chunks if len(c.text.split()) >= min_words] or chunks
    if len(candidates) > n:
        candidates = [candidates[i * len(candidates) // n] for i in range(n)]
    return [RetrievedChunk(c.page_number, c.text, 0.0) for c in candidates]


def _check_owner(session: Session, owner_id: int, document_id: int) -> None:
    if session.scalar(select(Document.owner_id).where(Document.id == document_id)) != owner_id:
        raise DocumentNotFound
