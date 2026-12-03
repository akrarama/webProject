import logging
import sys
from typing import Annotated, Literal

import advisor
import counter
import lessons
import openapi_docs
import problem
import realtime
import services
from auth import AdminUser, CurrentUser, SessionDep
from auth import router as auth_router
from config import settings
from fastapi import FastAPI, HTTPException, Query, Response
from fastapi.middleware.cors import CORSMiddleware
from graphql_api import graphql_app
from learning_models import Favorite, Lesson
from models import Course, Enrollment, Student
from schemas import (
    CourseCreate,
    CourseEdit,
    CourseOut,
    CourseStats,
    EnrollmentDetail,
    EnrollmentIn,
    EnrollmentOut,
    StudentIn,
    StudentOut,
    UserOut,
)
from sqlalchemy import delete, func, select
from sqlalchemy.dialects.postgresql import insert

logging.basicConfig(
    level=logging.INFO,
    stream=sys.stdout,
    format="%(asctime)s %(levelname)s %(name)s %(message)s",
)
logging.getLogger("httpx").setLevel(logging.WARNING)
production = settings.env == "production"
app = FastAPI(
    title="Каталог курсов",
    docs_url=None if production else "/docs",
    redoc_url=None if production else "/redoc",
    openapi_url=None if production else "/openapi.json",
)
problem.install(app)
counter.install(app)
for router in (auth_router, lessons.router, realtime.router, advisor.router):
    app.include_router(router)
app.include_router(graphql_app, prefix="/graphql", include_in_schema=False)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_origin],
    allow_methods=["GET"],
    allow_headers=["Accept"],
    expose_headers=["X-Total-Count", "X-SQL-Queries"],
)


@app.get("/health")
def health(db: SessionDep) -> dict[str, str]:
    db.execute(select(1))
    return {"status": "ok"}


@app.get("/me", response_model=UserOut)
def me(user: CurrentUser, response: Response):
    response.headers["Cache-Control"] = "no-store"
    return user


def course_rows():
    lesson_stats = (
        select(
            Lesson.course_id,
            func.count().label("lessons"),
            func.sum(Lesson.duration_seconds).label("duration"),
        )
        .where(Lesson.video_key.is_not(None))
        .group_by(Lesson.course_id)
        .subquery()
    )
    students = (
        select(Enrollment.course_id, func.count().label("students"))
        .group_by(Enrollment.course_id)
        .subquery()
    )
    return (
        select(
            Course,
            func.coalesce(lesson_stats.c.lessons, 0),
            func.coalesce(lesson_stats.c.duration, 0),
            func.coalesce(students.c.students, 0),
        )
        .outerjoin(lesson_stats, lesson_stats.c.course_id == Course.id)
        .outerjoin(students, students.c.course_id == Course.id)
    )


def present(row):
    course, lessons_count, duration, enrolled = row
    return CourseOut.model_validate(course).model_copy(
        update={
            "lessons_count": lessons_count,
            "duration_seconds": duration,
            "enrolled_count": enrolled,
        }
    )


