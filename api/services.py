"""Общие правила записи и лайков для REST и GraphQL."""

from config import settings
from learning_models import Lesson
from models import Course, Enrollment, Student, User
from sqlalchemy import delete, func, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

CONSTRAINT_ERRORS = {
    "users_email_key": ("EMAIL_TAKEN", "Email already in use"),
    "courses_pkey": ("COURSE_ID_TAKEN", "Course id already exists"),
    "students_email_key": ("EMAIL_TAKEN", "Student with this email already exists"),
    "enrollments_course_id_student_id_key": (
        "ALREADY_ENROLLED",
        "Student is already enrolled in this course",
    ),
    "enrollments_course_id_fkey": ("COURSE_NOT_FOUND", "Course not found"),
    "enrollments_student_id_fkey": ("STUDENT_NOT_FOUND", "Student not found"),
}


class ServiceError(Exception):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


def commit(db: Session) -> None:
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        error = CONSTRAINT_ERRORS.get(exc.orig.diag.constraint_name)
        if error is None:
            raise
        raise ServiceError(*error) from exc


def create_student(db: Session, name: str, email: str) -> Student:
    student = Student(name=name, email=email)
    db.add(student)
    commit(db)
    return student


def enroll(db: Session, course_id: str, student_id: int) -> Enrollment:
    enrollment = Enrollment(course_id=course_id, student_id=student_id)
    db.add(enrollment)
    commit(db)
    return enrollment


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


def register(db, name, email, hashed):
    student = Student(name=name, email=email)
    db.add(student)
    try:
        db.flush()
    except IntegrityError as exc:
        db.rollback()
        if exc.orig.diag.constraint_name == "students_email_key":
            raise ServiceError("EMAIL_TAKEN", "Email already in use") from exc
        raise
    user = User(
        email=email, student_id=student.id, role="student", password_hash=hashed
    )
    db.add(user)
    commit(db)
    return user


def course_or_fail(db, course_id, *, lock=False):
    stmt = select(Course).where(Course.id == course_id)
    if lock:
        stmt = stmt.with_for_update()
    course = db.scalar(stmt)
    if course is None:
        raise ServiceError("COURSE_NOT_FOUND", "Курс не найден")
    return course


def save_course(db, data, course_id=None):
    if course_id is None:
        course = Course(**data.model_dump())
        db.add(course)
    else:
        course = course_or_fail(db, course_id, lock=True)
        for name, value in data.model_dump().items():
            setattr(course, name, value)
    commit(db)
    return course


def delete_course(db, course_id):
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


def enrollment_count(db, course_id):
    return db.scalar(
        select(func.count())
        .select_from(Enrollment)
        .where(Enrollment.course_id == course_id)
    )


def cancel(db, enrollment_id, user):
    row = db.get(Enrollment, enrollment_id, with_for_update=True)
    if row is None:
        raise ServiceError("ENROLLMENT_NOT_FOUND", "Запись не найдена")
    if not can_access_student(user, row.student_id):
        raise ServiceError("FORBIDDEN", "Чужая запись")
    db.delete(row)
    commit(db)
    return row.course_id


def can_access_student(user, student_id):
    return user.role == "admin" or user.student_id == student_id
