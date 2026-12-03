"""JWT на 15 минут (PyJWT, HS256). Если в лабораторной 9 уже есть create_access_token - берите свой."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

import jwt


def create_access_token(*, user_id: int | str, role: str, secret_key: str, minutes: int,
                        now: datetime | None = None) -> str:
    now = now or datetime.now(timezone.utc)
    payload = {"sub": str(user_id), "role": role, "iat": now, "exp": now + timedelta(minutes=minutes)}
    return jwt.encode(payload, secret_key, algorithm="HS256")


def decode_access_token(token: str, secret_key: str) -> dict:
    # algorithms=[...] задаём явно: токен с alg=none не принимается
    return jwt.decode(token, secret_key, algorithms=["HS256"], options={"require": ["exp", "sub"]})
