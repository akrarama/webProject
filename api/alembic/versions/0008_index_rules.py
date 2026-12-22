"""API-03/06, AI-05. Соглашение об именах и целостность векторов."""

from alembic import op

revision = "0008"
down_revision = "0007"
branch_labels = None
depends_on = None


def upgrade():
    op.execute(
        "ALTER INDEX ix_login_attempts_email_attempted_at RENAME TO login_attempts_email_attempted_at_idx"
    )
    op.execute(
        "ALTER INDEX ix_login_attempts_attempted_at RENAME TO login_attempts_attempted_at_idx"
    )
    op.create_check_constraint("model", "course_embeddings", "length(trim(model)) > 0")
    op.create_check_constraint(
        "hash", "course_embeddings", "content_hash ~ '^[0-9a-f]{64}$'"
    )
    op.create_check_constraint(
        "vector",
        "course_embeddings",
        "array_ndims(embedding) = 1 AND cardinality(embedding) BETWEEN 8 AND 3072 "
        "AND array_position(embedding, NULL) IS NULL",
    )


def downgrade():
    for name in ("model", "hash", "vector"):
        op.drop_constraint(
            op.f(f"course_embeddings_{name}_check"), "course_embeddings", type_="check"
        )
    op.execute(
        "ALTER INDEX login_attempts_attempted_at_idx RENAME TO ix_login_attempts_attempted_at"
    )
    op.execute(
        "ALTER INDEX login_attempts_email_attempted_at_idx RENAME TO ix_login_attempts_email_attempted_at"
    )
