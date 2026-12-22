"""Автономный CLI-скрипт полного пересчёта векторного индекса курсов.

Вызывается вручную (`docker compose run --rm api python reindex.py`) после смены
модели эмбеддингов, размерности вектора или переключения `AI_MODE` между `mock` и `live`.
"""

from core.config import settings
from core.db import SessionLocal
from models.catalog import Course
from services.advisor import reindex_course
from services.errors import ServiceError
from sqlalchemy import select

if __name__ == "__main__":
    if settings.ai_mode == "live" and not settings.openai_api_key.strip():
        raise SystemExit("Для индексации в live нужен OPENAI_API_KEY")
    with SessionLocal() as db:
        for course in db.scalars(select(Course)).all():
            try:
                reindex_course(db, course)
            except ServiceError as error:
                raise SystemExit(error.message) from None
