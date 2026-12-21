"""Сквозной приёмочный тест запущенного development-стека (`python check_all.py`).

Проверяет REST API, GraphQL (включая отсутствие N+1), WebSocket, mock-режим AI/поиска,
загрузку и Range-отдачу видео, права доступа, защитные заголовки и SEO-маршруты.
Требует внешних пакетов: `pip install httpx websockets`.
"""

import json
import os
import re
from contextlib import ExitStack
from uuid import uuid4

import httpx
from websockets.exceptions import ConnectionClosed, InvalidStatus, WebSocketException
from websockets.sync.client import connect

API = os.getenv("API_URL", "http://localhost:8000").rstrip("/")
WEB = os.getenv("WEB_URL", "http://localhost:3000").rstrip("/")
MAX_MB = int(os.getenv("MAX_VIDEO_MB", "50"))
PUBLIC = {
    ("get", "/health"),
    ("post", "/auth/register"),
    ("post", "/auth/login"),
    ("get", "/courses"),
    ("get", "/courses/{course_id}"),
    ("get", "/stats/courses"),
    ("get", "/courses/{course_id}/lessons"),
    ("get", "/courses/{course_id}/similar"),
}
client = httpx.Client(base_url=API, timeout=30, trust_env=False)
results = []
prefix = "check-" + uuid4().hex[:12]
password = uuid4().hex
courses = []
enrollments = []


def check(label, ok, fact):
    results.append(bool(ok))
    print("ok" if ok else "FAIL", label, "—", fact, flush=True)
    return ok


def call(method, path, status, token=None, **kwargs):
    headers = kwargs.pop("headers", {})
    if token:
        headers["Authorization"] = "Bearer " + token
    response = client.request(method, path, headers=headers, **kwargs)
    ok = response.status_code == status
    if status >= 400:
        ok = ok and response.headers.get("content-type", "").startswith(
            "application/problem+json"
        )
        if ok:
            body = response.json()
            ok = bool(body.get("type")) and body.get("status") == status
            if status == 422:
                ok = ok and bool(body.get("errors"))
    check(f"{method} {path} → {status}", ok, response.status_code)
    return response


def register(tag):
    email = prefix + tag + "@example.test"
    payload = {"name": "Test Student", "email": email, "password": password}
    response = call("POST", "/auth/register", 201, json=payload)
    token = response.json()["access_token"]
    return token, call("GET", "/me", 200, token).json()["studentId"]


def graphql(query, token=None, variables=None):
    return call(
        "POST",
        "/graphql",
        200,
        token,
        json={"query": query, "variables": variables or {}},
    )


def ws_checks(token, course_id):
    url = API.replace("http", "ws", 1) + "/ws"

    def ticket():
        return call("POST", "/ws/ticket", 200, token).json()["ticket"]

    def opened(key, origin=WEB):
        return connect(
            url + "?ticket=" + key,
            origin=origin,
            open_timeout=4,
            close_timeout=1,
            proxy=None,
        )

    def refused(key, origin=WEB):
        try:
            with opened(key, origin) as ws:
                ws.recv(timeout=1)
        except InvalidStatus as exc:
            return exc.response.status_code == 403
        except ConnectionClosed as exc:
            return exc.rcvd is not None and exc.rcvd.code == 4401
        except TimeoutError:
            return False
        return False

    check("WS требует билет", refused(""), "рукопожатие")
    check(
        "WS проверяет Origin", refused(ticket(), "https://other.example"), "рукопожатие"
    )
    key = ticket()
    with ExitStack() as stack:
        first = stack.enter_context(opened(key))
        second = stack.enter_context(opened(ticket()))
        check("Билет одноразовый", refused(key), "повтор")
        first.send(json.dumps({"type": "ping"}))
        check("WS ping", json.loads(first.recv(timeout=2)) == {"type": "pong"}, "pong")
        call("POST", f"/courses/{course_id}/like", 200, token)
        event = json.loads(second.recv(timeout=2))
        check(
            "WS после лайка",
            set(event) == {"type", "courseId", "likes"}
            and event["type"] == "course.liked"
            and event["courseId"] == course_id,
            sorted(event),
        )
        for _ in range(3):
            stack.enter_context(opened(ticket()))
        with opened(ticket()) as sixth:
            try:
                sixth.recv(timeout=2)
                code = 0
            except ConnectionClosed as exc:
                code = exc.rcvd.code
            check("Пять соединений", code == 4429, code)
        # Освобождаем очереди после широковещательного события.
        json.loads(first.recv(timeout=2))
        first.send(" " * 1025)
        try:
            first.recv(timeout=2)
            code = 0
        except ConnectionClosed as exc:
            code = exc.rcvd.code
        check("Размер входящего WS-сообщения", code == 1008, code)
        second.send('{"type":"unknown"}')
        try:
            second.recv(timeout=2)
            code = 0
        except ConnectionClosed as exc:
            code = exc.rcvd.code
        check("WS допускает только ping", code == 1008, code)


