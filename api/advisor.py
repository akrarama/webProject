"""Поиск по сохранённым векторам и две операции с чат-моделью."""

import hashlib
import json
import logging
import math
import re
from pathlib import Path
from time import monotonic
from typing import Annotated

from auth import CurrentUser, SessionDep
from config import settings
from fastapi import APIRouter, Depends, HTTPException, Query
from learning_models import CourseEmbedding
from limits import ai_requests
from models import Course, Enrollment
from openai import OpenAI, OpenAIError
from pydantic import BaseModel, Field, ValidationError
from services import ServiceError, course_or_fail
from sqlalchemy import select

router = APIRouter(tags=["Помощник"])
log = logging.getLogger("catalog")
PROMPT = (Path(__file__).parent / "prompts/advisor.md").read_text()
EMPTY = "В каталоге нет подходящих курсов"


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


def client():
    return OpenAI(api_key=settings.openai_api_key, timeout=18, max_retries=0)


def model_name():
    model = (
        "mock-bow" if settings.ai_mode == "mock" else settings.openai_embedding_model
    )
    return f"{model}:{settings.embedding_dimensions}"


def vector(text):
    if settings.ai_mode == "mock":
        values = [0.0] * settings.embedding_dimensions
        for word in re.findall(r"\w+", text.lower()):
            index = int.from_bytes(hashlib.sha256(word.encode()).digest()[:8])
            values[index % len(values)] += 1
        return values
    start = monotonic()
    try:
        result = client().embeddings.create(
            input=text,
            model=settings.openai_embedding_model,
            dimensions=settings.embedding_dimensions,
        )
        log.info(
            "model=%s ms=%d tokens=%d",
            settings.openai_embedding_model,
            1000 * (monotonic() - start),
            result.usage.total_tokens,
        )
        return result.data[0].embedding
    except OpenAIError:
        raise ServiceError("AI_UNAVAILABLE", "Поиск временно недоступен") from None


def reindex_course(db, course):
    text = f"{course.title}\n{course.description}\n{course.level}"
    digest = hashlib.sha256(text.encode()).hexdigest()
    row = db.get(CourseEmbedding, course.id)
    if row and row.content_hash == digest and row.model == model_name():
        return
    values = vector(text)
    if row is None:
        row = CourseEmbedding(course_id=course.id)
        db.add(row)
    row.embedding, row.content_hash, row.model = values, digest, model_name()
    db.commit()


def cosine(a, b):
    length = math.sqrt(sum(x * x for x in a) * sum(x * x for x in b))
    return sum(x * y for x, y in zip(a, b)) / length if length else 0


class Hit(BaseModel):
    courseId: str
    title: str
    score: float


def ranked(db, query_vector, limit, *, exclude=None, threshold=None):
    rows = db.execute(
        select(CourseEmbedding, Course.title)
        .join(Course)
        .where(CourseEmbedding.model == model_name())
    )
    hits = [
        Hit(
            courseId=row.course_id,
            title=title,
            score=cosine(query_vector, row.embedding),
        )
        for row, title in rows
        if row.course_id != exclude
    ]
    hits.sort(key=lambda hit: (-hit.score, hit.courseId))
    return [hit for hit in hits if threshold is None or hit.score >= threshold][:limit]


@router.get("/search", response_model=list[Hit])
def search(
    db: SessionDep,
    user: AIUser,
    q: Annotated[str, Query(min_length=2, max_length=200)],
    limit: Annotated[int, Query(ge=1, le=10)] = 5,
):
    return ranked(db, vector(q), limit, threshold=settings.search_min_score)


@router.get("/courses/{course_id}/similar", response_model=list[Hit])
def similar(
    course_id: str, db: SessionDep, limit: Annotated[int, Query(ge=1, le=10)] = 4
):
    course_or_fail(db, course_id)
    row = db.get(CourseEmbedding, course_id)
    if row is None or row.model != model_name():
        return []
    return ranked(db, row.embedding, limit, exclude=course_id)


