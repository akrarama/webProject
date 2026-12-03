from http import HTTPStatus

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException

from services import ServiceError

BASE = "https://example.com/problems/"
PROBLEMS = {
    "EMAIL_TAKEN": (409, "email-taken", "Email already in use"),
    "ALREADY_ENROLLED": (409, "already-enrolled", "Already enrolled"),
    "COURSE_NOT_FOUND": (404, "course-not-found", "Course not found"),
    "STUDENT_NOT_FOUND": (404, "student-not-found", "Student not found"),
}


def problem(request, status, title, detail=None, kind="about:blank", headers=None):
    body = {
        "type": kind, "title": title, "status": status, "instance": request.url.path,
    }
    if detail is not None:
        body["detail"] = detail
    return JSONResponse(
        body, status_code=status, headers=headers, media_type="application/problem+json"
    )


def install(app: FastAPI) -> None:
    @app.exception_handler(ServiceError)
    async def service_error(request: Request, exc: ServiceError):
        status, slug, title = PROBLEMS[exc.code]
        return problem(request, status, title, exc.message, BASE + slug)

    @app.exception_handler(HTTPException)
    async def http_error(request: Request, exc: HTTPException):
        title = HTTPStatus(exc.status_code).phrase
        detail = None if exc.detail == title else str(exc.detail)
        return problem(request, exc.status_code, title, detail, headers=exc.headers)
