"""Доступ к урокам и общий расчёт прогресса для REST и GraphQL."""

from collections.abc import Sequence

from core.config import settings
from models.catalog import Enrollment, User
from models.learning import Lesson, LessonProgress
from models.schemas import LessonIn, Progress
from sqlalchemy import delete, func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from services.catalog import course_or_fail
from services.errors import ServiceError, commit


def find_lesson(db: Session, lesson_id: int, *, lock: bool = False) -> Lesson:
    lesson = db.get(Lesson, lesson_id, with_for_update=lock)
    if lesson is None:
        raise ServiceError("LESSON_NOT_FOUND", "Урок не найден")
    return lesson


def list_lessons(
    db: Session, course_id: str, offset: int, size: int, *, include_drafts: bool
) -> Sequence[Lesson]:
    course_or_fail(db, course_id)
    stmt = select(Lesson).where(Lesson.course_id == course_id)
    if not include_drafts:
        stmt = stmt.where(Lesson.video_key.is_not(None))
    return db.scalars(
        stmt.order_by(Lesson.position, Lesson.id).offset(offset).limit(size)
    ).all()


def create_lesson(db: Session, course_id: str, data: LessonIn) -> Lesson:
    course_or_fail(db, course_id, lock=True)
    lesson = Lesson(course_id=course_id, **data.model_dump())
    if lesson.position is None:
        last = db.scalar(
            select(func.max(Lesson.position)).where(Lesson.course_id == course_id)
        )
        lesson.position = min((last or 0) + 1, 2**31 - 1)
    db.add(lesson)
    commit(db)
    return lesson


def edit_lesson(db: Session, lesson_id: int, data: LessonIn) -> Lesson:
    lesson = find_lesson(db, lesson_id, lock=True)
    for field, value in data.model_dump(exclude_none=True).items():
        setattr(lesson, field, value)
    commit(db)
    return lesson


def delete_lesson(db: Session, lesson_id: int) -> None:
    lesson = find_lesson(db, lesson_id, lock=True)
    key = lesson.video_key
    db.delete(lesson)
    commit(db)
    if key:
        (settings.video_dir / key).unlink(missing_ok=True)


def enrolled(db: Session, user: User, course_id: str) -> bool:
    if user.student_id is None:
        return False
    query = select(Enrollment.id).where(
        Enrollment.student_id == user.student_id, Enrollment.course_id == course_id
    )
    return db.scalar(query) is not None


def readable(db: Session, user: User, lesson_id: int) -> Lesson:
    lesson = find_lesson(db, lesson_id)
    if user.role == "admin":
        return lesson
    if not lesson.video_key:
        raise ServiceError("LESSON_NOT_FOUND", "Урок не найден")
    if not lesson.is_preview and not enrolled(db, user, lesson.course_id):
        raise ServiceError("FORBIDDEN", "Для просмотра нужна запись на курс")
    return lesson


def progress_for(lessons: Sequence[Lesson], done: set[int]) -> Progress:
    ids = [lesson.id for lesson in lessons]
    completed = [i for i in ids if i in done]
    return Progress(
        completed_lesson_ids=completed,
        completed_lessons=len(completed),
        total_lessons=len(ids),
        percent=100 * len(completed) // len(ids) if ids else 0,
        next_lesson_id=next((i for i in ids if i not in done), None),
    )


def course_progress(db: Session, course_id: str, user: User) -> Progress:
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


def set_completed(db: Session, user: User, lesson_id: int, completed: bool) -> None:
    lesson = readable(db, user, lesson_id)
    if user.role != "student" or not enrolled(db, user, lesson.course_id):
        raise ServiceError("FORBIDDEN", "Требуется запись студента на курс")
    key = {"student_id": user.student_id, "lesson_id": lesson_id}
    if completed:
        db.execute(insert(LessonProgress).values(**key).on_conflict_do_nothing())
    else:
        db.execute(delete(LessonProgress).filter_by(**key))
    commit(db)
