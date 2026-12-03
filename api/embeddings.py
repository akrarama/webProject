"""Эмбеддинги курсов (AI-05). Режим mock - хэшированный мешок слов без сети и ключа (AI-01).
Размерность задаёт EMBEDDING_DIMENSIONS и одинакова в mock и live.
Чистые функции вверху файла не требуют БД и библиотек; работа с БД - ниже, импорты внутри функций.
"""
from __future__ import annotations

import hashlib
import logging
import math
import re
from collections import Counter
from dataclasses import dataclass
from typing import Iterable

log = logging.getLogger("embeddings")

MOCK_MODEL = "mock-bow-v1"
STEM_LEN = 6  # грубая «основа»: algorithm/algorithms, программа/программы дают один токен
_TOKEN_RE = re.compile(r"[^\W_]+", re.UNICODE)
_STOP = {
    "the", "and", "for", "with", "from", "this", "that", "are", "you", "your", "into", "about",
    "для", "при", "как", "что", "это", "или", "его", "она", "они", "все", "так", "про", "над", "без",
}


class EmbeddingUnavailable(Exception):
    """Сбой расчёта (сеть, ключ, неверная размерность). Сохранение курса из-за него не отменяется."""


@dataclass(frozen=True)
class EmbeddingConfig:
    mode: str  # "mock" | "live"
    dim: int
    model: str = "text-embedding-3-small"
    api_key: str | None = None

    @property
    def model_name(self) -> str:
        return MOCK_MODEL if self.mode == "mock" else self.model


def config_from_settings(s) -> EmbeddingConfig:
    return EmbeddingConfig(mode=s.ai_mode, dim=s.embedding_dimensions, model=s.openai_embedding_model,
                           api_key=s.openai_api_key)


def tokenize(text: str) -> list[str]:
    tokens = (t[:STEM_LEN] for t in _TOKEN_RE.findall(text.lower()))
    return [t for t in tokens if len(t) >= 3 and t not in _STOP]


def _normalize(vec: list[float]) -> list[float]:
    norm = math.sqrt(sum(x * x for x in vec))
    return vec if norm == 0 else [x / norm for x in vec]


def embed_mock(text: str, dim: int) -> list[float]:
    vec = [0.0] * dim
    for token, count in Counter(tokenize(text)).items():
        # blake2b, а не hash(): значение стабильно между процессами и перезапусками
        h = int.from_bytes(hashlib.blake2b(token.encode(), digest_size=8).digest(), "big")
        vec[h % dim] += 1.0 + math.log(count)
    return _normalize(vec)


def cosine(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    na, nb = math.sqrt(sum(x * x for x in a)), math.sqrt(sum(y * y for y in b))
    return 0.0 if na == 0 or nb == 0 else dot / (na * nb)


def course_text(title: str, description: str | None, level: str) -> str:
    """Вектор строится из title, description и level (название повторено: оно важнее)."""
    return f"{title}. {title}. {description or ''}. {level}"


def content_hash(model: str, dim: int, text: str) -> str:
    return hashlib.sha256(f"{model}|{dim}|{text}".encode()).hexdigest()


def embed_live(texts: list[str], cfg: EmbeddingConfig) -> list[list[float]]:
    if not cfg.api_key:
        raise EmbeddingUnavailable("no api key")
    try:
        from openai import OpenAI

        client = OpenAI(api_key=cfg.api_key, timeout=20, max_retries=1)
        # параметр dimensions есть у text-embedding-3-*; у других провайдеров (OpenRouter) проверьте
        resp = client.embeddings.create(model=cfg.model, input=texts, dimensions=cfg.dim)
        return [list(d.embedding) for d in resp.data]
    except Exception as exc:
        raise EmbeddingUnavailable(type(exc).__name__) from None  # без cause: в нём может быть ключ


def embed_many(texts: list[str], cfg: EmbeddingConfig) -> list[list[float]]:
    vectors = [embed_mock(t, cfg.dim) for t in texts] if cfg.mode == "mock" else embed_live(texts, cfg)
    if any(len(v) != cfg.dim for v in vectors):
        raise EmbeddingUnavailable("wrong dimensions")
    return vectors


def rank(query_vec: list[float], items: Iterable[tuple[str, list[float]]], min_score: float,
         limit: int) -> list[tuple[str, float]]:
    """По убыванию косинусной близости, ниже порога SEARCH_MIN_SCORE - не возвращаются (основа AI-06)."""
    scored = [(cid, cosine(query_vec, vec)) for cid, vec in items]
    scored = [(cid, s) for cid, s in scored if s >= min_score]
    scored.sort(key=lambda p: (-p[1], p[0]))
    return scored[:limit]


# ---------------------------- работа с БД ----------------------------

def upsert_course_embedding(db, course, cfg: EmbeddingConfig) -> bool:
    """True, если эмбеддинг пересчитан. Коммит - на вызывающем."""
    from sqlalchemy import func
    from sqlalchemy.dialects.postgresql import insert

    from models_ds import CourseEmbedding

    text = course_text(course.title, course.description, course.level)
    digest = content_hash(cfg.model_name, cfg.dim, text)
    current = db.get(CourseEmbedding, course.id)
    if current is not None and current.content_hash == digest and current.model == cfg.model_name:
        return False
    vector = embed_many([text], cfg)[0]
    stmt = insert(CourseEmbedding).values(course_id=course.id, model=cfg.model_name,
                                          content_hash=digest, embedding=vector)
    db.execute(stmt.on_conflict_do_update(
        index_elements=["course_id"],
        set_={"model": stmt.excluded.model, "content_hash": stmt.excluded.content_hash,
              "embedding": stmt.excluded.embedding, "updated_at": func.now()}))
    return True


def refresh_course_embedding_safe(db, course, cfg: EmbeddingConfig) -> None:
    """Вызывать ПОСЛЕ коммита создания/правки курса: сбой расчёта курс не откатывает."""
    try:
        upsert_course_embedding(db, course, cfg)
        db.commit()
    except Exception as exc:
        db.rollback()
        log.warning("event=embedding_refresh_failed course=%s type=%s", course.id, type(exc).__name__)


def reindex_all(db, cfg: EmbeddingConfig, batch: int = 64) -> tuple[int, int]:
    """Досчитывает недостающие и устаревшие (другой content_hash или модель). -> (обновлено, всего)."""
    from sqlalchemy import func, select
    from sqlalchemy.dialects.postgresql import insert

    from models import Course
    from models_ds import CourseEmbedding

    courses = db.scalars(select(Course).order_by(Course.id)).all()
    existing = {e.course_id: (e.model, e.content_hash) for e in db.scalars(select(CourseEmbedding))}
    todo = []
    for c in courses:
        text = course_text(c.title, c.description, c.level)
        digest = content_hash(cfg.model_name, cfg.dim, text)
        if existing.get(c.id) != (cfg.model_name, digest):
            todo.append((c.id, text, digest))
    for i in range(0, len(todo), batch):
        part = todo[i:i + batch]
        vectors = embed_many([t for _, t, _ in part], cfg)
        for (cid, _, digest), vec in zip(part, vectors):
            stmt = insert(CourseEmbedding).values(course_id=cid, model=cfg.model_name,
                                                  content_hash=digest, embedding=vec)
            db.execute(stmt.on_conflict_do_update(
                index_elements=["course_id"],
                set_={"model": stmt.excluded.model, "content_hash": stmt.excluded.content_hash,
                      "embedding": stmt.excluded.embedding, "updated_at": func.now()}))
        db.commit()
    return len(todo), len(courses)
