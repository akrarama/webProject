"""SEC-03: таблица неудачных попыток входа (`login_attempts`) и CHECK нижнего регистра e-mail.

Revision ID: 0005
Revises: 0004
"""

import sqlalchemy as sa
from alembic import op

revision = "0005"
down_revision = "0004"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # В БД прежнего формата адреса могли попасть в смешанном регистре.
    for table in ("students", "users"):
        accounts = sa.table(table, sa.column("email", sa.Text))
        op.execute(
            accounts.update()
            .where(accounts.c.email != sa.func.lower(accounts.c.email))
            .values(email=sa.func.lower(accounts.c.email))
        )
        op.create_check_constraint("email_lowercase", table, "email = lower(email)")
    op.create_table(
        "login_attempts",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("email", sa.String(254), nullable=False),
        sa.Column(
            "attempted_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("login_attempts_pkey")),
    )
    op.create_index(
        "ix_login_attempts_email_attempted_at",
        "login_attempts",
        ["email", "attempted_at"],
    )
    op.create_index(
        "ix_login_attempts_attempted_at", "login_attempts", ["attempted_at"]
    )


def downgrade() -> None:
    op.drop_index("ix_login_attempts_attempted_at", table_name="login_attempts")
    op.drop_index("ix_login_attempts_email_attempted_at", table_name="login_attempts")
    op.drop_table("login_attempts")
    for table in ("students", "users"):
        op.drop_constraint(op.f(f"{table}_email_lowercase_check"), table, type_="check")
