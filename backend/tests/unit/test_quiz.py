import json
import re
from pathlib import Path

import pytest
from fakes.embedder import FakeEmbedder
from fakes.llm import FakeLLM, questions_json, verdicts_json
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
    generation = [p for p in llm.prompts if "multiple-choice" in p]
    assert len(generation) == 2  # two calls of five questions
    assert all(prompt.count("[Page ") == 5 for prompt in generation)
    assert len(llm.prompts) == 4  # plus one grounding check per group of five
    assert len({q.source_page for q in generated.questions}) >= 8  # spread, not one page
    for q in generated.questions:
        assert len(q.options) == 4
        assert q.options[q.correct_option].startswith("Right answer")  # shuffled, still right
    assert quiz.get_quiz(session, owner, generated.id) == generated
    assert (generated.level, generated.model, generated.llm_calls) == ("medium", "fake", 4)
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
    assert len(llm.prompts) == 5  # bad try, two good generation calls, two checks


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
    generation = [p for p in llm.prompts if "multiple-choice" in p]
    for prompt in generation:  # the model is given this level's rubric and no other
        assert quiz.RUBRICS[level] in prompt
        assert not any(quiz.RUBRICS[other] in prompt for other in quiz.RUBRICS if other != level)


def test_the_rubrics_doc_matches_the_prompt() -> None:
    doc = Path(__file__).parents[3] / "docs" / "DIFFICULTY.md"
    words = " ".join(doc.read_text().split())  # the doc wraps lines; compare word by word

    for rubric in quiz.RUBRICS.values():
        assert rubric in words


def _verdicts(*unsupported: int) -> str:
    """A check reply for five questions; the numbers listed (1 to 5) are unsupported."""
    return verdicts_json([n not in unsupported for n in range(1, 6)])


def test_each_check_sees_its_questions_with_page_text_and_answer(
    session: Session, make_pdf
) -> None:
    owner = _user(session)
    document = _ready_document(session, owner, make_pdf)
    llm = FakeLLM()

    generated = quiz.generate_quiz(session, owner, document, llm)

    checks = llm.prompts[2:]  # one per group, numbered from 1 in each
    halves = (generated.questions[:5], generated.questions[5:])
    for check, questions in zip(checks, halves, strict=True):
        for number, q in enumerate(questions, start=1):
            assert f"Question {number} (page {q.source_page})" in check
            assert q.question in check
            assert f"Correct answer: {q.options[q.correct_option]}" in check
            assert f"Lecture text, page {q.source_page}:" in check
            assert f"Topic {q.source_page} idea{q.source_page}w0" in check  # that page's text


def test_unsupported_questions_are_dropped_and_replaced(session: Session, make_pdf) -> None:
    owner = _user(session)
    document = _ready_document(session, owner, make_pdf)
    llm = FakeLLM([None, None, _verdicts(2)])  # the first group's second question fails

    generated = quiz.generate_quiz(session, owner, document, llm)

    dropped = re.findall(r"^Question 2 \(page \d+\)\n(.*)$", llm.prompts[2], re.M)[0]
    assert len(generated.questions) == 10
    assert dropped not in [q.question for q in generated.questions]
    assert "Write 2 multiple-choice" in llm.prompts[3]  # one missing plus one spare
    assert len(llm.prompts) == 2 + 1 + 2 + 1  # generate both, check, replace and recheck, check


def test_a_quiz_ships_short_when_replacements_also_fail(session: Session, make_pdf) -> None:
    owner = _user(session)
    document = _ready_document(session, owner, make_pdf)
    llm = FakeLLM(
        [None, None, _verdicts(1), None, verdicts_json([False]), _verdicts(5), None]
        + [verdicts_json([False])]
    )

    generated = quiz.generate_quiz(session, owner, document, llm)

    assert len(generated.questions) == 8
    assert quiz.get_quiz(session, owner, generated.id).questions == generated.questions


def test_a_question_without_a_verdict_counts_as_unsupported(session: Session, make_pdf) -> None:
    owner = _user(session)
    document = _ready_document(session, owner, make_pdf)
    four_verdicts = json.dumps({"verdicts": json.loads(_verdicts())["verdicts"][:4]})
    llm = FakeLLM([None, None, four_verdicts, None, verdicts_json([False])])

    generated = quiz.generate_quiz(session, owner, document, llm)

    assert len(generated.questions) == 9


def test_a_malformed_check_is_retried_once(session: Session, make_pdf) -> None:
    owner = _user(session)
    document = _ready_document(session, owner, make_pdf)
    llm = FakeLLM([None, None, "not json at all"])

    generated = quiz.generate_quiz(session, owner, document, llm)

    assert len(generated.questions) == 10
    assert len(llm.prompts) == 5  # two generation calls, a broken check, its retry, one check


def test_a_check_that_stays_malformed_fails_the_quiz(session: Session, make_pdf) -> None:
    owner = _user(session)
    document = _ready_document(session, owner, make_pdf)
    llm = FakeLLM([None, None, BadOutput("broken"), json.dumps({"verdicts": "yes"})])

    with pytest.raises(quiz.QuizGenerationFailed, match="check"):
        quiz.generate_quiz(session, owner, document, llm, sleep=_NoSleep())


def test_extra_calls_for_the_check_are_capped(session: Session, make_pdf) -> None:
    owner = _user(session)
    document = _ready_document(session, owner, make_pdf)
    none_pass = _verdicts(1, 2, 3, 4, 5)
    llm = FakeLLM([None, None, none_pass, None, none_pass, none_pass, None, none_pass])

    with pytest.raises(quiz.QuizGenerationFailed, match="did not support enough"):
        quiz.generate_quiz(session, owner, document, llm, sleep=_NoSleep())
    assert len(llm.prompts) - 2 <= quiz.MAX_EXTRA_CALLS


def test_the_quiz_records_what_the_model_proposed_and_what_passed(
    session: Session, make_pdf
) -> None:
    owner = _user(session)
    document = _ready_document(session, owner, make_pdf)

    clean = quiz.generate_quiz(session, owner, document, FakeLLM())
    one_dropped = quiz.generate_quiz(session, owner, document, FakeLLM([None, None, _verdicts(2)]))

    # each call asks for 5 + 1 spare; the check sees the 5 kept per group
    counts = lambda v: (v.proposed, v.valid, v.checked, v.supported)  # noqa: E731
    assert counts(clean) == (12, 12, 10, 10)
    assert counts(one_dropped) == (14, 14, 11, 10)  # + a replacement call of 1 + 1 spare
    assert counts(quiz.get_quiz(session, owner, one_dropped.id)) == (14, 14, 11, 10)
