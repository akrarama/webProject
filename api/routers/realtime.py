"""Подсистема событий реального времени через одноразовые WebSocket-билеты.

Выдаёт 30-секундный одноразовый билет (`POST /ws/ticket`), обслуживает подключение
`WS /ws` с проверкой `Origin`, лимитом 5 сокетов на пользователя и ping/pong, а также
экспортирует `broadcast` для рассылки обновлений лайков, записей и курсов.
"""

import asyncio
import json
import logging
import secrets
from time import monotonic

from core.config import settings
from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from pydantic import BaseModel
from services.enrollments import enrollment_count
from sqlalchemy.orm import Session

from routers.auth import CurrentUser

router = APIRouter(tags=["События"])
log = logging.getLogger("catalog")
tickets = {}
clients = {}


class Ticket(BaseModel):
    ticket: str


@router.post("/ws/ticket", response_model=Ticket)
async def issue_ticket(user: CurrentUser):
    now = monotonic()
    for key, (_, expires) in list(tickets.items()):
        if expires <= now:
            tickets.pop(key)
    key = secrets.token_urlsafe(32)
    tickets[key] = (user.id, now + 30)
    return Ticket(ticket=key)


async def broadcast(kind, course_id, **counts):
    event = {"type": kind, "courseId": course_id, **counts}

    async def send(socket):
        try:
            await asyncio.wait_for(socket.send_json(event), timeout=1)
        except (OSError, RuntimeError, WebSocketDisconnect, TimeoutError):
            clients.pop(socket, None)
            try:
                await asyncio.wait_for(socket.close(code=1011), timeout=0.25)
            except (OSError, RuntimeError, WebSocketDisconnect, TimeoutError):
                pass

    await asyncio.gather(*(send(socket) for socket in list(clients)))


async def notify_enrollment_created(db: Session, course_id: str) -> int:
    count = enrollment_count(db, course_id)
    await broadcast("enrollment.created", course_id, enrolled=count)
    return count


async def notify_course_liked(course_id: str, likes: int) -> None:
    await broadcast("course.liked", course_id, likes=likes)


@router.websocket("/ws")
async def events(socket: WebSocket):
    if socket.headers.get("origin") != settings.frontend_origin:
        log.warning("websocket rejected status=403 user=guest")
        await socket.close(code=4401)
        return
    ticket = tickets.pop(socket.query_params.get("ticket"), None)
    if not ticket or ticket[1] <= monotonic():
        log.warning("websocket rejected status=403 user=guest")
        await socket.close(code=4401)
        return
    if list(clients.values()).count(ticket[0]) >= 5:
        await socket.accept()
        log.warning("websocket rejected status=429 user=%s", ticket[0])
        await socket.close(code=4429)
        return
    clients[socket] = ticket[0]
    try:
        await socket.accept()
        while True:
            frame = await socket.receive()
            if frame["type"] == "websocket.disconnect":
                break
            data = frame.get("text")
            if (
                data is None
                or len(data.encode()) > 1024
                or json.loads(data) != {"type": "ping"}
            ):
                await socket.close(code=1008)
                break
            await socket.send_json({"type": "pong"})
    except (ValueError, RecursionError):
        await socket.close(code=1008)
    except (WebSocketDisconnect, OSError):
        pass
    finally:
        clients.pop(socket, None)
