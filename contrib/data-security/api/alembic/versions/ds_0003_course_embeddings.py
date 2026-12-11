"""AI-05: course_embeddings (real[], косинус считается в Python)

Revision ID: ds_0003
Revises: ds_0002
"""
import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "ds_0003"
down_revision = "ds_0002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "course_embeddings",
        sa.Column("course_id", sa.String(64), nullable=False),
        sa.Column("model", sa.String(100), nullable=False),
        sa.Column("content_hash", sa.String(64), nullable=False),
        sa.Column("embedding", postgresql.ARRAY(sa.REAL()), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.PrimaryKeyConstraint("course_id", name=op.f("course_embeddings_pkey")),
        sa.ForeignKeyConstraint(["course_id"], ["courses.id"], name=op.f("course_embeddings_course_id_fkey"), ondelete="CASCADE"),
        sa.CheckConstraint("cardinality(embedding) > 0", name=op.f("course_embeddings_embedding_not_empty_check")),
    )


def downgrade() -> None:
    op.drop_table("course_embeddings")
