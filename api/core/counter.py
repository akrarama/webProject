"""Middleware подсчёта числа SQL-запросов на один HTTP-запрос.

Слушает событие SQLAlchemy `before_cursor_execute` через `ContextVar` и выставляет
заголовок `X-SQL-Queries` в ответе. Нужен для контроля отсутствия проблемы N+1
(в том числе проверяется автотестами в `check_all.py`).
"""

from contextvars import ContextVar

from fastapi import FastAPI, Request
from sqlalchemy import event

from core.db import engine

# Один список виден и в задаче запроса, и в рабочих потоках FastAPI.
current_count: ContextVar[list[int] | None] = ContextVar("sql_count", default=None)


@event.listens_for(engine, "before_cursor_execute")
def count_query(conn, cursor, statement, parameters, context, executemany):
    count = current_count.get()
    if count is not None:
        count[0] += 1


def install(app: FastAPI) -> None:
    @app.middleware("http")
    async def add_sql_count(request: Request, call_next):
        count = [0]
        token = current_count.set(count)
        try:
            response = await call_next(request)
            response.headers["X-SQL-Queries"] = str(count[0])
            return response
        finally:
            current_count.reset(token)