def check_public_routes():
    routes = client.get("/openapi.json").json()["paths"]
    for path, operations in routes.items():
        example = re.sub(r"\{\w+\}", "1", path)
        for method in operations:
            if (method, path) not in PUBLIC:
                call(method.upper(), example, 401)
    call("GET", "/health", 200)
    catalog = call("GET", "/courses?page_size=100", 200)
    check(
        "Демо-курсы и опубликованные уроки",
        len(catalog.json()) >= 12
        and sum(c["lessonsCount"] for c in catalog.json()) >= 9,
        len(catalog.json()),
    )
    check(
        "Каталог без N+1",
        int(catalog.headers["X-SQL-Queries"]) <= 3,
        catalog.headers["X-SQL-Queries"],
    )
    check(
        "Полный размер каталога",
        int(catalog.headers["X-Total-Count"]) >= len(catalog.json()),
        catalog.headers["X-Total-Count"],
    )
    for query in ("level=other", "sort=other", "page_size=101", "page=0"):
        call("GET", "/courses?" + query, 422)
    call("PATCH", "/courses", 405)
    call("GET", "/courses/does-not-exist", 404)


def check_accounts(admin):
    student, sid = register("-student")
    other, _ = register("-other")
    ai_user, _ = register("-ai")
    email = prefix + "-student@example.test"
    for length in (14, 129):
        call(
            "POST",
            "/auth/register",
            422,
            json={"name": "Tester", "email": email, "password": "x" * length},
        )
    call(
        "POST",
        "/auth/register",
        201,
        json={
            "name": "Tester",
            "email": prefix + "-short@example.test",
            "password": "a" * 15,
        },
    )
    call(
        "POST",
        "/auth/register",
        409,
        json={"name": "Tester", "email": email.upper(), "password": password},
    )
    account = {"username": prefix + "-lock@example.test", "password": password}
    for _ in range(5):
        call("POST", "/auth/login", 401, data=account)
    denied = call("POST", "/auth/login", 429, data=account)
    check(
        "Время до разблокировки",
        int(denied.headers["Retry-After"]) > 0,
        denied.headers["Retry-After"],
    )
    call("GET", f"/students/{sid}", 200, student)
    call("GET", f"/students/{sid}", 403, other)
    call("GET", f"/students/{sid}/enrollments", 403, other)
    call("GET", "/enrollments", 403, student)
    call("GET", "/enrollments", 200, admin)
    return student, sid, other, ai_user


def create_test_course(admin, student):
    slug = prefix
    details = {
        "title": "Уроки Python",
        "description": "Пример <script>catalogExample</script>",
        "credits": 3,
        "isElective": True,
        "level": "beginner",
    }
    body = {"id": slug, **details}
    call("POST", "/courses", 403, student, json=body)
    call("POST", "/courses", 422, admin, json={**body, "likes": 2})
    call("POST", "/courses", 201, admin, json=body)
    courses.append(slug)
    call("POST", "/courses", 409, admin, json=body)
    page = httpx.get(WEB + "/courses/" + slug)
    check(
        "Описание экранировано",
        "&lt;script&gt;catalogExample&lt;/script&gt;" in page.text,
        page.status_code,
    )
    return body


