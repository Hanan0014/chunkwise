from functools import lru_cache
from typing import Annotated

from fastapi import APIRouter, Body, Depends, HTTPException, status
from pydantic import BaseModel

from app import quiz
from app.adapters.llm import GroqClient, LLMClient
from app.config import get_settings
from app.web.auth import CurrentAccount, DbSession

router = APIRouter()

_GENERATE_ERRORS = {
    quiz.DocumentNotFound: (404, "Document not found."),
    quiz.DocumentNotReady: (409, "This PDF is still being processed. Try again when it is ready."),
}


class QuestionResponse(BaseModel):
    question: str
    options: list[str]
    correct_option: int
    explanation: str
    source_page: int
    level: str


class QuizResponse(BaseModel):
    id: int
    document_id: int
    level: str
    questions: list[QuestionResponse]


@lru_cache
def _groq() -> GroqClient:
    settings = get_settings()
    return GroqClient(
        settings.groq_api_key,
        settings.groq_model,
        reasoning_effort=settings.groq_reasoning_effort,
    )


def get_llm() -> LLMClient:
    """Groq in production; tests replace it with a fake."""
    if not get_settings().groq_api_key:
        raise HTTPException(status_code=503, detail="Quiz generation is not set up yet.")
    return _groq()


@router.post("/documents/{document_id}/quizzes", status_code=status.HTTP_201_CREATED)
def generate_quiz(
    document_id: int,
    account: CurrentAccount,
    session: DbSession,
    llm: Annotated[LLMClient, Depends(get_llm)],
    level: Annotated[quiz.Level, Body(embed=True)] = "medium",
) -> QuizResponse:
    try:
        generated = quiz.generate_quiz(session, account.id, document_id, llm, level)
    except tuple(_GENERATE_ERRORS) as exc:
        code, message = _GENERATE_ERRORS[type(exc)]
        raise HTTPException(status_code=code, detail=message) from exc
    except quiz.QuizGenerationFailed as exc:  # its message is written for the student
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    return _response(generated)


@router.get("/quizzes/{quiz_id}")
def get_quiz(quiz_id: int, account: CurrentAccount, session: DbSession) -> QuizResponse:
    try:
        return _response(quiz.get_quiz(session, account.id, quiz_id))
    except quiz.QuizNotFound as exc:
        raise HTTPException(status_code=404, detail="Quiz not found.") from exc


def _response(view: quiz.QuizView) -> QuizResponse:
    return QuizResponse(
        id=view.id,
        document_id=view.document_id,
        level=view.level,
        questions=[QuestionResponse(**q.__dict__) for q in view.questions],
    )
