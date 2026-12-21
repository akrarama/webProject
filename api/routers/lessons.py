"""REST-роутер управления уроками, потоковым видео и прогрессом обучения.

Метаданные урока хранятся в БД, а видеофайлы — в закрытом томе (`VIDEO_DIR`).
Отвечает за CRUD уроков, потоковую загрузку видео с проверкой сигнатур MP4/WebM
и лимита размера, раздачу с одиночным HTTP `Range` (206) и отметку прохождения уроков.
"""

import logging

from core.config import settings
from core.problem import problem
from fastapi import APIRouter, Request, Response
from fastapi.responses import StreamingResponse
from models.learning import Lesson
from models.schemas import (
    LessonAdmin,
    LessonDetail,
    LessonIn,
    LessonPublic,
    Mark,
    Progress,
)
from services import lessons, video
from services.errors import ServiceError

from routers.auth import AdminUser, CurrentUser, OptionalUser, SessionDep
from routers.paging import Page

router = APIRouter(tags=["Уроки"])


def admin_view(lesson: Lesson) -> LessonAdmin:
    return LessonAdmin(
        **LessonDetail.model_validate(lesson).model_dump(),
        has_video=lesson.video_key is not None,
        video_type=lesson.video_type,
        video_size=lesson.video_size,
    )


@router.get(
    "/courses/{course_id}/lessons", response_model=list[LessonAdmin | LessonPublic]
)
def list_lessons(course_id: str, db: SessionDep, user: OptionalUser, page: Page):
    admin = user is not None and user.role == "admin"
    rows = lessons.list_lessons(db, course_id, *page, include_drafts=admin)
    if admin:
        return [admin_view(row) for row in rows]
    return [LessonPublic.model_validate(row) for row in rows]


@router.post(
    "/courses/{course_id}/lessons", response_model=LessonAdmin, status_code=201
)
def create_lesson(course_id: str, data: LessonIn, db: SessionDep, user: AdminUser):
    return admin_view(lessons.create_lesson(db, course_id, data))


@router.get("/lessons/{lesson_id}", response_model=LessonDetail)
def detail(lesson_id: int, db: SessionDep, user: CurrentUser):
    return lessons.readable(db, user, lesson_id)


@router.put("/lessons/{lesson_id}", response_model=LessonAdmin)
def edit_lesson(lesson_id: int, data: LessonIn, db: SessionDep, user: AdminUser):
    return admin_view(lessons.edit_lesson(db, lesson_id, data))


@router.delete("/lessons/{lesson_id}", status_code=204)
def delete_lesson(lesson_id: int, db: SessionDep, user: AdminUser):
    lessons.delete_lesson(db, lesson_id)


@router.put("/lessons/{lesson_id}/video", response_model=LessonAdmin)
async def upload(lesson_id: int, request: Request, db: SessionDep, user: AdminUser):
    lesson = await video.replace_video(db, lesson_id, request.stream())
    return admin_view(lesson)


@router.get("/lessons/{lesson_id}/video", response_class=Response)
def download(lesson_id: int, request: Request, db: SessionDep, user: CurrentUser):
    lesson = lessons.readable(db, user, lesson_id)
    if not lesson.video_key:
        raise ServiceError("VIDEO_NOT_FOUND", "Видео не загружено")
    try:
        stream = (settings.video_dir / lesson.video_key).open("rb")
    except FileNotFoundError:
        logging.getLogger("catalog").error("missing video lesson=%s", lesson_id)
        raise ServiceError("VIDEO_NOT_FOUND", "Файл видео недоступен") from None
    size = lesson.video_size
    headers = {
        "Accept-Ranges": "bytes",
        "Cache-Control": "private",
        "X-Content-Type-Options": "nosniff",
    }
    start, end, status = 0, size - 1, 200
    if "range" in request.headers:
        try:
            start, end = video.byte_range(request.headers["range"], size)
        except ValueError:
            stream.close()
            headers["Content-Range"] = f"bytes */{size}"
            return problem(
                request, 416, "invalid-range", "Диапазон недоступен", headers
            )
        status = 206
        headers["Content-Range"] = f"bytes {start}-{end}/{size}"
    length = end - start + 1
    headers["Content-Length"] = str(length)

    # Файл уже открыт. Не держим транзакцию БД, пока браузер читает видео.
    media_type = "video/" + lesson.video_type
    db.rollback()
    return StreamingResponse(
        video.chunks(stream, start, length),
        status_code=status,
        headers=headers,
        media_type=media_type,
    )


@router.get("/courses/{course_id}/progress", response_model=Progress)
def course_progress(course_id: str, db: SessionDep, user: CurrentUser):
    return lessons.course_progress(db, course_id, user)


@router.put("/lessons/{lesson_id}/progress", response_model=Mark)
def mark_progress(lesson_id: int, data: Mark, db: SessionDep, user: CurrentUser):
    lessons.set_completed(db, user, lesson_id, data.completed)
    return data
