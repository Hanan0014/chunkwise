"""Accounts module: sign up with an invite code, log in, identify the caller.

Password hashing, token signing and expiry, and invite-code limits are hidden in here.
"""

import secrets
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.accounts.models import InviteCode, User
from app.config import get_settings

MIN_PASSWORD_LENGTH = 8
TOKEN_LIFETIME = timedelta(days=7)

# OWASP's minimum Argon2id profile (19 MiB, 2 passes, 1 lane): safe, and light on Render's RAM.
_hasher = PasswordHasher(time_cost=2, memory_cost=19 * 1024, parallelism=1)
# Verified against when the email is unknown, so both failures take the same time.
_DUMMY_HASH = _hasher.hash("not-a-real-password")


class AccountError(Exception):
    """Base class for every error this module raises."""


class InvalidInviteCode(AccountError):
    pass


class InviteCodeUsedUp(AccountError):
    pass


class EmailAlreadyRegistered(AccountError):
    pass


class PasswordTooShort(AccountError):
    pass


class InvalidCredentials(AccountError):
    pass


class InvalidToken(AccountError):
    pass


@dataclass(frozen=True)
class Account:
    id: int
    email: str


def create_invite(session: Session, max_uses: int) -> str:
    code = secrets.token_urlsafe(9)
    session.add(InviteCode(code=code, max_uses=max_uses, uses=0))
    session.commit()
    return code


def sign_up(session: Session, invite_code: str, email: str, password: str) -> Account:
    email = _normalise(email)
    if len(password) < MIN_PASSWORD_LENGTH:
        raise PasswordTooShort
    if session.scalar(select(User.id).where(User.email == email)) is not None:
        raise EmailAlreadyRegistered

    # One atomic UPDATE: two sign-ups racing for the last use cannot both succeed.
    used = session.execute(
        update(InviteCode)
        .where(InviteCode.code == invite_code, InviteCode.uses < InviteCode.max_uses)
        .values(uses=InviteCode.uses + 1)
    )
    if used.rowcount == 0:
        exists = session.scalar(select(InviteCode.id).where(InviteCode.code == invite_code))
        session.rollback()
        raise InviteCodeUsedUp if exists is not None else InvalidInviteCode

    user = User(email=email, password_hash=_hasher.hash(password))
    session.add(user)
    try:
        session.commit()  # the invite use and the new user are saved together, or not at all
    except IntegrityError as exc:  # the same email signed up a moment ago
        session.rollback()
        raise EmailAlreadyRegistered from exc
    return Account(id=user.id, email=user.email)


def log_in(session: Session, email: str, password: str, now: datetime | None = None) -> str:
    """Return a signed token. `now` exists so tests can issue an already-expired token."""
    user = session.scalar(select(User).where(User.email == _normalise(email)))
    try:
        _hasher.verify(user.password_hash if user else _DUMMY_HASH, password)
    except VerifyMismatchError as exc:
        raise InvalidCredentials from exc
    if user is None:
        raise InvalidCredentials

    issued = now or datetime.now(UTC)
    claims = {"sub": str(user.id), "iat": issued, "exp": issued + TOKEN_LIFETIME}
    return jwt.encode(claims, _secret(), algorithm="HS256")


def identify(session: Session, token: str) -> Account:
    try:
        claims = jwt.decode(token, _secret(), algorithms=["HS256"], options={"require": ["exp"]})
        user = session.get(User, int(claims["sub"]))
    except (jwt.InvalidTokenError, KeyError, ValueError) as exc:  # expired, tampered or malformed
        raise InvalidToken from exc
    if user is None:
        raise InvalidToken
    return Account(id=user.id, email=user.email)


def _normalise(email: str) -> str:
    return email.strip().lower()


def _secret() -> str:
    secret = get_settings().jwt_secret
    if not secret:
        raise RuntimeError("JWT_SECRET must be set")
    return secret
