"""Метаданные урока хранятся в БД, содержимое видео — в закрытом каталоге."""

import logging
import re
from pathlib import Path
from tempfile import NamedTemporaryFile
from uuid import uuid4

from auth import AdminUser, CurrentUser, OptionalUser, SessionDep
from config import settings
from fastapi import APIRouter, HTTPException, Request, Response
from fastapi.responses import StreamingResponse
from learning_models import Lesson, LessonProgress
from models import Enrollment
from problem import problem
from schemas import LessonAdmin, LessonDetail, LessonIn, LessonPublic, Mark, Progress
from services import ServiceError, commit, course_or_fail
from sqlalchemy import delete, func, select
from sqlalchemy.dialects.postgresql import insert

router = APIRouter(tags=["Уроки"])
CHUNK = 1024 * 1024


def find_lesson(db, lesson_id, *, lock=False):
    lesson = db.get(Lesson, lesson_id, with_for_update=lock)
    if lesson is None:
        raise ServiceError("LESSON_NOT_FOUND", "Урок не найден")
    return lesson


def admin_view(lesson):
    return LessonAdmin(
        **LessonDetail.model_validate(lesson).model_dump(),
        has_video=lesson.video_key is not None,
        video_type=lesson.video_type,
        video_size=lesson.video_size,
    )


def enrolled(db, user, course_id):
    return (
        user.student_id is not None
        and db.scalar(
            select(Enrollment.id).where(
                Enrollment.student_id == user.student_id,
                Enrollment.course_id == course_id,
            )
        )
        is not None
    )


def readable(db, user, lesson_id):
    lesson = find_lesson(db, lesson_id)
    if user.role == "admin":
        return lesson
    if not lesson.video_key:
        raise ServiceError("LESSON_NOT_FOUND", "Урок не найден")
    if not lesson.is_preview and not enrolled(db, user, lesson.course_id):
        raise HTTPException(403, "Для просмотра нужна запись на курс")
    return lesson


@router.get(
    "/courses/{course_id}/lessons", response_model=list[LessonAdmin | LessonPublic]
)
def list_lessons(course_id: str, db: SessionDep, user: OptionalUser):
    course_or_fail(db, course_id)
    stmt = (
        select(Lesson)
        .where(Lesson.course_id == course_id)
        .order_by(Lesson.position, Lesson.id)
    )
    if user and user.role == "admin":
        return [admin_view(row) for row in db.scalars(stmt)]
    return [
        LessonPublic.model_validate(row)
        for row in db.scalars(stmt.where(Lesson.video_key.is_not(None)))
    ]


@router.post(
    "/courses/{course_id}/lessons", response_model=LessonAdmin, status_code=201
)
def create_lesson(course_id: str, data: LessonIn, db: SessionDep, user: AdminUser):
    course_or_fail(db, course_id, lock=True)
    lesson = Lesson(course_id=course_id, **data.model_dump())
    if lesson.position is None:
        last = db.scalar(
            select(func.max(Lesson.position)).where(Lesson.course_id == course_id)
        )
        lesson.position = (last or 0) + 1
    db.add(lesson)
    commit(db)
    return admin_view(lesson)


@router.get("/lessons/{lesson_id}", response_model=LessonDetail)
def detail(lesson_id: int, db: SessionDep, user: CurrentUser):
    return readable(db, user, lesson_id)


@router.put("/lessons/{lesson_id}", response_model=LessonAdmin)
def edit_lesson(lesson_id: int, data: LessonIn, db: SessionDep, user: AdminUser):
    lesson = find_lesson(db, lesson_id, lock=True)
    for field, value in data.model_dump(exclude_none=True).items():
        setattr(lesson, field, value)
    commit(db)
    return admin_view(lesson)


@router.delete("/lessons/{lesson_id}", status_code=204)
def delete_lesson(lesson_id: int, db: SessionDep, user: AdminUser):
    lesson = find_lesson(db, lesson_id, lock=True)
    key = lesson.video_key
    db.delete(lesson)
    commit(db)
    if key:
        (settings.video_dir / key).unlink(missing_ok=True)


def video_format(header):
    if header[4:8] == b"ftyp":
        return "mp4"
    if header.startswith(bytes.fromhex("1a45dfa3")):
        return "webm"
    raise ServiceError("UNSUPPORTED_VIDEO_TYPE", "Поддерживаются MP4 и WebM")


