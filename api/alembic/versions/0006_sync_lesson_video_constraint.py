"""Align lesson video metadata constraint with the ORM model."""

from collections.abc import Sequence

from alembic import op

revision: str = "0006"
down_revision: str | Sequence[str] | None = "0005"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.drop_constraint(op.f("lessons_format_check"), "lessons", type_="check")
    op.create_check_constraint(
        op.f("lessons_format_check"),
        "lessons",
        "(video_key IS NULL AND video_type IS NULL AND video_size IS NULL) "
        "OR (video_size > 0 AND video_type IN ('mp4', 'webm'))",
    )


def downgrade() -> None:
    op.drop_constraint(op.f("lessons_format_check"), "lessons", type_="check")
    op.create_check_constraint(
        op.f("lessons_format_check"),
        "lessons",
        "video_size > 0 AND video_type IN ('mp4', 'webm')",
    )
