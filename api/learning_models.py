from datetime import datetime

from db import Base
from sqlalchemy import (
    REAL,
    BigInteger,
    CheckConstraint,
    ForeignKey,
    Identity,
    Index,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.orm import Mapped, mapped_column


class Lesson(Base):
    __tablename__ = "lessons"
    __table_args__ = (
        CheckConstraint("position >= 1", name="position"),
        CheckConstraint("char_length(title) BETWEEN 3 AND 120", name="title"),
        CheckConstraint("char_length(description) <= 2000", name="description"),
        CheckConstraint("duration_seconds BETWEEN 1 AND 21600", name="duration"),
        CheckConstraint(
            "num_nonnulls(video_key, video_type, video_size) IN (0, 3)", name="video"
        ),
        CheckConstraint(
            "video_size > 0 AND video_type IN ('mp4', 'webm')", name="format"
        ),
        Index("lessons_course_id_position_idx", "course_id", "position"),
    )
    id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    course_id: Mapped[str] = mapped_column(ForeignKey("courses.id", ondelete="CASCADE"))
    position: Mapped[int]
    title: Mapped[str]
    description: Mapped[str]
    duration_seconds: Mapped[int]
    is_preview: Mapped[bool] = mapped_column(server_default=text("false"))
    video_key: Mapped[str | None] = mapped_column(unique=True)
    video_type: Mapped[str | None]
    video_size: Mapped[int | None] = mapped_column(BigInteger)


class LessonProgress(Base):
    __tablename__ = "lesson_progress"
    student_id: Mapped[int] = mapped_column(
        ForeignKey("students.id", ondelete="CASCADE"), primary_key=True
    )
    lesson_id: Mapped[int] = mapped_column(
        ForeignKey("lessons.id", ondelete="CASCADE"), primary_key=True, index=True
    )
    completed_at: Mapped[datetime] = mapped_column(server_default=func.now())


class Favorite(Base):
    __tablename__ = "favorites"
    student_id: Mapped[int] = mapped_column(
        ForeignKey("students.id", ondelete="CASCADE"), primary_key=True
    )
    course_id: Mapped[str] = mapped_column(
        ForeignKey("courses.id", ondelete="CASCADE"), primary_key=True, index=True
    )


class CourseEmbedding(Base):
    __tablename__ = "course_embeddings"
    course_id: Mapped[str] = mapped_column(
        ForeignKey("courses.id", ondelete="CASCADE"), primary_key=True
    )
    model: Mapped[str]
    content_hash: Mapped[str]
    embedding: Mapped[list[float]] = mapped_column(ARRAY(REAL))
    updated_at: Mapped[datetime] = mapped_column(
        server_default=func.now(), onupdate=func.now()
    )


class SeedVersion(Base):
    __tablename__ = "seed_versions"
    name: Mapped[str] = mapped_column(primary_key=True)
