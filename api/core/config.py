"""Конфигурация API через переменные окружения и файл `.env` (Pydantic Settings).

Читает и валидирует параметры БД, JWT (`SECRET_KEY`, срок жизни токена),
`FRONTEND_ORIGIN`, каталога видео, режима AI (`mock`/`live`), ключей OpenAI
и учётных данных первого администратора. Экспортирует глобальный объект `settings`.
"""

from pathlib import Path
from typing import Literal
from urllib.parse import urlsplit

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", extra="ignore", hide_input_in_errors=True
    )
    database_url: str = Field(min_length=1, repr=False)
    secret_key: str = Field(min_length=32, repr=False)
    env: Literal["development", "production"] = "development"
    frontend_origin: str = "http://localhost:3000"
    access_token_minutes: int = Field(default=15, gt=0)
    graphql_introspection: bool = True
    sql_echo: bool = False
    video_dir: Path = Path("/data/videos")
    max_video_mb: int = Field(default=50, gt=0)
    ai_mode: Literal["mock", "live"] = "mock"
    openai_api_key: str = Field(default="", repr=False)
    openai_model: str = "gpt-4o-mini"
    openai_embedding_model: str = "text-embedding-3-small"
    embedding_dimensions: int = Field(default=256, ge=8, le=3072)
    search_min_score: float = Field(default=0.25, ge=0, le=1)
    admin_email: str = ""
    admin_password: str = Field(default="", repr=False)

    @model_validator(mode="after")
    def check_origin(self):
        if len(self.secret_key.strip()) < 32:
            raise ValueError("SECRET_KEY должен содержать минимум 32 символа")
        self.frontend_origin = self.frontend_origin.rstrip("/")
        origin = urlsplit(self.frontend_origin)
        if (
            origin.scheme not in ("http", "https")
            or not origin.hostname
            or origin.path
            or origin.query
            or origin.fragment
            or origin.username
            or origin.password
            or "*" in origin.netloc
        ):
            raise ValueError(
                "FRONTEND_ORIGIN должен содержать точный HTTP(S)-адрес сайта"
            )
        if self.env == "production" and origin.scheme != "https":
            raise ValueError("В production укажите HTTPS в FRONTEND_ORIGIN")
        return self


settings = Settings()
