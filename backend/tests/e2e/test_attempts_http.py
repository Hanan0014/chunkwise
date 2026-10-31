from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app import accounts, quiz

PASSWORD = "correct horse battery"


def _sign_up(client: TestClient, session: Session, email: str) -> dict[str, str]:
    code = accounts.create_invite(session, max_uses=1)
    response = client.post(
        "/auth/signup", json={"invite_code": code, "email": email, "password": PASSWORD}
    )
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


def _quiz(client: TestClient, headers: dict[str, str], make_pdf) -> dict:
    pages = [f"Topic {i} " + " ".join(f"idea{i}w{n}" for n in range(40)) for i in range(1, 21)]
    document = client.post(
        "/documents",
        headers=headers,
        files={"file": ("notes.pdf", make_pdf(pages), "application/pdf")},
    ).json()["id"]
    return client.post(f"/documents/{document}/quizzes", headers=headers).json()


def test_the_quiz_sent_to_the_browser_has_no_answers(
    client: TestClient, session: Session, make_pdf
) -> None:
    alice = _sign_up(client, session, "alice@example.com")

    generated = _quiz(client, alice, make_pdf)
    fetched = client.get(f"/quizzes/{generated['id']}", headers=alice).json()

    for body in (generated, fetched):
        for question in body["questions"]:
            # the PDF's name is not an answer: a module quiz shows which lecture a question is from
            assert set(question) == {"question", "options", "level", "source_name"}


def test_submit_then_see_results_and_history(
    client: TestClient, session: Session, make_pdf
) -> None:
    alice = _sign_up(client, session, "alice@example.com")
    bob = _sign_up(client, session, "bob@example.com")
    generated = _quiz(client, alice, make_pdf)
    stored = quiz.get_quiz(session, 1, generated["id"])  # alice is user 1
    answers = [q.correct_option for q in stored.questions[:7]] + [None] * 3

    submitted = client.post(
        f"/quizzes/{generated['id']}/attempts", json={"answers": answers}, headers=alice
    )

    assert submitted.status_code == 201
    result = submitted.json()
    assert (result["score"], result["total"]) == (7, 10)
    first = result["results"][0]
    assert {"chosen", "correct_option", "is_correct", "explanation", "source_page"} <= set(first)
    history = client.get("/attempts", headers=alice).json()
    assert [(a["id"], a["score"], a["filename"]) for a in history] == [
        (result["id"], 7, "notes.pdf")
    ]
    assert client.get(f"/attempts/{result['id']}", headers=alice).json() == result
    assert client.get("/attempts", headers=bob).json() == []
    assert client.get(f"/attempts/{result['id']}", headers=bob).status_code == 404
    url = f"/quizzes/{generated['id']}/attempts"
    assert client.post(url, json={"answers": answers}, headers=bob).status_code == 404
    assert client.post(url, json={"answers": [0] * 3}, headers=alice).status_code == 422
    assert client.get("/attempts").status_code == 401


def test_the_review_shows_exactly_the_option_the_student_clicked(
    client: TestClient, session: Session, make_pdf
) -> None:
    """Regression check for "I clicked D but the review shows C" (owner report, T19)."""
    alice = _sign_up(client, session, "alice@example.com")
    shown = _quiz(client, alice, make_pdf)  # what the browser renders, in this order
    for pick in (3, None):  # D on every question; then a different letter per question
        answers = [3] * len(shown["questions"]) if pick == 3 else [i % 4 for i in range(10)]

        review = client.post(
            f"/quizzes/{shown['id']}/attempts", json={"answers": answers}, headers=alice
        ).json()

        for question, result, clicked in zip(
            shown["questions"], review["results"], answers, strict=True
        ):
            assert result["options"] == question["options"]  # same order as on screen
            assert result["chosen"] == clicked
            assert result["options"][result["chosen"]] == question["options"][clicked]
