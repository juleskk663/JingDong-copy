from datetime import datetime
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import ok, fail, get_current_user
from app.models import User, Order
from app.schemas import UserOut, UserUpdateIn, UserStatsOut

router = APIRouter(prefix="/users", tags=["用户"])

PAID_STATUSES = ("pending_ship", "pending_receive", "completed")


def _user_dict(user: User) -> dict:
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

    def sum_amount(since: datetime) -> Decimal:
        val = (
            db.query(func.coalesce(func.sum(Order.total_amount), 0))
            .filter(
                Order.user_id == user.id,
                Order.status.in_(PAID_STATUSES),
                func.coalesce(Order.paid_at, Order.created_at) >= since,
            )
            .scalar()
        )
        return Decimal(str(val or 0))

    order_count = (
        db.query(func.count(Order.id))
        .filter(Order.user_id == user.id, Order.status.in_(PAID_STATUSES))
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
