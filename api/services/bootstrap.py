"""Начальное заполнение БД и каталога видео при старте контейнера (`python -m services.bootstrap`).

Содержит фиксированный список учебных аккаунтов `DEMO_USERS` для `development`.
В `production` запрещает наличие демо-аккаунтов и идемпотентно создаёт первого
администратора из `ADMIN_EMAIL` / `ADMIN_PASSWORD`. В `development` один раз
(по маркеру `seed_versions`) создаёт 12 курсов, студентов, уроки с `sample.mp4` и индекс.
"""

import shutil
from pathlib import Path
from uuid import uuid4

from core.config import settings
from core.db import SessionLocal
from core.security import password_hash
from models.catalog import Course, Enrollment, Student, User
from models.learning import Lesson, LessonProgress, SeedVersion
from models.schemas import normalize_email
from sqlalchemy import select

from services.advisor import update_index

DEMO_USERS = [
    ("admin@example.com", "admin", None, "admin-demo-password"),
    ("aigerim@example.com", "student", 1, "aigerim-demo-pass"),
    ("daniyar@example.com", "student", 2, "daniyar-demo-pass"),
    ("asel@example.com", "student", 3, "asel-demo-password"),
]

CATALOG = [
    (
        "modern-frontend",
        "Интерфейсы на React",
        "Компоненты, формы и маршруты Next.js.",
        "intermediate",
    ),
    (
        "backend-fastapi",
        "Backend на FastAPI",
        "Python, REST и валидация данных.",
        "intermediate",
    ),
    (
        "databases-postgresql",
        "Реляционные базы данных",
        "PostgreSQL, таблицы, SQL и транзакции.",
        "beginner",
    ),
    ("api-design", "Дизайн API", "Контракт REST и схема GraphQL.", "intermediate"),
    (
        "web-security",
        "Безопасность веб-приложений",
        "Права доступа, пароли и защита данных.",
        "advanced",
    ),
    (
        "ai-integration",
        "Поиск и рекомендации",
        "Эмбеддинги, ранжирование и RAG.",
        "advanced",
    ),
    (
        "python-start",
        "Первые шаги в Python",
        "Переменные, циклы и функции.",
        "beginner",
    ),
    ("layout", "Адаптивная вёрстка", "CSS, сетки и мобильные экраны.", "beginner"),
    (
        "analytics",
        "Анализ данных",
        "Агрегация, диаграммы и статистика.",
        "intermediate",
    ),
    (
        "testing",
        "Тестирование сервисов",
        "pytest, фикстуры и интеграционные проверки.",
        "intermediate",
    ),
    ("containers", "Контейнеры Docker", "Образы, тома и сети Compose.", "beginner"),
    ("networks", "Компьютерные сети", "TCP, HTTP и доставка пакетов.", "advanced"),
]
TOPICS = [
    ["Компонент карточки", "Форма обратной связи", "Маршруты каталога"],
    ["Первый маршрут", "Проверка формы", "Ответ сервера"],
    ["Таблицы и ключи", "Первый SELECT", "Транзакции"],
]


def setup(db):
    settings.video_dir.mkdir(parents=True, exist_ok=True)
    if settings.env == "production":
        if db.scalar(
            select(User.id).where(User.email.in_([email for email, *_ in DEMO_USERS]))
        ):
            raise SystemExit("Production требует базу без демо-аккаунтов")
        if db.scalar(select(User.id).where(User.role == "admin")):
            return
        if not settings.admin_email or not 15 <= len(settings.admin_password) <= 128:
            raise SystemExit("Задайте ADMIN_EMAIL и ADMIN_PASSWORD (15–128 знаков)")
        try:
            address = normalize_email(settings.admin_email.strip())
        except ValueError:
            raise SystemExit("Укажите корректный ADMIN_EMAIL") from None
        if address in {
            email for email, *_ in DEMO_USERS
        } or settings.admin_password in {password for *_, password in DEMO_USERS}:
            raise SystemExit("Для production нужны отдельные данные администратора")
        db.add(
            User(
                email=address,
                role="admin",
                password_hash=password_hash.hash(settings.admin_password),
            )
        )
        db.commit()
        return

    # Метка в БД переживает перезапуск и удаление демо-курса администратором.
    if db.get(SeedVersion, "final-v1"):
        return
    sample_video = Path(__file__).resolve().parent.parent / "seed/sample.mp4"
    created_files = []
    try:
        for i, (slug, title, description, level) in enumerate(CATALOG):
            if db.get(Course, slug) is None:
                db.add(
                    Course(
                        id=slug,
                        title=title,
                        description=description,
                        level=level,
                        credits=3 + i % 3,
                        is_elective=bool(i % 2),
                        likes=i,
                    )
                )
        db.flush()
        students = []
        roster = [
            (email, email.split("@")[0].title())
            for email, role, *_ in DEMO_USERS
            if role == "student"
        ]
        roster += [(f"learner{i}@example.com", f"Студент {i}") for i in range(4, 9)]
        for email, name in roster:
            student = db.scalar(select(Student).where(Student.email == email))
            if student is None:
                student = Student(name=name, email=email)
                db.add(student)
                db.flush()
            students.append(student)
        for email, role, number, password in DEMO_USERS:
            if db.scalar(select(User.id).where(User.email == email)) is None:
                db.add(
                    User(
                        email=email,
                        role=role,
                        student_id=students[number - 1].id if number else None,
                        password_hash=password_hash.hash(password),
                    )
                )
        for i, topics in enumerate(TOPICS):
            course_id = CATALOG[i][0]
            for pos, title in enumerate(topics, 1):
                key = f"{uuid4()}.mp4"
                path = settings.video_dir / key
                shutil.copyfile(sample_video, path)
                created_files.append(path)
                lesson = Lesson(
                    course_id=course_id,
                    title=title,
                    description=f"Демонстрационный урок «{title}».",
                    duration_seconds=5,
                    position=pos,
                    is_preview=pos == 1,
                    video_key=key,
                    video_type="mp4",
                    video_size=path.stat().st_size,
                )
                db.add(lesson)
                db.flush()
                if i == 0 and pos == 1:
                    db.add(
                        LessonProgress(student_id=students[0].id, lesson_id=lesson.id)
                    )
            if i < 2:
                student_id = students[i].id
                if not db.scalar(
                    select(Enrollment.id).filter_by(
                        course_id=course_id, student_id=student_id
                    )
                ):
                    db.add(Enrollment(course_id=course_id, student_id=student_id))
        db.add(SeedVersion(name="final-v1"))
        db.commit()
    except Exception:
        db.rollback()
        for path in created_files:
            path.unlink(missing_ok=True)
        raise


if __name__ == "__main__":
    with SessionLocal() as db:
        setup(db)
        # После смены режима или размерности восстанавливаем локальный индекс.
        # Платный пересчёт существующих записей запускается только через reindex.py.
        if settings.ai_mode == "mock":
            for course in db.scalars(select(Course)).all():
                update_index(db, course)