@router.put("/lessons/{lesson_id}/video", response_model=LessonAdmin)
async def upload(lesson_id: int, request: Request, db: SessionDep, user: AdminUser):
    find_lesson(db, lesson_id)
    db.rollback()  # Загрузка может быть долгой. Берём блокировку только для замены.
    size = 0
    header = bytearray()
    target = None
    with NamedTemporaryFile(dir=settings.video_dir, delete=False) as tmp:
        temporary = Path(tmp.name)
        try:
            async for block in request.stream():
                size += len(block)
                if size > settings.max_video_mb * CHUNK:
                    raise ServiceError("VIDEO_TOO_LARGE", "Видео превышает лимит")
                header.extend(block[: 8 - len(header)])
                tmp.write(block)
            kind = video_format(header)
            tmp.close()
            lesson = find_lesson(db, lesson_id, lock=True)
            old_key = lesson.video_key
            key = f"{uuid4()}.{kind}"
            target = settings.video_dir / key
            temporary.replace(target)
            lesson.video_key, lesson.video_type, lesson.video_size = key, kind, size
            commit(db)
            target = None  # Теперь файл принадлежит уроку.
        finally:
            temporary.unlink(missing_ok=True)
            if target:
                target.unlink(missing_ok=True)
    if old_key:
        (settings.video_dir / old_key).unlink(missing_ok=True)
    return admin_view(lesson)


def byte_range(value, size):
    match = re.fullmatch(r"bytes=(\d*)-(\d*)", value)
    if not match or not any(match.groups()):
        raise ValueError
    first, last = match.groups()
    if not first:
        if int(last) == 0:
            raise ValueError
        return max(0, size - int(last)), size - 1
    start = int(first)
    end = min(int(last), size - 1) if last else size - 1
    if start > end:
        raise ValueError
    return start, end


@router.get("/lessons/{lesson_id}/video", response_class=Response)
def download(lesson_id: int, request: Request, db: SessionDep, user: CurrentUser):
    lesson = readable(db, user, lesson_id)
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
            start, end = byte_range(request.headers["range"], size)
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

    def chunks():
        with stream:
            stream.seek(start)
            remaining = length
            while remaining:
                part = stream.read(min(remaining, CHUNK))
                if not part:
                    break
                remaining -= len(part)
                yield part

    return StreamingResponse(
        chunks(),
        status_code=status,
        headers=headers,
        media_type="video/" + lesson.video_type,
    )


def progress_for(lessons, done):
    ids = [lesson.id for lesson in lessons]
    completed = [i for i in ids if i in done]
    return Progress(
        completed_lesson_ids=completed,
        completed_lessons=len(completed),
        total_lessons=len(ids),
        percent=100 * len(completed) // len(ids) if ids else 0,
        next_lesson_id=next((i for i in ids if i not in done), None),
    )


@router.get("/courses/{course_id}/progress", response_model=Progress)
def course_progress(course_id: str, db: SessionDep, user: CurrentUser):
    course_or_fail(db, course_id)
    if not enrolled(db, user, course_id):
        return progress_for([], set())
    lessons = db.scalars(
        select(Lesson)
        .where(Lesson.course_id == course_id, Lesson.video_key.is_not(None))
        .order_by(Lesson.position, Lesson.id)
    ).all()
    done = set(
        db.scalars(
            select(LessonProgress.lesson_id).where(
                LessonProgress.student_id == user.student_id,
                LessonProgress.lesson_id.in_([row.id for row in lessons]),
            )
        )
    )
    return progress_for(lessons, done)


@router.put("/lessons/{lesson_id}/progress", response_model=Mark)
def mark_progress(lesson_id: int, data: Mark, db: SessionDep, user: CurrentUser):
    lesson = readable(db, user, lesson_id)
    if user.role != "student" or not enrolled(db, user, lesson.course_id):
        raise HTTPException(403, "Требуется запись студента на курс")
    key = {"student_id": user.student_id, "lesson_id": lesson_id}
    if data.completed:
        db.execute(insert(LessonProgress).values(**key).on_conflict_do_nothing())
    else:
        db.execute(delete(LessonProgress).filter_by(**key))
    commit(db)
    return data
