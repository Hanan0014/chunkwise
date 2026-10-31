"""Summary module: a PDF's main sections with the pages they come from, made once and kept.

Splitting long PDFs into parts, prompts, validation, page checks, retries, rate-limit waits and
storage are hidden in here. The LLM client is passed in (Groq in production, a fake in tests).
"""

import json
import time
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, Field, StringConstraints, ValidationError
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.adapters.llm import BadOutput, LLMClient, LLMReply, LLMUnavailable, RateLimited
from app.ingest.models import Document, DocumentPage
from app.summary.models import Summary

# Groq's free tier allows about 8k tokens a minute; 2,500 words is about 3.3k tokens of slides.
PART_WORDS = 2500
MAX_SECTIONS = 8
MAX_ATTEMPTS = 2  # tries per call while the reply is unusable
MAX_RATE_LIMIT_WAITS = 3
MAX_WAIT_SECONDS = 30

SYSTEM_PROMPT = (
    "You summarise lecture slides for university students revising for an exam. Use only the "
    "text you are given, never outside knowledge. Reply with JSON only."
)

RULES = """Keep only what matters for understanding the lecture: key concepts, definitions, \
principles, methods and their trade-offs. Leave out titles, agendas, admin, references and \
minor examples.

Rules:
- Each section has a short title and 2 to 4 key points.
- Each key point is one clear sentence in your own words.
- "pages" lists the page numbers the section comes from.
- Never mention page numbers, "the slides" or "the lecture" inside titles or points.

Reply in exactly this JSON shape:
{"sections": [{"title": "...", "points": ["...", "..."], "pages": [1, 2]}]}"""

PART_PROMPT = """Summarise these lecture slides into their {count} most important sections, in \
the order they appear.

{rules}

Slides:
{slides}"""

MERGE_PROMPT = """Merge these summaries of consecutive parts of one lecture into one summary of \
its 4 to 8 most important sections, in lecture order. Combine sections on the same topic and \
drop minor ones. A merged section's pages are those of the sections it came from.

{rules}

Part summaries:
{parts}"""


class SummaryError(Exception):
    """Base class for every error this module raises."""


class DocumentNotFound(SummaryError):
    pass


class DocumentNotReady(SummaryError):
    pass


class SummaryFailed(SummaryError):
    """The message is safe to show to the student."""


@dataclass(frozen=True)
class Section:
    title: str
    points: tuple[str, ...]
    pages: tuple[int, ...]


@dataclass(frozen=True)
class SummaryView:
    document_id: int
    sections: tuple[Section, ...]
    model: str
    llm_calls: int
    prompt_tokens: int
    completion_tokens: int
    created_at: datetime


def saved_summary(session: Session, owner_id: int, document_id: int) -> SummaryView | None:
    """The summary made earlier, or None. Another user's document is not found."""
    _check_owner(session, owner_id, document_id)
    record = session.scalar(select(Summary).where(Summary.document_id == document_id))
    return _view(record) if record else None


def summarise(
    session: Session,
    owner_id: int,
    document_id: int,
    llm: LLMClient,
    sleep: Callable[[float], None] = time.sleep,
) -> SummaryView:
    """The saved summary, or a new one made from every page, stored and returned.

    Long PDFs are summarised in parts of at most PART_WORDS words, then merged in one more call.
    `sleep` exists so tests can skip the rate-limit waits.
    """
    saved = saved_summary(session, owner_id, document_id)
    if saved:
        return saved
    status = session.scalar(select(Document.status).where(Document.id == document_id))
    if status != "ready":
        raise DocumentNotReady
    pages = session.execute(
        select(DocumentPage.page_number, DocumentPage.text)
        .where(DocumentPage.document_id == document_id)
        .order_by(DocumentPage.page_number)
    ).all()
    session.commit()  # end the read so no database connection is held during the slow LLM calls

    usage = _Usage()
    parts = _parts([(p.page_number, p.text) for p in pages if p.text.strip()])
    if not parts:
        raise SummaryFailed("This PDF has no text to summarise.")
    every_page = {number for part in parts for number, _ in part}
    count = "4 to 8" if len(parts) == 1 else "2 to 4"
    drafts = []
    for part in parts:
        slides = "\n\n".join(f"[Page {number}]\n{text}" for number, text in part)
        prompt = PART_PROMPT.format(count=count, rules=RULES, slides=slides)
        drafts += _sections(llm, prompt, {number for number, _ in part}, sleep, usage)
    if len(parts) > 1:
        listed = json.dumps({"sections": [_as_dict(s) for s in drafts]}, ensure_ascii=False)
        prompt = MERGE_PROMPT.format(rules=RULES, parts=listed)
        drafts = _sections(llm, prompt, every_page, sleep, usage)

    record = Summary(
        document_id=document_id,
        sections=[_as_dict(s) for s in drafts[:MAX_SECTIONS]],
        model=llm.model,
        llm_calls=usage.calls,
        prompt_tokens=usage.prompt_tokens,
        completion_tokens=usage.completion_tokens,
    )
    session.add(record)
    try:
        session.commit()
    except IntegrityError:  # made meanwhile from another tab: keep that one
        session.rollback()
        return saved_summary(session, owner_id, document_id)
    return _view(record)


