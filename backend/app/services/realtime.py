"""进程内 WebSocket 推送：客服/商家发消息后立刻通知在线用户。"""
from __future__ import annotations

import asyncio
import json
import threading
from collections import defaultdict

from starlette.websockets import WebSocket

ADMIN_ROLES = {"cs", "biz_admin", "tech_admin"}


class RealtimeHub:
    def __init__(self):
        self._lock = threading.Lock()
        self._users: dict[int, set[WebSocket]] = defaultdict(set)
        self._admins: set[WebSocket] = set()
        self._loop: asyncio.AbstractEventLoop | None = None

    def bind_loop(self, loop: asyncio.AbstractEventLoop) -> None:
        self._loop = loop

    def register(self, user_id: int, role: str, ws: WebSocket) -> None:
        with self._lock:
            self._users[user_id].add(ws)
            if role in ADMIN_ROLES:
                self._admins.add(ws)

    def unregister(self, user_id: int, role: str, ws: WebSocket) -> None:
        with self._lock:
            sockets = self._users.get(user_id)
            if sockets:
                sockets.discard(ws)
                if not sockets:
                    self._users.pop(user_id, None)
            self._admins.discard(ws)

    def notify_user(self, user_id: int, payload: dict) -> None:
        with self._lock:
            sockets = list(self._users.get(user_id, ()))
        self._broadcast(sockets, payload)

    def notify_admins(self, payload: dict) -> None:
        with self._lock:
            sockets = list(self._admins)
        self._broadcast(sockets, payload)

    def _broadcast(self, sockets: list[WebSocket], payload: dict) -> None:
        if not sockets:
            return
        loop = self._loop
        if loop is None or not loop.is_running():
            return
        asyncio.run_coroutine_threadsafe(self._send_all(sockets, payload), loop)

    async def _send_all(self, sockets: list[WebSocket], payload: dict) -> None:
        text = json.dumps(payload, ensure_ascii=False)
        dead: list[WebSocket] = []
        for ws in sockets:
            try:
                await ws.send_text(text)
            except Exception:
                dead.append(ws)
        if not dead:
            return
        with self._lock:
            for ws in dead:
                self._admins.discard(ws)
                for uid, group in list(self._users.items()):
                    group.discard(ws)
                    if not group:
                        self._users.pop(uid, None)


hub = RealtimeHub()


def push_cs(session) -> None:
    payload = {"type": "cs_message", "session_id": session.id}
    hub.notify_user(session.user_id, payload)
    hub.notify_admins(payload)


def push_merchant(session, merchant_user_id: int | None = None) -> None:
    payload = {
        "type": "merchant_message",
        "session_id": session.id,
        "merchant_id": session.merchant_id,
    }
    hub.notify_user(session.user_id, payload)
    uid = merchant_user_id
    if uid is None:
        merchant = getattr(session, "merchant", None)
        if merchant is not None:
            uid = merchant.user_id
    if uid:
        hub.notify_user(uid, payload)