def check_upload(admin, student, other, course):
    lesson = {"title": "Первый урок", "durationSeconds": 5}
    row = call("POST", course + "/lessons", 201, admin, json=lesson).json()
    lesson_id = row["id"]
    path = "/lessons/" + str(lesson_id)
    check(
        "Черновик скрыт",
        call("GET", course + "/lessons", 200).json() == [],
        "список гостя",
    )
    call("GET", path, 404, student)
    call("GET", path + "/video", 404, admin)
    call("PUT", path + "/video", 403, student, content=b"video")
    call(
        "PUT",
        path + "/video",
        415,
        admin,
        headers={"Content-Type": "video/mp4"},
        content=b"plain text",
    )
    call(
        "PUT",
        path + "/video",
        413,
        admin,
        content=b"\x00\x00\x00\x18ftyp" + bytes(MAX_MB * 1024 * 1024),
    )
    for content in (
        bytes.fromhex("1a45dfa3") + bytes(32),
        b"\x00\x00\x00\x18ftyp" + bytes(48),
    ):
        uploaded = call(
            "PUT",
            path + "/video",
            200,
            admin,
            content=content,
            headers={"Content-Disposition": "attachment; filename=client-name.mp4"},
        )
        check(
            "В ответе только метаданные",
            uploaded.json()["hasVideo"]
            and "videoKey" not in uploaded.json()
            and "client-name" not in uploaded.text,
            uploaded.json()["videoType"],
        )
    view = call("GET", course + "/lessons", 200).json()
    check(
        "Публичные поля урока",
        set(view[0]) == {"id", "title", "position", "durationSeconds", "isPreview"},
        sorted(view[0]),
    )
    call("GET", path + "/video", 403, other)
    call("PUT", path, 200, admin, json={**lesson, "isPreview": True})
    call("GET", path + "/video", 200, other)
    call("PUT", path + "/progress", 403, other, json={"completed": True})
    call("PUT", path + "/progress", 403, admin, json={"completed": True})
    return path


def check_enrollment(admin, student, other, sid, slug):
    course = "/courses/" + slug
    call("POST", "/enrollments", 403, other, json={"courseId": slug, "studentId": sid})
    enrollment_id = call(
        "POST", "/enrollments", 201, student, json={"courseId": slug, "studentId": sid}
    ).json()["id"]
    enrollments.append(enrollment_id)
    call(
        "POST", "/enrollments", 409, student, json={"courseId": slug, "studentId": sid}
    )
    call("DELETE", course, 409, admin)
    call("DELETE", "/enrollments/" + str(enrollment_id), 403, other)
    return enrollment_id


def check_playback(student, course, path):
    for header in ("bytes=0-9", "bytes=46-", "bytes=-10"):
        part = call("GET", path + "/video", 206, student, headers={"Range": header})
        check(
            "Видео: 10 байт",
            len(part.content) == 10
            and part.headers["Content-Range"].startswith("bytes "),
            len(part.content),
        )
    failed = call(
        "GET", path + "/video", 416, student, headers={"Range": "bytes=1000-"}
    )
    check(
        "Размер для 416",
        failed.headers.get("Content-Range") == "bytes */56",
        failed.headers.get("Content-Range"),
    )
    for completed in (True, True, False, True):
        call("PUT", path + "/progress", 200, student, json={"completed": completed})
        progress = call("GET", course + "/progress", 200, student).json()
        check(
            "Прогресс урока",
            progress["percent"] == (100 if completed else 0),
            progress["percent"],
        )


def check_graphql(admin, student, other, sid, body):
    slug = body["id"]
    my_query = """
        query MyCourses($id: ID!) {
            student(id: $id) {
                enrollments {
                    id
                    course { id title }
                    progress { percent totalLessons nextLessonId }
                }
            }
        }
    """

    def mine():
        res = graphql(my_query, student, {"id": str(sid)})
        check(
            "Мои записи и прогресс",
            "errors" not in res.json(),
            res.headers["X-SQL-Queries"],
        )
        return int(res.headers["X-SQL-Queries"])

    first = mine()
    for i in range(4):
        key = f"{slug}-{i}"
        call("POST", "/courses", 201, admin, json={**body, "id": key})
        courses.append(key)
        enrollment = call(
            "POST",
            "/enrollments",
            201,
            student,
            json={"courseId": key, "studentId": sid},
        ).json()
        enrollments.append(enrollment["id"])
    five = mine()
    check(
        "GraphQL без N+1: одна и пять записей",
        first == five and five <= 6,
        (first, five),
    )
    for query, actor in [
        ("{students{id}}", student),
        ("{courses{enrollments{id}}}", other),
        ("{enrollments{id}}", None),
        (f'{{student(id:"{sid}"){{name}}}}', other),
        ("{students(limit:101){id}}", admin),
    ]:
        check(
            "Ограничение GraphQL",
            bool(graphql(query, actor).json().get("errors")),
            "отказ",
        )
    for query in [
        "{" + " ".join(f"a{i}: courses{{id}}" for i in range(11)) + "}",
        "{students{enrollments{course{enrollments{student{enrollments{id}}}}}}}",
    ]:
        check(
            "Бюджет запроса GraphQL",
            bool(graphql(query, admin).json().get("errors")),
            "отказ",
        )


