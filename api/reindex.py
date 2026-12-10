"""Автономный CLI-скрипт полного пересчёта векторного индекса курсов.

Вызывается вручную (`docker compose run --rm api python reindex.py`) после смены
модели эмбеддингов, размерности вектора или переключения `AI_MODE` между `mock` и `live`.
"""

from core.db import SessionLocal
from models.catalog import Course
from services.advisor import reindex_course
from sqlalchemy import select

if __name__ == "__main__":
    with SessionLocal() as db:
        for course in db.scalars(select(Course)).all():
            reindex_course(db, course)
