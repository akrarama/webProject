"""Автономные проверки без реального ключа, соединения с БД или запросов в OpenAI."""

import asyncio
import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

from core.config import settings
from openai import OpenAIError
from services import advisor, video
from services.errors import ServiceError


class ProviderTests(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch.object(settings, "ai_mode", "live"))
        self.client = self.enterContext(patch.object(advisor, "client")).return_value
        self.create = self.client.responses.create
        self.course = SimpleNamespace(
            id="alpha",
            title="Alpha",
            level="beginner",
            credits=1,
            description="Курс",
            private="Не отправлять",
        )
        self.db = Mock()
        self.db.scalars.return_value.all.return_value = [self.course]

    @staticmethod
    def response(payload):
        return SimpleNamespace(output_text=json.dumps(payload), usage=None)

    def test_retry_and_public_fields(self):
        item = {"courseId": "alpha", "reason": "Подходит"}
        self.create.side_effect = [
            self.response({"recommendations": [item, item]}),
            self.response({"recommendations": [item]}),
        ]
        result = advisor.recommend_courses(self.db, 1, "Тема пользователя")
        self.assertEqual(self.create.call_count, 2)
        self.assertEqual(result.recommendations[0].courseId, "alpha")
        args = self.create.call_args.kwargs
        self.assertNotIn("Тема пользователя", args["instructions"])
        self.assertEqual(args["input"][0]["role"], "user")
        sent = json.loads(args["input"][0]["content"])
        self.assertEqual(
            set(sent["catalog"][0]), {"id", "title", "level", "credits", "description"}
        )

    def test_invalid_model_output(self):
        self.create.return_value = self.response(
            {"recommendations": [{"courseId": "absent", "reason": "Нет"}]}
        )
        with self.assertRaises(ServiceError) as failed:
            advisor.recommend_courses(self.db, 1, "Курс")
        self.assertEqual(failed.exception.code, "AI_BAD_RESPONSE")
        self.assertEqual(self.create.call_count, 2)

    def test_provider_error(self):
        self.create.side_effect = OpenAIError("private test detail")
        with self.assertRaises(ServiceError) as failed:
            advisor.recommend_courses(self.db, 1, "Тема")
        self.assertEqual(failed.exception.code, "AI_UNAVAILABLE")
        self.assertNotIn("private", str(failed.exception))
        self.assertEqual(self.create.call_count, 1)

    def test_empty_context_skips_chat(self):
        with (
            patch.object(advisor, "vector", return_value=[]),
            patch.object(advisor, "ranked", return_value=[]),
        ):
            result = advisor.ask_catalog(self.db, "Вопрос")
        self.assertEqual(result.answer, "There are no suitable courses in the catalog")
        self.assertEqual(result.sources, [])
        self.create.assert_not_called()

    def test_sources_intersection(self):
        self.create.return_value = self.response(
            {"answer": "Alpha", "courseIds": ["alpha", "missing"]}
        )
        hit = advisor.Hit(courseId="alpha", title="Alpha", score=0.81)
        self.db.scalars.return_value = [self.course]
        with (
            patch.object(advisor, "vector", return_value=[]),
            patch.object(advisor, "ranked", return_value=[hit]),
        ):
            result = advisor.ask_catalog(self.db, "Вопрос")
        self.assertEqual(result.sources, [hit])

    def test_mock_terms(self):
        with patch.object(settings, "ai_mode", "mock"):
            for left, right in [
                ("Постгрес", "PostgreSQL"),
                ("стилизация", "CSS"),
                ("контейнеризация", "Docker"),
            ]:
                self.assertEqual(advisor.vector(left), advisor.vector(right))
            self.assertEqual(len(advisor.vector("курс")), settings.embedding_dimensions)
            self.client.embeddings.create.assert_not_called()

    def test_wrong_embedding_size(self):
        self.client.embeddings.create.return_value = SimpleNamespace(
            data=[SimpleNamespace(embedding=[1.0])], usage=None
        )
        with self.assertRaises(ServiceError) as failed:
            advisor.vector("Текст")
        self.assertEqual(failed.exception.code, "AI_UNAVAILABLE")


async def blocks(*parts):
    for part in parts:
        if isinstance(part, Exception):
            raise part
        yield part


class StorageTests(unittest.TestCase):
    def setUp(self):
        self.folder = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(patch.object(settings, "video_dir", self.folder))
        self.old = self.folder / "old.mp4"
        self.old.write_bytes(b"previous")
        self.db = Mock()
        self.lesson = SimpleNamespace(video_key=self.old.name)
        self.enterContext(patch.object(video, "find_lesson", return_value=self.lesson))

    def test_interrupted_upload(self):
        with self.assertRaises(ConnectionError):
            asyncio.run(
                video.replace_video(self.db, 1, blocks(b"abc", ConnectionError()))
            )
        self.assertEqual(list(self.folder.iterdir()), [self.old])

    def test_failed_commit(self):
        self.db.commit.side_effect = RuntimeError("database unavailable")
        with self.assertRaises(RuntimeError):
            asyncio.run(video.replace_video(self.db, 1, blocks(b"0000ft", b"ypdata")))
        self.assertEqual(list(self.folder.iterdir()), [self.old])
        self.assertEqual(self.old.read_bytes(), b"previous")

    def test_replace_after_commit(self):
        self.db.commit.side_effect = lambda: self.assertTrue(self.old.exists())
        result = asyncio.run(
            video.replace_video(self.db, 1, blocks(b"0000ft", b"ypdata"))
        )
        saved = self.folder / result.video_key
        self.assertEqual(list(self.folder.iterdir()), [saved])
        self.assertEqual(saved.read_bytes(), b"0000ftypdata")
