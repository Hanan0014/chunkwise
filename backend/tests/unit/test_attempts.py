import pytest
from fakes.embedder import FakeEmbedder
from fakes.llm import FakeLLM
from sqlalchemy.orm import Session

from app import ingest, quiz
from app.accounts.models import User


def _user(session: Session, email: str = "a@example.com") -> int:
    user = User(email=email, password_hash="not-used-here")
    session.add(user)
    session.commit()
    return user.id


def _quiz(session: Session, owner: int, make_pdf) -> quiz.QuizView:
    pages = [f"Topic {i} " + " ".join(f"idea{i}w{n}" for n in range(40)) for i in range(1, 21)]
    document = ingest.add_document(session, owner, "notes.pdf", make_pdf(pages))
    ingest.process_document(session, document.id, FakeEmbedder())
    return quiz.generate_quiz(session, owner, document.id, FakeLLM())


def _right(generated: quiz.QuizView) -> list[int]:
    return [q.correct_option for q in generated.questions]


def _wrong(generated: quiz.QuizView) -> list[int]:
    return [(q.correct_option + 1) % 4 for q in generated.questions]


def test_all_correct(session: Session, make_pdf) -> None:
    owner = _user(session)
    generated = _quiz(session, owner, make_pdf)

    attempt = quiz.submit_attempt(session, owner, generated.id, _right(generated))

    assert (attempt.score, attempt.total) == (10, 10)
    assert all(r.is_correct for r in attempt.results)


def test_all_wrong(session: Session, make_pdf) -> None:
    owner = _user(session)
    generated = _quiz(session, owner, make_pdf)

    attempt = quiz.submit_attempt(session, owner, generated.id, _wrong(generated))

    assert (attempt.score, attempt.total) == (0, 10)
    assert not any(r.is_correct for r in attempt.results)


def test_partly_correct(session: Session, make_pdf) -> None:
    owner = _user(session)
    generated = _quiz(session, owner, make_pdf)
    answers = _right(generated)[:3] + _wrong(generated)[3:]

    attempt = quiz.submit_attempt(session, owner, generated.id, answers)

    assert attempt.score == 3
    assert [r.is_correct for r in attempt.results] == [True] * 3 + [False] * 7


def test_unanswered_questions_count_as_wrong(session: Session, make_pdf) -> None:
    owner = _user(session)
    generated = _quiz(session, owner, make_pdf)
    answers = _right(generated)[:5] + [None] * 5

    attempt = quiz.submit_attempt(session, owner, generated.id, answers)

    assert attempt.score == 5
    assert [r.chosen for r in attempt.results[5:]] == [None] * 5
    assert not any(r.is_correct for r in attempt.results[5:])


def test_results_show_the_answer_explanation_and_page(session: Session, make_pdf) -> None:
    owner = _user(session)
    generated = _quiz(session, owner, make_pdf)

    attempt = quiz.submit_attempt(session, owner, generated.id, _wrong(generated))

    for result, q in zip(attempt.results, generated.questions, strict=True):
        assert (result.question, result.options) == (q.question, q.options)
        assert (result.correct_option, result.explanation) == (q.correct_option, q.explanation)
        assert result.source_page == q.source_page
        assert result.chosen == (q.correct_option + 1) % 4


@pytest.mark.parametrize("answers", [[0] * 9, [0] * 11, [4] + [0] * 9, [-1] + [0] * 9])
def test_answers_must_fit_the_quiz(session: Session, make_pdf, answers) -> None:
    owner = _user(session)
    generated = _quiz(session, owner, make_pdf)

    with pytest.raises(quiz.InvalidAnswers):
        quiz.submit_attempt(session, owner, generated.id, answers)


def test_history_lists_the_callers_attempts_newest_first(session: Session, make_pdf) -> None:
    owner = _user(session)
    generated = _quiz(session, owner, make_pdf)
    first = quiz.submit_attempt(session, owner, generated.id, _wrong(generated))
    second = quiz.submit_attempt(session, owner, generated.id, _right(generated))

    history = quiz.list_attempts(session, owner)

    assert [a.id for a in history] == [second.id, first.id]
    assert (history[0].filename, history[0].level, history[0].score) == ("notes.pdf", "medium", 10)
    assert quiz.get_attempt(session, owner, first.id) == first


def test_one_student_cannot_see_or_use_anothers_quiz_or_attempts(
    session: Session, make_pdf
) -> None:
    owner = _user(session)
    other = _user(session, "b@example.com")
    generated = _quiz(session, owner, make_pdf)
    attempt = quiz.submit_attempt(session, owner, generated.id, _right(generated))

    assert quiz.list_attempts(session, other) == []
    with pytest.raises(quiz.AttemptNotFound):
        quiz.get_attempt(session, other, attempt.id)
    with pytest.raises(quiz.QuizNotFound):
        quiz.submit_attempt(session, other, generated.id, _right(generated))
