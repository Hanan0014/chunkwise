from datetime import UTC, datetime, timedelta

import pytest
from sqlalchemy import text
from sqlalchemy.orm import Session

from app import accounts

PASSWORD = "correct horse battery"


def test_sign_up_log_in_and_identify(session: Session) -> None:
    code = accounts.create_invite(session, max_uses=1)

    account = accounts.sign_up(session, code, "Student@Example.com ", PASSWORD)
    token = accounts.log_in(session, "student@example.com", PASSWORD)

    assert account.email == "student@example.com"
    assert accounts.identify(session, token) == account


def test_bad_invite_code_is_rejected(session: Session) -> None:
    with pytest.raises(accounts.InvalidInviteCode):
        accounts.sign_up(session, "no-such-code", "a@example.com", PASSWORD)


def test_used_up_invite_code_is_rejected(session: Session) -> None:
    code = accounts.create_invite(session, max_uses=1)
    accounts.sign_up(session, code, "first@example.com", PASSWORD)

    with pytest.raises(accounts.InviteCodeUsedUp):
        accounts.sign_up(session, code, "second@example.com", PASSWORD)


def test_duplicate_email_is_rejected_and_does_not_use_up_the_code(session: Session) -> None:
    code = accounts.create_invite(session, max_uses=2)
    accounts.sign_up(session, code, "a@example.com", PASSWORD)

    with pytest.raises(accounts.EmailAlreadyRegistered):
        accounts.sign_up(session, code, "A@example.com", PASSWORD)
    accounts.sign_up(session, code, "b@example.com", PASSWORD)  # second use still available


def test_wrong_password_is_rejected(session: Session) -> None:
    code = accounts.create_invite(session, max_uses=1)
    accounts.sign_up(session, code, "a@example.com", PASSWORD)

    with pytest.raises(accounts.InvalidCredentials):
        accounts.log_in(session, "a@example.com", "wrong password")


def test_unknown_email_gets_the_same_error_as_a_wrong_password(session: Session) -> None:
    with pytest.raises(accounts.InvalidCredentials):
        accounts.log_in(session, "nobody@example.com", PASSWORD)


def test_expired_token_is_rejected(session: Session) -> None:
    code = accounts.create_invite(session, max_uses=1)
    accounts.sign_up(session, code, "a@example.com", PASSWORD)
    eight_days_ago = datetime.now(UTC) - timedelta(days=8)

    token = accounts.log_in(session, "a@example.com", PASSWORD, now=eight_days_ago)

    with pytest.raises(accounts.InvalidToken):
        accounts.identify(session, token)


def test_tampered_token_is_rejected(session: Session) -> None:
    code = accounts.create_invite(session, max_uses=1)
    accounts.sign_up(session, code, "a@example.com", PASSWORD)
    token = accounts.log_in(session, "a@example.com", PASSWORD)

    with pytest.raises(accounts.InvalidToken):
        accounts.identify(session, token[:-2] + ("AA" if token[-2:] != "AA" else "BB"))


def test_short_password_is_rejected(session: Session) -> None:
    code = accounts.create_invite(session, max_uses=1)

    with pytest.raises(accounts.PasswordTooShort):
        accounts.sign_up(session, code, "a@example.com", "short")


def test_password_is_stored_hashed(session: Session) -> None:
    code = accounts.create_invite(session, max_uses=1)
    accounts.sign_up(session, code, "a@example.com", PASSWORD)

    stored = session.execute(text("SELECT password_hash FROM users")).scalar_one()

    assert PASSWORD not in stored
    assert stored.startswith("$argon2id$")
