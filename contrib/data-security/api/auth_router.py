"""POST /auth/register (201, 409 email-taken, 422) и POST /auth/login (200, 401, 429 + Retry-After)."""
from __future__ import annotations

from fastapi import APIRouter, Depends
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy.orm import Session

import auth_service
from config import get_settings
from db import get_db  # из лабораторной 9
from hardening import problem_response
from tokens import create_access_token

router = APIRouter(prefix="/auth", tags=["auth"])


# Потолок длины в схеме - защита от огромных «паролей» (Argon2 дорогой). Границы 15..128 проверяет сервис.
class RegisterIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    email: str = Field(max_length=254)
    name: str = Field(max_length=200)
    password: str = Field(max_length=1024)


class LoginIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    email: str = Field(max_length=254)
    password: str = Field(max_length=1024)


def _token(user) -> str:
    s = get_settings()
    return create_access_token(user_id=user.id, role=user.role, secret_key=s.secret_key,
                               minutes=s.access_token_minutes)


@router.post("/register", status_code=201, summary="Регистрация студента",
             responses={409: {"description": "email-taken"}, 422: {"description": "validation-error"}})
def register(body: RegisterIn, db: Session = Depends(get_db)):
    try:
        user = auth_service.register_user(db, email=body.email, name=body.name, password=body.password)
    except auth_service.EmailTaken:
        return problem_response(409, "email-taken", "Этот e-mail уже зарегистрирован")
    except auth_service.InvalidInput as exc:
        return problem_response(422, "validation-error", "Ошибка проверки данных", errors=exc.errors)
    # после успеха пользователь сразу вошёл: отдаём токен, как /auth/login
    return {"id": user.id, "email": user.email, "role": user.role,
            "access_token": _token(user), "token_type": "bearer"}


@router.post("/login", summary="Вход",
             responses={401: {"description": "один ответ на любой отказ"}, 429: {"description": "rate-limited"}})
def login(body: LoginIn, db: Session = Depends(get_db)):
    try:
        user = auth_service.login_user(db, email=body.email, password=body.password)
    except auth_service.RateLimited as exc:
        return problem_response(429, "rate-limited", "Слишком много неудачных попыток входа",
                                "Повторите попытку позже", headers={"Retry-After": str(exc.retry_after)})
    except auth_service.InvalidCredentials:
        # одинаковые статус и текст для неверного e-mail и неверного пароля
        return problem_response(401, "invalid-credentials", "Неверный e-mail или пароль",
                                headers={"WWW-Authenticate": "Bearer"})
    return {"access_token": _token(user), "token_type": "bearer"}
