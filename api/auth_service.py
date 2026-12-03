"""Регистрация и вход (FR-03, SEC-02, SEC-03). Правила живут здесь, а не в роутере (API-04):
перенесите функции в services.py или импортируйте оттуда.

Допущения о моделях лабораторной 9 (поправьте имена полей, если отличаются):
  User(id, email, password_hash, role, student_id)   Student(id, email, name)
Сессия - синхронная SQLAlchemy Session.
"""
from __future__ import annotations

import logging
from datetime import timedelta

from sqlalchemy import delete, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from models import Student, User  # из лабораторной 9
from models_ds import LoginAttempt
from passwords import DUMMY_HASH, hash_password, verify_password
from security_core import (LOGIN_WINDOW, NAME_MAX, NAME_MIN, is_valid_email, normalize_email, retry_after,
                           safe_for_log, validate_password)

security_log = logging.getLogger("security")
PURGE_AFTER = timedelta(days=1)  # старые записи удаляются при очередной ошибке входа


class EmailTaken(Exception):
    pass


class InvalidInput(Exception):
    def __init__(self, errors: list[dict]):
        self.errors = errors


class InvalidCredentials(Exception):
    pass


class RateLimited(Exception):
    def __init__(self, retry_after_seconds: int):
        self.retry_after = retry_after_seconds


def _is_unique_violation(exc: IntegrityError) -> bool:
    return getattr(exc.orig, "sqlstate", None) == "23505" or getattr(exc.orig, "pgcode", None) == "23505"


def register_user(db: Session, *, email: str, name: str, password: str) -> User:
    """Профиль студента и пользователь создаются в одной транзакции (профилей-сирот не остаётся)."""
    email, name = normalize_email(email), name.strip()
    errors: list[dict] = []
    if not is_valid_email(email):
        errors.append({"field": "email", "message": "Некорректный e-mail"})
    if not NAME_MIN <= len(name) <= NAME_MAX:
        errors.append({"field": "name", "message": f"Имя: от {NAME_MIN} до {NAME_MAX} знаков"})
    errors += [{"field": "password", "message": m} for m in validate_password(password)]
    if errors:
        raise InvalidInput(errors)

    if db.scalar(select(User.id).where(User.email == email)) is not None:
        raise EmailTaken()

    password_hash = hash_password(password)  # тяжёлый Argon2 - до открытия записи, не внутри неё
    try:
        student = Student(email=email, name=name)
        db.add(student)
        db.flush()
        user = User(email=email, password_hash=password_hash, role="student", student_id=student.id)
        db.add(user)
        db.commit()  # гонка двух регистраций ловится UNIQUE в БД, а не проверкой выше
    except IntegrityError as exc:
        db.rollback()
        if _is_unique_violation(exc):
            raise EmailTaken() from None
        raise
    db.refresh(user)
    return user


def _db_now(db: Session):
    return db.scalar(select(func.now()))  # одни часы (БД) и для записи, и для проверки окна


def login_user(db: Session, *, email: str, password: str) -> User:
    email = normalize_email(email)[:254]
    now = _db_now(db)

    failures = db.scalars(
        select(LoginAttempt.attempted_at).where(LoginAttempt.email == email,
                                                LoginAttempt.attempted_at > now - LOGIN_WINDOW)
    ).all()
    wait = retry_after(list(failures), now)
    if wait is not None:  # пароль даже не проверяем: верный пароль при блокировке тоже даёт 429
        security_log.warning("event=login_blocked email=%s retry_after=%s", safe_for_log(email), wait)
        raise RateLimited(wait)

    user = db.scalar(select(User).where(User.email == email))
    # Argon2 выполняется ВСЕГДА (для несуществующего адреса - на DUMMY_HASH): время ответа одинаково
    password_ok = verify_password(password, user.password_hash if user else DUMMY_HASH)

    if user is None or not password_ok:
        db.add(LoginAttempt(email=email))  # считаем и неизвестные адреса: иначе 429 выдал бы, что адрес есть
        db.execute(delete(LoginAttempt).where(LoginAttempt.attempted_at < now - PURGE_AFTER))
        db.commit()
        security_log.warning("event=login_failed email=%s", safe_for_log(email))
        raise InvalidCredentials()

    db.execute(delete(LoginAttempt).where(LoginAttempt.email == email))
    db.commit()
    return user
