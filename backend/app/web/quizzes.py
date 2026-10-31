from datetime import datetime
from functools import lru_cache
from typing import Annotated

from fastapi import APIRouter, Body, Depends, HTTPException, status
from pydantic import BaseModel

from app import limits, quiz
from app.adapters.llm import GroqClient, LLMClient
from app.config import get_settings
from app.web.auth import CurrentAccount, DbSession

router = APIRouter()

_GENERATE_ERRORS = {
    quiz.DocumentNotFound: (404, "Document not found."),
    quiz.DocumentNotReady: (409, "This PDF is still being processed. Try again when it is ready."),
}


class QuestionResponse(BaseModel):
    """What the student sees while taking the quiz: no answer, explanation or page."""

    question: str
    options: list[str]
    level: str
    source_name: str | None  # which PDF, for a module quiz


class QuizResponse(BaseModel):
    id: int
    document_id: int | None
    course_id: int | None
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
        limits.check_quiz(session, account.id)
    except limits.LimitReached as exc:  # its message is written for the student
        raise HTTPException(status_code=429, detail=str(exc)) from exc
    try:
        generated = quiz.generate_quiz(session, account.id, document_id, llm, level)
    except tuple(_GENERATE_ERRORS) as exc:
        code, message = _GENERATE_ERRORS[type(exc)]
        raise HTTPException(status_code=code, detail=message) from exc
    except quiz.QuizGenerationFailed as exc:  # its message is written for the student
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    return _response(generated)


@router.post("/modules/{course_id}/quizzes", status_code=status.HTTP_201_CREATED)
def generate_module_quiz(
    course_id: int,
    account: CurrentAccount,
    session: DbSession,
    llm: Annotated[LLMClient, Depends(get_llm)],
    level: Annotated[quiz.Level, Body(embed=True)] = "medium",
) -> QuizResponse:
    try:
        limits.check_quiz(session, account.id)
    except limits.LimitReached as exc:  # its message is written for the student
        raise HTTPException(status_code=429, detail=str(exc)) from exc
    try:
        generated = quiz.generate_course_quiz(session, account.id, course_id, llm, level)
    except quiz.CourseNotFound as exc:
        raise HTTPException(status_code=404, detail="Module not found.") from exc
    except quiz.DocumentNotReady as exc:
        raise HTTPException(status_code=409, detail="This module has no ready PDFs yet.") from exc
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
        course_id=view.course_id,
        level=view.level,
        questions=[
            QuestionResponse(
                question=q.question,
                options=list(q.options),
                level=q.level,
                source_name=q.source_name,
            )
            for q in view.questions
        ],
    )


class AttemptRequest(BaseModel):
    answers: list[int | None]  # an option index per question, in order; null for blank


class QuestionResultResponse(BaseModel):
    question: str
    options: list[str]
    chosen: int | None
    correct_option: int
    is_correct: bool
    explanation: str
    source_page: int
    source_name: str | None


class AttemptSummaryResponse(BaseModel):
    id: int
    quiz_id: int
    filename: str
    level: str
    score: int
    total: int
    created_at: datetime


class AttemptResponse(AttemptSummaryResponse):
    results: list[QuestionResultResponse]


@router.post("/quizzes/{quiz_id}/attempts", status_code=status.HTTP_201_CREATED)
def submit_attempt(
    quiz_id: int, body: AttemptRequest, account: CurrentAccount, session: DbSession
) -> AttemptResponse:
    try:
        attempt = quiz.submit_attempt(session, account.id, quiz_id, body.answers)
    except quiz.QuizNotFound as exc:
        raise HTTPException(status_code=404, detail="Quiz not found.") from exc
    except quiz.InvalidAnswers as exc:
        raise HTTPException(
            status_code=422, detail="Send one answer (or null) for every question."
        ) from exc
    return _attempt_response(attempt)


@router.get("/attempts")
def list_attempts(account: CurrentAccount, session: DbSession) -> list[AttemptSummaryResponse]:
    return [AttemptSummaryResponse(**a.__dict__) for a in quiz.list_attempts(session, account.id)]


@router.get("/attempts/{attempt_id}")
def get_attempt(attempt_id: int, account: CurrentAccount, session: DbSession) -> AttemptResponse:
    try:
        return _attempt_response(quiz.get_attempt(session, account.id, attempt_id))
    except quiz.AttemptNotFound as exc:
        raise HTTPException(status_code=404, detail="Result not found.") from exc


def _attempt_response(attempt: quiz.AttemptView) -> AttemptResponse:
    summary = {k: v for k, v in attempt.__dict__.items() if k != "results"}
    return AttemptResponse(
        **summary,
        results=[
            QuestionResultResponse(**{**r.__dict__, "options": list(r.options)})
            for r in attempt.results
        ],
    )


class AllowanceResponse(BaseModel):
    used: int
    per_day: int
    left: int
    class_has_budget: bool


@router.get("/quiz-allowance")
def quiz_allowance(account: CurrentAccount, session: DbSession) -> AllowanceResponse:
    return AllowanceResponse(**limits.quiz_allowance(session, account.id).__dict__)