@app.get("/courses", response_model=list[CourseOut])
def list_courses(
    db: SessionDep,
    response: Response,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
    is_elective: bool | None = None,
    level: Literal["beginner", "intermediate", "advanced"] | None = None,
    sort: Literal["popular", "title"] = "popular",
):
    filters = []
    if is_elective is not None:
        filters.append(Course.is_elective == is_elective)
    if level:
        filters.append(Course.level == level)
    count = db.scalar(select(func.count()).select_from(Course).where(*filters))
    response.headers["X-Total-Count"] = str(count)
    order = Course.title if sort == "title" else Course.likes.desc()
    rows = (
        course_rows()
        .where(*filters)
        .order_by(order, Course.id)
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    return [present(row) for row in db.execute(rows)]


@app.get("/courses/{course_id}", response_model=CourseOut)
def get_course(course_id: str, db: SessionDep):
    row = db.execute(course_rows().where(Course.id == course_id)).one_or_none()
    if row is None:
        raise services.ServiceError("COURSE_NOT_FOUND", "Курс не найден")
    return present(row)


@app.post("/courses/{course_id}/like", response_model=CourseOut)
async def like_course(course_id: str, db: SessionDep, user: CurrentUser):
    course = services.like_course(db, course_id)
    await realtime.broadcast("course.liked", course_id, likes=course.likes)
    return get_course(course_id, db)


def update_index(db, course):
    try:
        advisor.reindex_course(db, course)
    except services.ServiceError:
        db.rollback()
        logging.getLogger("catalog").warning("index unavailable course=%s", course.id)


@app.post("/courses", response_model=CourseOut, status_code=201)
def create_course(data: CourseCreate, db: SessionDep, user: AdminUser):
    course = services.save_course(db, data)
    update_index(db, course)
    return course


@app.put("/courses/{course_id}", response_model=CourseOut)
async def edit_course(
    course_id: str, data: CourseEdit, db: SessionDep, user: AdminUser
):
    course = services.save_course(db, data, course_id)
    update_index(db, course)
    await realtime.broadcast("course.updated", course_id)
    return get_course(course_id, db)


@app.delete("/courses/{course_id}", status_code=204)
async def remove_course(course_id: str, db: SessionDep, user: AdminUser):
    services.delete_course(db, course_id)
    await realtime.broadcast("course.deleted", course_id)


@app.post("/students", response_model=StudentOut, status_code=201)
def create_student(data: StudentIn, db: SessionDep, user: AdminUser):
    return services.create_student(db, data.name, data.email)


def owner(user, student_id):
    if not services.can_access_student(user, student_id):
        raise HTTPException(403, "Чужой профиль")


@app.post("/enrollments", response_model=EnrollmentOut, status_code=201)
async def create_enrollment(data: EnrollmentIn, db: SessionDep, user: CurrentUser):
    owner(user, data.student_id)
    row = services.enroll(db, data.course_id, data.student_id)
    await realtime.broadcast(
        "enrollment.created",
        data.course_id,
        enrolled=services.enrollment_count(db, data.course_id),
    )
    return row


@app.delete("/enrollments/{enrollment_id}", status_code=204)
async def cancel(enrollment_id: int, db: SessionDep, user: CurrentUser):
    course_id = services.cancel(db, enrollment_id, user)
    await realtime.broadcast(
        "enrollment.deleted",
        course_id,
        enrolled=services.enrollment_count(db, course_id),
    )


def enrollment_details():
    return (
        select(
            Enrollment.id,
            Enrollment.course_id,
            Course.title.label("course_title"),
            Enrollment.student_id,
            Student.name.label("student_name"),
            Enrollment.enrolled_at,
        )
        .join(Enrollment.course)
        .join(Enrollment.student)
        .order_by(Enrollment.id)
    )


@app.get("/enrollments", response_model=list[EnrollmentDetail])
def list_enrollments(db: SessionDep, user: AdminUser):
    return db.execute(enrollment_details()).all()


@app.get("/students/{student_id}", response_model=StudentOut)
def student(student_id: int, db: SessionDep, user: CurrentUser):
    owner(user, student_id)
    result = db.get(Student, student_id)
    if result is None:
        raise services.ServiceError("STUDENT_NOT_FOUND", "Студент не найден")
    return result


@app.get("/students/{student_id}/enrollments", response_model=list[EnrollmentDetail])
def student_enrollments(student_id: int, db: SessionDep, user: CurrentUser):
    student(student_id, db, user)
    return db.execute(
        enrollment_details().where(Enrollment.student_id == student_id)
    ).all()


@app.get("/stats/courses", response_model=list[CourseStats])
def course_stats(db: SessionDep):
    enrolled = func.count(Enrollment.id).label("enrolled")
    return db.execute(
        select(Course.id.label("course_id"), enrolled)
        .outerjoin(Course.enrollments)
        .group_by(Course.id)
        .order_by(enrolled.desc(), Course.id)
    ).all()


def student_key(user):
    if user.role != "student" or user.student_id is None:
        raise HTTPException(403, "Требуется профиль студента")
    return user.student_id


@app.get("/favorites", response_model=list[CourseOut])
def favorites(db: SessionDep, user: CurrentUser):
    stmt = (
        course_rows()
        .join(Favorite, Favorite.course_id == Course.id)
        .where(Favorite.student_id == student_key(user))
    )
    return [present(row) for row in db.execute(stmt.order_by(Course.title))]


@app.put("/favorites/{course_id}", status_code=204)
def add_favorite(course_id: str, db: SessionDep, user: CurrentUser):
    student_id = student_key(user)
    services.course_or_fail(db, course_id, lock=True)
    db.execute(
        insert(Favorite)
        .values(course_id=course_id, student_id=student_id)
        .on_conflict_do_nothing()
    )
    db.commit()


@app.delete("/favorites/{course_id}", status_code=204)
def remove_favorite(course_id: str, db: SessionDep, user: CurrentUser):
    db.execute(
        delete(Favorite).filter_by(course_id=course_id, student_id=student_key(user))
    )
    db.commit()


# Добавляем ответы Problem Details, включая ошибки проверок прав в зависимостях.
openapi_docs.install(app)
