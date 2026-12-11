"""VID-01: lessons и lesson_progress

Revision ID: ds_0001
Revises: REPLACE_WITH_CURRENT_HEAD   <- выполните `alembic heads` и подставьте
"""
import sqlalchemy as sa
from alembic import op

revision = "ds_0001"
down_revision = "REPLACE_WITH_CURRENT_HEAD"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "lessons",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("course_id", sa.String(64), nullable=False),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column("title", sa.String(120), nullable=False),
        sa.Column("description", sa.String(2000), nullable=False, server_default=""),
        sa.Column("duration_seconds", sa.Integer(), nullable=False),
        sa.Column("is_preview", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("video_key", sa.String(64)),
        sa.Column("video_type", sa.String(4)),
        sa.Column("video_size", sa.BigInteger()),
        sa.PrimaryKeyConstraint("id", name=op.f("lessons_pkey")),
        sa.ForeignKeyConstraint(["course_id"], ["courses.id"], name=op.f("lessons_course_id_fkey"), ondelete="CASCADE"),
        sa.UniqueConstraint("video_key", name=op.f("lessons_video_key_key")),
        sa.CheckConstraint('"position" >= 1', name=op.f("lessons_position_positive_check")),
        sa.CheckConstraint("char_length(title) BETWEEN 3 AND 120", name=op.f("lessons_title_length_check")),
        sa.CheckConstraint("char_length(description) <= 2000", name=op.f("lessons_description_length_check")),
        sa.CheckConstraint("duration_seconds BETWEEN 1 AND 21600", name=op.f("lessons_duration_range_check")),
        sa.CheckConstraint("video_type IN ('mp4', 'webm')", name=op.f("lessons_video_type_known_check")),
        sa.CheckConstraint("video_size > 0", name=op.f("lessons_video_size_positive_check")),
        sa.CheckConstraint(
            "(video_key IS NULL AND video_type IS NULL AND video_size IS NULL) OR "
            "(video_key IS NOT NULL AND video_type IS NOT NULL AND video_size IS NOT NULL)",
            name=op.f("lessons_video_all_or_nothing_check")),
    )
    op.create_index("ix_lessons_course_id_position_id", "lessons", ["course_id", "position", "id"])

    op.create_table(
        "lesson_progress",
        sa.Column("student_id", sa.Integer(), nullable=False),
        sa.Column("lesson_id", sa.Integer(), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.PrimaryKeyConstraint("student_id", "lesson_id", name=op.f("lesson_progress_pkey")),
        sa.ForeignKeyConstraint(["student_id"], ["students.id"], name=op.f("lesson_progress_student_id_fkey"), ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["lesson_id"], ["lessons.id"], name=op.f("lesson_progress_lesson_id_fkey"), ondelete="CASCADE"),
    )
    op.create_index("ix_lesson_progress_lesson_id", "lesson_progress", ["lesson_id"])


def downgrade() -> None:
    op.drop_index("ix_lesson_progress_lesson_id", table_name="lesson_progress")
    op.drop_table("lesson_progress")
    op.drop_index("ix_lessons_course_id_position_id", table_name="lessons")
    op.drop_table("lessons")