class Interests(BaseModel):
    interests: str = Field(min_length=3, max_length=500)


class Question(BaseModel):
    question: str = Field(min_length=3, max_length=500)


class Pick(BaseModel):
    courseId: str
    reason: str = Field(min_length=1, max_length=300)


class Picks(BaseModel):
    recommendations: list[Pick] = Field(min_length=1, max_length=5)


class Advice(BaseModel):
    recommendations: list[Pick]
    mode: str
    model: str


class Answer(BaseModel):
    answer: str
    sources: list[Hit]


class GroundedAnswer(BaseModel):
    answer: str = Field(min_length=1, max_length=3000)
    courseIds: list[str]


def public(course):
    return {
        key: getattr(course, key)
        for key in ("id", "title", "description", "credits", "level")
    }


def chat(task, message, catalog, schema, validate):
    for attempt in range(2):
        start = monotonic()
        try:
            result = client().responses.create(
                model=settings.openai_model,
                max_output_tokens=900,
                instructions=PROMPT + "\n" + task,
                input=json.dumps(
                    {"query": message, "catalog": catalog}, ensure_ascii=False
                ),
                text={"format": {"type": "json_object"}},
            )
            log.info(
                "model=%s ms=%d tokens=%d",
                settings.openai_model,
                1000 * (monotonic() - start),
                result.usage.total_tokens if result.usage else 0,
            )
            parsed = schema.model_validate_json(result.output_text)
            if validate(parsed):
                return parsed
        except OpenAIError:
            raise ServiceError(
                "AI_UNAVAILABLE", "Помощник временно недоступен"
            ) from None
        except ValidationError:
            continue
    raise ServiceError("AI_BAD_RESPONSE", "Помощник вернул некорректный ответ")


@router.post("/ai/recommend", response_model=Advice)
def recommend(data: Interests, db: SessionDep, user: AIUser):
    enrolled = select(Enrollment.course_id).where(
        Enrollment.student_id == user.student_id
    )
    courses = db.scalars(
        select(Course).where(Course.id.not_in(enrolled)).order_by(Course.id)
    ).all()
    allowed_ids = {c.id for c in courses}
    model = "mock" if settings.ai_mode == "mock" else settings.openai_model
    picks = []
    if settings.ai_mode == "mock":
        query = vector(data.interests)
        courses.sort(
            key=lambda c: -cosine(query, vector(c.title + " " + c.description))
        )
        picks = [
            Pick(courseId=c.id, reason=f"Изучите тему «{c.title}».")
            for c in courses[:5]
        ]
    elif courses:

        def valid(result):
            ids = [item.courseId for item in result.recommendations]
            return len(set(ids)) == len(ids) and set(ids) <= allowed_ids

        picks = chat(
            'Верни JSON {"recommendations":[{"courseId":"…","reason":"…"}]}, 1–5 курсов.',
            data.interests,
            [public(c) for c in courses],
            Picks,
            valid,
        ).recommendations
    return Advice(recommendations=picks, mode=settings.ai_mode, model=model)


@router.post("/ai/ask", response_model=Answer)
def ask(data: Question, db: SessionDep, user: AIUser):
    hits = ranked(db, vector(data.question), 4, threshold=settings.search_min_score)
    if not hits:
        return Answer(answer=EMPTY, sources=[])
    courses = [db.get(Course, hit.courseId) for hit in hits]
    if settings.ai_mode == "mock":
        return Answer(answer=courses[0].description, sources=hits)
    result = chat(
        'Ответь только по каталогу. Верни JSON {"answer":"текст без ссылок","courseIds":["id"]}.',
        data.question,
        [public(c) for c in courses],
        GroundedAnswer,
        lambda answer: True,
    )
    return Answer(
        answer=result.answer,
        sources=[hit for hit in hits if hit.courseId in result.courseIds],
    )
