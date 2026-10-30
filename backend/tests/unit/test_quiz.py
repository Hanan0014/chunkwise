import json
from pathlib import Path

import pytest
from fakes.embedder import FakeEmbedder
from fakes.llm import FakeLLM, questions_json
from sqlalchemy.orm import Session

from app import ingest, quiz
from app.accounts.models import User
from app.adapters.llm import BadOutput, RateLimited


def _user(session: Session, email: str = "a@example.com") -> int:
    user = User(email=email, password_hash="not-used-here")
    session.add(user)
    session.commit()
    return user.id


def _page(i: int) -> str:
    return f"Topic {i} " + " ".join(f"idea{i}w{n}" for n in range(40))


def _ready_document(session: Session, owner: int, make_pdf, pages: int = 20) -> int:
    document = ingest.add_document(
        session, owner, "notes.pdf", make_pdf([_page(i) for i in range(1, pages + 1)])
    )
    ingest.process_document(session, document.id, FakeEmbedder())
    return document.id


class _NoSleep:
    def __init__(self) -> None:
        self.waits: list[float] = []

    def __call__(self, seconds: float) -> None:
        self.waits.append(seconds)


def test_generates_ten_valid_questions_across_the_document(session: Session, make_pdf) -> None:
    owner = _user(session)
    document = _ready_document(session, owner, make_pdf)
    llm = FakeLLM()

    generated = quiz.generate_quiz(session, owner, document, llm)

    assert len(generated.questions) == 10
    assert len(llm.prompts) == 2  # two calls of five questions
    assert all(prompt.count("[Page ") == 5 for prompt in llm.prompts)
    assert len({q.source_page for q in generated.questions}) >= 8  # spread, not one page
    for q in generated.questions:
        assert len(q.options) == 4
        assert q.options[q.correct_option].startswith("Right answer")  # shuffled, still right
    assert quiz.get_quiz(session, owner, generated.id) == generated
    assert (generated.level, generated.model, generated.llm_calls) == ("medium", "fake", 2)
    assert generated.prompt_tokens > 0 and generated.completion_tokens > 0


def test_every_prompt_stays_under_the_token_budget(session: Session, make_pdf) -> None:
    owner = _user(session)
    long_page = " ".join(f"word{n}" for n in range(400))  # becomes two full 200-word chunks
    document = ingest.add_document(session, owner, "long.pdf", make_pdf([long_page] * 20))
    ingest.process_document(session, document.id, FakeEmbedder())
    llm = FakeLLM()

    quiz.generate_quiz(session, owner, document.id, llm)

    # about 4 characters per token; leaves room for the reply within about 4k tokens
    assert all(len(prompt) / 4 < 2500 for prompt in llm.prompts)


@pytest.mark.parametrize(
    "malformed",
    [
        {"options": ["A", "B", "C"]},  # three options
        {"options": ["A", "A", "B", "C"]},  # repeated option
        {"correct_option": 4},  # no such option
        {"explanation": "First line.\nSecond line."},  # not one line
        {"explanation": ""},  # missing explanation
        {"source_page": 999},  # a page it was not given
        {"question": ""},  # empty question
    ],
)
def test_each_malformed_question_is_rejected(session: Session, make_pdf, malformed) -> None:
    owner = _user(session)
    document = _ready_document(session, owner, make_pdf)
    bad = questions_json([1, 1, 1, 1, 1], **malformed)
    llm = FakeLLM([bad] * 10)

    with pytest.raises(quiz.QuizGenerationFailed):
        quiz.generate_quiz(session, owner, document, llm, sleep=_NoSleep())
    assert len(llm.prompts) == quiz.MAX_ATTEMPTS  # bounded: gives up after the first call's tries


def test_a_reply_that_is_not_json_is_rejected(session: Session, make_pdf) -> None:
    owner = _user(session)
    document = _ready_document(session, owner, make_pdf)
    llm = FakeLLM(["Sure! Here are your questions:", json.dumps({"questions": "none"})] * 5)

    with pytest.raises(quiz.QuizGenerationFailed):
        quiz.generate_quiz(session, owner, document, llm, sleep=_NoSleep())


