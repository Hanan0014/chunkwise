"""Retrieval module: given a document, a query and k, return the closest chunks with page numbers.

Query embedding, the pgvector search and the ownership check are hidden in here.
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
    if session.scalar(select(Document.owner_id).where(Document.id == document_id)) != owner_id:
        raise DocumentNotFound
    distance = Chunk.embedding.cosine_distance(embedder.embed([query])[0])
    rows = session.execute(
        select(Chunk.page_number, Chunk.text, distance.label("distance"))
        .where(Chunk.document_id == document_id)
        .order_by(distance)
        .limit(k)
    )
    return [RetrievedChunk(row.page_number, row.text, 1 - row.distance) for row in rows]
