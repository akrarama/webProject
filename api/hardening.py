"""Problem Details, CORS, обработчики ошибок, журнал безопасности (SEC-08, SEC-11, SEC-12, API-01).

Если у вас уже есть problem.py из лабораторной 8 - оставьте его, а из этого файла возьмите
install_cors, app_kwargs и принцип: в ответах и журнале нет ни паролей, ни SQL, ни трассировок.
Использование в main.py:

    settings = get_settings()
    app = FastAPI(**app_kwargs(settings))
    install_cors(app, settings)
    install_handlers(app, settings)
"""
from __future__ import annotations

import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from config import Settings
from security_core import safe_for_log

PROBLEM_BASE = "https://example.com/problems/"
security_log = logging.getLogger("security")
app_log = logging.getLogger("app")

_DEFAULT_SLUGS = {
    401: ("unauthorized", "Требуется вход"),
    403: ("forbidden", "Недостаточно прав"),
    404: ("not-found", "Не найдено"),
    405: ("method-not-allowed", "Метод не разрешён"),
    413: ("payload-too-large", "Слишком большой запрос"),
    415: ("unsupported-media-type", "Неподдерживаемый тип данных"),
    429: ("rate-limited", "Слишком много запросов"),
}


def problem_response(status: int, slug: str, title: str, detail: str | None = None, *,
                     errors: list[dict] | None = None, headers: dict | None = None) -> JSONResponse:
    body: dict = {"type": PROBLEM_BASE + slug, "title": title, "status": status}
    if detail:
        body["detail"] = detail
    if errors is not None:
        body["errors"] = errors
    return JSONResponse(body, status_code=status, media_type="application/problem+json", headers=headers)


def app_kwargs(settings: Settings) -> dict:
    """SEC-11: в production документация и схема выключены."""
    if settings.is_production:
        return {"docs_url": None, "redoc_url": None, "openapi_url": None}
    return {}


def install_cors(app: FastAPI, settings: Settings) -> None:
    """SEC-08: точный список, без *, без cookie."""
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[settings.frontend_origin],
        allow_credentials=False,
        allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type"],
        expose_headers=["X-Total-Count", "X-SQL-Queries", "Retry-After"],
    )


def _log_denied(request: Request, status: int) -> None:
    client = request.client.host if request.client else "-"
    security_log.warning("event=denied status=%s method=%s path=%s client=%s",
                         status, request.method, safe_for_log(request.url.path, 200), client)


def install_handlers(app: FastAPI, settings: Settings) -> None:
    @app.exception_handler(StarletteHTTPException)
    async def _http(request: Request, exc: StarletteHTTPException):
        if exc.status_code in (401, 403, 429):
            _log_denied(request, exc.status_code)
        slug, title = _DEFAULT_SLUGS.get(exc.status_code, ("error", "Ошибка"))
        detail = None
        if isinstance(exc.detail, dict):  # HTTPException(404, detail={"slug": "course-not-found", "title": "..."})
            slug = exc.detail.get("slug", slug)
            title = exc.detail.get("title", title)
            detail = exc.detail.get("detail")
        elif isinstance(exc.detail, str) and exc.status_code != 404:
            detail = exc.detail
        return problem_response(exc.status_code, slug, title, detail, headers=dict(exc.headers or {}))

    @app.exception_handler(RequestValidationError)
    async def _validation(request: Request, exc: RequestValidationError):
        # Стандартный ответ FastAPI возвращает "input" - там мог быть пароль. Берём только поле и текст.
        errors = [
            {"field": ".".join(str(p) for p in e["loc"][1:]) or str(e["loc"][0]), "message": e["msg"]}
            for e in exc.errors()
        ]
        return problem_response(422, "validation-error", "Ошибка проверки данных", errors=errors)

    @app.exception_handler(Exception)
    async def _unhandled(request: Request, exc: Exception):
        # Ни текста SQL, ни параметров, ни трассировки: только тип ошибки (в development - ещё трассировка).
        name = type(exc).__name__
        db_down = name in {"OperationalError", "InterfaceError", "DBAPIError"} or "psycopg" in type(exc).__module__
        app_log.error("event=unhandled type=%s method=%s path=%s", name, request.method,
                      safe_for_log(request.url.path, 200), exc_info=None if settings.is_production else exc)
        if db_down:
            return problem_response(503, "service-unavailable", "Сервис временно недоступен")
        return problem_response(500, "internal-error", "Внутренняя ошибка сервера")


def configure_logging() -> None:
    """Всё в stdout (docker compose logs). Уровень INFO; пароли и токены не логируются нигде."""
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
