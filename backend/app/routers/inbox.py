"""用户消息中心：商家会话 + 评价互动。"""
from sqlalchemy.orm import Session, joinedload
from fastapi import APIRouter, Depends, HTTPException, Query

from app.database import get_db
from app.deps import fail, get_current_user, ok
from app.models import (
    ActivityNotify,
    CsSession,
    Merchant,
    MerchantMessage,
    MerchantSession,
    ProductReview,
    ReviewComment,
    ReviewNotify,
    User,
)
from app.schemas import ChatMessageIn, ReviewCommentIn
from app.services import merchant_chat as chat_svc
from app.services.realtime import push_merchant
from app.services.reviews import add_review_comment
from app.services.activity import expire_stale_coupons, flush_coupon_expiry_reminders
from app.services.seckill import expire_hot_enrollments, flush_seckill_reminders

router = APIRouter(prefix="/inbox", tags=["消息中心"])


def _dt(v):
    return chat_svc._dt(v)


def _owned_chat(db: Session, user: User, session_id: int) -> MerchantSession:
    session = (
        db.query(MerchantSession)
        .filter(MerchantSession.id == session_id, MerchantSession.user_id == user.id)
        .first()
    )
    if not session:
        raise HTTPException(status_code=404, detail=fail(404, "会话不存在"))
    return session


def _flush_notifies(db: Session) -> None:
    expire_hot_enrollments(db)
    flush_seckill_reminders(db)
    expire_stale_coupons(db)
    flush_coupon_expiry_reminders(db)


