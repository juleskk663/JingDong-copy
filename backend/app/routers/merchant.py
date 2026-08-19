from datetime import datetime
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session, joinedload, selectinload

from app.database import get_db
from app.deps import ok, fail, require_role
from app.models import User, Merchant, Product, Order, OrderItem, Refund, MerchantSession, Activity, ActivityCoupon, ActivityEnrollment, ActivityEnrollmentProduct, ActivityEnrollmentCoupon, ActivityEnrollmentProductCoupon
from app.schemas import (
    MerchantProductIn,
    MerchantProductPatchIn,
    MerchantProfileOut,
    MerchantOrderOut,
    MerchantRefundOut,
    OrderItemOut,
    ProductOut,
    RefundRejectIn,
    ChatMessageIn,
    ActivityEnrollIn,
    ActivityEnrollItemIn,
)
from app.services import apply_refund_auto_approve
from app.services import merchant_chat as chat_svc
from app.services.activity import serialize_activity, serialize_enrollment, KIND_LABEL
from app.services.seckill import (
    biz_date as seckill_biz_date,
    dump_slots,
    expire_hot_enrollments,
    parse_slots,
)
from app.services.realtime import push_merchant

router = APIRouter(prefix="/merchant", tags=["商家后台"])


def get_current_merchant(
    user: User = Depends(require_role("merchant")),
    db: Session = Depends(get_db),
) -> Merchant:
    """商家身份依赖：JWT 角色须为 merchant，且存在商家档案。"""
    merchant = db.query(Merchant).filter(Merchant.user_id == user.id).first()
    if not merchant:
        raise HTTPException(status_code=404, detail=fail(404, "商家档案不存在"))
    if merchant.status != "active":
        raise HTTPException(status_code=403, detail=fail(403, "店铺已被禁用"))
    return merchant


def merchant_order_ids(db: Session, merchant_id: int):
    """包含本店商品的订单 id 子查询。

    注意：当前订单未按商家拆单，一个订单可能含多家商品（设计局限，
    已在 docs 中记录；真实京东按店铺拆单）。商家视角只展示本店 items。
    """
    return (
        db.query(OrderItem.order_id)
        .join(Product, Product.id == OrderItem.product_id)
        .filter(Product.merchant_id == merchant_id)
    )


def merchant_refund_ids(db: Session, merchant_id: int):
    """涉及本店商品的退款单 id 子查询（退款单 → 订单 → 明细 → 商品 → 商家）。"""
    return (
        db.query(Refund.id)
        .join(Order, Order.id == Refund.order_id)
        .join(OrderItem, OrderItem.order_id == Order.id)
        .join(Product, Product.id == OrderItem.product_id)
        .filter(Product.merchant_id == merchant_id)
    )


def own_order_or_404(db: Session, merchant: Merchant, order_id: int) -> Order:
    order = (
        db.query(Order)
        .options(joinedload(Order.items))
        .filter(Order.id == order_id, Order.id.in_(merchant_order_ids(db, merchant.id)))
        .first()
    )
    if not order:
        raise HTTPException(status_code=404, detail=fail(404, "订单不存在或不属于本店"))
    return order


def own_refund_or_404(db: Session, merchant: Merchant, refund_id: int) -> Refund:
    refund = (
        db.query(Refund)
        .filter(Refund.id == refund_id, Refund.id.in_(merchant_refund_ids(db, merchant.id)))
        .first()
    )
    if not refund:
        raise HTTPException(status_code=404, detail=fail(404, "退款单不存在或不属于本店"))
    return refund


def serialize_product(p: Product) -> dict:
    return ProductOut(
        id=p.id,
        merchant_id=p.merchant_id,
        category_id=p.category_id,
        title=p.title,
        desc=p.desc or "",
        price=p.price,
        original_price=p.original_price,
        stock=p.stock,
        cover_url=p.cover_url or "",
        status=p.status,
        sold=p.sold,
        shop_name=p.merchant.shop_name if p.merchant else "",
        province=p.province or "",
    ).model_dump(mode="json")


