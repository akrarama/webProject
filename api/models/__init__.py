"""Пакет ORM-моделей SQLAlchemy и Pydantic-схем REST API.

Реэкспортирует все таблицы БД, чтобы `import models` гарантировал полную
регистрацию метаданных в `Base.metadata` (включая `alembic check` и autogenerate).
"""

from models.catalog import Course, Enrollment, LoginAttempt, Student, User
from models.learning import (
    CourseEmbedding,
    Favorite,
    Lesson,
    LessonProgress,
    SeedVersion,
)

__all__ = [
    "Course",
    "CourseEmbedding",
    "Enrollment",
    "Favorite",
    "Lesson",
    "LessonProgress",
    "LoginAttempt",
    "SeedVersion",
    "Student",
    "User",
]
