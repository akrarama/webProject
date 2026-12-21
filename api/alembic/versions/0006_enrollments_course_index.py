"""API-06: индекс внешнего ключа `enrollments.course_id`, описанный в модели Enrollment.

Revision ID: 0006
Revises: 0005
"""

from alembic import op

revision = "0006"
down_revision = "0005"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_index("enrollments_course_id_idx", "enrollments", ["course_id"])


def downgrade() -> None:
    op.drop_index("enrollments_course_id_idx", table_name="enrollments")
