"""Quiz module: generate a quiz for a document or a course, read it back, grade attempts, list
history.

Section choice, prompts, structured-output validation, retries, shuffling and storage are hidden
in here. The LLM client is passed in (Groq in production, a fake in tests).
"""

import json
import random
import time
from collections.abc import Callable
from dataclasses import dataclass, replace
from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, Field, StringConstraints, ValidationError, field_validator
from sqlalchemy import func, literal, select
from sqlalchemy.orm import Session

from app import retrieval
from app.adapters.llm import BadOutput, LLMClient, LLMReply, LLMUnavailable, RateLimited
from app.ingest.models import Course, Document
from app.quiz.models import Quiz, QuizAttempt, QuizQuestion

Level = Literal["easy", "medium", "hard"]
# Kept word for word in docs/DIFFICULTY.md, which adds example questions.
RUBRICS: dict[str, str] = {
    "easy": (
        "The answer is a fact, term, number or definition stated directly in the lecture. The "
        "question uses simple, direct wording. The student only has to remember it, not reason "
        "about it. Wrong options are other terms or values from the same topic, clearly different "
        "from the right one."
    ),
    "medium": (
        "The student must show they understand an idea by explaining it in other words or using "
        "it in a simple, concrete situation. The right answer is not a sentence copied from the "
        "lecture. Wrong options are common misunderstandings of the same idea."
    ),
    "hard": (
        "The student must analyze a scenario or judge between options: compare methods, weigh "
        "trade-offs, pick the best choice under stated constraints, or decide whether a claim "
        "holds. Every option is plausible, and finding the best one needs reasoning across two or "
        "more ideas from the lecture, not recall of one fact."
    ),
}
QUESTIONS_PER_QUIZ = 10
QUESTIONS_PER_CALL = 5  # two calls of five keep each call under about 4k tokens
MAX_ATTEMPTS = 3  # tries per call while the replies are malformed
SPARE_QUESTIONS = 1  # asked for on top of what is missing; far cheaper than a retry
MAX_RATE_LIMIT_WAITS = 3
MIN_QUESTIONS = 5  # if fewer pass the grounding check, the quiz fails rather than ship
MAX_EXTRA_CALLS = 8  # grounding, per group: check, its retry, one replacement call, recheck
MAX_WAIT_SECONDS = 30

SYSTEM_PROMPT = (
    "You write multiple-choice questions for university students. Use only the lecture "
    "excerpts you are given, never outside knowledge. Reply with JSON only."
)

CHECK_SYSTEM_PROMPT = (
    "You check quiz questions against lecture text. Judge only from the text given, never "
    "outside knowledge. Reply with JSON only."
)

CHECK_PROMPT = """For each question below, decide whether it is supported by the lecture text of \
its page.

A question is supported only if all three hold:
1. The correct answer is stated in, or follows directly from, that page's text.
2. No other option is also correct according to that text.
3. Answering needs nothing beyond that text and plain common sense.

Reply in exactly this JSON shape, with one verdict for every question:
{{"verdicts": [{{"question": 1, "supported": true, "reason": "one short sentence"}}]}}

{pages}

{questions}"""

PROMPT = """Write {count} multiple-choice questions at {level} level.

{level} level: {rubric}

Rules for every question:
- It can be answered from the excerpts alone.
- Exactly 4 options. Exactly one is correct; the other three are plausible but wrong according to \
the excerpts.
- "correct_option" is the index (0 to 3) of the correct option.
- "explanation" is one sentence saying why the correct option is right, based on the excerpts.
- "source_page" is the page number of the excerpt that answers it.
- Each question tests a different idea.
- Write the question and explanation as a lecturer would: never mention page numbers, "the \
excerpt", "the slide" or "the material".

Reply in exactly this JSON shape:
{{"questions": [{{"question": "...", "options": ["...", "...", "...", "..."], \
"correct_option": 0, "explanation": "...", "source_page": 1}}]}}

Excerpts:
{excerpts}"""


class QuizError(Exception):
    """Base class for every error this module raises."""


class DocumentNotFound(QuizError):
    pass


class DocumentNotReady(QuizError):
    pass


class CourseNotFound(QuizError):
    pass


