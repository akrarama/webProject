"""Сервис векторного индекса курсов, семантического поиска, рекомендаций и RAG.

Индексирует курсы в `course_embeddings` (`reindex_course`), вычисляет векторы и
косинусную близость в режиме `mock` (мешок слов по SHA-256 без сети) или `live`
(OpenAI SDK с валидацией JSON). Используется роутером `routers.advisor`, сидером и `reindex.py`.
"""

import hashlib
import json
import logging
import math
import re
from pathlib import Path
from time import monotonic

from core.config import settings
from models.catalog import Course, Enrollment
from models.learning import CourseEmbedding
from openai import OpenAI, OpenAIError
from pydantic import BaseModel, Field, ValidationError
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError

from services.catalog import course_or_fail
from services.errors import ServiceError

log = logging.getLogger("catalog")
PROMPT = (Path(__file__).resolve().parent.parent / "prompts/advisor.md").read_text()
EMPTY = "There are no suitable courses in the catalog"


# Локальный словарь терминов. Нормализация одинакова для текста курса и запроса.
# При изменении словаря версия индекса автоматически меняется.
TERMS = {
    "питон": "python",
    "пайтон": "python",
    "реакт": "react",
    "постгрес": "postgresql",
    "postgres": "postgresql",
    "постгрескл": "postgresql",
    "докер": "docker",
    "контейнеризация": "docker",
    "стилизация": "css",
    "роутинг": "маршруты",
    "графики": "диаграммы",
    "верстка": "вёрстка",
}
MOCK_MODEL = (
    "mock-bow-"
    + hashlib.sha256(json.dumps(TERMS, sort_keys=True).encode()).hexdigest()[:10]
)


class Hit(BaseModel):
    courseId: str
    title: str
    score: float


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


def client():
    if not settings.openai_api_key.strip():
        raise ServiceError("AI_UNAVAILABLE", "Помощник временно недоступен")
    try:
        return OpenAI(api_key=settings.openai_api_key, timeout=18, max_retries=0)
    except (ImportError, ValueError, OpenAIError):
        raise ServiceError("AI_UNAVAILABLE", "Помощник временно недоступен") from None


def model_name():
    model = (
        MOCK_MODEL if settings.ai_mode == "mock" else settings.openai_embedding_model
    )
    return f"{model}:{settings.embedding_dimensions}"


def vector(text):
    if settings.ai_mode == "mock":
        values = [0.0] * settings.embedding_dimensions
        for word in re.findall(r"\w+", text.lower()):
            term = TERMS.get(word, word)
            index = int.from_bytes(hashlib.sha256(term.encode()).digest()[:8])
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
            result.usage.total_tokens if result.usage else 0,
        )
        values = result.data[0].embedding if result.data else []
        if (
            not values
            or len(values) != settings.embedding_dimensions
            or not all(isinstance(x, (int, float)) and math.isfinite(x) for x in values)
        ):
            raise ServiceError("AI_UNAVAILABLE", "Поиск временно недоступен")
        return values
    except OpenAIError:
        raise ServiceError("AI_UNAVAILABLE", "Поиск временно недоступен") from None


def course_text(course):
    return f"{course.title}\n{course.description}\n{course.level}"


def reindex_course(db, course):
    text = course_text(course)
    digest = hashlib.sha256(text.encode()).hexdigest()
    row = db.get(CourseEmbedding, course.id)
    if row and row.content_hash == digest and row.model == model_name():
        return
    values = vector(text)
    # Не перезаписываем индекс более свежего редактирования.
    current = db.get(Course, course.id, with_for_update=True, populate_existing=True)
    if current is None or course_text(current) != text:
        db.rollback()
        return
    row = db.get(CourseEmbedding, course.id, populate_existing=True)
    if row is None:
        row = CourseEmbedding(course_id=course.id)
        db.add(row)
    row.embedding, row.content_hash, row.model = values, digest, model_name()
    db.commit()


def update_index(db, course):
    course_id = course.id
    try:
        reindex_course(db, course)
    except (ServiceError, SQLAlchemyError):
        db.rollback()
        log.warning("index unavailable course=%s", course_id)


def cosine(a, b):
    length = math.sqrt(sum(x * x for x in a) * sum(x * x for x in b))
    return sum(x * y for x, y in zip(a, b)) / length if length else 0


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


def similar_courses(db, course_id: str, limit: int) -> list[Hit]:
    course_or_fail(db, course_id)
    row = db.get(CourseEmbedding, course_id)
    if row is None or row.model != model_name():
        return []
    return ranked(db, row.embedding, limit, exclude=course_id)


def public(course):
    return {
        key: getattr(course, key)
        for key in ("id", "title", "description", "credits", "level")
    }


def chat(task, message, catalog, schema, validate):
    for _ in range(2):
        start = monotonic()
        try:
            result = client().responses.create(
                model=settings.openai_model,
                max_output_tokens=900,
                store=False,
                instructions=PROMPT,
                input=[
                    {
                        "role": "user",
                        "content": json.dumps(
                            {
                                "task": task,
                                "query": message,
                                "catalog": catalog,
                                "format": "JSON",
                            },
                            ensure_ascii=False,
                        ),
                    }
                ],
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


def recommend_courses(db, student_id: int | None, interests: str) -> Advice:
    enrolled = select(Enrollment.course_id).where(Enrollment.student_id == student_id)
    courses = db.scalars(
        select(Course).where(Course.id.not_in(enrolled)).order_by(Course.id)
    ).all()
    allowed_ids = {c.id for c in courses}
    model = "mock" if settings.ai_mode == "mock" else settings.openai_model
    picks = []
    if settings.ai_mode == "mock":
        query = vector(interests)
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
            "recommend",
            interests,
            [public(c) for c in courses],
            Picks,
            valid,
        ).recommendations
    return Advice(recommendations=picks, mode=settings.ai_mode, model=model)


def ask_catalog(db, question: str) -> Answer:
    hits = ranked(db, vector(question), 4, threshold=settings.search_min_score)
    if not hits:
        return Answer(answer=EMPTY, sources=[])
    rows = db.scalars(
        select(Course).where(Course.id.in_([hit.courseId for hit in hits]))
    )
    by_id = {row.id: row for row in rows}
    hits = [hit for hit in hits if hit.courseId in by_id]
    if not hits:
        return Answer(answer=EMPTY, sources=[])
    courses = [by_id[hit.courseId] for hit in hits]
    if settings.ai_mode == "mock":
        return Answer(answer=courses[0].description or courses[0].title, sources=hits)
    result = chat(
        "ask",
        question,
        [public(c) for c in courses],
        GroundedAnswer,
        lambda answer: bool(answer.answer.strip()),
    )
    return Answer(
        answer=result.answer,
        sources=[hit for hit in hits if hit.courseId in result.courseIds],
    )
