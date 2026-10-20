from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app import accounts
from app.db.session import get_db_session

router = APIRouter()
_bearer = HTTPBearer(auto_error=False)

DbSession = Annotated[Session, Depends(get_db_session)]

_SIGNUP_ERRORS = {
    accounts.InvalidInviteCode: (400, "This invite code is not valid."),
    accounts.InviteCodeUsedUp: (400, "This invite code has already been used up."),
    accounts.EmailAlreadyRegistered: (409, "An account with this email already exists."),
    accounts.PasswordTooShort: (
        400,
        f"Password must be at least {accounts.MIN_PASSWORD_LENGTH} characters.",
    ),
}


class SignUpRequest(BaseModel):
    invite_code: str
    email: str
    password: str


class LogInRequest(BaseModel):
    email: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


def current_account(
    session: DbSession,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)],
) -> accounts.Account:
    """Dependency for every non-public route: rejects anonymous and invalid callers."""
    unauthorised = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Please log in.",
        headers={"WWW-Authenticate": "Bearer"},
    )
    if credentials is None:
        raise unauthorised
    try:
        return accounts.identify(session, credentials.credentials)
    except accounts.InvalidToken as exc:
        raise unauthorised from exc


CurrentAccount = Annotated[accounts.Account, Depends(current_account)]


@router.post("/auth/signup", status_code=status.HTTP_201_CREATED)
def sign_up(body: SignUpRequest, session: DbSession) -> TokenResponse:
    try:
        accounts.sign_up(session, body.invite_code, body.email, body.password)
    except tuple(_SIGNUP_ERRORS) as exc:
        code, message = _SIGNUP_ERRORS[type(exc)]
        raise HTTPException(status_code=code, detail=message) from exc
    return TokenResponse(access_token=accounts.log_in(session, body.email, body.password))


@router.post("/auth/login")
def log_in(body: LogInRequest, session: DbSession) -> TokenResponse:
    try:
        return TokenResponse(access_token=accounts.log_in(session, body.email, body.password))
    except accounts.InvalidCredentials as exc:
        raise HTTPException(status_code=401, detail="Email or password is incorrect.") from exc


@router.get("/me")
def me(account: CurrentAccount) -> dict[str, str]:
    return {"email": account.email}
