"""Новые таблицы роли Data и Security (VID-01, SEC-03, AI-05).

Допущение: Base живёт в db.py (`from db import Base`), students.id и users.id - Integer,
courses.id - строка-slug до 64 знаков. Имена CHECK - короткие: итоговое имя достраивает
naming_convention (например, lessons_position_positive_check). Если ваша convention для "ck"
не содержит %(constraint_name)s, имена в миграциях всё равно заданы явно через op.f().
"""
from __future__ import annotations

from datetime import datetime

from sqlalchemy import (ARRAY, REAL, BigInteger, Boolean, CheckConstraint, DateTime, ForeignKey, Index,
                        Integer, PrimaryKeyConstraint, String, UniqueConstraint, func, text)
from sqlalchemy.orm import Mapped, mapped_column

from db import Base


class Lesson(Base):
    __tablename__ = "lessons"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    course_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("courses.id", ondelete="CASCADE", name="lessons_course_id_fkey"), nullable=False)
    position: Mapped[int] = mapped_column(Integer, nullable=False)
    title: Mapped[str] = mapped_column(String(120), nullable=False)
    description: Mapped[str] = mapped_column(String(2000), nullable=False, server_default="")
    duration_seconds: Mapped[int] = mapped_column(Integer, nullable=False)
    is_preview: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=text("false"))
    video_key: Mapped[str | None] = mapped_column(String(64))
    video_type: Mapped[str | None] = mapped_column(String(4))
    video_size: Mapped[int | None] = mapped_column(BigInteger)

    __table_args__ = (
        UniqueConstraint("video_key", name="lessons_video_key_key"),
        CheckConstraint('"position" >= 1', name="position_positive"),
        CheckConstraint("char_length(title) BETWEEN 3 AND 120", name="title_length"),
        CheckConstraint("char_length(description) <= 2000", name="description_length"),
        CheckConstraint("duration_seconds BETWEEN 1 AND 21600", name="duration_range"),
        CheckConstraint("video_type IN ('mp4', 'webm')", name="video_type_known"),
        CheckConstraint("video_size > 0", name="video_size_positive"),
        # три поля видео: либо все пусты (черновик), либо все заполнены
        CheckConstraint(
            "(video_key IS NULL AND video_type IS NULL AND video_size IS NULL) OR "
            "(video_key IS NOT NULL AND video_type IS NOT NULL AND video_size IS NOT NULL)",
            name="video_all_or_nothing"),
        Index("ix_lessons_course_id_position_id", "course_id", "position", "id"),
    )

    @property
    def has_video(self) -> bool:
        return self.video_key is not None


class LessonProgress(Base):
    __tablename__ = "lesson_progress"

    student_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("students.id", ondelete="CASCADE", name="lesson_progress_student_id_fkey"))
    lesson_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("lessons.id", ondelete="CASCADE", name="lesson_progress_lesson_id_fkey"))
    completed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())

    __table_args__ = (
        PrimaryKeyConstraint("student_id", "lesson_id", name="lesson_progress_pkey"),
        Index("ix_lesson_progress_lesson_id", "lesson_id"),
    )


class LoginAttempt(Base):
    """Неудачные попытки входа (SEC-03). Счётчик в PostgreSQL: общий для всех экземпляров API."""
    __tablename__ = "login_attempts"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    email: Mapped[str] = mapped_column(String(254), nullable=False)
    attempted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())

    __table_args__ = (
        Index("ix_login_attempts_email_attempted_at", "email", "attempted_at"),
        Index("ix_login_attempts_attempted_at", "attempted_at"),
    )


class CourseEmbedding(Base):
    """Эмбеддинг курса (AI-05). real[] + косинус в Python; переход на pgvector описан в ARCHITECTURE."""
    __tablename__ = "course_embeddings"

    course_id: Mapped[str] = mapped_column(
        String(64), ForeignKey("courses.id", ondelete="CASCADE", name="course_embeddings_course_id_fkey"),
        primary_key=True)
    model: Mapped[str] = mapped_column(String(100), nullable=False)
    content_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    embedding: Mapped[list[float]] = mapped_column(ARRAY(REAL), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, server_default=func.now())

    __table_args__ = (CheckConstraint("cardinality(embedding) > 0", name="embedding_not_empty"),)
