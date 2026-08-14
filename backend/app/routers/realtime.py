"""实时消息 WebSocket。连接：/api/v1/ws?token=<jwt>"""
import asyncio

from fastapi import APIRouter, Query, WebSocket, WebSocketDisconnect

from app.auth.jwt import decode_token
from app.database import SessionLocal
from app.models import User
from app.services.realtime import hub

router = APIRouter(tags=["实时消息"])


@router.websocket("/ws")
async def chat_ws(websocket: WebSocket, token: str = Query("")):
    payload = decode_token(token or "")
    if not payload or "sub" not in payload:
        await websocket.close(code=1008)
        return
    db = SessionLocal()
    try:
        user = db.get(User, int(payload["sub"]))
    finally:
        db.close()
    if not user:
        await websocket.close(code=1008)
        return

    await websocket.accept()
    hub.bind_loop(asyncio.get_running_loop())
    hub.register(user.id, user.role, websocket)
    try:
        while True:
            data = await websocket.receive_text()
            if data == "ping":
                await websocket.send_text('{"type":"pong"}')
    except WebSocketDisconnect:
        pass
    except Exception:
        pass
    finally:
        hub.unregister(user.id, user.role, websocket)
