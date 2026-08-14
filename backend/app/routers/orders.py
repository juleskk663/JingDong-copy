from datetime import datetime
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import and_, exists
from sqlalchemy.orm import Session, joinedload, selectinload

from app.database import get_db
from app.deps import ok, fail, get_current_user
from app.models import User, Order, OrderItem, Product, CartItem, ProductReview, Refund, ReviewAppend
from app.schemas import OrderCreateIn, OrderOut, OrderItemOut

router = APIRouter(prefix="/orders", tags=["订单"])

REVIEWABLE_STATUSES = ("pending_receive", "completed")


def _reviewed_product_ids(db: Session, user_id: int) -> set[int]:
    rows = db.query(ProductReview.product_id).filter(ProductReview.user_id == user_id).all()
    return {r[0] for r in rows}


def _review_meta(db: Session, user_id: int) -> tuple[dict[int, int], set[int]]:
    rows = db.query(ProductReview).filter(ProductReview.user_id == user_id).all()
    reviewed = {r.product_id: r.id for r in rows}
    appended: set[int] = set()
    if reviewed:
        appended = {
            x[0]
            for x in db.query(ReviewAppend.review_id)
            .filter(ReviewAppend.review_id.in_(list(reviewed.values())))
            .all()
        }
    return reviewed, appended


def _latest_refund(order: Order) -> Refund | None:
    refunds = list(order.refunds or [])
    if not refunds:
        return None
    return max(refunds, key=lambda r: r.id)


def serialize_order(
    order: Order,
    reviewed_pids: set[int] | dict[int, int] | None = None,
    appended_ids: set[int] | None = None,
) -> dict:
    reviewed_map: dict[int, int] = {}
    if isinstance(reviewed_pids, dict):
        reviewed_map = reviewed_pids
    elif reviewed_pids:
        reviewed_map = {pid: 0 for pid in reviewed_pids}
    appended_ids = appended_ids if appended_ids is not None else set()
    can_review_order = order.status in REVIEWABLE_STATUSES
    items = []
    has_unreviewed = False
    for i in order.items:
        reviewed = i.product_id in reviewed_map
        review_id = reviewed_map.get(i.product_id) or None
        if can_review_order and not reviewed:
            has_unreviewed = True
        items.append(
            OrderItemOut(
                id=i.id,
                product_id=i.product_id,
                product_title=i.product_title,
                price=i.price,
                quantity=i.quantity,
                reviewed=reviewed,
                review_id=review_id if reviewed else None,
                appended=bool(review_id and review_id in appended_ids),
            )
        )
    refund = _latest_refund(order)
    return OrderOut(
        id=order.id,
        status=order.status,
        total_amount=order.total_amount,
        address=order.address,
        created_at=order.created_at,
        paid_at=order.paid_at,
        items=items,
        has_unreviewed=has_unreviewed,
        refund_status=refund.status if refund else None,
        refund_id=refund.id if refund else None,
    ).model_dump(mode="json")


