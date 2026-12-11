"""Безопасность аутентификации: пароли, JWT-токены и чистые правила защиты (SEC-02/03/12).

Содержит хеширование Argon2id (`pwdlib`, `DUMMY_HASH`), выпуск и чтение HS256 JWT
(`PyJWT`), нормализацию e-mail (FR-03), расчёт `retry_after` для окна неудачных
попыток входа (SEC-03) и очистку строк от управляющих символов для журнала (SEC-12).
"""

from __future__ import annotations

import math
import re
from datetime import UTC, datetime, timedelta

import jwt
from pwdlib import PasswordHash

from core.config import settings

ALGORITHM = "HS256"
ISSUER = "course-catalog-api"

PASSWORD_MIN = 15  # NIST SP 800-63B-4: длина важнее состава
PASSWORD_MAX = 128
EMAIL_MAX = 254
LOGIN_MAX_FAILURES = 5
LOGIN_WINDOW = timedelta(minutes=15)

_CONTROL_RE = re.compile(r"[\x00-\x1f\x7f]")

password_hash = PasswordHash.recommended()
DUMMY_HASH = password_hash.hash("not-a-real-password")


def normalize_email(raw: str) -> str:
    """E-mail хранится в нижнем регистре: A@x.kz и a@x.kz - один адрес."""
    return raw.strip().lower()


def retry_after(
    failures: list[datetime],
    now: datetime,
    limit: int = LOGIN_MAX_FAILURES,
    window: timedelta = LOGIN_WINDOW,
) -> int | None:
    """None, если вход разрешён; иначе число секунд до снятия блокировки (Retry-After)."""
    recent = sorted((t for t in failures if now - t < window), reverse=True)
    if len(recent) < limit:
        return None
    unblock_at = (
        recent[limit - 1] + window
    )  # когда самая старая из последних `limit` ошибок выйдет из окна
    return max(1, math.ceil((unblock_at - now).total_seconds()))


def safe_for_log(value: str, max_len: int = EMAIL_MAX) -> str:
    """Убирает управляющие символы (защита от подделки строк журнала)."""
    return _CONTROL_RE.sub("?", value)[:max_len]


def create_access_token(user_id: int) -> str:
    now = datetime.now(UTC)
    claims = {
        "sub": str(user_id),
        "iss": ISSUER,
        "iat": now,
        "exp": now + timedelta(minutes=settings.access_token_minutes),
    }
    return jwt.encode(claims, settings.secret_key, algorithm=ALGORITHM)


def read_access_token(token: str) -> int:
    claims = jwt.decode(
        token,
        settings.secret_key,
        algorithms=[ALGORITHM],
        issuer=ISSUER,
        options={"require": ["sub", "iss", "iat", "exp"]},
    )
    try:
        user_id = int(claims["sub"])
    except (TypeError, ValueError):
        raise jwt.InvalidTokenError("Invalid subject") from None
    if not 1 <= user_id <= 2**63 - 1:
        raise jwt.InvalidTokenError("Invalid subject")
    return user_id
