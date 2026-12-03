from collections import defaultdict
from datetime import datetime
from typing import Annotated

import services
import strawberry
from auth import OptionalUser
from config import settings
from db import get_db
from fastapi import Depends
from graphql import GraphQLError
from learning_models import Lesson, LessonProgress
from lessons import progress_for
from models import Course, Enrollment, Student, User
from realtime import broadcast
from services import can_access_student
from sqlalchemy import func, select
from sqlalchemy.orm import Session
from strawberry.dataloader import DataLoader
from strawberry.extensions import (
    DisableIntrospection,
    MaskErrors,
    MaxAliasesLimiter,
    QueryDepthLimiter,
)
from strawberry.fastapi import BaseContext, GraphQLRouter
from strawberry.permission import BasePermission
from strawberry.types import Info


def check_limit(limit: int) -> int:
    if not 1 <= limit <= 100:
        raise GraphQLError("limit must be between 1 and 100")
    return limit


def parse_id(value: strawberry.ID) -> int:
    try:
        return int(value)
    except ValueError:
        raise GraphQLError(f"Invalid ID: {value!r}") from None


def should_mask(error: GraphQLError) -> bool:
    original = error.original_error
    return original is not None and not isinstance(original, GraphQLError)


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


class IsAuthenticated(BasePermission):
    message = "Authentication required"

    def has_permission(self, source, info: Info, **kwargs) -> bool:
        return info.context.user is not None


class IsAdmin(BasePermission):
    message = "Admin role required"

    def has_permission(self, source, info: Info, **kwargs) -> bool:
        user = info.context.user
        return user is not None and user.role == "admin"


class IsSelfOrAdmin(BasePermission):
    message = "Not allowed to read this field"

    def has_permission(self, source, info: Info, **kwargs) -> bool:
        user = info.context.user
        return user is not None and can_access_student(user, int(source.id))


@strawberry.type(name="User")
class UserType:
    id: strawberry.ID
    email: str
    role: str


@strawberry.type
class PublicLesson:
    id: int
    position: int
    title: str
    duration_seconds: int
    is_preview: bool


@strawberry.type
class LearningProgress:
    completed_lessons: int
    total_lessons: int
    percent: int
    next_lesson_id: int | None


@strawberry.type(name="Course")
class CourseType:
    id: strawberry.ID
    title: str
    description: str
    credits: int
    is_elective: bool
    likes: int
    level: str

    @strawberry.field
    async def lessons(self, info: Info) -> list[PublicLesson]:
        return await info.context.lessons.load(self.id)

    @strawberry.field
    async def lessons_count(self, info: Info) -> int:
        return len(await info.context.lessons.load(self.id))

    @strawberry.field
    async def duration_seconds(self, info: Info) -> int:
        return sum(
            row.duration_seconds for row in await info.context.lessons.load(self.id)
        )

    @strawberry.field
    async def enrolled_count(self, info: Info) -> int:
        return await info.context.counts.load(self.id)

    @strawberry.field(permission_classes=[IsAdmin])
    async def enrollments(self, info: Info) -> list["EnrollmentType"]:
        return await info.context.course_enrollments.load(self.id)


@strawberry.type(name="Student")
class StudentType:
    id: strawberry.ID
    name: str
    email: str | None = strawberry.field(permission_classes=[IsSelfOrAdmin])

    @strawberry.field(permission_classes=[IsSelfOrAdmin])
    async def enrollments(self, info: Info) -> list["EnrollmentType"]:
        return await info.context.student_enrollments.load(self.id)


@strawberry.type(name="Enrollment")
class EnrollmentType:
    id: strawberry.ID
    enrolled_at: datetime
    course_id: strawberry.Private[str]
    student_id: strawberry.Private[int]

    @strawberry.field(permission_classes=[IsAuthenticated])
    async def progress(self, info: Info) -> LearningProgress:
        if not can_access_student(info.context.user, self.student_id):
            raise GraphQLError("Чужая запись")
        lessons = await info.context.lessons.load(self.course_id)
        done = await info.context.done.load(self.student_id)
        return progress_for(lessons, done)

    @strawberry.field
    async def course(self, info: Info) -> CourseType:
        return await info.context.courses.load(self.course_id)

    @strawberry.field
    async def student(self, info: Info) -> StudentType:
        return await info.context.students.load(self.student_id)


