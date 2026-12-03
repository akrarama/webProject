from typing import Annotated

import services
from auth_service import InvalidCredentials, RateLimited, login_user
from db import get_db
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from jwt import InvalidTokenError
from models import User
from schemas import RegisterIn, Token
from security import create_access_token, password_hash, read_access_token
from sqlalchemy.orm import Session

router = APIRouter(prefix="/auth", tags=["auth"])
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="auth/login", auto_error=False)
SessionDep = Annotated[Session, Depends(get_db)]


def unauthorized(detail: str) -> HTTPException:
    return HTTPException(401, detail, headers={"WWW-Authenticate": "Bearer"})


@router.post("/login", response_model=Token)
def login(
    form: Annotated[OAuth2PasswordRequestForm, Depends()],
    db: SessionDep,
    response: Response,
):
    try:
        user = login_user(db, email=form.username, password=form.password)
    except InvalidCredentials:
        raise unauthorized("Incorrect email or password") from None
    except RateLimited as exc:
        raise HTTPException(
            429, "Слишком много попыток", headers={"Retry-After": str(exc.retry_after)}
        ) from None
    response.headers["Cache-Control"] = "no-store"
    return Token(access_token=create_access_token(user.id))


def get_optional_user(
    request: Request,
    token: Annotated[str | None, Depends(oauth2_scheme)],
    db: SessionDep,
) -> User | None:
    if not token:
        if "authorization" in request.headers:
            raise unauthorized("Invalid or expired token")
        return None
    try:
        user_id = read_access_token(token)
    except InvalidTokenError:
        raise unauthorized("Invalid or expired token") from None
    user = db.get(User, user_id)
    if user is None:
        raise unauthorized("Invalid or expired token")
    request.state.user_id = user.id
    return user


OptionalUser = Annotated[User | None, Depends(get_optional_user)]


def get_current_user(user: OptionalUser) -> User:
    if user is None:
        raise unauthorized("Not authenticated")
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]


def require_admin(user: CurrentUser) -> User:
    if user.role != "admin":
        raise HTTPException(403, "Admin role required")
    return user


AdminUser = Annotated[User, Depends(require_admin)]


@router.post("/register", status_code=201, response_model=Token)
def register(data: RegisterIn, db: SessionDep, response: Response):
    user = services.register(
        db, data.name, data.email, password_hash.hash(data.password)
    )
    response.headers["Cache-Control"] = "no-store"
    return Token(access_token=create_access_token(user.id))
