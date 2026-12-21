"""Основные REST-маршруты каталога, студентов, записей, статистики и избранного.

Реализует `/health`, `/me`, CRUD курсов (с индексацией в `services.advisor`
и рассылкой событий в `routers.realtime`), операции со студентами и записями,
публичную статистику `/stats/courses` и личное избранное `/favorites`.
"""

from typing import Annotated, Literal

from fastapi import APIRouter, HTTPException, Query, Response
from models.schemas import (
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
from services import advisor as advisor_service
from services import catalog, enrollments
from sqlalchemy import select
from starlette.concurrency import run_in_threadpool

from routers import realtime
from routers.auth import AdminUser, CurrentUser, SessionDep
from routers.paging import Page

router = APIRouter()


@router.get("/health")
def health(db: SessionDep) -> dict[str, str]:
    db.execute(select(1))
    return {"status": "ok"}


@router.get("/me", response_model=UserOut)
def me(user: CurrentUser, response: Response):
    response.headers["Cache-Control"] = "no-store"
    return user


@router.get("/courses", response_model=list[CourseOut])
def list_courses(
    db: SessionDep,
    response: Response,
    page: Annotated[int, Query(ge=1, le=2**63 // 100)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
    is_elective: bool | None = None,
    level: Literal["beginner", "intermediate", "advanced"] | None = None,
    sort: Literal["popular", "title"] = "popular",
):
    courses, count = catalog.list_courses(
        db,
        page=page,
        page_size=page_size,
        is_elective=is_elective,
        level=level,
        sort=sort,
    )
    response.headers["X-Total-Count"] = str(count)
    return courses


@router.get("/courses/{course_id}", response_model=CourseOut)
def get_course(course_id: str, db: SessionDep):
    return catalog.course_detail(db, course_id)


@router.post("/courses/{course_id}/like", response_model=CourseOut)
async def like_course(course_id: str, db: SessionDep, user: CurrentUser):
    course = catalog.like_course(db, course_id)
    await realtime.notify_course_liked(course_id, course.likes)
    return catalog.course_detail(db, course_id)


@router.post("/courses", response_model=CourseOut, status_code=201)
def create_course(data: CourseCreate, db: SessionDep, user: AdminUser):
    course = catalog.save_course(db, data)
    advisor_service.update_index(db, course)
    return course


@router.put("/courses/{course_id}", response_model=CourseOut)
async def edit_course(
    course_id: str, data: CourseEdit, db: SessionDep, user: AdminUser
):
    course = catalog.save_course(db, data, course_id)
    await realtime.broadcast("course.updated", course_id)
    await run_in_threadpool(advisor_service.update_index, db, course)
    return catalog.course_detail(db, course_id)


@router.delete("/courses/{course_id}", status_code=204)
async def remove_course(course_id: str, db: SessionDep, user: AdminUser):
    catalog.delete_course(db, course_id)
    await realtime.broadcast("course.deleted", course_id)


@router.post("/students", response_model=StudentOut, status_code=201)
def create_student(data: StudentIn, db: SessionDep, user: AdminUser):
    return enrollments.create_student(db, data.name, data.email)


def require_owner(user, student_id):
    if not enrollments.can_access_student(user, student_id):
        raise HTTPException(403, "Чужой профиль")


@router.post("/enrollments", response_model=EnrollmentOut, status_code=201)
async def create_enrollment(data: EnrollmentIn, db: SessionDep, user: CurrentUser):
    require_owner(user, data.student_id)
    row = enrollments.enroll(db, data.course_id, data.student_id)
    await realtime.notify_enrollment_created(db, data.course_id)
    return row


@router.delete("/enrollments/{enrollment_id}", status_code=204)
async def cancel(enrollment_id: int, db: SessionDep, user: CurrentUser):
    course_id = enrollments.cancel(db, enrollment_id, user)
    await realtime.broadcast(
        "enrollment.deleted",
        course_id,
        enrolled=enrollments.enrollment_count(db, course_id),
    )


@router.get("/enrollments", response_model=list[EnrollmentDetail])
def list_enrollments(db: SessionDep, user: AdminUser, page: Page):
    return enrollments.enrollment_details(db, *page)


@router.get("/students/{student_id}", response_model=StudentOut)
def student(student_id: int, db: SessionDep, user: CurrentUser):
    require_owner(user, student_id)
    return enrollments.student_or_fail(db, student_id)


@router.get("/students/{student_id}/enrollments", response_model=list[EnrollmentDetail])
def student_enrollments(student_id: int, db: SessionDep, user: CurrentUser, page: Page):
    require_owner(user, student_id)
    enrollments.student_or_fail(db, student_id)
    return enrollments.enrollment_details(db, *page, student_id=student_id)


@router.get("/stats/courses", response_model=list[CourseStats])
def course_stats(db: SessionDep, page: Page):
    return catalog.course_stats(db, *page)


def student_key(user):
    if user.role != "student" or user.student_id is None:
        raise HTTPException(403, "Требуется профиль студента")
    return user.student_id


@router.get("/favorites", response_model=list[CourseOut])
def favorites(db: SessionDep, user: CurrentUser, page: Page):
    return catalog.favorites(db, student_key(user), *page)


@router.put("/favorites/{course_id}", status_code=204)
def add_favorite(course_id: str, db: SessionDep, user: CurrentUser):
    catalog.add_favorite(db, student_key(user), course_id)


@router.delete("/favorites/{course_id}", status_code=204)
def remove_favorite(course_id: str, db: SessionDep, user: CurrentUser):
    catalog.remove_favorite(db, student_key(user), course_id)
