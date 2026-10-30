from datetime import datetime
from functools import lru_cache
from typing import Annotated

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query, UploadFile, status
from pydantic import BaseModel

from app import ingest, retrieval
from app.adapters.embedder import Embedder, FastembedEmbedder
from app.db.session import new_session
from app.web.auth import CurrentAccount, DbSession

router = APIRouter()

_UPLOAD_ERRORS = {
    ingest.NotAPdf: (
        400,
        "This file is not a readable PDF. Password-protected PDFs are not supported.",
    ),
    ingest.FileTooLarge: (
        413,
        f"This PDF is larger than {ingest.MAX_BYTES // (1024 * 1024)} MB. "
        "Please upload a smaller file.",
    ),
    ingest.TooManyPages: (
        400,
        f"This PDF has more than {ingest.MAX_PAGES} pages. Please split it and upload one part.",
    ),
    ingest.ScannedPdf: (
        400,
        "Most pages of this PDF have no selectable text, so it looks scanned. "
        "Please upload a text-based PDF.",
    ),
}


class DocumentResponse(BaseModel):
    id: int
    filename: str
    page_count: int
    status: str
    error: str | None
    created_at: datetime


@lru_cache
def get_embedder() -> Embedder:
    """One model per process; tests replace it with a fake."""
    return FastembedEmbedder()


def _process_in_background(document_id: int, embedder: Embedder) -> None:
    # The request's session is closed by now, so the job opens its own.
    with new_session() as session:
        ingest.process_document(session, document_id, embedder)


@router.post("/documents", status_code=status.HTTP_201_CREATED)
def upload_document(
    file: UploadFile,
    account: CurrentAccount,
    session: DbSession,
    jobs: BackgroundTasks,
    embedder: Annotated[Embedder, Depends(get_embedder)],
) -> DocumentResponse:
    data = file.file.read(ingest.MAX_BYTES + 1)  # one byte over is enough to know it is too large
    try:
        document = ingest.add_document(session, account.id, file.filename or "document.pdf", data)
    except tuple(_UPLOAD_ERRORS) as exc:
        code, message = _UPLOAD_ERRORS[type(exc)]
        raise HTTPException(status_code=code, detail=message) from exc
    jobs.add_task(_process_in_background, document.id, embedder)  # runs after the response is sent
    return DocumentResponse(**document.__dict__)


@router.get("/documents")
def list_documents(account: CurrentAccount, session: DbSession) -> list[DocumentResponse]:
    return [DocumentResponse(**d.__dict__) for d in ingest.list_documents(session, account.id)]


class ChunkResponse(BaseModel):
    page_number: int
    text: str
    score: float


@router.get("/documents/{document_id}/search")
def search_document(
    document_id: int,
    q: Annotated[str, Query(min_length=1, max_length=500)],
    account: CurrentAccount,
    session: DbSession,
    embedder: Annotated[Embedder, Depends(get_embedder)],
    k: Annotated[int, Query(ge=1, le=20)] = 5,
) -> list[ChunkResponse]:
    """Debug view for retrieval: the chunks a quiz question would be built from."""
    try:
        results = retrieval.search(session, account.id, document_id, q, embedder, k)
    except retrieval.DocumentNotFound as exc:
        raise HTTPException(status_code=404, detail="Document not found.") from exc
    return [ChunkResponse(**r.__dict__) for r in results]
