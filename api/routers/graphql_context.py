"""Один набор DataLoader на запрос. Данные разных пользователей не смешиваются."""

from collections import defaultdict
from typing import Annotated

from core.db import get_db
from fastapi import Depends
from models.catalog import Course, Enrollment, Student, User
from models.learning import Lesson, LessonProgress
from sqlalchemy import func, select
from sqlalchemy.orm import Session
from strawberry.dataloader import DataLoader
from strawberry.fastapi import BaseContext

from routers.auth import OptionalUser


def batch_loader(db: Session, column, many: bool = False) -> DataLoader:
    model = column.class_

    async def load(keys: list) -> list:
        stmt = select(model).where(column.in_(keys)).order_by(model.id)
        groups = defaultdict(list)
        for row in db.scalars(stmt):
            groups[getattr(row, column.key)].append(row)

        # DataLoader сопоставляет ключи и результаты по позиции.
        if many:
            return [groups[key] for key in keys]
        return [groups[key][0] if groups[key] else None for key in keys]

    return DataLoader(load_fn=load)


class Context(BaseContext):
    def __init__(self, db: Session, user: User | None):
        super().__init__()
        self.db = db
        self.user = user
        self.courses = batch_loader(db, Course.id)
        self.students = batch_loader(db, Student.id)
        self.course_enrollments = batch_loader(db, Enrollment.course_id, many=True)
        self.student_enrollments = batch_loader(db, Enrollment.student_id, many=True)

        async def load_lessons(keys):
            stmt = (
                select(Lesson)
                .where(Lesson.course_id.in_(keys), Lesson.video_key.is_not(None))
                .order_by(Lesson.position, Lesson.id)
            )
            grouped = defaultdict(list)
            for lesson in db.scalars(stmt):
                grouped[lesson.course_id].append(lesson)
            return [grouped[key] for key in keys]

        async def load_done(keys):
            rows = db.execute(
                select(LessonProgress.student_id, LessonProgress.lesson_id).where(
                    LessonProgress.student_id.in_(keys)
                )
            )
            grouped = defaultdict(set)
            for student_id, lesson_id in rows:
                grouped[student_id].add(lesson_id)
            return [grouped[key] for key in keys]

        async def load_counts(keys):
            rows = db.execute(
                select(Enrollment.course_id, func.count())
                .where(Enrollment.course_id.in_(keys))
                .group_by(Enrollment.course_id)
            )
            counts = dict(rows.all())
            return [counts.get(key, 0) for key in keys]

        self.lessons = DataLoader(load_fn=load_lessons)
        self.done = DataLoader(load_fn=load_done)
        self.counts = DataLoader(load_fn=load_counts)


def get_context(db: Annotated[Session, Depends(get_db)], user: OptionalUser) -> Context:
    return Context(db, user)