def test_recovers_from_bad_output_and_asks_only_for_what_is_missing(
    session: Session, make_pdf
) -> None:
    owner = _user(session)
    document = _ready_document(session, owner, make_pdf)
    llm = FakeLLM([BadOutput("broken JSON")])  # first try fails, the rest are answered correctly

    generated = quiz.generate_quiz(session, owner, document, llm, sleep=_NoSleep())

    assert len(generated.questions) == 10
    assert len(llm.prompts) == 3


def test_keeps_valid_questions_and_asks_again_for_the_rest(session: Session, make_pdf) -> None:
    owner = _user(session)
    document = _ready_document(session, owner, make_pdf)
    llm = FakeLLM()
    quiz.generate_quiz(session, owner, document, llm)  # learn which pages the first call gets
    first_pages = sorted({int(p.split("]")[0]) for p in llm.prompts[0].split("[Page ")[1:]})
    three_good = json.loads(questions_json(first_pages[:3]))["questions"]
    two_bad = json.loads(questions_json([999, 999]))["questions"]
    llm = FakeLLM([json.dumps({"questions": three_good + two_bad})])

    generated = quiz.generate_quiz(session, owner, document, llm, sleep=_NoSleep())

    assert len(generated.questions) == 10
    # 6 asked (5 + 1 spare), 3 valid: the retry asks for the missing 2 plus 1 spare
    assert "Write 6 multiple-choice" in llm.prompts[0]
    assert "Write 3 multiple-choice" in llm.prompts[1]


def test_rate_limits_are_waited_out_with_a_capped_wait(session: Session, make_pdf) -> None:
    owner = _user(session)
    document = _ready_document(session, owner, make_pdf)
    sleep = _NoSleep()
    llm = FakeLLM([RateLimited(5), RateLimited(120)])

    generated = quiz.generate_quiz(session, owner, document, llm, sleep=sleep)

    assert len(generated.questions) == 10
    assert sleep.waits == [5, quiz.MAX_WAIT_SECONDS]


def test_too_many_rate_limits_give_up(session: Session, make_pdf) -> None:
    owner = _user(session)
    document = _ready_document(session, owner, make_pdf)
    llm = FakeLLM([RateLimited(1)] * 20)

    with pytest.raises(quiz.QuizGenerationFailed, match="busy"):
        quiz.generate_quiz(session, owner, document, llm, sleep=_NoSleep())
    assert len(llm.prompts) == quiz.MAX_RATE_LIMIT_WAITS + 1


def test_a_document_that_is_not_ready_cannot_get_a_quiz(session: Session, make_pdf) -> None:
    owner = _user(session)
    document = ingest.add_document(session, owner, "notes.pdf", make_pdf([_page(1)]))

    with pytest.raises(quiz.DocumentNotReady):
        quiz.generate_quiz(session, owner, document.id, FakeLLM())


def test_only_the_owner_can_generate_or_read_a_quiz(session: Session, make_pdf) -> None:
    owner = _user(session)
    other = _user(session, "b@example.com")
    document = _ready_document(session, owner, make_pdf)
    generated = quiz.generate_quiz(session, owner, document, FakeLLM())

    with pytest.raises(quiz.DocumentNotFound):
        quiz.generate_quiz(session, other, document, FakeLLM())
    with pytest.raises(quiz.QuizNotFound):
        quiz.get_quiz(session, other, generated.id)


@pytest.mark.parametrize("level", ["easy", "medium", "hard"])
def test_every_question_carries_the_requested_level(session: Session, make_pdf, level) -> None:
    owner = _user(session)
    document = _ready_document(session, owner, make_pdf)
    llm = FakeLLM()

    generated = quiz.generate_quiz(session, owner, document, llm, level=level)

    assert generated.level == level
    assert all(q.level == level for q in generated.questions)
    assert all(q.level == level for q in quiz.get_quiz(session, owner, generated.id).questions)
    for prompt in llm.prompts:  # the model is given this level's rubric and no other
        assert quiz.RUBRICS[level] in prompt
        assert not any(quiz.RUBRICS[other] in prompt for other in quiz.RUBRICS if other != level)


def test_the_rubrics_doc_matches_the_prompt() -> None:
    doc = Path(__file__).parents[3] / "docs" / "DIFFICULTY.md"
    words = " ".join(doc.read_text().split())  # the doc wraps lines; compare word by word

    for rubric in quiz.RUBRICS.values():
        assert rubric in words
