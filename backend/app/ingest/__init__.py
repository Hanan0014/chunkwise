"""Ingest module: add an uploaded PDF, process it into embedded chunks, list and read documents.

PDF parsing, the size, page and scanned-PDF rules, page-aware chunking, embedding, job status
and per-owner storage are hidden in here.
"""

import logging
import threading
from dataclasses import dataclass
from datetime import datetime
from io import BytesIO

from pypdf import PdfReader
from pypdf.errors import PyPdfError
from sqlalchemy import delete, select, update
from sqlalchemy.orm import Session

from app.adapters.embedder import Embedder
from app.ingest.models import Chunk, Document, DocumentPage

MAX_BYTES = 10 * 1024 * 1024
MAX_PAGES = 150
CHUNK_WORDS = 200  # about 270 tokens, under the model's 512-token input limit
OVERLAP_WORDS = 40

QUEUED, PROCESSING, READY, FAILED = "queued", "processing", "ready", "failed"

logger = logging.getLogger(__name__)
# One document at a time: two embeddings at once could exceed Render's 512 MB.
_one_at_a_time = threading.Lock()


class IngestError(Exception):
    """Base class for every error this module raises."""


class NotAPdf(IngestError):
    pass


class FileTooLarge(IngestError):
    pass


class TooManyPages(IngestError):
    pass


class ScannedPdf(IngestError):
    pass


class DocumentNotFound(IngestError):
    pass


@dataclass(frozen=True)
class DocumentSummary:
    id: int
    filename: str
    page_count: int
    status: str
    error: str | None
    created_at: datetime


@dataclass(frozen=True)
class PageChunk:
    page_number: int
    text: str


def add_document(session: Session, owner_id: int, filename: str, data: bytes) -> DocumentSummary:
    if len(data) > MAX_BYTES:
        raise FileTooLarge
    pages = _extract_pages(data)
    # Picture-only slides are normal; a file that is mostly pictures is a scan.
    if sum(1 for text in pages if not text) > len(pages) / 2:
        raise ScannedPdf

    document = Document(
        owner_id=owner_id, filename=filename[:255], page_count=len(pages), status=QUEUED
    )
    session.add(document)
    session.flush()  # assigns document.id for the pages
    session.add_all(
        DocumentPage(document_id=document.id, page_number=number, text=text)
        for number, text in enumerate(pages, start=1)
    )
    session.commit()  # the document and its pages are saved together, or not at all
    return _summary(document)


def list_documents(session: Session, owner_id: int) -> list[DocumentSummary]:
    documents = session.scalars(
        select(Document)
        .where(Document.owner_id == owner_id)
        .order_by(Document.created_at.desc(), Document.id.desc())
    )
    return [_summary(document) for document in documents]


def read_pages(session: Session, owner_id: int, document_id: int) -> list[str]:
    """Text of each page in order. Another user's document is reported as not found."""
    document = session.get(Document, document_id)
    if document is None or document.owner_id != owner_id:
        raise DocumentNotFound
    pages = session.scalars(
        select(DocumentPage.text)
        .where(DocumentPage.document_id == document_id)
        .order_by(DocumentPage.page_number)
    )
    return list(pages)


def process_document(
    session: Session,
    document_id: int,
    embedder: Embedder,
    max_words: int = CHUNK_WORDS,
    overlap_words: int = OVERLAP_WORDS,
) -> None:
    """Chunk, embed and store a queued document; it ends ready, or failed with a reason.

    Safe to run again: the document's old chunks are replaced, never added to.
    The chunk settings are inputs only so the retrieval eval can compare them.
    """
    with _one_at_a_time:
        document = session.get(Document, document_id)
        document.status, document.error = PROCESSING, None
        session.commit()
        try:
            pages = session.scalars(
                select(DocumentPage.text)
                .where(DocumentPage.document_id == document_id)
                .order_by(DocumentPage.page_number)
            )
            chunks = chunk_pages(list(pages), max_words, overlap_words)
            vectors = embedder.embed([chunk.text for chunk in chunks])
            session.execute(delete(Chunk).where(Chunk.document_id == document_id))
            session.add_all(
                Chunk(
                    document_id=document_id,
                    page_number=chunk.page_number,
                    text=chunk.text,
                    embedding=vector,
                )
                for chunk, vector in zip(chunks, vectors, strict=True)
            )
            document.status = READY
            session.commit()  # the new chunks and "ready" are saved together, or not at all
        except Exception:  # anything at all: the student must see failed, never a stuck job
            logger.exception("Processing document %s failed", document_id)
            session.rollback()
            document.status = FAILED
            document.error = "Processing failed on the server. Please upload the PDF again."
            session.commit()


def chunk_pages(
    pages: list[str], max_words: int = CHUNK_WORDS, overlap_words: int = OVERLAP_WORDS
) -> list[PageChunk]:
    """Split each page into overlapping windows of words. A chunk never crosses a page."""
    chunks = []
    for page_number, text in enumerate(pages, start=1):
        words = text.split()
        start = 0
        while words:
            chunks.append(PageChunk(page_number, " ".join(words[start : start + max_words])))
            if start + max_words >= len(words):
                break
            start += max_words - overlap_words
    return chunks


def fail_interrupted_jobs(session: Session) -> None:
    """Run at startup: jobs that were queued or processing died with the old server process."""
    session.execute(
        update(Document)
        .where(Document.status.in_([QUEUED, PROCESSING]))
        .values(
            status=FAILED,
            error="The server restarted before this PDF was processed. Please upload it again.",
        )
    )
    session.commit()


def _extract_pages(data: bytes) -> list[str]:
    try:
        reader = PdfReader(BytesIO(data))
        if len(reader.pages) > MAX_PAGES:  # checked before the slow part: reading text
            raise TooManyPages
        return [page.extract_text().strip() for page in reader.pages]
    except PyPdfError as exc:  # not a PDF, damaged, or password-protected
        raise NotAPdf from exc


def _summary(document: Document) -> DocumentSummary:
    return DocumentSummary(
        id=document.id,
        filename=document.filename,
        page_count=document.page_count,
        status=document.status,
        error=document.error,
        created_at=document.created_at,
    )
