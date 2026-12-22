"""Точка сборки FastAPI-приложения.

Настраивает логирование, подключает обработчики Problem Details, счётчик SQL-запросов,
CORS, все роутеры из `routers/` (REST, GraphQL и WebSocket) и схему Swagger/OpenAPI.
"""

import logging
import sys

from core import counter, openapi_docs, problem
from core.config import settings
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from routers import advisor, auth, catalog, lessons, realtime
from routers.graphql import graphql_app

logging.basicConfig(
    level=logging.INFO,
    stream=sys.stdout,
    format="%(asctime)s %(levelname)s %(name)s %(message)s",
)
for name in ("httpx", "httpx2", "openai"):
    logging.getLogger(name).setLevel(logging.WARNING)

production = settings.env == "production"
app = FastAPI(
    title="Каталог курсов",
    docs_url=None if production else "/docs",
    redoc_url=None if production else "/redoc",
    openapi_url=None if production else "/openapi.json",
)

problem.install(app)
counter.install(app)

for router in (
    catalog.router,
    auth.router,
    lessons.router,
    realtime.router,
    advisor.router,
):
    app.include_router(router)
app.include_router(graphql_app, prefix="/graphql", include_in_schema=False)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_origin],
    allow_methods=["GET"],
    allow_headers=["Accept"],
    expose_headers=["X-Total-Count", "X-SQL-Queries"],
)

# Добавляем ответы Problem Details, включая ошибки проверок прав в зависимостях.
openapi_docs.install(app)
