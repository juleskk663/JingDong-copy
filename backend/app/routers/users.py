from datetime import datetime
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import ok, fail, get_current_user
from app.models import Refund, User, Order, UserCoupon, Product
from app.schemas import UserOut, UserUpdateIn, UserStatsOut
from app.services.activity import serialize_user_coupon, eligible_subtotal, expire_stale_coupons

router = APIRouter(prefix="/users", tags=["用户"])

PAID_STATUSES = ("pending_ship", "pending_receive", "completed")


def _user_dict(user: User) -> dict:
    if user.coins is None:
        user.coins = 0
    return UserOut.model_validate(user).model_dump(mode="json")


@router.get("/me")
def me(user: User = Depends(get_current_user)):
    return ok(_user_dict(user))


@router.patch("/me")
def update_me(
    body: UserUpdateIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if body.nickname is not None:
        user.nickname = body.nickname.strip() or user.username
    if body.avatar is not None:
        user.avatar = body.avatar.strip()
    if body.gender is not None:
        if body.gender not in ("male", "female", "secret"):
            raise HTTPException(status_code=400, detail=fail(400, "性别取值无效"))
        user.gender = body.gender
    if body.birthday is not None:
        user.birthday = body.birthday.strip()
    if body.email is not None:
        email = body.email.strip()
        if email:
            import re

            if not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", email):
                raise HTTPException(status_code=400, detail=fail(400, "邮箱格式不正确"))
            exists = (
                db.query(User)
                .filter(User.email == email, User.id != user.id)
                .first()
            )
            if exists:
                raise HTTPException(status_code=400, detail=fail(400, "邮箱已被注册"))
        user.email = email
    db.add(user)
    db.commit()
    db.refresh(user)
    return ok(_user_dict(user))


@router.get("/me/stats")
def my_stats(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    now = datetime.utcnow()
    month_start = datetime(now.year, now.month, 1)
    year_start = datetime(now.year, 1, 1)

    refund_exclude_statuses = ["approved", "returning", "arbitrating", "completed"]
    refunded_order_ids = (
        db.query(Refund.order_id)
        .filter(Refund.user_id == user.id, Refund.status.in_(refund_exclude_statuses))
        .subquery()
    )

    def sum_amount(since: datetime) -> Decimal:
        # 统计“净消费”：如果订单产生了退款且退款未被驳回（rejected / closed），
        # 则不计入消费金额；否则会把“已退款/退款中”的订单金额也加进来。
        val = (
            db.query(func.coalesce(func.sum(Order.total_amount), 0))
            .filter(
                Order.user_id == user.id,
                Order.status.in_(PAID_STATUSES),
                func.coalesce(Order.paid_at, Order.created_at) >= since,
            )
            .filter(~Order.id.in_(refunded_order_ids))
            .scalar()
        )
        return Decimal(str(val or 0))

    order_count = (
        db.query(func.count(Order.id))
        .filter(Order.user_id == user.id, Order.status.in_(PAID_STATUSES))
        .filter(
            ~Order.id.in_(refunded_order_ids)
        )
        .scalar()
        or 0
    )
    created = user.created_at or now
    joined_days = max((now - created).days, 0)
    data = UserStatsOut(
        month_amount=sum_amount(month_start),
        year_amount=sum_amount(year_start),
        joined_days=joined_days,
        order_count=int(order_count),
    )
    return ok(data.model_dump(mode="json"))


@router.get("/me/coupons")
def my_coupons(
    status: str | None = None,
    product_ids: str | None = None,
    quantities: str | None = None,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    expire_stale_coupons(db, user.id)
    db.commit()
    q = db.query(UserCoupon).filter(UserCoupon.user_id == user.id)
    if status in ("unused", "used", "expired"):
        q = q.filter(UserCoupon.status == status)
    rows = q.order_by(UserCoupon.id.desc()).all()

    lines: list[tuple[Product, int]] = []
    pids = [int(x) for x in (product_ids or "").split(",") if x.strip().isdigit()]
    qtys_raw = [x.strip() for x in (quantities or "").split(",") if x.strip()]
    if pids:
        products = {p.id: p for p in db.query(Product).filter(Product.id.in_(pids)).all()}
        for i, pid in enumerate(pids):
            p = products.get(pid)
            if not p:
                continue
            qty = 1
            if i < len(qtys_raw) and qtys_raw[i].isdigit():
                qty = max(1, int(qtys_raw[i]))
            lines.append((p, qty))

    items = []
    for r in rows:
        data = serialize_user_coupon(r)
        if lines:
            eligible = eligible_subtotal(db, r, lines)
            data["eligible_amount"] = str(eligible)
            data["usable"] = (
                r.status == "unused"
                and eligible > 0
                and eligible >= Decimal(r.min_amount)
                and (data.get("remaining_seconds") is None or data["remaining_seconds"] > 0)
            )
        items.append(data)
    return ok(items)
