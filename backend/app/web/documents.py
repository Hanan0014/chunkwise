from datetime import datetime
from functools import lru_cache
from typing import Annotated

from fastapi import (
    APIRouter,
    BackgroundTasks,
    Depends,
    Form,
    HTTPException,
    Query,
    UploadFile,
    status,
)
from pydantic import BaseModel, StringConstraints

from app import ingest, retrieval
from app.adapters.embedder import Embedder, FastembedEmbedder
from app.db.session import new_session
from app.web.auth import CurrentAccount, DbSession

router = APIRouter()

_UPLOAD_ERRORS = {
    ingest.CourseNotFound: (404, "Module not found."),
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
    course_id: int | None
    position: int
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
    course_id: Annotated[int | None, Form()] = None,
) -> DocumentResponse:
    data = file.file.read(ingest.MAX_BYTES + 1)  # one byte over is enough to know it is too large
    try:
        document = ingest.add_document(
            session, account.id, file.filename or "document.pdf", data, course_id
        )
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


# "Modules" to students; courses in the code (docs/ARCHITECTURE.md reserves "module").
class ModuleRequest(BaseModel):
    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]


class ModuleResponse(BaseModel):
    id: int
    name: str
    document_count: int


class MoveRequest(BaseModel):
    course_id: int | None  # null takes the document out of its module


@router.post("/modules", status_code=status.HTTP_201_CREATED)
def create_module(
    body: ModuleRequest, account: CurrentAccount, session: DbSession
) -> ModuleResponse:
    try:
        course = ingest.create_course(session, account.id, body.name)
    except ingest.CourseNameTaken as exc:
        raise HTTPException(
            status_code=409, detail="You already have a module with that name."
        ) from exc
    return ModuleResponse(**course.__dict__)


@router.get("/modules")
def list_modules(account: CurrentAccount, session: DbSession) -> list[ModuleResponse]:
    return [ModuleResponse(**c.__dict__) for c in ingest.list_courses(session, account.id)]


@router.put("/documents/{document_id}/module")
def move_document(
    document_id: int, body: MoveRequest, account: CurrentAccount, session: DbSession
) -> DocumentResponse:
    try:
        document = ingest.assign_course(session, account.id, document_id, body.course_id)
    except ingest.DocumentNotFound as exc:
        raise HTTPException(status_code=404, detail="Document not found.") from exc
    except ingest.CourseNotFound as exc:
        raise HTTPException(status_code=404, detail="Module not found.") from exc
    return DocumentResponse(**document.__dict__)


class OrderRequest(BaseModel):
    document_ids: list[int]  # the student's documents, first to last


@router.put("/documents/order")
def reorder_documents(
    body: OrderRequest, account: CurrentAccount, session: DbSession
) -> list[DocumentResponse]:
    try:
        ingest.reorder_documents(session, account.id, body.document_ids)
    except ingest.DocumentNotFound as exc:
        raise HTTPException(status_code=404, detail="Document not found.") from exc
    return [DocumentResponse(**d.__dict__) for d in ingest.list_documents(session, account.id)]


@router.delete("/documents/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_document(document_id: int, account: CurrentAccount, session: DbSession) -> None:
    try:
        ingest.delete_document(session, account.id, document_id)
    except ingest.DocumentNotFound as exc:
        raise HTTPException(status_code=404, detail="Document not found.") from exc
