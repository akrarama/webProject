"""Профили студентов, проверка владельца и запись на курс."""

from models.catalog import Course, Enrollment, Student, User
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from services.errors import ServiceError, commit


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


def enrollment_count(db: Session, course_id: str) -> int:
    return db.scalar(
        select(func.count())
        .select_from(Enrollment)
        .where(Enrollment.course_id == course_id)
    )


def cancel(db: Session, enrollment_id: int, user: User) -> str:
    row = db.get(Enrollment, enrollment_id, with_for_update=True)
    if row is None:
        raise ServiceError("ENROLLMENT_NOT_FOUND", "Запись не найдена")
    if not can_access_student(user, row.student_id):
        raise ServiceError("FORBIDDEN", "Чужая запись")
    db.delete(row)
    commit(db)
    return row.course_id


def can_access_student(user: User, student_id: int) -> bool:
    return user.role == "admin" or user.student_id == student_id


def student_or_fail(db: Session, student_id: int) -> Student:
    result = db.get(Student, student_id)
    if result is None:
        raise ServiceError("STUDENT_NOT_FOUND", "Студент не найден")
    return result


def enrollment_details(
    db: Session, offset: int, size: int, *, student_id: int | None = None
):
    stmt = (
        select(
            Enrollment.id,
            Enrollment.course_id,
            Course.title.label("course_title"),
            Enrollment.student_id,
            Student.name.label("student_name"),
            Enrollment.enrolled_at,
        )
        .join(Enrollment.course)
        .join(Enrollment.student)
        .order_by(Enrollment.id)
    )

    if student_id is not None:
        stmt = stmt.where(Enrollment.student_id == student_id)
    return db.execute(stmt.offset(offset).limit(size)).all()
