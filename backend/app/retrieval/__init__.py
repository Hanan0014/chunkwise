"""Retrieval module: the chunks of a document closest to a query, or spread across a document or
across the documents of a course.

Query embedding, the pgvector search, chunk selection and the ownership check are hidden in here.
"""

from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.adapters.embedder import Embedder
from app.ingest.models import Chunk, Course, Document


class DocumentNotFound(Exception):
    pass


class CourseNotFound(Exception):
    pass


@dataclass(frozen=True)
class RetrievedChunk:
    page_number: int
    text: str
    score: float  # cosine similarity: 1 is the same meaning, 0 is unrelated
    source: str | None = None  # the document's file name, when spread across documents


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
    filename = session.scalar(select(Document.filename).where(Document.id == document_id))
    return _evenly(_content_chunks(session, document_id, filename, min_words), n)


def spread_course(
    session: Session, owner_id: int, course_id: int, n: int, min_words: int = 30
) -> list[RetrievedChunk]:
    """Up to n chunks across the course's documents, taken in turn so each document gets at
    least one when there are n or fewer; with more, n documents are chosen evenly.
    Chunks name their document in `source`.
    """
    if session.scalar(select(Course.owner_id).where(Course.id == course_id)) != owner_id:
        raise CourseNotFound
    documents = session.execute(
        select(Document.id, Document.filename)
        .where(Document.course_id == course_id, Document.status == "ready")
        .order_by(Document.id)
    ).all()
    per_document = [
        _evenly(_content_chunks(session, d.id, d.filename, min_words), n)
        for d in _evenly(documents, n)
    ]
    taken = []
    for turn in range(n):  # one chunk from each document per round, until n are taken
        taken += [chunks[turn] for chunks in per_document if turn < len(chunks)]
    return taken[:n]


def _content_chunks(
    session: Session, document_id: int, filename: str, min_words: int
) -> list[RetrievedChunk]:
    chunks = session.execute(
        select(Chunk.page_number, Chunk.text)
        .where(Chunk.document_id == document_id)
        .order_by(Chunk.page_number, Chunk.id)
    ).all()
    candidates = [c for c in chunks if len(c.text.split()) >= min_words] or chunks
    return [RetrievedChunk(c.page_number, c.text, 0.0, filename) for c in candidates]


def _evenly(items: list, n: int) -> list:
    return [items[i * len(items) // n] for i in range(n)] if len(items) > n else list(items)


def _check_owner(session: Session, owner_id: int, document_id: int) -> None:
    if session.scalar(select(Document.owner_id).where(Document.id == document_id)) != owner_id:
        raise DocumentNotFound