class QuizNotFound(QuizError):
    pass


class QuizGenerationFailed(QuizError):
    """The message is safe to show to the student."""


class InvalidAnswers(QuizError):
    pass


class AttemptNotFound(QuizError):
    pass


@dataclass(frozen=True)
class Question:
    question: str
    options: tuple[str, ...]
    correct_option: int
    explanation: str
    source_page: int
    level: str
    source_name: str | None = None  # the PDF; questions stored before T18 have none


@dataclass(frozen=True)
class QuizView:
    id: int
    document_id: int | None  # exactly one of document_id and course_id is set
    course_id: int | None
    level: str
    model: str
    llm_calls: int
    prompt_tokens: int
    completion_tokens: int
    proposed: int  # questions the model wrote, spares and replacements included
    valid: int  # of those, with a valid shape
    checked: int  # seen by the grounding check
    supported: int  # found supported by it
    created_at: datetime
    questions: tuple[Question, ...]


def generate_quiz(
    session: Session,
    owner_id: int,
    document_id: int,
    llm: LLMClient,
    level: Level = "medium",
    sleep: Callable[[float], None] = time.sleep,
) -> QuizView:
    """Ten valid questions at the level from chunks spread across the document, stored and returned.

    `sleep` exists so tests can skip the rate-limit waits.
    """
    try:
        chunks = retrieval.spread(session, owner_id, document_id, QUESTIONS_PER_QUIZ)
    except retrieval.DocumentNotFound as exc:
        raise DocumentNotFound from exc
    return _make(session, owner_id, chunks, llm, level, sleep, document_id=document_id)


def generate_course_quiz(
    session: Session,
    owner_id: int,
    course_id: int,
    llm: LLMClient,
    level: Level = "medium",
    sleep: Callable[[float], None] = time.sleep,
) -> QuizView:
    """Like generate_quiz, from chunks taken in turn across the course's ready documents.

    Each question names the document it came from. Another user's course is not found.
    """
    try:
        chunks = retrieval.spread_course(session, owner_id, course_id, QUESTIONS_PER_QUIZ)
    except retrieval.CourseNotFound as exc:
        raise CourseNotFound from exc
    return _make(session, owner_id, chunks, llm, level, sleep, course_id=course_id)


def get_quiz(session: Session, owner_id: int, quiz_id: int) -> QuizView:
    """Another user's quiz is reported as not found."""
    record = session.scalar(select(Quiz).where(Quiz.id == quiz_id, Quiz.owner_id == owner_id))
    if record is None:
        raise QuizNotFound
    rows = session.scalars(
        select(QuizQuestion).where(QuizQuestion.quiz_id == quiz_id).order_by(QuizQuestion.position)
    )
    return QuizView(
        id=record.id,
        document_id=record.document_id,
        course_id=record.course_id,
        level=record.level,
        model=record.model,
        llm_calls=record.llm_calls,
        prompt_tokens=record.prompt_tokens,
        completion_tokens=record.completion_tokens,
        proposed=record.questions_proposed,
        valid=record.questions_valid,
        checked=record.questions_checked,
        supported=record.questions_supported,
        created_at=record.created_at,
        questions=tuple(
            Question(
                r.question,
                tuple(r.options),
                r.correct_option,
                r.explanation,
                r.source_page,
                r.level,
                r.source_name,
            )
            for r in rows
        ),
    )


@dataclass(frozen=True)
class QuestionResult:
    question: str
    options: tuple[str, ...]
    chosen: int | None  # None when left blank
    correct_option: int
    is_correct: bool
    explanation: str
    source_page: int
    source_name: str | None


@dataclass(frozen=True)
class AttemptSummary:
    id: int
    quiz_id: int
    filename: str  # the PDF, or "Module: <name>" for a course quiz
    level: str
    score: int
    total: int
    created_at: datetime


@dataclass(frozen=True)
class AttemptView(AttemptSummary):
    results: tuple[QuestionResult, ...]