def _parts(pages: list[tuple[int, str]]) -> list[list[tuple[int, str]]]:
    """Consecutive pages grouped so each group has at most PART_WORDS words."""
    parts: list[list[tuple[int, str]]] = [[]]
    words = 0
    for number, text in pages:
        text = " ".join(text.split()[:PART_WORDS])  # a page longer than a part is cut
        size = len(text.split())
        if parts[-1] and words + size > PART_WORDS:
            parts.append([])
            words = 0
        parts[-1].append((number, text))
        words += size
    return parts if parts[-1] else []  # no pages with text: no parts


Point = Annotated[str, StringConstraints(strip_whitespace=True, min_length=5, max_length=400)]


class _Draft(BaseModel):
    """One section as the model must write it."""

    title: Annotated[str, StringConstraints(strip_whitespace=True, min_length=3, max_length=120)]
    points: Annotated[list[Point], Field(min_length=1, max_length=5)]
    pages: list[int]


@dataclass
class _Usage:
    calls: int = 0
    prompt_tokens: int = 0
    completion_tokens: int = 0

    def add(self, reply: LLMReply) -> None:
        self.calls += 1
        self.prompt_tokens += reply.prompt_tokens
        self.completion_tokens += reply.completion_tokens


def _sections(
    llm: LLMClient,
    prompt: str,
    pages: set[int],
    sleep: Callable[[float], None],
    usage: _Usage,
) -> list[Section]:
    """The well-formed sections of the first usable reply, keeping only pages that exist."""
    for _ in range(MAX_ATTEMPTS):
        found = _valid_sections(_ask(llm, prompt, sleep, usage), pages)
        if found:
            return found
    raise SummaryFailed("The AI could not summarise this PDF. Please try again.")


def _valid_sections(text: str | None, pages: set[int]) -> list[Section]:
    if text is None:
        return []
    try:
        items = json.loads(text)["sections"]
    except (json.JSONDecodeError, KeyError, TypeError):
        return []
    if not isinstance(items, list):
        return []
    found = []
    for item in items:
        try:
            draft = _Draft.model_validate(item)
        except ValidationError:
            continue
        cited = tuple(sorted(set(draft.pages) & pages))
        if cited:  # a section citing no real page is not from this PDF
            found.append(Section(draft.title, tuple(draft.points), cited))
    return found


def _ask(llm: LLMClient, prompt: str, sleep: Callable[[float], None], usage: _Usage) -> str | None:
    """The reply text, or None when the model broke the JSON. Waits out rate limits, a few times."""
    for waits in range(MAX_RATE_LIMIT_WAITS + 1):
        try:
            reply = llm.complete_json(SYSTEM_PROMPT, prompt)
        except RateLimited as exc:
            if waits == MAX_RATE_LIMIT_WAITS:
                raise SummaryFailed(
                    "The AI service is busy. Please try again in a minute."
                ) from exc
            sleep(min(exc.retry_after, MAX_WAIT_SECONDS))
            continue
        except BadOutput:
            usage.calls += 1
            return None
        except LLMUnavailable as exc:
            raise SummaryFailed("Could not reach the AI service. Please try again later.") from exc
        usage.add(reply)
        return reply.text


def _as_dict(section: Section) -> dict:
    return {"title": section.title, "points": list(section.points), "pages": list(section.pages)}


def _view(record: Summary) -> SummaryView:
    return SummaryView(
        document_id=record.document_id,
        sections=tuple(
            Section(s["title"], tuple(s["points"]), tuple(s["pages"])) for s in record.sections
        ),
        model=record.model,
        llm_calls=record.llm_calls,
        prompt_tokens=record.prompt_tokens,
        completion_tokens=record.completion_tokens,
        created_at=record.created_at,
    )


def _check_owner(session: Session, owner_id: int, document_id: int) -> None:
    if session.scalar(select(Document.owner_id).where(Document.id == document_id)) != owner_id:
        raise DocumentNotFound
