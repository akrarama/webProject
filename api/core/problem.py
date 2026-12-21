"""Единый формат ошибок API по стандарту RFC 9457 (`application/problem+json`).

Перехватывает `ServiceError`, `HTTPException`, ошибки валидации Pydantic, сбои БД
и непредвиденные исключения, скрывает внутренние детали/SQL, а отказы доступа
(401, 403, 429) записывает в журнал.
"""

import logging
from http import HTTPStatus

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from services.errors import ServiceError
from sqlalchemy.exc import InterfaceError, OperationalError
from sqlalchemy.exc import TimeoutError as PoolTimeout
from starlette.exceptions import HTTPException

log = logging.getLogger("catalog")
STATUS = {
    "EMAIL_TAKEN": 409,
    "ALREADY_ENROLLED": 409,
    "COURSE_ID_TAKEN": 409,
    "COURSE_HAS_ENROLLMENTS": 409,
    "FORBIDDEN": 403,
    "VIDEO_TOO_LARGE": 413,
    "UNSUPPORTED_VIDEO_TYPE": 415,
    "AI_UNAVAILABLE": 503,
    "AI_BAD_RESPONSE": 502,
}


def problem(request, status, code, detail, headers=None, errors=None):
    body = {
        "type": "https://example.com/problems/" + code,
        "title": HTTPStatus(status).phrase,
        "status": status,
        "detail": detail,
        "instance": request.url.path,
    }
    if errors is not None:
        body["errors"] = errors
    if status in (401, 403, 429):
        log.warning(
            "access status=%s user=%s",
            status,
            getattr(request.state, "user_id", "guest"),
        )
    return JSONResponse(
        body, status_code=status, headers=headers, media_type="application/problem+json"
    )


def install(app: FastAPI):
    @app.exception_handler(ServiceError)
    async def rule(request: Request, exc: ServiceError):
        return problem(
            request,
            STATUS.get(exc.code, 404),
            exc.code.lower().replace("_", "-"),
            exc.message,
        )

    @app.exception_handler(HTTPException)
    async def http(request: Request, exc: HTTPException):
        slug = (
            "rate-limited"
            if exc.status_code == 429
            else HTTPStatus(exc.status_code).phrase.lower().replace(" ", "-")
        )
        return problem(request, exc.status_code, slug, str(exc.detail), exc.headers)

    @app.exception_handler(RequestValidationError)
    async def invalid(request: Request, exc: RequestValidationError):
        errors = [
            {"field": ".".join(map(str, e["loc"][1:])), "message": e["msg"]}
            for e in exc.errors()
        ]
        return problem(
            request, 422, "validation-error", "Проверьте поля формы", errors=errors
        )

    @app.exception_handler(PoolTimeout)
    @app.exception_handler(InterfaceError)
    @app.exception_handler(OperationalError)
    async def offline(request: Request, exc):
        return problem(request, 503, "database-unavailable", "База временно недоступна")

    # Не передаём исключение в Uvicorn, который пишет полный traceback и SQL.
    @app.middleware("http")
    async def unexpected(request: Request, call_next):
        try:
            return await call_next(request)
        except Exception as exc:  # noqa: BLE001 - последний рубеж HTTP без вывода внутренней ошибки.
            log.error("request failed: %s", type(exc).__name__)
            return problem(request, 500, "internal-error", "Внутренняя ошибка")