def submit_attempt(
    session: Session, owner_id: int, quiz_id: int, answers: list[int | None]
) -> AttemptView:
    """Grade one answer (an option index, or None for blank) per question, in order, and store it.

    A blank counts as wrong. Another user's quiz is reported as not found.
    """
    taken = get_quiz(session, owner_id, quiz_id)
    if len(answers) != len(taken.questions) or any(
        a is not None and (isinstance(a, bool) or not 0 <= a < 4) for a in answers
    ):
        raise InvalidAnswers
    score = sum(a == q.correct_option for a, q in zip(answers, taken.questions, strict=True))
    record = QuizAttempt(
        quiz_id=quiz_id, answers=list(answers), score=score, total=len(taken.questions)
    )
    session.add(record)
    session.commit()
    return get_attempt(session, owner_id, record.id)


def list_attempts(session: Session, owner_id: int) -> list[AttemptSummary]:
    """The caller's attempts, newest first."""
    rows = session.execute(_attempts(owner_id).order_by(QuizAttempt.id.desc()))
    return [_summary(row) for row in rows]


def get_attempt(session: Session, owner_id: int, attempt_id: int) -> AttemptView:
    """One attempt with every question's answer, explanation and page. Others' are not found."""
    row = session.execute(_attempts(owner_id).where(QuizAttempt.id == attempt_id)).first()
    if row is None:
        raise AttemptNotFound
    taken = get_quiz(session, owner_id, row.QuizAttempt.quiz_id)
    results = tuple(
        QuestionResult(
            q.question,
            q.options,
            chosen,
            q.correct_option,
            chosen == q.correct_option,
            q.explanation,
            q.source_page,
            q.source_name,
        )
        for q, chosen in zip(taken.questions, row.QuizAttempt.answers, strict=True)
    )
    return AttemptView(**_summary(row).__dict__, results=results)


def _make(
    session: Session,
    owner_id: int,
    chunks: list[retrieval.RetrievedChunk],
    llm: LLMClient,
    level: Level,
    sleep: Callable[[float], None],
    document_id: int | None = None,
    course_id: int | None = None,
) -> QuizView:
    """Generate, check, store and return a quiz from these chunks (two calls of five)."""
    if not chunks:  # still processing, failed, or a course with no ready document
        raise DocumentNotReady
    session.commit()  # end the read so no database connection is held during the slow LLM calls

    usage = _Usage()
    groups = [_labelled(g) for g in (chunks[0::2], chunks[1::2] or chunks)]
    drafts = []
    for group, _ in groups:
        drafts.append(_questions_for(group, QUESTIONS_PER_CALL, level, llm, sleep, usage))
        if len(drafts[-1]) < QUESTIONS_PER_CALL:
            raise QuizGenerationFailed("The AI kept writing unusable questions. Please try again.")

    # Grounding, per group: drop what the cited page does not support, then one replacement round.
    questions: list[Question] = []
    for (group, sources), draft in zip(groups, drafts, strict=True):
        kept = _supported(group, draft, llm, sleep, usage)
        missing = QUESTIONS_PER_CALL - len(kept)
        if missing:
            extra = _questions_for(
                group, missing, level, llm, sleep, usage, attempts=1, avoid=draft
            )
            kept += _supported(group, extra, llm, sleep, usage)
        questions += [_sourced(q, sources) for q in kept]
    if len(questions) < MIN_QUESTIONS:
        raise QuizGenerationFailed(
            "The slides did not support enough questions. Please try another level or PDF."
        )

    record = Quiz(
        owner_id=owner_id,
        document_id=document_id,
        course_id=course_id,
        level=level,
        model=llm.model,
        llm_calls=usage.calls,
        prompt_tokens=usage.prompt_tokens,
        completion_tokens=usage.completion_tokens,
        questions_proposed=usage.proposed,
        questions_valid=usage.valid,
        questions_checked=usage.checked,
        questions_supported=usage.supported,
    )
    session.add(record)
    session.flush()  # assigns record.id for the questions
    session.add_all(
        QuizQuestion(
            quiz_id=record.id,
            position=position,
            question=q.question,
            options=list(q.options),
            correct_option=q.correct_option,
            explanation=q.explanation,
            source_page=q.source_page,
            source_name=q.source_name,
            level=q.level,
        )
        for position, q in enumerate(questions, start=1)
    )
    session.commit()
    return get_quiz(session, owner_id, record.id)


