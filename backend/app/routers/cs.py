"""用户侧官方客服"""
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import fail, get_current_user, ok
from app.models import CsSession, User
from app.services import cs as cs_svc
from app.services.realtime import push_cs

router = APIRouter(prefix="/cs", tags=["客服"])


class CsMessageIn(BaseModel):
    content: str = Field(min_length=1, max_length=1000)
    message_type: str = "text"  # text / order_card
    extra_data: str = ""  # JSON 字符串


def _owned_session(db: Session, user: User, session_id: int) -> CsSession:
    session = (
        db.query(CsSession)
        .filter(CsSession.id == session_id, CsSession.user_id == user.id)
        .first()
    )
    if not session:
        raise HTTPException(status_code=404, detail=fail(404, "会话不存在"))
    return cs_svc.close_if_idle(db, session)


@router.get("/session")
def current_session(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """当前官方客服：有进行中的继续聊；若都已结束则返回最近一条（不自动开新会话）。"""
    cs_svc.close_idle_for_user(db, user.id)
    session = (
        db.query(CsSession)
        .filter(CsSession.user_id == user.id, CsSession.status != "closed")
        .order_by(CsSession.last_message_at.desc(), CsSession.id.desc())
        .first()
    )
    if not session:
        session = (
            db.query(CsSession)
            .filter(CsSession.user_id == user.id)
            .order_by(CsSession.last_message_at.desc(), CsSession.id.desc())
            .first()
        )
    if not session:
        return ok({"id": None, "status": "none", "messages": []})
    if session.hidden_by_user:
        session.hidden_by_user = 0
        db.commit()
    return ok(cs_svc.serialize_session(db, session, include_messages=True, mark_read="user"))


@router.post("/session")
def start_session(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """开始新会话：已有进行中的则继续，否则新建。"""
    session = cs_svc.get_or_create_open_session(db, user.id)
    if session.hidden_by_user:
        session.hidden_by_user = 0
        db.commit()
    return ok(cs_svc.serialize_session(db, session, include_messages=True, mark_read="user"))


@router.get("/sessions")
def list_sessions(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=50),
    status: str | None = Query("closed", description="closed / all"),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """历史会话列表，默认只返回已结束的会话。"""
    cs_svc.close_idle_for_user(db, user.id)
    q = db.query(CsSession).filter(CsSession.user_id == user.id)
    if status != "all":
        q = q.filter(CsSession.status == (status or "closed"))
    total = q.count()
    rows = (
        q.order_by(CsSession.last_message_at.desc(), CsSession.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    return ok({
        "items": [cs_svc.serialize_session(db, s) for s in rows],
        "total": total,
        "page": page,
        "page_size": page_size,
    })


@router.get("/sessions/{session_id}")
def session_detail(
    session_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    session = _owned_session(db, user, session_id)
    if session.hidden_by_user:
        session.hidden_by_user = 0
        db.commit()
    return ok(cs_svc.serialize_session(db, session, include_messages=True, mark_read="user"))


@router.post("/sessions/{session_id}/messages")
def send_message(
    session_id: int,
    body: CsMessageIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    session = _owned_session(db, user, session_id)
    if session.status == "closed":
        raise HTTPException(status_code=400, detail=fail(400, "会话已结束，请开始新会话"))

    content = body.content.strip()
    if not content:
        raise HTTPException(status_code=400, detail=fail(400, "请输入内容"))
    
    # 发送用户消息（支持订单卡片）
    cs_svc.add_message(
        db, session, "user", content,
        sender_id=user.id,
        message_type=body.message_type,
        extra_data=body.extra_data
    )

    if cs_svc.wants_human(content):
        if session.status == "human":
            cs_svc.add_message(db, session, "bot", cs_svc.ALREADY_HUMAN)
        else:
            session.status = "human"
            cs_svc.add_message(db, session, "bot", cs_svc.TRANSFER_ACK)
    elif session.status == "bot":
        cs_svc.add_message(db, session, "bot", cs_svc.auto_reply_text(content))

    db.commit()
    db.refresh(session)
    push_cs(session)
    return ok(cs_svc.serialize_session(db, session, include_messages=True, mark_read="user"))


@router.post("/sessions/{session_id}/close")
def close_session(
    session_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    session = _owned_session(db, user, session_id)
    if session.status == "closed":
        return ok(cs_svc.serialize_session(db, session, include_messages=True, mark_read="user"))
    session = cs_svc.close_session(db, session, by_user=True)
    return ok(cs_svc.serialize_session(db, session, include_messages=True, mark_read="user"))
