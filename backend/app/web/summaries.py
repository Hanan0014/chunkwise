from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from app import limits, summary
from app.adapters.llm import LLMClient
from app.web.auth import CurrentAccount, DbSession
from app.web.quizzes import get_llm

router = APIRouter()


class SectionResponse(BaseModel):
    title: str
    points: list[str]
    pages: list[int]


class SummaryResponse(BaseModel):
    document_id: int
    sections: list[SectionResponse]
    created_at: datetime


@router.post("/documents/{document_id}/summary")
def summarise_document(
    document_id: int,
    account: CurrentAccount,
    session: DbSession,
    llm: Annotated[LLMClient, Depends(get_llm)],
) -> SummaryResponse:
    """The PDF's saved summary, or a new one (made once; only a new one uses the class budget)."""
    try:
        made = summary.saved_summary(session, account.id, document_id)
        if made is None:
            limits.check_class_budget(session)
            made = summary.summarise(session, account.id, document_id, llm)
    except summary.DocumentNotFound as exc:
        raise HTTPException(status_code=404, detail="Document not found.") from exc
    except summary.DocumentNotReady as exc:
        raise HTTPException(
            status_code=409, detail="This PDF is still being processed. Try again when it is ready."
        ) from exc
    except (limits.LimitReached, summary.SummaryFailed) as exc:  # messages written for the student
        code = 429 if isinstance(exc, limits.LimitReached) else 503
        raise HTTPException(status_code=code, detail=str(exc)) from exc
    return SummaryResponse(
        document_id=made.document_id,
        sections=[
            SectionResponse(title=s.title, points=list(s.points), pages=list(s.pages))
            for s in made.sections
        ],
        created_at=made.created_at,
    )