def serialize_order(db: Session, merchant: Merchant, order: Order) -> dict:
    buyer = db.get(User, order.user_id)
    own_items = [
        i for i in order.items if i.product_id in {
            pid for (pid,) in db.query(Product.id).filter(Product.merchant_id == merchant.id)
        }
    ]
    # 只展示本店商品明细，避免泄露其他商家信息
    items = own_items or list(order.items)
    return MerchantOrderOut(
        id=order.id,
        status=order.status,
        total_amount=order.total_amount,
        address=order.address,
        buyer_nickname=buyer.nickname if buyer else "",
        created_at=order.created_at,
        paid_at=order.paid_at,
        items=[
            OrderItemOut(
                id=i.id,
                product_id=i.product_id,
                product_title=i.product_title,
                price=i.price,
                quantity=i.quantity,
            )
            for i in items
        ],
    ).model_dump(mode="json")


def serialize_refund(db: Session, r: Refund) -> dict:
    buyer = db.get(User, r.user_id)
    order = db.get(Order, r.order_id)
    return MerchantRefundOut(
        id=r.id,
        order_id=r.order_id,
        status=r.status,
        reason=r.reason or "",
        reject_reason=r.reject_reason or "",
        return_tracking=r.return_tracking or "",
        buyer_nickname=buyer.nickname if buyer else "",
        order_amount=order.total_amount if order else 0,
        created_at=r.created_at,
        urged_at=r.urged_at,
    ).model_dump(mode="json")


# ---------- 店铺概览 ----------


@router.get("/profile")
def get_profile(
    merchant: Merchant = Depends(get_current_merchant),
    db: Session = Depends(get_db),
):
    apply_refund_auto_approve(db)
    product_count = db.query(Product).filter(Product.merchant_id == merchant.id).count()
    pending_ship_count = (
        db.query(Order)
        .filter(Order.id.in_(merchant_order_ids(db, merchant.id)), Order.status == "pending_ship")
        .count()
    )
    pending_refund_count = (
        db.query(Refund)
        .filter(Refund.id.in_(merchant_refund_ids(db, merchant.id)), Refund.status == "pending")
        .count()
    )
    return ok(
        MerchantProfileOut(
            shop_name=merchant.shop_name,
            product_count=product_count,
            pending_ship_count=pending_ship_count,
            pending_refund_count=pending_refund_count,
        ).model_dump(mode="json")
    )


# ---------- 商品管理 ----------


