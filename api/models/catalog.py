"""Основные ORM-модели каталога и учётных записей (база из лабораторной 9 + SEC-03).

Описывает таблицы:
- `courses` — курсы, уровень сложности, кредиты, счётчик лайков и DB-ограничения;
- `students` — профили студентов и уникальный e-mail в нижнем регистре;
- `enrollments` — записи студентов на курсы (ограничение уникальности пары);
- `users` — учётные записи входа (e-mail, хеш пароля, роль, связь со студентом);
- `login_attempts` — журнал неудачных попыток входа для блокировки перебора в БД.
"""

from datetime import datetime

from core.db import Base
from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    ForeignKey,
    Identity,
    Index,
    String,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship


class Course(Base):
    __tablename__ = "courses"
    __table_args__ = (
        CheckConstraint("credits > 0", name="credits"),
        CheckConstraint("likes >= 0", name="likes"),
        CheckConstraint(
            "level IN ('beginner','intermediate','advanced')", name="level"
        ),
        CheckConstraint("char_length(title) BETWEEN 3 AND 120", name="title"),
        CheckConstraint("char_length(description) <= 2000", name="description"),
        CheckConstraint(
            "char_length(id) <= 64 AND id ~ '^[a-z0-9]+(-[a-z0-9]+)*$'", name="slug"
        ),
    )

    id: Mapped[str] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(index=True)
    description: Mapped[str]
    credits: Mapped[int]
    is_elective: Mapped[bool] = mapped_column(server_default=text("false"), index=True)
    likes: Mapped[int] = mapped_column(server_default=text("0"), index=True)
    level: Mapped[str] = mapped_column(index=True)

    enrollments: Mapped[list["Enrollment"]] = relationship(
        back_populates="course", passive_deletes=True
    )


class Student(Base):
    __tablename__ = "students"
    __table_args__ = (
        CheckConstraint("char_length(name) >= 2", name="name"),
        CheckConstraint("email = lower(email)", name="email_lowercase"),
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(always=True), primary_key=True)
    name: Mapped[str]
    email: Mapped[str] = mapped_column(unique=True)

    enrollments: Mapped[list["Enrollment"]] = relationship(
        back_populates="student", passive_deletes=True
    )


cclass Enrollment(Base):
    __tablename__ = "enrollments"
    __table_args__ = (
        UniqueConstraint("course_id", "student_id"),
        Index("enrollments_course_id_idx", "course_id"),
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(always=True), primary_key=True)
    course_id: Mapped[str] = mapped_column(
        ForeignKey("courses.id", ondelete="RESTRICT")
    )
    student_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("students.id", ondelete="CASCADE"), index=True
    )
    enrolled_at: Mapped[datetime] = mapped_column(server_default=func.now())

    course: Mapped[Course] = relationship(back_populates="enrollments")
    student: Mapped[Student] = relationship(back_populates="enrollments")


class User(Base):
    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint("role IN ('student', 'admin')", name="role"),
        CheckConstraint("email = lower(email)", name="email_lowercase"),
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(always=True), primary_key=True)
    email: Mapped[str] = mapped_column(unique=True)
    password_hash: Mapped[str]
    role: Mapped[str] = mapped_column(server_default=text("'student'"))
    student_id: Mapped[int | None] = mapped_column(
        BigInteger, ForeignKey("students.id", ondelete="SET NULL"), unique=True
    )


class LoginAttempt(Base):
    """Неудачные попытки входа (SEC-03). Счётчик в PostgreSQL: общий для всех экземпляров API."""

    __tablename__ = "login_attempts"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    email: Mapped[str] = mapped_column(String(254), nullable=False)
    attempted_at: Mapped[datetime] = mapped_column(
        nullable=False, server_default=func.now()
    )

    __table_args__ = (
        Index("ix_login_attempts_email_attempted_at", "email", "attempted_at"),
        Index("ix_login_attempts_attempted_at", "attempted_at"),
    )
