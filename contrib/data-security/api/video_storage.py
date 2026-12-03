"""Безопасная запись видео на диск (SEC-14, VID-03). Ядро синхронное и без зависимостей - его легко тестировать.

Использование в PUT /lessons/{id}/video (права проверены ДО чтения тела: в сигнатуре нет UploadFile/Form,
иначе FastAPI примет весь файл раньше проверки прав):

    @router.put("/lessons/{lesson_id}/video")
    async def upload(lesson_id: int, request: Request, admin=Depends(require_admin), db=Depends(get_db)):
        lesson = get_lesson_or_404(db, lesson_id)
        try:
            saved = await save_request_body(request, s.video_dir, s.max_video_mb * 1024 * 1024)
        except VideoTooLarge:      -> 413 video-too-large
        except UnsupportedVideo:   -> 415 unsupported-video-type
        old_key = lesson.video_key
        try:
            lesson.video_key, lesson.video_type, lesson.video_size = saved.key, saved.video_type, saved.size
            db.commit()
        except Exception:
            db.rollback(); remove_video(s.video_dir, saved.key); raise   # файлов-сирот нет
        if old_key: remove_video(s.video_dir, old_key)                   # старый - только после коммита
"""
from __future__ import annotations

import logging
import os
import re
import time
import uuid
from dataclasses import dataclass
from pathlib import Path

log = logging.getLogger("video")

_KEY_RE = re.compile(r"^[0-9a-f]{32}\.(mp4|webm)$")
_TMP_PREFIX = ".upload-"
SNIFF_BYTES = 8


class VideoError(Exception):
    pass


class VideoTooLarge(VideoError):
    pass


class UnsupportedVideo(VideoError):
    pass


@dataclass(frozen=True)
class SavedVideo:
    key: str          # только имя файла: <uuid>.mp4 / <uuid>.webm; путь наружу не отдаётся
    video_type: str   # "mp4" | "webm"
    size: int


def sniff_video_type(head: bytes) -> str | None:
    """Формат - по сигнатуре начала файла, а не по Content-Type клиента."""
    if len(head) >= 8 and head[4:8] == b"ftyp":
        return "mp4"
    if head[:4] == b"\x1a\x45\xdf\xa3":
        return "webm"
    return None


class VideoWriter:
    """Принимает тело кусками; на любую ошибку удаляет недописанный файл."""

    def __init__(self, video_dir: str, max_bytes: int):
        self._dir = Path(video_dir)
        self._max = max_bytes
        self._size = 0
        self._head = bytearray()
        self._type: str | None = None
        self._file = None
        self._tmp: Path | None = None
        self._done = False

    def feed(self, chunk: bytes) -> None:
        if not chunk:
            return
        self._size += len(chunk)
        if self._size > self._max:
            self.abort()
            raise VideoTooLarge()
        if self._file is None:
            self._head += chunk
            if len(self._head) < SNIFF_BYTES:
                return
            self._type = sniff_video_type(bytes(self._head[:SNIFF_BYTES]))
            if self._type is None:
                self.abort()
                raise UnsupportedVideo()
            self._dir.mkdir(parents=True, exist_ok=True)
            self._tmp = self._dir / f"{_TMP_PREFIX}{uuid.uuid4().hex}.part"  # временное имя, не от клиента
            self._file = open(self._tmp, "xb")
            self._file.write(self._head)
            self._head = bytearray()
        else:
            self._file.write(chunk)

    def finish(self) -> SavedVideo:
        if self._file is None:  # тело короче 8 байт или пустое
            self.abort()
            raise UnsupportedVideo()
        self._file.flush()
        os.fsync(self._file.fileno())
        self._file.close()
        self._file = None
        key = f"{uuid.uuid4().hex}.{self._type}"
        os.replace(self._tmp, self._dir / key)  # итоговое имя - после всех проверок
        self._done = True
        return SavedVideo(key=key, video_type=self._type, size=self._size)

    def abort(self) -> None:
        if self._file is not None:
            try:
                self._file.close()
            except OSError:
                pass
            self._file = None
        if self._tmp is not None and not self._done:
            try:
                self._tmp.unlink(missing_ok=True)
            except OSError:
                log.warning("event=video_tmp_cleanup_failed")  # путь в журнал не пишем
        self._head = bytearray()


async def save_request_body(request, video_dir: str, max_bytes: int) -> SavedVideo:
    """Читает тело из request.stream() кусками (в память целиком не попадает)."""
    from starlette.concurrency import run_in_threadpool

    declared = request.headers.get("content-length", "")
    if declared.isdigit() and int(declared) > max_bytes:  # ранний отказ; настоящий лимит - счётчик ниже
        raise VideoTooLarge()
    writer = VideoWriter(video_dir, max_bytes)
    try:
        async for chunk in request.stream():
            await run_in_threadpool(writer.feed, chunk)
        return await run_in_threadpool(writer.finish)
    except BaseException:  # в т.ч. обрыв соединения (ClientDisconnect) и отмена
        writer.abort()
        raise


def video_path(video_dir: str, key: str) -> Path:
    """Путь к файлу по ключу из БД; ключ проверяется шаблоном (защита от ../)."""
    if not _KEY_RE.match(key):
        raise ValueError("bad video key")
    return Path(video_dir) / key


def remove_video(video_dir: str, key: str) -> None:
    try:
        video_path(video_dir, key).unlink(missing_ok=True)
    except (ValueError, OSError):
        log.warning("event=video_remove_failed")


def cleanup_stale_tmp(video_dir: str, max_age_seconds: int = 3600) -> int:
    """Вызывайте при старте API: удаляет недописанные .part после аварийного завершения."""
    removed = 0
    d = Path(video_dir)
    if not d.is_dir():
        return 0
    for p in d.glob(f"{_TMP_PREFIX}*.part"):
        try:
            if time.time() - p.stat().st_mtime > max_age_seconds:
                p.unlink()
                removed += 1
        except OSError:
            pass
    return removed
