from datetime import datetime, timedelta

from sqlalchemy.orm import Session

from app.config import settings
from app.models import CsMessage, CsSession, User

WELCOME = (
    "您好，我是官方智能客服。您可以咨询订单、退款、物流、账号等问题。"
    "输入「转人工」可联系人工客服。"
)
TRANSFER_ACK = "已为您转接人工客服，请稍候，客服看到后会回复您。"
ALREADY_HUMAN = "您已在人工客服会话中，请直接描述问题，客服会尽快回复。"
CLOSED_TIP = "因超过10分钟无消息往来，本次会话已结束。"
USER_CLOSE_TIP = "您已结束本次会话。"
DEFAULT_REPLY = (
    "抱歉，我暂时无法准确理解您的问题。您可以换个说法，"
    "或输入「转人工」联系官方客服。"
)

_AUTO_REPLIES = [
    (
        ("退款", "退货", "售后"),
        "退款入口：订单详情 → 申请退款。商家审核中可催办；超时 48 小时未审将自动通过。"
        "商家拒绝后可申请客服介入。输入「转人工」可让人工客服协助。",
    ),
    (
        ("订单", "下单", "支付", "待发货", "待收货"),
        "下单后请先完成支付，订单进入「待发货」；商家发货后变为「待收货」，确认收货即完成。"
        "可在「我的订单」查看进度。需要人工协助请输入「转人工」。",
    ),
    (
        ("物流", "发货", "快递", "到哪"),
        "商品由卖家从发货地发出。支付后请等待商家发货；发货后订单会变为「待收货」。"
        "若长时间未发货，可输入「转人工」由客服跟进。",
    ),
    (
        ("账号", "密码", "登录", "注册"),
        "可在登录页使用「忘记密码」通过注册邮箱重置。个人信息请到个人中心 → 编辑修改。"
        "遇到无法登录等问题可输入「转人工」。",
    ),
    (
        ("优惠", "券", "活动", "发票"),
        "当前为演示环境，优惠券与发票能力暂未开放。其他购物问题可继续提问，或输入「转人工」。",
    ),
    (
        ("地址", "收货"),
        "收货地址请在个人中心 → 收货地址中管理，下单时会优先使用默认地址。",
    ),
]


def _now() -> datetime:
    return datetime.utcnow()


def _dt(v: datetime | None) -> str | None:
    if not v:
        return None
    return v.strftime("%Y-%m-%d %H:%M:%S")


def idle_deadline() -> datetime:
    return _now() - timedelta(minutes=settings.cs_idle_minutes)


def close_session(db: Session, session: CsSession, *, by_user: bool = False) -> CsSession:
    if session.status == "closed":
        return session
    session.status = "closed"
    session.closed_at = _now()
    add_message(db, session, "system", USER_CLOSE_TIP if by_user else CLOSED_TIP)
    db.commit()
    db.refresh(session)
    return session


def close_if_idle(db: Session, session: CsSession) -> CsSession:
    if session.status == "closed":
        return session
    last = session.last_message_at or session.created_at
    if last and last > idle_deadline():
        return session
    return close_session(db, session, by_user=False)


def close_idle_for_user(db: Session, user_id: int) -> None:
    rows = (
        db.query(CsSession)
        .filter(CsSession.user_id == user_id, CsSession.status != "closed")
        .all()
    )
    for s in rows:
        close_if_idle(db, s)


def auto_reply_text(content: str) -> str:
    text = (content or "").strip()
    for keys, reply in _AUTO_REPLIES:
        if any(k in text for k in keys):
            return reply
    return DEFAULT_REPLY


def wants_human(content: str) -> bool:
    text = (content or "").strip().replace(" ", "")
    return "转人工" in text or text in ("人工", "人工客服")


def add_message(
    db: Session,
    session: CsSession,
    sender_role: str,
    content: str,
    sender_id: int | None = None,
    message_type: str = "text",
    extra_data: str = "",
) -> CsMessage:
    msg = CsMessage(
        session_id=session.id,
        sender_role=sender_role,
        sender_id=sender_id,
        content=content,
        message_type=message_type,
        extra_data=extra_data,
        created_at=_now(),
    )
    db.add(msg)
    db.flush()
    session.last_message_at = msg.created_at
    # 订单卡片显示为 [订单消息]
    if message_type == "order_card":
        session.last_preview = "[订单咨询]"
    else:
        session.last_preview = (content or "")[:200]
    session.last_sender_role = sender_role
    if sender_role == "user":
        if session.status == "human":
            session.cs_unread = (session.cs_unread or 0) + 1
        session.user_unread = 0
    else:
        session.user_unread = (session.user_unread or 0) + 1
        if sender_role == "cs":
            session.cs_unread = 0
    return msg


def create_session(db: Session, user_id: int) -> CsSession:
    session = CsSession(
        user_id=user_id,
        status="bot",
        last_message_at=_now(),
        last_sender_role="bot",
        last_preview=WELCOME[:200],
    )
    db.add(session)
    db.flush()
    add_message(db, session, "bot", WELCOME)
    db.commit()
    db.refresh(session)
    return session


def get_or_create_open_session(db: Session, user_id: int) -> CsSession:
    close_idle_for_user(db, user_id)
    session = (
        db.query(CsSession)
        .filter(CsSession.user_id == user_id, CsSession.status != "closed")
        .order_by(CsSession.id.desc())
        .first()
    )
    if session:
        if getattr(session, "hidden_by_user", 0):
            session.hidden_by_user = 0
            db.commit()
        return session
    return create_session(db, user_id)


def serving_tip(admin: User) -> str:
    return f"当前客服 {admin.id} 正在为你服务"


def claim_session(db: Session, session: CsSession, admin: User) -> bool:
    """客服第一次进入进行中的会话时接入，并通知用户。"""
    if session.status != "human" or session.assigned_cs_id:
        return False
    session.assigned_cs_id = admin.id
    add_message(db, session, "system", serving_tip(admin), sender_id=admin.id)
    db.commit()
    db.refresh(session)
    return True


def serialize_message(m: CsMessage) -> dict:
    return {
        "id": m.id,
        "session_id": m.session_id,
        "sender_role": m.sender_role,
        "sender_id": m.sender_id,
        "content": m.content,
        "message_type": getattr(m, "message_type", "text"),
        "extra_data": getattr(m, "extra_data", ""),
        "created_at": _dt(m.created_at),
    }


def serialize_session(
    db: Session,
    session: CsSession,
    *,
    include_messages: bool = False,
    mark_read: str | None = None,
) -> dict:
    if mark_read == "user":
        session.user_unread = 0
        db.commit()
    elif mark_read == "cs":
        session.cs_unread = 0
        db.commit()

    user = session.user or db.get(User, session.user_id)
    data = {
        "id": session.id,
        "user_id": session.user_id,
        "username": user.username if user else "",
        "nickname": (user.nickname or user.username) if user else "",
        "status": session.status,
        "assigned_cs_id": session.assigned_cs_id,
        "last_message_at": _dt(session.last_message_at),
        "last_preview": session.last_preview or "",
        "last_sender_role": session.last_sender_role or "",
        "cs_unread": session.cs_unread or 0,
        "user_unread": session.user_unread or 0,
        "created_at": _dt(session.created_at),
        "closed_at": _dt(session.closed_at),
    }
    if include_messages:
        msgs = (
            db.query(CsMessage)
            .filter(CsMessage.session_id == session.id)
            .order_by(CsMessage.id.asc())
            .all()
        )
        data["messages"] = [serialize_message(m) for m in msgs]
    return data
