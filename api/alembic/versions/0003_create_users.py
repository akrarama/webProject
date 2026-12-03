"""Создать таблицу учётных записей."""

from alembic import op
import sqlalchemy as sa

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.BigInteger(), sa.Identity(always=True), nullable=False),
        sa.Column("email", sa.Text(), nullable=False),
        sa.Column("password_hash", sa.Text(), nullable=False),
        sa.Column("role", sa.Text(), server_default=sa.text("'student'"), nullable=False),
        sa.Column("student_id", sa.BigInteger(), nullable=True),
        sa.PrimaryKeyConstraint("id", name=op.f("users_pkey")),
        sa.UniqueConstraint("email", name=op.f("users_email_key")),
        sa.UniqueConstraint("student_id", name=op.f("users_student_id_key")),
        sa.ForeignKeyConstraint(
            ["student_id"], ["students.id"],
            name=op.f("users_student_id_fkey"), ondelete="SET NULL",
        ),
        sa.CheckConstraint("role IN ('student', 'admin')", name=op.f("users_role_check")),
    )


def downgrade() -> None:
    # Откат удаляет учётные записи. Таблицы каталога сохраняются.
    op.drop_table("users")