@strawberry.type
class Query:
    @strawberry.field(permission_classes=[IsAuthenticated])
    def me(self, info: Info) -> UserType:
        return info.context.user

    @strawberry.field
    def courses(
        self, info: Info, is_elective: bool | None = None, limit: int = 20
    ) -> list[CourseType]:
        stmt = (
            select(Course)
            .order_by(Course.likes.desc(), Course.id)
            .limit(check_limit(limit))
        )
        if is_elective is not None:
            stmt = stmt.where(Course.is_elective == is_elective)
        return info.context.db.scalars(stmt).all()

    @strawberry.field
    def course(self, info: Info, id: strawberry.ID) -> CourseType | None:
        return info.context.db.get(Course, id)

    @strawberry.field(permission_classes=[IsAdmin])
    def students(self, info: Info, limit: int = 20) -> list[StudentType]:
        return info.context.db.scalars(
            select(Student).order_by(Student.id).limit(check_limit(limit))
        ).all()

    @strawberry.field(permission_classes=[IsAuthenticated])
    def student(self, info: Info, id: strawberry.ID) -> StudentType | None:
        if not can_access_student(info.context.user, parse_id(id)):
            raise GraphQLError("Чужой профиль")
        return info.context.db.get(Student, parse_id(id))

    @strawberry.field(permission_classes=[IsAdmin])
    def enrollments(self, info: Info, limit: int = 20) -> list[EnrollmentType]:
        stmt = select(Enrollment).order_by(Enrollment.id).limit(check_limit(limit))
        return info.context.db.scalars(stmt).all()


@strawberry.type
class UserError:
    code: str
    message: str


@strawberry.input
class EnrollInput:
    course_id: strawberry.ID
    student_id: strawberry.ID


@strawberry.type
class EnrollPayload:
    enrollment: EnrollmentType | None = None
    user_errors: list[UserError] = strawberry.field(default_factory=list)


@strawberry.type
class LikePayload:
    course: CourseType | None = None
    user_errors: list[UserError] = strawberry.field(default_factory=list)


def as_user_errors(error: services.ServiceError) -> list[UserError]:
    return [UserError(code=error.code, message=error.message)]


@strawberry.type
class Mutation:
    @strawberry.mutation(permission_classes=[IsAuthenticated])
    async def enroll(self, info: Info, input: EnrollInput) -> EnrollPayload:
        if not can_access_student(info.context.user, parse_id(input.student_id)):
            raise GraphQLError("Чужая запись")
        try:
            enrollment = services.enroll(
                info.context.db, input.course_id, parse_id(input.student_id)
            )
        except services.ServiceError as error:
            return EnrollPayload(user_errors=as_user_errors(error))
        # Следующее поле той же мутации должно увидеть новую запись.
        info.context.course_enrollments.clear_all()
        info.context.student_enrollments.clear_all()
        await broadcast(
            "enrollment.created",
            input.course_id,
            enrolled=services.enrollment_count(info.context.db, input.course_id),
        )
        return EnrollPayload(enrollment=enrollment)

    @strawberry.mutation(permission_classes=[IsAuthenticated])
    async def like_course(self, info: Info, id: strawberry.ID) -> LikePayload:
        try:
            course = services.like_course(info.context.db, id)
        except services.ServiceError as error:
            return LikePayload(user_errors=as_user_errors(error))
        info.context.courses.clear_all()
        await broadcast("course.liked", id, likes=course.likes)
        return LikePayload(course=course)


# Передаём фабрики, чтобы расширения создавались для каждой операции.
extensions = [
    lambda: QueryDepthLimiter(max_depth=5),
    lambda: MaxAliasesLimiter(max_alias_count=10),
    lambda: MaskErrors(should_mask_error=should_mask),
]
if settings.env == "production" or not settings.graphql_introspection:
    extensions.append(DisableIntrospection)

schema = strawberry.Schema(query=Query, mutation=Mutation, extensions=extensions)
graphql_app = GraphQLRouter(
    schema,
    context_getter=get_context,
    graphql_ide=None if settings.env == "production" else "graphiql",
    subscription_protocols=(),
)
