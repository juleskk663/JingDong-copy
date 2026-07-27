from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import ok, fail, get_current_user
from app.models import User, Order, Refund
from app.schemas import RefundCreateIn, RefundOut

router = APIRouter(prefix="/refunds", tags=["退款"])


def serialize_refund(r: Refund) -> dict:
    return RefundOut(
        id=r.id,
        order_id=r.order_id,
        status=r.status,
        reason=r.reason or "",
        created_at=r.created_at,
        urged_at=r.urged_at,
    ).model_dump(mode="json")


@router.post("")
def create_refund(
    body: RefundCreateIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    order = db.query(Order).filter(Order.id == body.order_id, Order.user_id == user.id).first()
    if not order:
        raise HTTPException(status_code=404, detail=fail(404, "订单不存在"))
    if order.status not in ("pending_receive", "completed", "pending_ship"):
        raise HTTPException(status_code=400, detail=fail(400, "当前订单状态不可退款"))
    exists = (
        db.query(Refund)
        .filter(
            Refund.order_id == order.id,
            Refund.status.in_(["pending", "approved", "returning", "arbitrating"]),
        )
        .first()
    )
    if exists:
        raise HTTPException(status_code=400, detail=fail(400, "已有进行中的退款"))
    refund = Refund(
        order_id=order.id,
        user_id=user.id,
        status="pending",
        reason=body.reason or "",
    )
    db.add(refund)
    db.commit()
    db.refresh(refund)
    return ok(serialize_refund(refund))


@router.get("")
def list_refunds(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = db.query(Refund).filter(Refund.user_id == user.id)
    total = q.count()
    rows = (
        q.order_by(Refund.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    return ok(
        {
            "items": [serialize_refund(r) for r in rows],
            "total": total,
            "page": page,
            "page_size": page_size,
        }
    )


@router.post("/{refund_id}/urge")
def urge_refund(
    refund_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    refund = db.query(Refund).filter(Refund.id == refund_id, Refund.user_id == user.id).first()
    if not refund:
        raise HTTPException(status_code=404, detail=fail(404, "退款单不存在"))
    if refund.status != "pending":
        raise HTTPException(status_code=400, detail=fail(400, "当前状态不可催办"))
    refund.urged_at = datetime.utcnow()
    db.commit()
    db.refresh(refund)
    return ok(serialize_refund(refund))