@router.get("/products")
def list_products(
    status: str | None = None,
    keyword: str | None = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=100),
    merchant: Merchant = Depends(get_current_merchant),
    db: Session = Depends(get_db),
):
    q = db.query(Product).filter(Product.merchant_id == merchant.id)
    if status:
        q = q.filter(Product.status == status)
    if keyword:
        q = q.filter(Product.title.like(f"%{keyword}%"))
    total = q.count()
    rows = (
        q.order_by(Product.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    return ok(
        {
            "items": [serialize_product(p) for p in rows],
            "total": total,
            "page": page,
            "page_size": page_size,
        }
    )


@router.post("/products")
def create_product(
    body: MerchantProductIn,
    merchant: Merchant = Depends(get_current_merchant),
    db: Session = Depends(get_db),
):
    product = Product(
        merchant_id=merchant.id,
        category_id=body.category_id,
        title=body.title,
        desc=body.desc or "",
        price=body.price,
        original_price=body.original_price,
        stock=body.stock,
        cover_url=body.cover_url or "",
        province=(body.province or "").strip(),
        status="on_sale",
        sold=0,
    )
    db.add(product)
    db.commit()
    db.refresh(product)
    return ok(serialize_product(product))


@router.patch("/products/{product_id}")
def update_product(
    product_id: int,
    body: MerchantProductPatchIn,
    merchant: Merchant = Depends(get_current_merchant),
    db: Session = Depends(get_db),
):
    product = (
        db.query(Product)
        .filter(Product.id == product_id, Product.merchant_id == merchant.id)
        .first()
    )
    if not product:
        raise HTTPException(status_code=404, detail=fail(404, "商品不存在或不属于本店"))

    data = body.model_dump(exclude_unset=True)
    if "status" in data and data["status"] not in ("on_sale", "off_sale"):
        raise HTTPException(status_code=400, detail=fail(400, "非法的商品状态"))
    if "province" in data and data["province"] is not None:
        data["province"] = str(data["province"]).strip()
    for key, value in data.items():
        setattr(product, key, value)
    db.commit()
    db.refresh(product)
    return ok(serialize_product(product))


# ---------- 订单发货 ----------


@router.get("/orders")
def list_orders(
    status: str | None = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=100),
    merchant: Merchant = Depends(get_current_merchant),
    db: Session = Depends(get_db),
):
    q = (
        db.query(Order)
        .options(joinedload(Order.items))
        .filter(Order.id.in_(merchant_order_ids(db, merchant.id)))
    )
    if status:
        q = q.filter(Order.status == status)
    total = q.count()
    rows = (
        q.order_by(Order.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    return ok(
        {
            "items": [serialize_order(db, merchant, o) for o in rows],
            "total": total,
            "page": page,
            "page_size": page_size,
        }
    )


@router.post("/orders/{order_id}/ship")
def ship_order(
    order_id: int,
    merchant: Merchant = Depends(get_current_merchant),
    db: Session = Depends(get_db),
):
    order = own_order_or_404(db, merchant, order_id)
    if order.status != "pending_ship":
        raise HTTPException(status_code=400, detail=fail(400, "订单当前状态不可发货"))
    order.status = "pending_receive"
    order.shipped_at = datetime.utcnow()
    db.commit()
    return ok(serialize_order(db, merchant, order))


# ---------- 退款审核 ----------


@router.get("/refunds")
def list_refunds(
    status: str | None = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=100),
    merchant: Merchant = Depends(get_current_merchant),
    db: Session = Depends(get_db),
):
    apply_refund_auto_approve(db)  # 惰性触发超时自动通过
    q = db.query(Refund).filter(Refund.id.in_(merchant_refund_ids(db, merchant.id)))
    if status:
        q = q.filter(Refund.status == status)
    total = q.count()
    rows = (
        # 催办优先（urged_at 非空排前），其次按申请时间正序（先申请先处理）
        q.order_by(Refund.urged_at.is_(None), Refund.created_at.asc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    return ok(
        {
            "items": [serialize_refund(db, r) for r in rows],
            "total": total,
            "page": page,
            "page_size": page_size,
        }
    )


@router.post("/refunds/{refund_id}/approve")
def approve_refund(
    refund_id: int,
    merchant: Merchant = Depends(get_current_merchant),
    db: Session = Depends(get_db),
):
    refund = own_refund_or_404(db, merchant, refund_id)
    if refund.status != "pending":
        raise HTTPException(status_code=400, detail=fail(400, "当前状态不可审核通过"))
    refund.status = "approved"
    db.commit()
    return ok(serialize_refund(db, refund), message="已同意退款，等待用户寄回商品")


@router.post("/refunds/{refund_id}/reject")
def reject_refund(
    refund_id: int,
    body: RefundRejectIn,
    merchant: Merchant = Depends(get_current_merchant),
    db: Session = Depends(get_db),
):
    refund = own_refund_or_404(db, merchant, refund_id)
    if refund.status != "pending":
        raise HTTPException(status_code=400, detail=fail(400, "当前状态不可拒绝"))
    refund.status = "rejected"
    refund.reject_reason = body.reason
    db.commit()
    return ok(serialize_refund(db, refund), message="已拒绝退款申请")


@router.post("/refunds/{refund_id}/confirm-return")
def confirm_return(
    refund_id: int,
    merchant: Merchant = Depends(get_current_merchant),
    db: Session = Depends(get_db),
):
    """商家确认收到寄回商品 → 退款完成，并回补本店商品库存。"""
    refund = own_refund_or_404(db, merchant, refund_id)
    if refund.status != "returning":
        raise HTTPException(status_code=400, detail=fail(400, "当前状态不可确认收货"))
    refund.status = "completed"

    # 库存回补：只回补订单明细中属于本店的商品（与"商家视角只展示本店明细"一致，
    # 跨店订单不动别家库存）。已售同步回退，max 防负数兜底（防御历史脏数据）。
    order = db.get(Order, refund.order_id)
    restored = 0
    if order:
        own_ids = {
            pid for (pid,) in db.query(Product.id).filter(Product.merchant_id == merchant.id)
        }
        for item in order.items:
            if item.product_id not in own_ids:
                continue
            product = db.get(Product, item.product_id)
            if not product:
                continue
            product.stock += item.quantity
            product.sold = max(product.sold - item.quantity, 0)
            restored += item.quantity
    db.commit()
    message = "退款完成"
    if restored:
        message += f"，已回补 {restored} 件库存"
    return ok(serialize_refund(db, refund), message=message)


@router.get("/chats")
def list_chats(
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=100),
    merchant: Merchant = Depends(get_current_merchant),
    db: Session = Depends(get_db),
):
    q = db.query(MerchantSession).filter(MerchantSession.merchant_id == merchant.id)
    total = q.count()
    rows = (
        q.order_by(MerchantSession.merchant_unread.desc(), MerchantSession.last_message_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    return ok(
        {
            "items": [chat_svc.serialize_session(db, s) for s in rows],
            "total": total,
            "page": page,
            "page_size": page_size,
        }
    )


def _own_chat(db: Session, merchant: Merchant, session_id: int) -> MerchantSession:
    session = (
        db.query(MerchantSession)
        .filter(MerchantSession.id == session_id, MerchantSession.merchant_id == merchant.id)
        .first()
    )
    if not session:
        raise HTTPException(status_code=404, detail=fail(404, "会话不存在"))
    return session


@router.get("/chats/{session_id}")
def get_chat(
    session_id: int,
    merchant: Merchant = Depends(get_current_merchant),
    db: Session = Depends(get_db),
):
    session = _own_chat(db, merchant, session_id)
    return ok(chat_svc.serialize_session(db, session, include_messages=True, mark_read="merchant"))


@router.post("/chats/{session_id}/messages")
def reply_chat(
    session_id: int,
    body: ChatMessageIn,
    merchant: Merchant = Depends(get_current_merchant),
    db: Session = Depends(get_db),
):
    session = _own_chat(db, merchant, session_id)
    chat_svc.add_message(
        db, session, "merchant", body.content.strip(), sender_id=merchant.user_id
    )
    db.commit()
    db.refresh(session)
    push_merchant(session, merchant.user_id)
    return ok(chat_svc.serialize_session(db, session, include_messages=True, mark_read="merchant"))


# ---------- 活动报名 ----------
def _merchant_enrollment_query(db: Session):
    return db.query(ActivityEnrollment).options(
        selectinload(ActivityEnrollment.merchant),
        selectinload(ActivityEnrollment.activity).selectinload(Activity.coupons),
        selectinload(ActivityEnrollment.products).selectinload(ActivityEnrollmentProduct.product),
        selectinload(ActivityEnrollment.coupons).selectinload(ActivityEnrollmentCoupon.coupon),
        selectinload(ActivityEnrollment.product_coupons),
    )


@router.get("/activities")
def merchant_activities(
    merchant: Merchant = Depends(get_current_merchant),
    db: Session = Depends(get_db),
):
    expire_hot_enrollments(db)
    db.commit()
    rows = (
        _merchant_enrollment_query(db)
        .filter(ActivityEnrollment.merchant_id == merchant.id)
        .order_by(ActivityEnrollment.id.desc())
        .all()
    )
    items = []
    for e in rows:
        data = serialize_enrollment(e)
        data["activity"] = serialize_activity(e.activity) if e.activity else None
        items.append(data)
    return ok(items)


@router.get("/activities/{activity_id}")
def merchant_activity_detail(
    activity_id: int,
    merchant: Merchant = Depends(get_current_merchant),
    db: Session = Depends(get_db),
):
    enrollment = (
        _merchant_enrollment_query(db)
        .filter(
            ActivityEnrollment.activity_id == activity_id,
            ActivityEnrollment.merchant_id == merchant.id,
        )
        .first()
    )
    if not enrollment:
        raise HTTPException(status_code=404, detail=fail(404, "尚未收到该活动邀请"))
    coupons = []
    if enrollment.activity:
        for c in sorted(enrollment.activity.coupons, key=lambda x: (x.sort, x.id)):
            coupons.append(
                {
                    "id": c.id,
                    "name": c.name,
                    "kind": c.kind,
                    "kind_label": KIND_LABEL.get(c.kind, c.name),
                    "min_amount": str(c.min_amount),
                    "discount_amount": str(c.discount_amount),
                    "coin_cost": c.coin_cost,
                }
            )
    return ok(
        {
            "activity": serialize_activity(enrollment.activity) if enrollment.activity else None,
            "enrollment": serialize_enrollment(enrollment),
            "coupons": coupons,
        }
    )


@router.put("/activities/{activity_id}/enroll")
def merchant_enroll_activity(
    activity_id: int,
    body: ActivityEnrollIn,
    merchant: Merchant = Depends(get_current_merchant),
    db: Session = Depends(get_db),
):
    enrollment = (
        db.query(ActivityEnrollment)
        .filter(
            ActivityEnrollment.activity_id == activity_id,
            ActivityEnrollment.merchant_id == merchant.id,
        )
        .first()
    )
    if not enrollment:
        raise HTTPException(status_code=403, detail=fail(403, "尚未收到该活动邀请"))

    expire_hot_enrollments(db)
    is_hot = bool(enrollment.activity and enrollment.activity.theme == "hot")

    items: list[tuple[int, list[int], dict]] = []
    if is_hot:
        source = body.items or []
        if not source and body.product_ids:
            source = [ActivityEnrollItemIn(product_id=pid) for pid in body.product_ids]
        for it in source:
            slots = parse_slots(it.slots)
            price = Decimal(it.seckill_price or 0)
            quota = int(it.quota or 0)
            if price <= 0 or quota < 1 or not slots:
                continue
            items.append(
                (
                    int(it.product_id),
                    list(dict.fromkeys(it.coupon_ids or [])),
                    {"seckill_price": price, "quota": quota, "slots": dump_slots(slots)},
                )
            )
        if not items:
            raise HTTPException(
                status_code=400, detail=fail(400, "请填写折后价、秒杀数量并选择场次")
            )
    elif body.items:
        for it in body.items:
            cids = list(dict.fromkeys(it.coupon_ids or []))
            if not cids:
                continue
            items.append((int(it.product_id), cids, {}))
    else:
        product_ids = list(dict.fromkeys(body.product_ids or []))
        coupon_ids = list(dict.fromkeys(body.coupon_ids or []))
        if product_ids and coupon_ids:
            items = [(pid, list(coupon_ids), {}) for pid in product_ids]

    if not items:
        raise HTTPException(status_code=400, detail=fail(400, "请为每个参与商品选择可用优惠券"))

    product_ids = [pid for pid, _, _ in items]
    coupon_ids = list(dict.fromkeys(cid for _, cids, _ in items for cid in cids))

    products = (
        db.query(Product)
        .filter(
            Product.id.in_(product_ids),
            Product.merchant_id == merchant.id,
            Product.status == "on_sale",
        )
        .all()
    )
    if len(products) != len(set(product_ids)):
        raise HTTPException(status_code=400, detail=fail(400, "只能选择本店已上架商品"))
    product_map = {p.id: p for p in products}

    if coupon_ids:
        coupons = (
            db.query(ActivityCoupon)
            .filter(ActivityCoupon.id.in_(coupon_ids), ActivityCoupon.activity_id == activity_id)
            .all()
        )
        if len(coupons) != len(set(coupon_ids)):
            raise HTTPException(status_code=400, detail=fail(400, "优惠券不属于该活动"))

    if is_hot:
        for pid, _, extra in items:
            origin = Decimal(product_map[pid].price)
            if extra["seckill_price"] >= origin:
                raise HTTPException(
                    status_code=400,
                    detail=fail(400, f"{product_map[pid].title} 折后价须低于原价"),
                )

    db.query(ActivityEnrollmentProduct).filter(
        ActivityEnrollmentProduct.enrollment_id == enrollment.id
    ).delete(synchronize_session=False)
    db.query(ActivityEnrollmentCoupon).filter(
        ActivityEnrollmentCoupon.enrollment_id == enrollment.id
    ).delete(synchronize_session=False)
    db.query(ActivityEnrollmentProductCoupon).filter(
        ActivityEnrollmentProductCoupon.enrollment_id == enrollment.id
    ).delete(synchronize_session=False)
    today = seckill_biz_date() if is_hot else ""
    for pid, cids, extra in items:
        db.add(
            ActivityEnrollmentProduct(
                enrollment_id=enrollment.id,
                product_id=pid,
                seckill_price=extra.get("seckill_price") or 0,
                quota=int(extra.get("quota") or 0),
                sold_qty=0,
                slots=extra.get("slots") or "",
                biz_date=today,
            )
        )
        for cid in cids:
            db.add(
                ActivityEnrollmentProductCoupon(
                    enrollment_id=enrollment.id,
                    product_id=pid,
                    coupon_id=cid,
                )
            )
    for cid in coupon_ids:
        db.add(ActivityEnrollmentCoupon(enrollment_id=enrollment.id, coupon_id=cid))

    enrollment.status = "pending"
    enrollment.submitted_at = datetime.utcnow()
    enrollment.reviewed_at = None
    enrollment.review_note = ""
    db.commit()
    enrollment = (
        _merchant_enrollment_query(db)
        .filter(ActivityEnrollment.id == enrollment.id)
        .first()
    )
    return ok(serialize_enrollment(enrollment), message="已提交，等待平台审核")


@router.post("/activities/{activity_id}/withdraw")
def merchant_withdraw_activity(
    activity_id: int,
    merchant: Merchant = Depends(get_current_merchant),
    db: Session = Depends(get_db),
):
    enrollment = (
        db.query(ActivityEnrollment)
        .filter(
            ActivityEnrollment.activity_id == activity_id,
            ActivityEnrollment.merchant_id == merchant.id,
        )
        .first()
    )
    if not enrollment:
        raise HTTPException(status_code=403, detail=fail(403, "尚未收到该活动邀请"))
    if enrollment.status != "approved":
        raise HTTPException(status_code=400, detail=fail(400, "仅审核通过后可中止参与"))

    db.query(ActivityEnrollmentProduct).filter(
        ActivityEnrollmentProduct.enrollment_id == enrollment.id
    ).delete(synchronize_session=False)
    db.query(ActivityEnrollmentCoupon).filter(
        ActivityEnrollmentCoupon.enrollment_id == enrollment.id
    ).delete(synchronize_session=False)
    db.query(ActivityEnrollmentProductCoupon).filter(
        ActivityEnrollmentProductCoupon.enrollment_id == enrollment.id
    ).delete(synchronize_session=False)
    enrollment.status = "withdrawn"
    enrollment.reviewed_at = datetime.utcnow()
    enrollment.review_note = "商家中止参与，商品已退出会场"
    db.commit()
    enrollment = (
        _merchant_enrollment_query(db)
        .filter(ActivityEnrollment.id == enrollment.id)
        .first()
    )
    return ok(serialize_enrollment(enrollment), message="已中止参与，需重新申报并经平台审核")
