"""Подключение к PostgreSQL, фабрика сессий и базовая модель SQLAlchemy.

Создаёт `engine`, `SessionLocal`, базовый класс `Base` с единым соглашением
именования ограничений и индексов для Alembic, а также зависимость `get_db`,
открывающую и закрывающую сессию БД на время каждого запроса.
"""

from collections.abc import Iterator
from datetime import datetime
from typing import ClassVar

from sqlalchemy import DateTime, MetaData, Text, create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from core.config import settings

engine = create_engine(
    settings.database_url,
    echo=settings.sql_echo and settings.env == "development",
    pool_pre_ping=True,
    hide_parameters=True,
    pool_timeout=5,
    connect_args={"connect_timeout": 5},
)
SessionLocal = sessionmaker(engine, expire_on_commit=False)

NAMING_CONVENTION = {
    "ix": "%(table_name)s_%(column_0_N_name)s_idx",
    "uq": "%(table_name)s_%(column_0_N_name)s_key",
    "ck": "%(table_name)s_%(constraint_name)s_check",
    "fk": "%(table_name)s_%(column_0_name)s_fkey",
    "pk": "%(table_name)s_pkey",
}


class Base(DeclarativeBase):
    metadata = MetaData(naming_convention=NAMING_CONVENTION)
    type_annotation_map: ClassVar = {str: Text, datetime: DateTime(timezone=True)}


def get_db() -> Iterator[Session]:
    # На каждый запрос своя сессия. При выходе она закрывается.
    with SessionLocal() as session:
        yield session
