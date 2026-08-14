import json
from datetime import datetime

from sqlalchemy.orm import Session, joinedload

from app.models import (
    ProductReview,
    ReviewAppend,
    ReviewComment,
    ReviewLike,
    ReviewNotify,
    User,
)
from app.schemas import ReviewAppendOut, ReviewCommentOut, ReviewOut


def _now() -> datetime:
    return datetime.utcnow()


def actor_name(user: User | None) -> str:
    if not user:
        return "用户"
    return user.nickname or user.username


def add_notify(
    db: Session,
    *,
    user_id: int,
    actor_id: int,
    review_id: int,
    kind: str,
    preview: str,
    comment_id: int | None = None,
) -> None:
    if user_id == actor_id:
        return
    db.add(
        ReviewNotify(
            user_id=user_id,
            actor_id=actor_id,
            review_id=review_id,
            kind=kind,
            comment_id=comment_id,
            preview=(preview or "")[:200],
            is_read=0,
            hidden=0,
            created_at=_now(),
        )
    )


def add_review_comment(
    db: Session,
    review: ProductReview,
    user: User,
    content: str,
    parent_id: int | None = None,
) -> ReviewComment:
    parent = None
    if parent_id:
        parent = (
            db.query(ReviewComment)
            .filter(ReviewComment.id == parent_id, ReviewComment.review_id == review.id)
            .first()
        )
        if not parent:
            parent_id = None
    comment = ReviewComment(
        review_id=review.id,
        user_id=user.id,
        parent_id=parent_id,
        content=content,
        created_at=_now(),
    )
    db.add(comment)
    db.flush()
    preview = content[:80]
    add_notify(
        db,
        user_id=review.user_id,
        actor_id=user.id,
        review_id=review.id,
        kind="reply" if parent else "comment",
        preview=preview,
        comment_id=comment.id,
    )
    if parent and parent.user_id != review.user_id:
        add_notify(
            db,
            user_id=parent.user_id,
            actor_id=user.id,
            review_id=review.id,
            kind="reply",
            preview=preview,
            comment_id=comment.id,
        )
    return comment


def serialize_comment(c: ReviewComment, parent_map: dict[int, ReviewComment]) -> dict:
    u = c.user
    reply_to = ""
    if c.parent_id and c.parent_id in parent_map:
        pu = parent_map[c.parent_id].user
        reply_to = actor_name(pu)
    return ReviewCommentOut(
        id=c.id,
        user_id=c.user_id,
        nickname=actor_name(u),
        avatar=(u.avatar or "") if u else "",
        content=c.content or "",
        parent_id=c.parent_id,
        reply_to=reply_to,
        created_at=c.created_at,
    ).model_dump(mode="json")


def serialize_review(r: ProductReview, db: Session | None = None, me: User | None = None) -> dict:
    anonymous = bool(getattr(r, "is_anonymous", 0))
    nickname = "匿名用户"
    avatar = ""
    if not anonymous and r.user:
        nickname = r.user.nickname or r.user.username
        avatar = r.user.avatar or "preset:0"
    like_count = 0
    liked = False
    comments_out = []
    append_out = None
    if db is not None:
        likes = db.query(ReviewLike).filter(ReviewLike.review_id == r.id).all()
        like_count = len(likes)
        liked = bool(me and any(x.user_id == me.id for x in likes))
        comments = (
            db.query(ReviewComment)
            .options(joinedload(ReviewComment.user))
            .filter(ReviewComment.review_id == r.id)
            .order_by(ReviewComment.id.asc())
            .all()
        )
        parent_map = {c.id: c for c in comments}
        comments_out = [serialize_comment(c, parent_map) for c in comments]
        append = db.query(ReviewAppend).filter(ReviewAppend.review_id == r.id).first()
        if append:
            try:
                images = json.loads(append.images or "[]")
            except json.JSONDecodeError:
                images = []
            if not isinstance(images, list):
                images = []
            append_out = ReviewAppendOut(
                content=append.content or "",
                images=[str(x) for x in images if x],
                created_at=append.created_at,
            )
    return ReviewOut(
        id=r.id,
        product_id=r.product_id,
        merchant_id=r.merchant_id,
        level=r.level,
        content=r.content or "",
        score_overall=r.score_overall,
        score_logistics=r.score_logistics,
        score_aftersale=r.score_aftersale,
        score_consult=r.score_consult,
        is_anonymous=anonymous,
        nickname=nickname,
        avatar=avatar,
        created_at=r.created_at,
        like_count=like_count,
        liked=liked,
        comments=comments_out,
        append=append_out,
    ).model_dump(mode="json")
