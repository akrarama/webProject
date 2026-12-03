"""Проверка пароля и учёт неудачных входов в PostgreSQL."""

from __future__ import annotations

import hashlib
import logging
from datetime import timedelta

from models import LoginAttempt, User
from security import DUMMY_HASH, password_hash
from security_core import (
    LOGIN_WINDOW,
    normalize_email,
    retry_after,
    safe_for_log,
)
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

security_log = logging.getLogger("security")
PURGE_AFTER = timedelta(days=1)  # старые записи удаляются при очередной ошибке входа


class InvalidCredentials(Exception):
    pass


class RateLimited(Exception):
    def __init__(self, retry_after_seconds: int):
        self.retry_after = retry_after_seconds


def login_user(db: Session, *, email: str, password: str) -> User:
    email = normalize_email(email)
    if len(email) > 254:
        # Некорректно длинный ввод не должен совпасть с существующим адресом после обрезки.
        email = hashlib.sha256(email.encode()).hexdigest()
    # Все попытки одного адреса обслуживаются последовательно, даже разными процессами.
    db.execute(select(func.pg_advisory_xact_lock(func.hashtextextended(email, 0))))
    now = db.scalar(select(func.clock_timestamp()))

    failures = db.scalars(
        select(LoginAttempt.attempted_at).where(
            LoginAttempt.email == email, LoginAttempt.attempted_at > now - LOGIN_WINDOW
        )
    ).all()
    wait = retry_after(list(failures), now)
    if (
        wait is not None
    ):  # пароль даже не проверяем: верный пароль при блокировке тоже даёт 429
        security_log.warning(
            "event=login_blocked email=%s retry_after=%s", safe_for_log(email), wait
        )
        raise RateLimited(wait)

    user = db.scalar(select(User).where(User.email == email))
    # Argon2 выполняется ВСЕГДА (для несуществующего адреса - на DUMMY_HASH): время ответа одинаково
    password_ok = password_hash.verify(
        password, user.password_hash if user else DUMMY_HASH
    )

    if user is None or not password_ok:
        db.add(
            LoginAttempt(email=email)
        )  # считаем и неизвестные адреса: иначе 429 выдал бы, что адрес есть
        db.execute(
            delete(LoginAttempt).where(LoginAttempt.attempted_at < now - PURGE_AFTER)
        )
        db.commit()
        security_log.warning("event=login_failed email=%s", safe_for_log(email))
        raise InvalidCredentials()

    db.execute(delete(LoginAttempt).where(LoginAttempt.email == email))
    db.commit()
    return user