def check_graphql_enrollment_count(admin, course, student_id, other_id):
    course_id = course["id"] + "-count"
    call("POST", "/courses", 201, admin, json={**course, "id": course_id})
    courses.append(course_id)

    # Оба поля выполняются по порядку и используют один кэш GraphQL.
    mutation = """
        mutation EnrollTwice($first: EnrollInput!, $second: EnrollInput!) {
            first: enroll(input: $first) {
                enrollment { id course { enrolledCount } }
            }
            second: enroll(input: $second) {
                enrollment { id course { enrolledCount } }
            }
        }
    """
    variables = {
        "first": {"courseId": course_id, "studentId": str(student_id)},
        "second": {"courseId": course_id, "studentId": str(other_id)},
    }
    result = graphql(mutation, admin, variables).json()
    counts = []
    for field in ("first", "second"):
        row = result["data"][field]["enrollment"]
        if row:
            enrollments.append(row["id"])
            counts.append(row["course"]["enrolledCount"])
    check("GraphQL обновляет enrolledCount после каждой записи", counts == [1, 2], counts)


def check_favorites(admin, student, other, slug):
    call("PUT", "/favorites/" + slug, 204, student)
    call("PUT", "/favorites/" + slug, 204, student)
    check(
        "Избранное уникально",
        len(call("GET", "/favorites", 200, student).json()) == 1,
        "один курс",
    )
    check(
        "Избранное только своё",
        call("GET", "/favorites", 200, other).json() == [],
        "чужой список пуст",
    )
    call("DELETE", "/favorites/" + slug, 204, student)
    call("PUT", "/favorites/" + slug, 403, admin)


def check_assistant(admin, student, ai_user, body):
    slug = body["id"]
    course = "/courses/" + slug
    hits = call("GET", course + "/similar?limit=2", 200).json()
    check(
        "Похожие исключают исходный курс",
        len(hits) == 2 and all(h["courseId"] != slug for h in hits),
        len(hits),
    )
    call("GET", course + "/similar?limit=0", 422)
    empty = call(
        "POST",
        "/ai/ask",
        200,
        student,
        json={"question": "звездоплавание ксенобиология гравитоны антиматерия"},
    ).json()
    check(
        "Вопрос вне каталога",
        empty == {"answer": "В каталоге нет подходящих курсов", "sources": []},
        len(empty["sources"]),
    )
    word = "catalog" + uuid4().hex
    call(
        "PUT",
        course,
        200,
        admin,
        json={
            "title": word,
            "description": word + " " + word,
            "credits": body["credits"],
            "level": body["level"],
            "isElective": body["isElective"],
        },
    )
    found = call("GET", "/search", 200, student, params={"q": word, "limit": 2}).json()
    check(
        "Поиск после правки",
        found and found[0]["courseId"] == slug and len(found) <= 2,
        [h["courseId"] for h in found],
    )
    answer = call("POST", "/ai/ask", 200, student, json={"question": word}).json()
    check(
        "Источники RAG",
        slug in [h["courseId"] for h in answer["sources"]],
        len(answer["sources"]),
    )
    picks = call(
        "POST", "/ai/recommend", 200, student, json={"interests": "изучать Python"}
    ).json()
    ids = [i["courseId"] for i in picks["recommendations"]]
    check(
        "Рекомендации mock",
        picks["mode"] == "mock" and 1 <= len(ids) <= 5 and not set(ids) & set(courses),
        len(ids),
    )
    call("GET", "/search?q=x", 422, student)
    call("POST", "/ai/recommend", 422, student, json={"interests": ""})
    for _ in range(10):
        call("GET", "/search?q=python", 200, ai_user)
    limited = call("POST", "/ai/ask", 429, ai_user, json={"question": "Python"})
    check("Общий лимит AI", "Retry-After" in limited.headers, limited.status_code)


