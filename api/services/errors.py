"""Единые ошибки бизнес-правил для REST и GraphQL."""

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
