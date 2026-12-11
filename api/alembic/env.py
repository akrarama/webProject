"""Конфигурация окружения миграций Alembic для SQLAlchemy.

Импортирует пакет `models`, чтобы `Base.metadata` содержал актуальную схему
всех таблиц при `alembic check` и автогенерации миграций, и берёт URL БД
из `core.config.settings.database_url`.
"""

from logging.config import fileConfig

import models  # noqa: F401 - Загружает все таблицы в Base.metadata для autogenerate.
from alembic import context
from core.config import settings
from core.db import Base
from sqlalchemy import create_engine, pool

config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name)
target_metadata = Base.metadata


def run_migrations_offline():
    context.configure(
        url=settings.database_url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online():
    engine = create_engine(settings.database_url, poolclass=pool.NullPool)
    with engine.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata)
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
