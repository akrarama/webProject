"""Настройка OpenAPI/Swagger-схемы под контракт ошибок и потокового видео.

Дополняет автогенерируемую схему FastAPI описанием `ProblemDetails`, кодами ошибок
из матрицы прав доступа (`docs/ARCHITECTURE.md`) и бинарными ответами `video/mp4`
и `video/webm` (200/206) для эндпоинта выдачи видео.
"""

from fastapi.openapi.utils import get_openapi

ERRORS = {
    "GET /health": [503],
    "POST /auth/register": [409, 422],
    "POST /auth/login": [401, 422, 429],
    "GET /me": [401],
    "GET /courses": [422],
    "GET /courses/{course_id}": [404],
    "POST /courses/{course_id}/like": [401, 404],
    "POST /courses": [401, 403, 409, 422],
    "PUT /courses/{course_id}": [401, 403, 404, 422],
    "DELETE /courses/{course_id}": [401, 403, 404, 409],
    "GET /courses/{course_id}/lessons": [404],
    "POST /courses/{course_id}/lessons": [401, 403, 404, 422],
    "GET /lessons/{lesson_id}": [401, 403, 404],
    "PUT /lessons/{lesson_id}": [401, 403, 404, 422],
    "DELETE /lessons/{lesson_id}": [401, 403, 404],
    "PUT /lessons/{lesson_id}/video": [401, 403, 404, 413, 415],
    "GET /lessons/{lesson_id}/video": [401, 403, 404, 416],
    "PUT /lessons/{lesson_id}/progress": [401, 403, 404, 422],
    "GET /courses/{course_id}/progress": [401, 404],
    "POST /enrollments": [401, 403, 404, 409, 422],
    "DELETE /enrollments/{enrollment_id}": [401, 403, 404],
    "GET /enrollments": [401, 403],
    "GET /students/{student_id}": [401, 403, 404],
    "GET /students/{student_id}/enrollments": [401, 403, 404],
    "POST /students": [401, 403, 409, 422],
    "GET /stats/courses": [],
    "GET /search": [401, 422, 429, 503],
    "POST /ai/recommend": [401, 422, 429, 502, 503],
    "POST /ai/ask": [401, 422, 429, 502, 503],
    "POST /ws/ticket": [401],
    "GET /favorites": [401, 403],
    "PUT /favorites/{course_id}": [401, 403, 404],
    "DELETE /favorites/{course_id}": [401, 403],
    "GET /courses/{course_id}/similar": [404, 422],
}


def install(app):
    def schema():
        if app.openapi_schema:
            return app.openapi_schema
        doc = get_openapi(title=app.title, version=app.version, routes=app.routes)
        detail = {
            "type": "object",
            "required": ["type", "title", "status", "instance"],
            "properties": {
                "type": {"type": "string"},
                "title": {"type": "string"},
                "detail": {"type": "string"},
                "status": {"type": "integer"},
                "instance": {"type": "string"},
                "errors": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "field": {"type": "string"},
                            "message": {"type": "string"},
                        },
                    },
                },
            },
        }
        doc["components"]["schemas"]["ProblemDetails"] = detail
        for route, codes in ERRORS.items():
            method, path = route.split()
            responses = doc["paths"][path][method.lower()]["responses"]
            for code in codes:
                responses[str(code)] = {
                    "description": "Problem Details",
                    "content": {
                        "application/problem+json": {
                            "schema": {"$ref": "#/components/schemas/ProblemDetails"}
                        }
                    },
                }
        video = doc["paths"]["/lessons/{lesson_id}/video"]["get"]["responses"]
        for code in ("200", "206"):
            video[code] = {
                "description": "Видеопоток",
                "content": {
                    kind: {"schema": {"type": "string", "format": "binary"}}
                    for kind in ("video/mp4", "video/webm")
                },
            }
        app.openapi_schema = doc
        return doc

    app.openapi = schema
