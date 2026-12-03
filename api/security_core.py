"""Чистая логика безопасности без внешних зависимостей (легко тестируется).

SEC-02 (пароль), SEC-03 (окно попыток), FR-03 (нормализация e-mail), SEC-12 (журнал).
"""

from __future__ import annotations

import math
import re
from datetime import datetime, timedelta

PASSWORD_MIN = 15  # NIST SP 800-63B-4: длина важнее состава
PASSWORD_MAX = 128
NAME_MIN, NAME_MAX = 2, 120
EMAIL_MAX = 254
LOGIN_MAX_FAILURES = 5
LOGIN_WINDOW = timedelta(minutes=15)

_EMAIL_RE = re.compile(r"^[^@\s]{1,64}@[^@\s]+\.[^@\s]{2,}$")
_CONTROL_RE = re.compile(r"[\x00-\x1f\x7f]")


def normalize_email(raw: str) -> str:
    """E-mail хранится в нижнем регистре: A@x.kz и a@x.kz - один адрес."""
    return raw.strip().lower()


def is_valid_email(email: str) -> bool:
    return len(email) <= EMAIL_MAX and bool(_EMAIL_RE.match(email))


def validate_password(password: str) -> list[str]:
    """Только длина (в символах), без правил состава и без плановой смены."""
    if len(password) < PASSWORD_MIN:
        return [f"Пароль должен быть не короче {PASSWORD_MIN} знаков"]
    if len(password) > PASSWORD_MAX:
        return [f"Пароль должен быть не длиннее {PASSWORD_MAX} знаков"]
    return []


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
