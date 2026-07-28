from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import ok, fail, get_current_user
from app.models import User, Order, Refund
from app.schemas import RefundCreateIn, RefundOut, RefundReturnIn
from app.services import apply_refund_auto_approve

router = APIRouter(prefix="/refunds", tags=["退款"])


def serialize_refund(r: Refund) -> dict:
    return RefundOut(
        id=r.id,
        order_id=r.order_id,
        status=r.status,
        reason=r.reason or "",
        reject_reason=r.reject_reason or "",
        return_tracking=r.return_tracking or "",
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
    apply_refund_auto_approve(db)  # 惰性触发超时自动通过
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


@router.post("/{refund_id}/return")
def return_refund(
    refund_id: int,
    body: RefundReturnIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """用户寄回商品：approved → returning，填写物流单号。"""
    refund = db.query(Refund).filter(Refund.id == refund_id, Refund.user_id == user.id).first()
    if not refund:
        raise HTTPException(status_code=404, detail=fail(404, "退款单不存在"))
    if refund.status != "approved":
        raise HTTPException(status_code=400, detail=fail(400, "当前状态不可寄回"))
    refund.status = "returning"
    refund.return_tracking = body.tracking
    db.commit()
    db.refresh(refund)
    return ok(serialize_refund(refund), message="已寄回，等待商家确认收货")


@router.post("/{refund_id}/arbitrate")
def arbitrate_refund(
    refund_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """用户申请客服介入：rejected → arbitrating，等待平台客服裁决（C 角色）。"""
    refund = db.query(Refund).filter(Refund.id == refund_id, Refund.user_id == user.id).first()
    if not refund:
        raise HTTPException(status_code=404, detail=fail(404, "退款单不存在"))
    if refund.status != "rejected":
        raise HTTPException(status_code=400, detail=fail(400, "仅被拒绝的退款可申请客服介入"))
    refund.status = "arbitrating"
    db.commit()
    db.refresh(refund)
    return ok(serialize_refund(refund), message="已申请客服介入，请等待平台处理")
