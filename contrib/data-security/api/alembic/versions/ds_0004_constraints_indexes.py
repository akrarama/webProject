"""API-06, FR-03: ограничения и индексы существующих таблиц

Идемпотентно: то, что уже есть (по имени или по составу колонок), пропускается.
Допущение о колонках: users(email, role), students(email, name), courses(title, description,
credits, level, likes, is_elective), enrollments(student_id, course_id).
ВАЖНО: каждый индекс отсюда нужно объявить и в модели (см. README_DS.md), иначе `alembic check`
увидит расхождение.

Revision ID: ds_0004
Revises: ds_0003
"""
import sqlalchemy as sa
from alembic import op

revision = "ds_0004"
down_revision = "ds_0003"
branch_labels = None
depends_on = None

INDEXES = [
    ("ix_enrollments_student_id", "enrollments", ["student_id"]),
    ("ix_enrollments_course_id", "enrollments", ["course_id"]),
    ("ix_courses_level", "courses", ["level"]),
    ("ix_courses_is_elective", "courses", ["is_elective"]),
    ("ix_courses_likes", "courses", ["likes"]),
    ("ix_courses_title", "courses", ["title"]),
]

CHECKS = [
    ("users", "users_email_lowercase_check", "email = lower(email)"),
    ("students", "students_email_lowercase_check", "email = lower(email)"),
    ("users", "users_role_check", "role IN ('student', 'admin')"),  # добавите instructor - расширьте
    ("students", "students_name_length_check", "char_length(name) >= 2"),
    ("courses", "courses_credits_positive_check", "credits > 0"),
    ("courses", "courses_level_check", "level IN ('beginner', 'intermediate', 'advanced')"),
    ("courses", "courses_likes_nonnegative_check", "likes >= 0"),
    ("courses", "courses_title_length_check", "char_length(title) BETWEEN 3 AND 120"),
    ("courses", "courses_description_length_check", "char_length(description) <= 2000"),
]


def _existing_checks(table: str) -> set[str]:
    return {c["name"] for c in sa.inspect(op.get_bind()).get_check_constraints(table)}


def upgrade() -> None:
    # FR-03: e-mail хранится в нижнем регистре (если два адреса отличались только регистром,
    # следующая строка упадёт на UNIQUE - разберите такие записи вручную)
    op.execute("UPDATE users SET email = lower(email) WHERE email <> lower(email)")
    op.execute("UPDATE students SET email = lower(email) WHERE email <> lower(email)")

    for table, name, expr in CHECKS:
        if name not in _existing_checks(table):
            op.create_check_constraint(op.f(name), table, expr)

    # одна запись на пару «студент и курс» (409 already-enrolled)
    insp = sa.inspect(op.get_bind())
    has_pair_unique = any(
        set(u["column_names"]) == {"student_id", "course_id"} for u in insp.get_unique_constraints("enrollments")
    ) or any(
        i.get("unique") and set(i["column_names"]) == {"student_id", "course_id"} for i in insp.get_indexes("enrollments")
    )
    if not has_pair_unique:
        op.create_unique_constraint("enrollments_student_id_course_id_key", "enrollments", ["student_id", "course_id"])

    for name, table, cols in INDEXES:
        op.create_index(name, table, cols, if_not_exists=True)


def downgrade() -> None:
    for name, table, _ in reversed(INDEXES):
        op.drop_index(name, table_name=table, if_exists=True)
    for table, name, _ in reversed(CHECKS):
        if name in _existing_checks(table):
            op.drop_constraint(name, table, type_="check")
