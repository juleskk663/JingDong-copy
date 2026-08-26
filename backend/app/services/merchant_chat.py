from datetime import datetime

from sqlalchemy.orm import Session

from app.models import Merchant, MerchantMessage, MerchantSession, User

WELCOME = "您好，店铺客服很高兴为您服务！欢迎光临本店。"
DEFAULT_REPLY = "已收到您的咨询，商家看到后会尽快回复。您也可以点选下方常见问题。"

FAQS = [
    {
        "q": "发什么快递？",
        "a": "本店默认由合作快递发出，具体承运商以发货信息为准。",
        "keys": ("快递", "物流公司", "顺丰", "圆通", "中通"),
    },
    {
        "q": "是否开发票？",
        "a": "支持开具电子发票，请在咨询时提供抬头与税号（演示环境）。",
        "keys": ("发票", "抬头", "税号"),
    },
    {
        "q": "一般多久可以收到货？",
        "a": "付款后一般 1～3 天发货，物流时效因地区而异，请以物流跟踪为准。",
        "keys": ("多久", "几天", "收到货", "到货", "时效"),
    },
]


def _now() -> datetime:
    return datetime.utcnow()


def _dt(v: datetime | None) -> str | None:
    if not v:
        return None
    return v.strftime("%Y-%m-%d %H:%M:%S")


def match_faq(content: str) -> str | None:
    text = (content or "").strip()
    if not text:
        return None
    for item in FAQS:
        if text == item["q"] or any(k in text for k in item["keys"]):
            return item["a"]
    return None


def add_message(
    db: Session,
    session: MerchantSession,
    sender_role: str,
    content: str,
    sender_id: int | None = None,
    message_type: str = "text",
    extra_data: str = "",
) -> MerchantMessage:
    msg = MerchantMessage(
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
    # 订单卡片显示为 [订单咨询]
    if message_type == "order_card":
        session.last_preview = "[订单咨询]"
    else:
        session.last_preview = (content or "")[:200]
    session.last_sender_role = sender_role
    if sender_role == "user":
        session.merchant_unread = (session.merchant_unread or 0) + 1
        session.user_unread = 0
        session.hidden_by_user = 0
    else:
        session.user_unread = (session.user_unread or 0) + 1
        if sender_role == "merchant":
            session.merchant_unread = 0
    return msg


def has_merchant_reply(db: Session, session: MerchantSession) -> bool:
    return (
        db.query(MerchantMessage.id)
        .filter(
            MerchantMessage.session_id == session.id,
            MerchantMessage.sender_role == "merchant",
        )
        .first()
        is not None
    )


def maybe_auto_reply(db: Session, session: MerchantSession, user_text: str) -> None:
    faq = match_faq(user_text)
    if faq:
        add_message(db, session, "bot", faq)
        return
    if not has_merchant_reply(db, session):
        add_message(db, session, "bot", DEFAULT_REPLY)


def get_or_create_session(db: Session, user_id: int, merchant_id: int) -> MerchantSession:
    session = (
        db.query(MerchantSession)
        .filter(
            MerchantSession.user_id == user_id,
            MerchantSession.merchant_id == merchant_id,
        )
        .first()
    )
    if session:
        if session.hidden_by_user:
            session.hidden_by_user = 0
            db.commit()
            db.refresh(session)
        return session

    session = MerchantSession(
        user_id=user_id,
        merchant_id=merchant_id,
        last_message_at=_now(),
        last_sender_role="bot",
        last_preview=WELCOME[:200],
        hidden_by_user=0,
    )
    db.add(session)
    db.flush()
    add_message(db, session, "bot", WELCOME)
    db.commit()
    db.refresh(session)
    return session


def serialize_message(m: MerchantMessage) -> dict:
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
    session: MerchantSession,
    *,
    include_messages: bool = False,
    mark_read: str | None = None,
) -> dict:
    if mark_read == "user":
        session.user_unread = 0
        db.commit()
    elif mark_read == "merchant":
        session.merchant_unread = 0
        db.commit()

    merchant = session.merchant or db.get(Merchant, session.merchant_id)
    user = session.user or db.get(User, session.user_id)
    data = {
        "id": session.id,
        "type": "merchant",
        "user_id": session.user_id,
        "merchant_id": session.merchant_id,
        "shop_name": merchant.shop_name if merchant else "店铺客服",
        "username": user.username if user else "",
        "nickname": (user.nickname or user.username) if user else "",
        "last_message_at": _dt(session.last_message_at),
        "last_preview": session.last_preview or "",
        "last_sender_role": session.last_sender_role or "",
        "merchant_unread": session.merchant_unread or 0,
        "user_unread": session.user_unread or 0,
        "created_at": _dt(session.created_at),
        "faqs": [{"q": x["q"], "a": x["a"]} for x in FAQS],
    }
    if include_messages:
        msgs = (
            db.query(MerchantMessage)
            .filter(MerchantMessage.session_id == session.id)
            .order_by(MerchantMessage.id.asc())
            .all()
        )
        data["messages"] = [serialize_message(m) for m in msgs]
    return data
