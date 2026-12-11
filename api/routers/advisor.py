"""REST-роутер семантического поиска, похожих курсов, рекомендаций и RAG-помощника.

Проверяет лимит запросов `ai_requests`, доступность OpenAI в режиме `live`
и делегирует вычисления сервису `services.advisor`.
"""

from typing import Annotated

from core.config import settings
from core.limits import ai_requests
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from services import advisor as advisor_service
from services.errors import ServiceError

from routers.auth import CurrentUser, SessionDep

router = APIRouter(tags=["Помощник"])


def allowed(user: CurrentUser):
    wait = ai_requests.take(user.id)
    if wait:
        raise HTTPException(
            429, "Лимит запросов к помощнику", headers={"Retry-After": str(wait)}
        )
    if settings.ai_mode == "live" and not settings.openai_api_key:
        raise ServiceError("AI_UNAVAILABLE", "Помощник временно недоступен")
    return user


AIUser = Annotated[object, Depends(allowed)]


class Interests(BaseModel):
    interests: str = Field(min_length=3, max_length=500)


class Question(BaseModel):
    question: str = Field(min_length=3, max_length=500)


@router.get("/search", response_model=list[advisor_service.Hit])
def search(
    db: SessionDep,
    user: AIUser,
    q: Annotated[str, Query(min_length=2, max_length=200)],
    limit: Annotated[int, Query(ge=1, le=10)] = 5,
):
    return advisor_service.ranked(
        db, advisor_service.vector(q), limit, threshold=settings.search_min_score
    )


@router.get("/courses/{course_id}/similar", response_model=list[advisor_service.Hit])
def similar(
    course_id: str, db: SessionDep, limit: Annotated[int, Query(ge=1, le=10)] = 4
):
    return advisor_service.similar_courses(db, course_id, limit)


@router.post("/ai/recommend", response_model=advisor_service.Advice)
def recommend(data: Interests, db: SessionDep, user: AIUser):
    return advisor_service.recommend_courses(db, user.student_id, data.interests)


@router.post("/ai/ask", response_model=advisor_service.Answer)
def ask(data: Question, db: SessionDep, user: AIUser):
    return advisor_service.ask_catalog(db, data.question)