def check_web(slug, path):
    course = "/courses/" + slug
    for route in ("/", "/login"):
        html = httpx.get(WEB + route)
        policy = html.headers.get("Content-Security-Policy", "")
        check(
            "Защитные заголовки " + route,
            "'nonce-" in policy
            and "object-src 'none'" in policy
            and html.headers.get("X-Content-Type-Options") == "nosniff"
            and html.headers.get("Referrer-Policy")
            == "strict-origin-when-cross-origin",
            html.status_code,
        )
    bad = httpx.put(
        WEB + "/api" + path + "/video",
        headers={"Origin": "https://other.example"},
        content=b"",
    )
    check("Origin загрузки", bad.status_code == 403, bad.status_code)
    check(
        "Плеер требует вход",
        httpx.get(WEB + "/api" + path + "/video").status_code == 401,
        "без cookie",
    )
    check("SEO sitemap", course in httpx.get(WEB + "/sitemap.xml").text, slug)
    check("SEO robots", "/admin" in httpx.get(WEB + "/robots.txt").text, "robots.txt")
    preflight = client.options(
        "/courses",
        headers={
            "Origin": "https://other.example",
            "Access-Control-Request-Method": "GET",
        },
    )
    check(
        "CORS закрыт для чужого Origin",
        "access-control-allow-origin" not in preflight.headers,
        preflight.status_code,
    )


def check_reenrollment(admin, student, sid, slug, path, enrollment_id):
    course = "/courses/" + slug
    call("DELETE", "/enrollments/" + str(enrollment_id), 204, student)
    enrollments.remove(enrollment_id)
    call("DELETE", "/enrollments/" + str(enrollment_id), 404, student)
    rejoined = call(
        "POST", "/enrollments", 201, student, json={"courseId": slug, "studentId": sid}
    ).json()["id"]
    enrollments.append(rejoined)
    check(
        "Прогресс после повторной записи",
        call("GET", course + "/progress", 200, student).json()["percent"] == 100,
        "100%",
    )
    call("DELETE", path, 204, admin)
    call("GET", path, 404, admin)


def run(admin):
    check_public_routes()
    student, student_id, other, ai_user = check_accounts(admin)
    course = create_test_course(admin, student)
    slug = course["id"]
    course_path = "/courses/" + slug
    lesson_path = check_upload(admin, student, other, course_path)
    enrollment_id = check_enrollment(admin, student, other, student_id, slug)

    check_playback(student, course_path, lesson_path)
    check_graphql(admin, student, other, student_id, course)
    check_favorites(admin, student, other, slug)
    check_assistant(admin, student, ai_user, course)
    ws_checks(student, slug)
    check_web(slug, lesson_path)
    check_reenrollment(admin, student, student_id, slug, lesson_path, enrollment_id)
    other_id = call("GET", "/me", 200, other).json()["studentId"]
    check_graphql_enrollment_count(admin, course, student_id, other_id)


if __name__ == "__main__":
    admin = None
    try:
        login = call(
            "POST",
            "/auth/login",
            200,
            data={"username": "admin@example.com", "password": "admin-demo-password"},
        )
        admin = login.json()["access_token"]
        run(admin)
    except (
        httpx.HTTPError,
        WebSocketException,
        OSError,
        ValueError,
        KeyError,
        IndexError,
        TypeError,
    ) as exc:
        check(
            "Проверка завершилась с ошибкой",
            False,
            type(exc).__name__ + ": " + str(exc)[:220],
        )
    finally:
        for entry in enrollments:
            call("DELETE", "/enrollments/" + str(entry), 204, admin)
        for course_id in reversed(courses):
            call("DELETE", "/courses/" + course_id, 204, admin)
        client.close()
    print(f"{sum(results)} of {len(results)} as expected")
    raise SystemExit(0 if all(results) else 1)