def _labelled(
    chunks: list[retrieval.RetrievedChunk],
) -> tuple[list[retrieval.RetrievedChunk], dict[int, tuple[str | None, int]]]:
    """The chunks as the model will see them, and each page label's real document and page.

    Chunks from one document keep their real page numbers. Chunks from several documents are
    labelled page 1, 2, ... so that page 3 of one PDF cannot be taken for page 3 of another.
    """
    if len({chunk.source for chunk in chunks}) <= 1:
        return chunks, {c.page_number: (c.source, c.page_number) for c in chunks}
    labels: dict[tuple[str | None, int], int] = {}
    for chunk in chunks:
        labels.setdefault((chunk.source, chunk.page_number), len(labels) + 1)
    relabelled = [replace(c, page_number=labels[(c.source, c.page_number)]) for c in chunks]
    return relabelled, {label: where for where, label in labels.items()}


def _sourced(question: Question, sources: dict[int, tuple[str | None, int]]) -> Question:
    """The question with its page label turned back into its real document and page."""
    name, page = sources[question.source_page]
    return replace(question, source_page=page, source_name=name)


def _attempts(owner_id: int):
    title = func.coalesce(Document.filename, literal("Module: ") + Course.name)
    return (
        select(QuizAttempt, Quiz.level, title.label("filename"))
        .join(Quiz, QuizAttempt.quiz_id == Quiz.id)
        .outerjoin(Document, Quiz.document_id == Document.id)
        .outerjoin(Course, Quiz.course_id == Course.id)
        .where(Quiz.owner_id == owner_id)
    )


def _summary(row) -> AttemptSummary:
    attempt = row.QuizAttempt
    return AttemptSummary(
        id=attempt.id,
        quiz_id=attempt.quiz_id,
        filename=row.filename,
        level=row.level,
        score=attempt.score,
        total=attempt.total,
        created_at=attempt.created_at,
    )


Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=5, max_length=500)]
Option = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=300)]


class _Draft(BaseModel):
    """One question as the model must write it."""

    question: Text
    options: Annotated[list[Option], Field(min_length=4, max_length=4)]
    correct_option: int = Field(ge=0, le=3)
    explanation: Text
    source_page: int

    @field_validator("options")
    @classmethod
    def _all_different(cls, options: list[str]) -> list[str]:
        if len({option.casefold() for option in options}) < len(options):
            raise ValueError("options repeat")
        return options

    @field_validator("explanation")
    @classmethod
    def _one_line(cls, explanation: str) -> str:
        if "\n" in explanation:
            raise ValueError("explanation must be one line")
        return explanation


@dataclass
class _Usage:
    calls: int = 0
    prompt_tokens: int = 0
    completion_tokens: int = 0
    proposed: int = 0
    valid: int = 0
    checked: int = 0
    supported: int = 0

    def add(self, reply: LLMReply) -> None:
        self.calls += 1
        self.prompt_tokens += reply.prompt_tokens
        self.completion_tokens += reply.completion_tokens


def _questions_for(
    chunks: list[retrieval.RetrievedChunk],
    wanted: int,
    level: Level,
    llm: LLMClient,
    sleep: Callable[[float], None],
    usage: _Usage,
    attempts: int = MAX_ATTEMPTS,
    avoid: list[Question] | tuple = (),
) -> list[Question]:
    """Up to `wanted` valid questions about these chunks, keeping valid ones from every try.

    Fewer come back if the tries run out. Questions in `avoid` are not asked again.
    """
    pages = {chunk.page_number for chunk in chunks}
    excerpts = "\n\n".join(f"[Page {chunk.page_number}]\n{chunk.text}" for chunk in chunks)
    found: list[Question] = []
    for _ in range(attempts):
        prompt = PROMPT.format(
            count=wanted - len(found) + SPARE_QUESTIONS,
            level=level.capitalize(),
            rubric=RUBRICS[level],
            excerpts=excerpts,
        )
        reply = _ask(llm, prompt, sleep, usage)
        if reply is not None:
            valid = _valid_questions(reply, pages, level, [*avoid, *found], usage)
            found += valid
        if len(found) >= wanted:
            break
    return found[:wanted]


