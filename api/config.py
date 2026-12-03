from pathlib import Path
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", extra="ignore", hide_input_in_errors=True
    )
    database_url: str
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


settings = Settings()
