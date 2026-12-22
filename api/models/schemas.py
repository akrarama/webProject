"""Pydantic-схемы запросов и ответов REST API.

Задают валидацию входных данных (длина пароля, поля курса и урока, запрет лишних
полей через `extra="forbid"`, нормализация e-mail) и сериализацию ответов
в camelCase (через базовый класс `CamelModel`) для фронтенда на Next.js.
"""

from datetime import datetime
from typing import Annotated, Literal

from core.security import PASSWORD_MAX, PASSWORD_MIN
from email_validator import validate_email
from pydantic import (
    AfterValidator,
    BaseModel,
    ConfigDict,
    Field,
    StrictBool,
    field_validator,
)
from pydantic.alias_generators import to_camel


def normalize_email(value: str) -> str:
    return validate_email(
        value, check_deliverability=False, test_environment=True
    ).normalized.lower()


Email = Annotated[str, AfterValidator(normalize_email)]


class CamelModel(BaseModel):
    @field_validator("*", mode="before")
    @classmethod
    def postgres_text(cls, value, info):
        if isinstance(value, str) and info.field_name != "password" and "\x00" in value:
            raise ValueError("Недопустимый символ в тексте")
        return value

    model_config = ConfigDict(
        alias_generator=to_camel,
        validate_by_name=True,
        validate_by_alias=True,
        from_attributes=True,
    )


class CourseOut(CamelModel):
    id: str
    title: str
    description: str
    credits: int
    is_elective: bool
    likes: int
    enrolled_count: int = 0
    lessons_count: int = 0
    duration_seconds: int = 0
    level: str


class StudentIn(CamelModel):
    name: str = Field(min_length=2)
    email: Email


class StudentOut(StudentIn):
    id: int


class EnrollmentIn(CamelModel):
    course_id: str
    student_id: int = Field(gt=0, le=2**63 - 1, strict=True)


class EnrollmentOut(CamelModel):
    id: int
    course_id: str
    student_id: int
    enrolled_at: datetime


class EnrollmentDetail(EnrollmentOut):
    course_title: str
    student_name: str


class CourseStats(CamelModel):
    course_id: str
    enrolled: int


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserOut(CamelModel):
    id: int
    email: Email
    role: str
    student_id: int | None


class RegisterIn(StudentIn):
    password: str = Field(min_length=PASSWORD_MIN, max_length=PASSWORD_MAX)


class CourseEdit(CamelModel):
    model_config = ConfigDict(extra="forbid")
    title: str = Field(min_length=3, max_length=120)
    description: str = Field(max_length=2000)
    credits: int = Field(gt=0, le=2**31 - 1, strict=True)
    level: Literal["beginner", "intermediate", "advanced"]
    is_elective: bool = False


class CourseCreate(CourseEdit):
    id: str = Field(max_length=64, pattern=r"^[a-z0-9]+(-[a-z0-9]+)*$")


class LessonIn(CamelModel):
    model_config = ConfigDict(extra="forbid")
    title: str = Field(min_length=3, max_length=120)
    description: str = Field(default="", max_length=2000)
    duration_seconds: int = Field(ge=1, le=21600, strict=True)
    position: int | None = Field(default=None, ge=1, le=2**31 - 1, strict=True)
    is_preview: bool = False


class LessonPublic(CamelModel):
    id: int
    title: str
    position: int
    duration_seconds: int
    is_preview: bool


class LessonAdmin(LessonPublic):
    description: str
    has_video: bool
    video_type: str | None
    video_size: int | None


class LessonDetail(LessonPublic):
    course_id: str
    description: str


class Mark(CamelModel):
    completed: StrictBool


class Progress(CamelModel):
    completed_lesson_ids: list[int]
    completed_lessons: int
    total_lessons: int
    percent: int
    next_lesson_id: int | None
