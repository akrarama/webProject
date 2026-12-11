"""Потоковая замена видео и чтение одного диапазона байтов."""

import re
from collections.abc import AsyncIterable, Iterator
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import BinaryIO
from uuid import uuid4

from core.config import settings
from models.learning import Lesson
from sqlalchemy.orm import Session

from services.errors import ServiceError, commit
from services.lessons import find_lesson

CHUNK = 1024 * 1024


def video_format(header: bytes | bytearray) -> str:
    if header[4:8] == b"ftyp":
        return "mp4"
    if header.startswith(bytes.fromhex("1a45dfa3")):
        return "webm"
    raise ServiceError("UNSUPPORTED_VIDEO_TYPE", "Поддерживаются MP4 и WebM")


async def replace_video(
    db: Session, lesson_id: int, blocks: AsyncIterable[bytes]
) -> Lesson:
    find_lesson(db, lesson_id)
    db.rollback()  # Загрузка может быть долгой. Берём блокировку только для замены.
    size = 0
    header = bytearray()
    target = None
    with NamedTemporaryFile(dir=settings.video_dir, delete=False) as tmp:
        temporary = Path(tmp.name)
        try:
            async for block in blocks:
                size += len(block)
                if size > settings.max_video_mb * CHUNK:
                    raise ServiceError("VIDEO_TOO_LARGE", "Видео превышает лимит")
                header.extend(block[: 8 - len(header)])
                tmp.write(block)
            kind = video_format(header)
            tmp.close()
            lesson = find_lesson(db, lesson_id, lock=True)
            old_key = lesson.video_key
            key = f"{uuid4()}.{kind}"
            target = settings.video_dir / key
            temporary.replace(target)
            lesson.video_key, lesson.video_type, lesson.video_size = key, kind, size
            commit(db)
            target = None  # Теперь файл принадлежит уроку.
        finally:
            temporary.unlink(missing_ok=True)
            if target:
                target.unlink(missing_ok=True)
    if old_key:
        (settings.video_dir / old_key).unlink(missing_ok=True)
    return lesson


def byte_range(value: str, size: int) -> tuple[int, int]:
    """Возвращает границы включительно для a-b, a- или -n."""
    match = re.fullmatch(r"bytes=(\d*)-(\d*)", value)
    if not match or not any(match.groups()):
        raise ValueError
    first, last = match.groups()
    if not first:
        if int(last) == 0:
            raise ValueError
        return max(0, size - int(last)), size - 1
    start = int(first)
    end = min(int(last), size - 1) if last else size - 1
    if start > end:
        raise ValueError
    return start, end


def chunks(stream: BinaryIO, start: int, length: int) -> Iterator[bytes]:
    with stream:
        stream.seek(start)
        remaining = length
        while remaining:
            part = stream.read(min(remaining, CHUNK))
            if not part:
                break
            remaining -= len(part)
            yield part
