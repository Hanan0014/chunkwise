"""Summarise a PDF into its main sections (T20)."""

import json
import re
from datetime import UTC, datetime

import pytest
from fakes.embedder import FakeEmbedder
from fakes.llm import FakeLLM, summary_json
from sqlalchemy.orm import Session

from app import ingest, limits, summary
from app.accounts.models import User
from app.adapters.llm import BadOutput, RateLimited
from app.summary.models import Summary


def _user(session: Session, email: str = "a@example.com") -> int:
    user = User(email=email, password_hash="not-used-here")
    session.add(user)
    session.commit()
    return user.id


def _page(i: int, words: int = 40) -> str:
    return f"Topic {i} " + " ".join(f"idea{i}w{n}" for n in range(words))


def _ready(session: Session, owner: int, make_pdf, pages: list[str]) -> int:
    document = ingest.add_document(session, owner, "notes.pdf", make_pdf(pages))
    ingest.process_document(session, document.id, FakeEmbedder())
    return document.id


def _no_sleep(seconds: float) -> None:
    pass


def test_a_short_pdf_is_summarised_in_one_call(session: Session, make_pdf) -> None:
    owner = _user(session)
    document = _ready(session, owner, make_pdf, [_page(i) for i in range(1, 11)])
    llm = FakeLLM()

    made = summary.summarise(session, owner, document, llm)

    assert len(llm.prompts) == 1
    assert "[Page 1]" in llm.prompts[0] and "[Page 10]" in llm.prompts[0]
    assert 1 <= len(made.sections) <= summary.MAX_SECTIONS
    for section in made.sections:
        assert section.title and section.points
        assert set(section.pages) <= set(range(1, 11))
    assert made.llm_calls == 1 and made.prompt_tokens > 0


def test_a_long_pdf_is_summarised_in_parts_then_merged(session: Session, make_pdf) -> None:
    owner = _user(session)
    # 30 pages of about 300 words: about 9,000 words, over one call's share of the minute limit.
    document = _ready(session, owner, make_pdf, [_page(i, 300) for i in range(1, 31)])
    llm = FakeLLM()

    made = summary.summarise(session, owner, document, llm, sleep=_no_sleep)

    parts, merge = llm.prompts[:-1], llm.prompts[-1]
    assert len(parts) >= 2 and merge.startswith("Merge")
    for prompt in parts:  # every part stays under the per-call word limit
        assert len(prompt.split()) < summary.PART_WORDS + 400
    seen = {int(p) for prompt in parts for p in re.findall(r"\[Page (\d+)\]", prompt)}
    assert seen == set(range(1, 31))  # every page is read once
    assert made.llm_calls == len(llm.prompts)
    assert all(set(s.pages) <= set(range(1, 31)) for s in made.sections)


def test_sections_citing_pages_that_do_not_exist_are_dropped(session: Session, make_pdf) -> None:
    owner = _user(session)
    document = _ready(session, owner, make_pdf, [_page(i) for i in range(1, 6)])
    reply = json.dumps(
        {
            "sections": [
                {"title": "Real section", "points": ["A real key point."], "pages": [2, 99]},
                {"title": "Invented section", "points": ["Not in the PDF."], "pages": [42]},
            ]
        }
    )

    made = summary.summarise(session, owner, document, FakeLLM([reply]))

    assert [(s.title, s.pages) for s in made.sections] == [("Real section", (2,))]


def test_a_malformed_reply_is_asked_again(session: Session, make_pdf) -> None:
    owner = _user(session)
    document = _ready(session, owner, make_pdf, [_page(i) for i in range(1, 6)])
    for broken in ("not json", BadOutput("broken")):
        llm = FakeLLM([broken])  # then answers normally

        made = summary.summarise(session, owner, document, llm)

        assert made.sections and len(llm.prompts) == 2
        session.query(Summary).delete()
        session.commit()


def test_it_fails_with_a_message_when_every_try_is_unusable(session: Session, make_pdf) -> None:
    owner = _user(session)
    document = _ready(session, owner, make_pdf, [_page(i) for i in range(1, 6)])

    with pytest.raises(summary.SummaryFailed, match="try again"):
        summary.summarise(session, owner, document, FakeLLM(["{}"] * summary.MAX_ATTEMPTS))
    assert summary.saved_summary(session, owner, document) is None


def test_rate_limits_are_waited_out(session: Session, make_pdf) -> None:
    owner = _user(session)
    document = _ready(session, owner, make_pdf, [_page(i) for i in range(1, 6)])
    waits: list[float] = []

    summary.summarise(session, owner, document, FakeLLM([RateLimited(7)]), sleep=waits.append)

    assert waits == [7]


def test_the_saved_summary_is_reused_without_calling_the_llm(session: Session, make_pdf) -> None:
    owner = _user(session)
    document = _ready(session, owner, make_pdf, [_page(i) for i in range(1, 6)])
    first = summary.summarise(session, owner, document, FakeLLM([summary_json([[1, 2], [3]])]))
    llm = FakeLLM()

    again = summary.summarise(session, owner, document, llm)

    assert llm.prompts == []
    assert again == first == summary.saved_summary(session, owner, document)


def test_only_the_owner_can_summarise(session: Session, make_pdf) -> None:
    owner = _user(session)
    other = _user(session, "b@example.com")
    document = _ready(session, owner, make_pdf, [_page(i) for i in range(1, 6)])

    with pytest.raises(summary.DocumentNotFound):
        summary.summarise(session, other, document, FakeLLM())
    with pytest.raises(summary.DocumentNotFound):
        summary.saved_summary(session, other, document)


def test_a_pdf_still_processing_cannot_be_summarised(session: Session, make_pdf) -> None:
    owner = _user(session)
    document = ingest.add_document(session, owner, "notes.pdf", make_pdf([_page(1)])).id

    with pytest.raises(summary.DocumentNotReady):
        summary.summarise(session, owner, document, FakeLLM())


def test_the_summary_is_deleted_with_its_pdf(session: Session, make_pdf) -> None:
    owner = _user(session)
    document = _ready(session, owner, make_pdf, [_page(i) for i in range(1, 6)])
    summary.summarise(session, owner, document, FakeLLM())

    ingest.delete_document(session, owner, document)

    assert session.query(Summary).count() == 0


def test_summary_tokens_count_toward_the_class_budget(session: Session, make_pdf) -> None:
    owner = _user(session)
    document = _ready(session, owner, make_pdf, [_page(i) for i in range(1, 6)])
    summary.summarise(session, owner, document, FakeLLM())
    record = session.query(Summary).one()
    record.prompt_tokens = limits.DAILY_TOKEN_BUDGET
    session.commit()

    assert not limits.quiz_allowance(session, owner).class_has_budget
    with pytest.raises(limits.ClassLimitReached):
        limits.check_class_budget(session, datetime.now(UTC))
    assert limits.quiz_allowance(session, owner).left == limits.QUIZZES_PER_STUDENT_PER_DAY