@router.get("/unread")
def unread_count(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _flush_notifies(db)
    db.commit()
    chat = 0
    rows = (
        db.query(MerchantSession.user_unread)
        .filter(MerchantSession.user_id == user.id, MerchantSession.hidden_by_user == 0)
        .all()
    )
    chat += sum(int(r[0] or 0) for r in rows)
    official = (
        db.query(CsSession.user_unread)
        .filter(CsSession.user_id == user.id, CsSession.status != "closed")
        .all()
    )
    chat += sum(int(r[0] or 0) for r in official)
    interact = (
        db.query(ReviewNotify)
        .filter(
            ReviewNotify.user_id == user.id,
            ReviewNotify.hidden == 0,
            ReviewNotify.is_read == 0,
        )
        .count()
    )
    remind = (
        db.query(ActivityNotify)
        .filter(
            ActivityNotify.user_id == user.id,
            ActivityNotify.hidden == 0,
            ActivityNotify.is_read == 0,
        )
        .count()
    )
    return ok({"chat": chat, "interact": interact, "remind": remind, "total": chat + interact + remind})


@router.get("/conversations")
def list_conversations(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    items = []
    # 官方客服永远置顶：有进行中的优先，否则展示最近一条已结束会话。
    official = (
        db.query(CsSession)
        .filter(CsSession.user_id == user.id, CsSession.status != "closed")
        .order_by(CsSession.last_message_at.desc(), CsSession.id.desc())
        .first()
    )
    if not official:
        official = (
            db.query(CsSession)
            .filter(CsSession.user_id == user.id)
            .order_by(CsSession.last_message_at.desc(), CsSession.id.desc())
            .first()
        )
    if official:
        preview = official.last_preview or ""
        if official.status == "closed":
            preview = preview or "会话已结束，可开启新对话"
        items.append(
            {
                "type": "official",
                "id": official.id,
                "merchant_id": None,
                "pinned": True,
                "status": official.status,
                "title": "官方客服",
                "preview": preview,
                "unread": official.user_unread or 0,
                "last_message_at": _dt(official.last_message_at),
            }
        )
    else:
        items.append(
            {
                "type": "official",
                "id": None,
                "merchant_id": None,
                "pinned": True,
                "status": "none",
                "title": "官方客服",
                "preview": "有问题找官方客服",
                "unread": 0,
                "last_message_at": None,
            }
        )

    sessions = (
        db.query(MerchantSession)
        .options(joinedload(MerchantSession.merchant))
        .filter(MerchantSession.user_id == user.id, MerchantSession.hidden_by_user == 0)
        .order_by(MerchantSession.last_message_at.desc())
        .all()
    )
    for s in sessions:
        m = s.merchant
        items.append(
            {
                "type": "merchant",
                "id": s.id,
                "merchant_id": s.merchant_id,
                "pinned": False,
                "status": "open",
                "title": m.shop_name if m else "店铺客服",
                "preview": s.last_preview or "",
                "unread": s.user_unread or 0,
                "last_message_at": _dt(s.last_message_at),
            }
        )
    return ok({"items": items})


@router.delete("/conversations/{kind}/{item_id}")
def delete_conversation(
    kind: str,
    item_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if kind == "merchant":
        session = _owned_chat(db, user, item_id)
        db.query(MerchantMessage).filter(MerchantMessage.session_id == session.id).delete()
        db.delete(session)
        db.commit()
        return ok({"deleted": True})
    if kind == "official":
        session = (
            db.query(CsSession)
            .filter(CsSession.id == item_id, CsSession.user_id == user.id)
            .first()
        )
        if not session:
            raise HTTPException(status_code=404, detail=fail(404, "会话不存在"))
        session.hidden_by_user = 1
        session.user_unread = 0
        db.commit()
        return ok({"deleted": True})
    raise HTTPException(status_code=400, detail=fail(400, "无法删除该类型消息"))


@router.post("/chats/merchants/{merchant_id}")
def open_merchant_chat(
    merchant_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    merchant = db.get(Merchant, merchant_id)
    if not merchant or merchant.status != "active":
        raise HTTPException(status_code=404, detail=fail(404, "店铺不存在"))
    session = chat_svc.get_or_create_session(db, user.id, merchant_id)
    return ok(chat_svc.serialize_session(db, session, include_messages=True, mark_read="user"))


@router.get("/chats/{session_id}")
def get_merchant_chat(
    session_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    session = _owned_chat(db, user, session_id)
    session.hidden_by_user = 0
    db.commit()
    return ok(chat_svc.serialize_session(db, session, include_messages=True, mark_read="user"))


@router.post("/chats/{session_id}/messages")
def send_merchant_chat(
    session_id: int,
    body: ChatMessageIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    session = _owned_chat(db, user, session_id)
    session.hidden_by_user = 0
    merchant_user_id = session.merchant.user_id if session.merchant else None
    chat_svc.add_message(
        db, session, "user", body.content.strip(),
        sender_id=user.id,
        message_type=body.message_type,
        extra_data=body.extra_data
    )
    chat_svc.maybe_auto_reply(db, session, body.content.strip())
    db.commit()
    db.refresh(session)
    push_merchant(session, merchant_user_id)
    return ok(chat_svc.serialize_session(db, session, include_messages=True, mark_read="user"))


@router.get("/interactions")
def list_interactions(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=50),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = (
        db.query(ReviewNotify)
        .options(
            joinedload(ReviewNotify.actor),
            joinedload(ReviewNotify.review).joinedload(ProductReview.product),
        )
        .filter(ReviewNotify.user_id == user.id, ReviewNotify.hidden == 0)
    )
    total = q.count()
    rows = (
        q.order_by(ReviewNotify.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    items = []
    for n in rows:
        actor = n.actor
        review = n.review
        product = review.product if review else None
        items.append(
            {
                "id": n.id,
                "kind": n.kind,
                "preview": n.preview or "",
                "is_read": bool(n.is_read),
                "review_id": n.review_id,
                "comment_id": n.comment_id,
                "product_id": review.product_id if review else None,
                "product_title": product.title if product else "商品评价",
                "actor_nickname": (actor.nickname or actor.username) if actor else "用户",
                "actor_avatar": (actor.avatar or "") if actor else "",
                "created_at": _dt(n.created_at),
            }
        )
    return ok({"items": items, "total": total, "page": page, "page_size": page_size})


@router.post("/interactions/{notify_id}/read")
def read_interaction(
    notify_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    n = (
        db.query(ReviewNotify)
        .filter(ReviewNotify.id == notify_id, ReviewNotify.user_id == user.id)
        .first()
    )
    if not n:
        raise HTTPException(status_code=404, detail=fail(404, "通知不存在"))
    n.is_read = 1
    db.commit()
    return ok({"id": n.id, "is_read": True})


@router.delete("/interactions/{notify_id}")
def delete_interaction(
    notify_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    n = (
        db.query(ReviewNotify)
        .filter(ReviewNotify.id == notify_id, ReviewNotify.user_id == user.id)
        .first()
    )
    if not n:
        raise HTTPException(status_code=404, detail=fail(404, "通知不存在"))
    n.hidden = 1
    db.commit()
    return ok({"deleted": True})


@router.post("/interactions/{notify_id}/reply")
def reply_interaction(
    notify_id: int,
    body: ReviewCommentIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """从互动通知里回复别人给自己评价留下的评论。"""
    n = (
        db.query(ReviewNotify)
        .options(joinedload(ReviewNotify.review))
        .filter(ReviewNotify.id == notify_id, ReviewNotify.user_id == user.id)
        .first()
    )
    if not n or not n.review:
        raise HTTPException(status_code=404, detail=fail(404, "通知不存在"))
    if n.kind == "like":
        raise HTTPException(status_code=400, detail=fail(400, "点赞无需回复"))
    parent_id = n.comment_id
    if parent_id:
        parent = db.get(ReviewComment, parent_id)
        if not parent or parent.review_id != n.review_id:
            parent_id = None
    comment = add_review_comment(
        db,
        n.review,
        user,
        body.content.strip(),
        parent_id=parent_id,
    )
    n.is_read = 1
    db.commit()
    return ok({"id": comment.id, "content": comment.content})


@router.get("/reminders")
def list_reminders(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=50),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _flush_notifies(db)
    db.commit()
    q = db.query(ActivityNotify).filter(
        ActivityNotify.user_id == user.id, ActivityNotify.hidden == 0
    )
    total = q.count()
    rows = (
        q.order_by(ActivityNotify.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    items = [
        {
            "id": n.id,
            "kind": n.kind,
            "title": n.title,
            "preview": n.preview or "",
            "is_read": bool(n.is_read),
            "activity_id": n.activity_id,
            "product_id": n.product_id,
            "created_at": _dt(n.created_at),
        }
        for n in rows
    ]
    return ok({"items": items, "total": total, "page": page, "page_size": page_size})


@router.post("/reminders/{notify_id}/read")
def read_reminder(
    notify_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    n = (
        db.query(ActivityNotify)
        .filter(ActivityNotify.id == notify_id, ActivityNotify.user_id == user.id)
        .first()
    )
    if not n:
        raise HTTPException(status_code=404, detail=fail(404, "提醒不存在"))
    n.is_read = 1
    db.commit()
    return ok({"id": n.id, "is_read": True})


@router.delete("/reminders/{notify_id}")
def delete_reminder(
    notify_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    n = (
        db.query(ActivityNotify)
        .filter(ActivityNotify.id == notify_id, ActivityNotify.user_id == user.id)
        .first()
    )
    if not n:
        raise HTTPException(status_code=404, detail=fail(404, "提醒不存在"))
    n.hidden = 1
    db.commit()
    return ok({"deleted": True})
