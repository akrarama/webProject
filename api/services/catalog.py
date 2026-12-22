"""Курсы, агрегаты каталога и личное избранное."""

from core.config import settings
from models.catalog import Course, Enrollment
from models.learning import CourseEmbedding, Favorite, Lesson
from models.schemas import CourseCreate, CourseEdit, CourseOut
from sqlalchemy import delete, func, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from services.enrollments import enrollment_count
from services.errors import ServiceError, commit


def course_rows():
    # Считаем уроки и записи отдельно, чтобы JOIN не перемножал их количество.
    lesson_stats = (
        select(
            Lesson.course_id,
            func.count().label("lessons"),
            func.sum(Lesson.duration_seconds).label("duration"),
        )
        .where(Lesson.video_key.is_not(None))
        .group_by(Lesson.course_id)
        .subquery()
    )
    students = (
        select(Enrollment.course_id, func.count().label("students"))
        .group_by(Enrollment.course_id)
        .subquery()
    )
    return (
        select(
            Course,
            func.coalesce(lesson_stats.c.lessons, 0),
            func.coalesce(lesson_stats.c.duration, 0),
            func.coalesce(students.c.students, 0),
        )
        .outerjoin(lesson_stats, lesson_stats.c.course_id == Course.id)
        .outerjoin(students, students.c.course_id == Course.id)
    )


def course_summary(row) -> CourseOut:
    course, lessons_count, duration, enrolled = row
    return CourseOut.model_validate(course).model_copy(
        update={
            "lessons_count": lessons_count,
            "duration_seconds": duration,
            "enrolled_count": enrolled,
        }
    )


def list_courses(
    db: Session,
    *,
    page: int,
    page_size: int,
    is_elective: bool | None,
    level: str | None,
    sort: str,
) -> tuple[list[CourseOut], int]:
    filters = []
    if is_elective is not None:
        filters.append(Course.is_elective == is_elective)
    if level:
        filters.append(Course.level == level)
    count = db.scalar(select(func.count()).select_from(Course).where(*filters))
    order = Course.title if sort == "title" else Course.likes.desc()
    rows = (
        course_rows()
        .where(*filters)
        .order_by(order, Course.id)
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    return [course_summary(row) for row in db.execute(rows)], count


def course_detail(db: Session, course_id: str) -> CourseOut:
    row = db.execute(course_rows().where(Course.id == course_id)).one_or_none()
    if row is None:
        raise ServiceError("COURSE_NOT_FOUND", "Курс не найден")
    return course_summary(row)


def like_course(db: Session, course_id: str) -> Course:
    # Один UPDATE сохраняет оба лайка даже при параллельных запросах.
    stmt = (
        update(Course)
        .where(Course.id == course_id)
        .values(likes=Course.likes + 1)
        .returning(Course)
    )
    course = db.scalars(stmt).one_or_none()
    if course is None:
        raise ServiceError("COURSE_NOT_FOUND", "Course not found")
    commit(db)
    return course


def course_or_fail(db: Session, course_id: str, *, lock: bool = False) -> Course:
    stmt = select(Course).where(Course.id == course_id)
    if lock:
        stmt = stmt.with_for_update()
    course = db.scalar(stmt)
    if course is None:
        raise ServiceError("COURSE_NOT_FOUND", "Курс не найден")
    return course


def save_course(
    db: Session, data: CourseCreate | CourseEdit, course_id: str | None = None
) -> Course:
    if course_id is None:
        course = Course(**data.model_dump())
        db.add(course)
    else:
        course = course_or_fail(db, course_id, lock=True)
        if any(
            getattr(data, key) != getattr(course, key)
            for key in ("title", "description", "level")
        ):
            # Даже при недоступности провайдера поиск не должен возвращать старый текст.
            db.execute(
                delete(CourseEmbedding).where(CourseEmbedding.course_id == course_id)
            )
        for name, value in data.model_dump().items():
            setattr(course, name, value)
    commit(db)
    return course


def delete_course(db: Session, course_id: str) -> None:
    course_or_fail(db, course_id, lock=True)
    if enrollment_count(db, course_id):
        raise ServiceError("COURSE_HAS_ENROLLMENTS", "Сначала отмените записи")
    # Блокировка уроков сериализует удаление с заменой видео.
    keys = list(
        db.scalars(
            select(Lesson.video_key)
            .where(Lesson.course_id == course_id)
            .with_for_update()
        )
    )
    db.execute(delete(Course).where(Course.id == course_id))
    commit(db)
    for key in keys:
        if key:
            (settings.video_dir / key).unlink(missing_ok=True)


def course_stats(db: Session, offset: int, size: int):
    enrolled = func.count(Enrollment.id).label("enrolled")
    return db.execute(
        select(Course.id.label("course_id"), enrolled)
        .outerjoin(Course.enrollments)
        .group_by(Course.id)
        .order_by(enrolled.desc(), Course.id)
        .offset(offset)
        .limit(size)
    ).all()


def favorites(db: Session, student_id: int, offset: int, size: int) -> list[CourseOut]:
    stmt = (
        course_rows()
        .join(Favorite, Favorite.course_id == Course.id)
        .where(Favorite.student_id == student_id)
    )
    return [
        course_summary(row)
        for row in db.execute(
            stmt.order_by(Course.title, Course.id).offset(offset).limit(size)
        )
    ]


def add_favorite(db: Session, student_id: int, course_id: str) -> None:
    course_or_fail(db, course_id, lock=True)
    db.execute(
        insert(Favorite)
        .values(course_id=course_id, student_id=student_id)
        .on_conflict_do_nothing()
    )
    db.commit()


def remove_favorite(db: Session, student_id: int, course_id: str) -> None:
    db.execute(delete(Favorite).filter_by(course_id=course_id, student_id=student_id))
    db.commit()
