"""Добавить обязательный уровень, сохранив существующие курсы."""

import sqlalchemy as sa
from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Старые строки сначала получают NULL, затем осмысленное значение.
    op.add_column("courses", sa.Column("level", sa.Text(), nullable=True))
    op.execute(
        "UPDATE courses SET level = CASE WHEN is_elective "
        "THEN 'beginner' ELSE 'intermediate' END"
    )
    op.alter_column("courses", "level", nullable=False)


def downgrade() -> None:
    # Значения level теряются; остальные поля и строки сохраняются.
    op.drop_column("courses", "level")