def _supported(
    chunks: list[retrieval.RetrievedChunk],
    questions: list[Question],
    llm: LLMClient,
    sleep: Callable[[float], None],
    usage: _Usage,
) -> list[Question]:
    """Only the questions one check call finds supported by their cited page.

    Each question is checked against the text it was written from: these chunks on its page.
    A question with no verdict counts as unsupported.
    """
    if not questions:
        return []
    cited = sorted({q.source_page for q in questions})
    pages = "\n\n".join(
        f"Lecture text, page {page}:\n"
        + "\n".join(chunk.text for chunk in chunks if chunk.page_number == page)
        for page in cited
    )
    listed = "\n\n".join(
        f"Question {n} (page {q.source_page})\n{q.question}\n"
        + "Options: "
        + " | ".join(f"{letter}. {o}" for letter, o in zip("ABCD", q.options, strict=True))
        + f"\nCorrect answer: {q.options[q.correct_option]}"
        for n, q in enumerate(questions, start=1)
    )
    prompt = CHECK_PROMPT.format(pages=pages, questions=listed)
    for _ in range(2):  # a malformed reply is asked again once
        verdicts = _parse_verdicts(_ask(llm, prompt, sleep, usage, CHECK_SYSTEM_PROMPT))
        if verdicts is not None:
            break
    else:
        raise QuizGenerationFailed(
            "Could not check the questions against the slides. Please try again."
        )
    kept = [q for n, q in enumerate(questions, start=1) if verdicts.get(n) is True]
    usage.checked += len(questions)
    usage.supported += len(kept)
    return kept


def _parse_verdicts(text: str | None) -> dict[int, bool] | None:
    """Question number to supported, or None when the reply cannot be read at all."""
    if text is None:
        return None
    try:
        items = json.loads(text)["verdicts"]
    except (json.JSONDecodeError, KeyError, TypeError):
        return None
    if not isinstance(items, list):
        return None
    return {
        item["question"]: item["supported"]
        for item in items
        if isinstance(item, dict)
        and isinstance(item.get("question"), int)
        and isinstance(item.get("supported"), bool)
    }


def _ask(
    llm: LLMClient,
    prompt: str,
    sleep: Callable[[float], None],
    usage: _Usage,
    system: str = SYSTEM_PROMPT,
) -> str | None:
    """The reply text, or None when the model broke the JSON. Waits out rate limits, a few times."""
    for waits in range(MAX_RATE_LIMIT_WAITS + 1):
        try:
            reply = llm.complete_json(system, prompt)
        except RateLimited as exc:
            if waits == MAX_RATE_LIMIT_WAITS:
                raise QuizGenerationFailed(
                    "The AI service is busy. Please try again in a minute."
                ) from exc
            sleep(min(exc.retry_after, MAX_WAIT_SECONDS))
            continue
        except BadOutput:
            usage.calls += 1
            return None
        except LLMUnavailable as exc:
            raise QuizGenerationFailed(
                "Could not reach the AI service. Please try again later."
            ) from exc
        usage.add(reply)
        return reply.text


def _valid_questions(
    text: str, pages: set[int], level: Level, already: list[Question], usage: _Usage
) -> list[Question]:
    """Every well-formed, new question in the reply whose source page was one it was given."""
    try:
        items = json.loads(text)["questions"]
    except (json.JSONDecodeError, KeyError, TypeError):
        return []
    if not isinstance(items, list):
        return []
    usage.proposed += len(items)
    seen = {q.question.casefold() for q in already}
    valid = []
    for item in items:
        try:
            draft = _Draft.model_validate(item)
        except ValidationError:
            continue
        if draft.source_page not in pages or draft.question.casefold() in seen:
            continue
        seen.add(draft.question.casefold())
        valid.append(_shuffled(draft, level))
    usage.valid += len(valid)
    return valid


def _shuffled(draft: _Draft, level: Level) -> Question:
    """Models tend to put the right answer first; shuffle so its position tells nothing."""
    order = random.sample(range(4), 4)
    return Question(
        question=draft.question,
        options=tuple(draft.options[i] for i in order),
        correct_option=order.index(draft.correct_option),
        explanation=draft.explanation,
        source_page=draft.source_page,
        level=level,
    )
