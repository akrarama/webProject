"""Настройки из переменных окружения (SEC-10, SEC-11, DEP-04).

Без обязательной переменной процесс завершается с понятным сообщением.
SECRET_KEY: нет значения по умолчанию, минимум 32 знака.
"""
from __future__ import annotations

import os
import sys
from dataclasses import dataclass

_WEAK_KEYS = {"changeme", "change-me", "secret", "secretkey", "your-secret-key", "dev", "development"}


def _fail(message: str) -> None:
    print(f"[config] ОШИБКА: {message}", file=sys.stderr)
    raise SystemExit(1)


def _required(env: dict, name: str) -> str:
    value = (env.get(name) or "").strip()
    if not value:
        _fail(f"не задана переменная окружения {name} (см. .env.example)")
    return value


def _int(env: dict, name: str, default: int, lo: int, hi: int) -> int:
    raw = (env.get(name) or "").strip()
    if not raw:
        return default
    try:
        value = int(raw)
    except ValueError:
        _fail(f"{name} должна быть целым числом, получено {raw!r}")
    if not lo <= value <= hi:
        _fail(f"{name} должна быть в диапазоне {lo}..{hi}")
    return value


@dataclass(frozen=True)
class Settings:
    env: str
    database_url: str
    secret_key: str
    access_token_minutes: int
    frontend_origin: str
    admin_email: str | None
    admin_password: str | None
    video_dir: str
    max_video_mb: int
    graphql_introspection: bool
    ai_mode: str
    embedding_dimensions: int
    openai_api_key: str | None
    openai_embedding_model: str

    @property
    def is_production(self) -> bool:
        return self.env == "production"


def load_settings(env: dict | None = None) -> Settings:
    env = dict(os.environ if env is None else env)

    mode = (env.get("ENV") or "development").strip()
    if mode not in {"development", "production"}:
        _fail("ENV должна быть development или production")

    secret = _required(env, "SECRET_KEY")
    if len(secret) < 32 or secret.lower() in _WEAK_KEYS:
        _fail("SECRET_KEY должна быть случайной строкой не короче 32 знаков")

    origin = _required(env, "FRONTEND_ORIGIN").rstrip("/")
    if origin in {"*", "null"} or not origin.startswith(("http://", "https://")):
        _fail("FRONTEND_ORIGIN должен быть точным адресом (http://... или https://...), не * и не null")
    if mode == "production" and not origin.startswith("https://"):
        _fail("в production FRONTEND_ORIGIN должен начинаться с https://")

    admin_email = (env.get("ADMIN_EMAIL") or "").strip().lower() or None
    admin_password = env.get("ADMIN_PASSWORD") or None
    if mode == "production" and not (admin_email and admin_password):
        _fail("в production нужны ADMIN_EMAIL и ADMIN_PASSWORD (первый администратор)")

    ai_mode = (env.get("AI_MODE") or "mock").strip()
    if ai_mode not in {"mock", "live"}:
        _fail("AI_MODE должен быть mock или live")

    return Settings(
        env=mode,
        database_url=_required(env, "DATABASE_URL"),
        secret_key=secret,
        access_token_minutes=_int(env, "ACCESS_TOKEN_MINUTES", 15, 1, 24 * 60),
        frontend_origin=origin,
        admin_email=admin_email,
        admin_password=admin_password,
        video_dir=(env.get("VIDEO_DIR") or "/data/videos").strip(),
        max_video_mb=_int(env, "MAX_VIDEO_MB", 50, 1, 2048),
        graphql_introspection=(env.get("GRAPHQL_INTROSPECTION") or "true").lower() == "true" and mode != "production",
        ai_mode=ai_mode,
        embedding_dimensions=_int(env, "EMBEDDING_DIMENSIONS", 256, 8, 3072),
        openai_api_key=(env.get("OPENAI_API_KEY") or "").strip() or None,
        openai_embedding_model=(env.get("OPENAI_EMBEDDING_MODEL") or "text-embedding-3-small").strip(),
    )


_settings: Settings | None = None


def get_settings() -> Settings:
    """Ленивая загрузка: импорт модуля не падает, пока настройки не нужны."""
    global _settings
    if _settings is None:
        _settings = load_settings()
    return _settings
