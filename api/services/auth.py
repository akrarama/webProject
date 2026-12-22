"""Регистрация, проверка пароля и учёт неудачных входов в PostgreSQL."""

from __future__ import annotations

import hashlib
import logging
from datetime import timedelta

from core.security import (
    DUMMY_HASH,
    EMAIL_MAX,
    LOGIN_WINDOW,
    normalize_email,
    password_hash,
    retry_after,
    safe_for_log,
)
from models.catalog import LoginAttempt, Student, User
from sqlalchemy import delete, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from services.errors import ServiceError, commit

security_log = logging.getLogger("security")
PURGE_AFTER = timedelta(days=1)  # старые записи удаляются при очередной ошибке входа


class InvalidCredentials(Exception):
    pass


class RateLimited(Exception):
    def __init__(self, retry_after_seconds: int):
        self.retry_after = retry_after_seconds


def login_user(db: Session, *, email: str, password: str) -> User:
    email = normalize_email(email)
    if len(email) > EMAIL_MAX or "\x00" in email:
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
    # Для заблокированного адреса проверка пароля не нужна.
    if wait is not None:
        security_log.warning(
            "event=login_blocked email=%s retry_after=%s", safe_for_log(email), wait
        )
        raise RateLimited(wait)

    user = db.scalar(select(User).where(User.email == email))
    # Для неизвестного адреса тоже выполняем дорогую проверку Argon2.
    password_ok = password_hash.verify(
        password, user.password_hash if user else DUMMY_HASH
    )

    if user is None or not password_ok:
        db.add(LoginAttempt(email=email))
        db.execute(
            delete(LoginAttempt).where(LoginAttempt.attempted_at < now - PURGE_AFTER)
        )
        db.commit()
        security_log.warning("event=login_failed email=%s", safe_for_log(email))
        raise InvalidCredentials()

    db.execute(delete(LoginAttempt).where(LoginAttempt.email == email))
    db.commit()
    return user


def register_user(db: Session, name: str, email: str, password: str) -> User:
    hashed = password_hash.hash(password)
    student = Student(name=name, email=email)
    db.add(student)
    try:
        # flush выдаёт ID студента. Обе строки сохраняются одним commit.
        db.flush()
    except IntegrityError as exc:
        db.rollback()
        if exc.orig.diag.constraint_name == "students_email_key":
            raise ServiceError("EMAIL_TAKEN", "Email already in use") from exc
        raise
    user = User(
        email=email, student_id=student.id, role="student", password_hash=hashed
    )
    db.add(user)
    commit(db)
    return user