@router.post("")
def create_order(
    body: OrderCreateIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    lines: list[tuple[Product, int]] = []

    if body.cart_ids:
        cart_items = (
            db.query(CartItem)
            .options(joinedload(CartItem.product))
            .filter(CartItem.user_id == user.id, CartItem.id.in_(body.cart_ids))
            .all()
        )
        if not cart_items:
            raise HTTPException(status_code=400, detail=fail(400, "购物车为空"))
        for ci in cart_items:
            if not ci.product or ci.product.status != "on_sale":
                raise HTTPException(status_code=400, detail=fail(400, "商品不可购买"))
            lines.append((ci.product, ci.quantity))
    elif body.items:
        for row in body.items:
            pid = int(row.get("product_id", 0))
            qty = int(row.get("quantity", 1))
            product = db.get(Product, pid)
            if not product or product.status != "on_sale":
                raise HTTPException(status_code=400, detail=fail(400, f"商品 {pid} 不可购买"))
            if qty < 1:
                raise HTTPException(status_code=400, detail=fail(400, "数量无效"))
            lines.append((product, qty))
    else:
        raise HTTPException(status_code=400, detail=fail(400, "请选择商品"))

    total = Decimal("0")
    for product, qty in lines:
        if product.stock < qty:
            raise HTTPException(status_code=400, detail=fail(400, f"{product.title} 库存不足"))
        total += Decimal(product.price) * qty

    order = Order(
        user_id=user.id,
        status="pending_pay",
        total_amount=total,
        address=body.address or "默认地址",
    )
    db.add(order)
    db.flush()

    for product, qty in lines:
        db.add(
            OrderItem(
                order_id=order.id,
                product_id=product.id,
                product_title=product.title,
                price=product.price,
                quantity=qty,
            )
        )
        product.stock -= qty
        product.sold += qty

    if body.cart_ids:
        db.query(CartItem).filter(
            CartItem.user_id == user.id, CartItem.id.in_(body.cart_ids)
        ).delete(synchronize_session=False)

    db.commit()
    order = (
        db.query(Order)
        .options(joinedload(Order.items), selectinload(Order.refunds))
        .filter(Order.id == order.id)
        .first()
    )
    return ok(serialize_order(order, *_review_meta(db, user.id)))


@router.get("")
def list_orders(
    status: str | None = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = (
        db.query(Order)
        .options(joinedload(Order.items), selectinload(Order.refunds))
        .filter(Order.user_id == user.id)
    )
    if status == "unreviewed":
        reviewed_subq = db.query(ProductReview.product_id).filter(
            ProductReview.user_id == user.id
        )
        q = q.filter(Order.status.in_(REVIEWABLE_STATUSES)).filter(
            exists().where(
                and_(
                    OrderItem.order_id == Order.id,
                    OrderItem.product_id.notin_(reviewed_subq),
                )
            )
        )
    elif status in ("refund", "refunding"):
        # 待退款 / 退款中 / 已退款 都出现在「退款/售后」
        q = q.filter(exists().where(Refund.order_id == Order.id))
    elif status:
        q = q.filter(Order.status == status)
    total = q.count()
    rows = (
        q.order_by(Order.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    reviewed_map, appended_ids = _review_meta(db, user.id)
    return ok(
        {
            "items": [serialize_order(o, reviewed_map, appended_ids) for o in rows],
            "total": total,
            "page": page,
            "page_size": page_size,
        }
    )


@router.get("/{order_id}")
def get_order(
    order_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    order = (
        db.query(Order)
        .options(joinedload(Order.items), selectinload(Order.refunds))
        .filter(Order.id == order_id, Order.user_id == user.id)
        .first()
    )
    if not order:
        raise HTTPException(status_code=404, detail=fail(404, "订单不存在"))
    return ok(serialize_order(order, *_review_meta(db, user.id)))


@router.post("/{order_id}/pay")
def pay_order(
    order_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    order = db.query(Order).filter(Order.id == order_id, Order.user_id == user.id).first()
    if not order:
        raise HTTPException(status_code=404, detail=fail(404, "订单不存在"))
    if order.status != "pending_pay":
        raise HTTPException(status_code=400, detail=fail(400, "订单状态不可支付"))
    # 严格状态机：支付后进入待发货，由商家在商家后台发货后进入待收货
    order.status = "pending_ship"
    order.paid_at = datetime.utcnow()
    db.commit()
    order = (
        db.query(Order)
        .options(joinedload(Order.items), selectinload(Order.refunds))
        .filter(Order.id == order_id)
        .first()
    )
    return ok(serialize_order(order, *_review_meta(db, user.id)))


@router.post("/{order_id}/confirm")
def confirm_order(
    order_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    order = db.query(Order).filter(Order.id == order_id, Order.user_id == user.id).first()
    if not order:
        raise HTTPException(status_code=404, detail=fail(404, "订单不存在"))
    if order.status != "pending_receive":
        raise HTTPException(status_code=400, detail=fail(400, "订单状态不可确认收货"))
    order.status = "completed"
    order.completed_at = datetime.utcnow()
    db.commit()
    order = (
        db.query(Order)
        .options(joinedload(Order.items), selectinload(Order.refunds))
        .filter(Order.id == order_id)
        .first()
    )
    return ok(serialize_order(order, *_review_meta(db, user.id)))
