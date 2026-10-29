"""Ingest module: add an uploaded PDF, list a student's documents, read a document's pages.

PDF parsing, the size, page and scanned-PDF rules, and per-owner storage are hidden in here.
Chunking and embedding join in T08.
"""

from dataclasses import dataclass
from datetime import datetime
from io import BytesIO

from pypdf import PdfReader
from pypdf.errors import PyPdfError
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.ingest.models import Document, DocumentPage

MAX_BYTES = 10 * 1024 * 1024
MAX_PAGES = 150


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
    created_at: datetime


def add_document(session: Session, owner_id: int, filename: str, data: bytes) -> DocumentSummary:
    if len(data) > MAX_BYTES:
        raise FileTooLarge
    pages = _extract_pages(data)
    # Picture-only slides are normal; a file that is mostly pictures is a scan.
    if sum(1 for text in pages if not text) > len(pages) / 2:
        raise ScannedPdf

    document = Document(
        owner_id=owner_id, filename=filename[:255], page_count=len(pages), status="uploaded"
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
        created_at=document.created_at,
    )
