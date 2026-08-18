from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session, selectinload

from app.database import get_db
from app.deps import fail, get_current_user, get_current_user_optional, ok
from app.models import Activity, User
from app.schemas import SeckillRemindIn
from app.services.activity import (
    claim_coupon,
    claim_newcomer_stage1,
    checkin_state,
    do_checkin,
    hour_key,
    next_hour_iso,
    recommend_products,
    serialize_activity,
    serialize_coupon,
    serialize_newcomer_state,
)
from app.services.seckill import (
    expire_hot_enrollments,
    flush_seckill_reminders,
    list_seckill_products,
    session_state,
    subscribe_seckill,
)

router = APIRouter(prefix="/activities", tags=["活动"])


def _get_online(db: Session, activity_id: int) -> Activity:
    activity = (
        db.query(Activity)
        .options(selectinload(Activity.coupons))
        .filter(Activity.id == activity_id, Activity.status == "online")
        .first()
    )
    if not activity:
        raise HTTPException(status_code=404, detail=fail(404, "活动不存在"))
    return activity


@router.get("")
def list_activities(db: Session = Depends(get_db)):
    rows = (
        db.query(Activity)
        .filter(Activity.status == "online")
        .order_by(Activity.sort.asc(), Activity.id.asc())
        .all()
    )
    return ok([serialize_activity(a) for a in rows])


@router.get("/{activity_id}")
def activity_detail(
    activity_id: int,
    keyword: str | None = None,
    user: User | None = Depends(get_current_user_optional),
    db: Session = Depends(get_db),
):
    activity = _get_online(db, activity_id)
    if activity.theme == "hot":
        expire_hot_enrollments(db)
        if user:
            flush_seckill_reminders(db)
        products = list_seckill_products(
            db, activity, keyword=keyword, user_id=user.id if user else None
        )
        db.commit()
        return ok(
            {
                **serialize_activity(activity),
                "coins": int(user.coins or 0) if user else 0,
                "logged_in": bool(user),
                "seckill": session_state(),
                "products": products,
                "coupons": [],
            }
        )
    hk = hour_key()
    coupons = sorted(activity.coupons, key=lambda c: (c.sort, c.id))
    state = checkin_state(db, user)
    newcomer = None
    if activity.theme == "newuser":
        newcomer = serialize_newcomer_state(db, user, activity)
        db.commit()
    visible_coupons = coupons
    if activity.theme == "newuser":
        visible_coupons = [c for c in coupons if int(c.stage or 0) == 0]
    return ok(
        {
            **serialize_activity(activity),
            "coins": int(user.coins or 0) if user else 0,
            "logged_in": bool(user),
            **state,
            "hour_key": hk,
            "next_refresh_at": next_hour_iso(),
            "coupons": [serialize_coupon(db, c, user, hk) for c in visible_coupons],
            "products": recommend_products(db, activity, keyword=keyword, limit=20),
            "newcomer": newcomer,
        }
    )


@router.post("/{activity_id}/checkin")
def activity_checkin(
    activity_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _get_online(db, activity_id)
    data = do_checkin(db, user)
    return ok(data, message=f"签到成功，金币+{data['gained']}")


@router.post("/{activity_id}/coupons/{coupon_id}/claim")
def activity_claim(
    activity_id: int,
    coupon_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _get_online(db, activity_id)
    return ok(claim_coupon(db, user, activity_id, coupon_id), message="抢券成功")


@router.post("/{activity_id}/newcomer/claim")
def activity_newcomer_claim(
    activity_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    activity = _get_online(db, activity_id)
    data = claim_newcomer_stage1(db, user, activity)
    db.commit()
    return ok(data, message="已领取新人券，24小时内有效")


@router.get("/{activity_id}/products")
def activity_products(
    activity_id: int,
    keyword: str | None = None,
    slot: str | None = None,
    page_size: int = Query(20, ge=1, le=50),
    user: User | None = Depends(get_current_user_optional),
    db: Session = Depends(get_db),
):
    activity = _get_online(db, activity_id)
    if activity.theme == "hot":
        expire_hot_enrollments(db)
        if user:
            flush_seckill_reminders(db)
        items = list_seckill_products(
            db,
            activity,
            slot=slot,
            keyword=keyword,
            user_id=user.id if user else None,
            limit=page_size,
        )
        db.commit()
        return ok({"items": items, "seckill": session_state()})
    return ok({"items": recommend_products(db, activity, keyword=keyword, limit=page_size)})


@router.post("/{activity_id}/remind")
def activity_remind(
    activity_id: int,
    body: SeckillRemindIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    activity = _get_online(db, activity_id)
    if activity.theme != "hot":
        raise HTTPException(status_code=400, detail=fail(400, "仅限时秒杀可预约"))
    expire_hot_enrollments(db)
    data = subscribe_seckill(db, user.id, activity.id, body.product_id, body.slot)
    db.commit()
    return ok(data, message="已预约开抢提醒")


# ---------- 平台侧活动管理 ----------
from datetime import datetime as _dt
from decimal import Decimal

from sqlalchemy import func

from app.deps import require_role
from app.models import (
    ActivityCoupon,
    ActivityEnrollment,
    ActivityEnrollmentCoupon,
    ActivityEnrollmentProduct,
    Merchant,
    Product,
)
from app.schemas import ActivityInviteIn, ActivityReviewIn, SeckillRemindIn
from app.services.activity import enrollment_product_coupon_map, serialize_enrollment
from app.services.seckill import expire_hot_enrollments, flush_seckill_reminders

admin_router = APIRouter(prefix="/admin/activities", tags=["管理员-活动"])


def _admin_activity(db: Session, activity_id: int) -> Activity:
    activity = db.get(Activity, activity_id)
    if not activity:
        raise HTTPException(status_code=404, detail=fail(404, "活动不存在"))
    return activity


def _enrollment_query(db: Session):
    return db.query(ActivityEnrollment).options(
        selectinload(ActivityEnrollment.merchant),
        selectinload(ActivityEnrollment.activity),
        selectinload(ActivityEnrollment.products).selectinload(ActivityEnrollmentProduct.product),
        selectinload(ActivityEnrollment.coupons).selectinload(ActivityEnrollmentCoupon.coupon),
        selectinload(ActivityEnrollment.product_coupons),
    )


@admin_router.get("")
def admin_list_activities(
    _: User = Depends(require_role("biz_admin", "tech_admin")),
    db: Session = Depends(get_db),
):
    rows = db.query(Activity).order_by(Activity.sort.asc(), Activity.id.asc()).all()
    items = []
    for a in rows:
        counts = dict(
            db.query(ActivityEnrollment.status, func.count(ActivityEnrollment.id))
            .filter(ActivityEnrollment.activity_id == a.id)
            .group_by(ActivityEnrollment.status)
            .all()
        )
        items.append(
            {
                **serialize_activity(a),
                "invited": int(counts.get("invited", 0)),
                "pending": int(counts.get("pending", 0)),
                "approved": int(counts.get("approved", 0)),
                "rejected": int(counts.get("rejected", 0)),
            }
        )
    return ok(items)


@admin_router.get("/enrollments")
def admin_list_enrollments(
    _: User = Depends(require_role("biz_admin", "tech_admin")),
    db: Session = Depends(get_db),
):
    expire_hot_enrollments(db)
    rows = (
        _enrollment_query(db)
        .order_by(ActivityEnrollment.activity_id.asc(), ActivityEnrollment.id.desc())
        .all()
    )
    db.commit()
    return ok([serialize_enrollment(e) for e in rows])


@admin_router.get("/{activity_id}")
def admin_activity_detail(
    activity_id: int,
    _: User = Depends(require_role("biz_admin", "tech_admin")),
    db: Session = Depends(get_db),
):
    activity = _admin_activity(db, activity_id)
    enrollments = (
        _enrollment_query(db)
        .filter(ActivityEnrollment.activity_id == activity_id)
        .order_by(ActivityEnrollment.id.desc())
        .all()
    )
    coupons = (
        db.query(ActivityCoupon)
        .filter(ActivityCoupon.activity_id == activity_id)
        .order_by(ActivityCoupon.sort.asc(), ActivityCoupon.id.asc())
        .all()
    )
    return ok(
        {
            **serialize_activity(activity),
            "coupons": [
                {
                    "id": c.id,
                    "name": c.name,
                    "kind": c.kind,
                    "min_amount": str(c.min_amount),
                    "discount_amount": str(c.discount_amount),
                    "coin_cost": c.coin_cost,
                    "stock_per_hour": c.stock_per_hour,
                }
                for c in coupons
            ],
            "enrollments": [serialize_enrollment(e) for e in enrollments],
        }
    )


@admin_router.post("/{activity_id}/invite")
def admin_invite_merchants(
    activity_id: int,
    body: ActivityInviteIn,
    _: User = Depends(require_role("biz_admin", "tech_admin")),
    db: Session = Depends(get_db),
):
    _admin_activity(db, activity_id)
    if not body.merchant_ids:
        raise HTTPException(status_code=400, detail=fail(400, "请选择商家"))
    existed = {
        r[0]
        for r in db.query(ActivityEnrollment.merchant_id)
        .filter(ActivityEnrollment.activity_id == activity_id)
        .all()
    }
    created = 0
    skipped = 0
    now = _dt.utcnow()
    for mid in body.merchant_ids:
        merchant = db.get(Merchant, mid)
        if not merchant:
            continue
        if mid in existed:
            skipped += 1
            continue
        db.add(
            ActivityEnrollment(
                activity_id=activity_id,
                merchant_id=mid,
                status="invited",
                invited_at=now,
            )
        )
        existed.add(mid)
        created += 1
    db.commit()
    return ok({"created": created, "skipped": skipped}, message=f"已邀请 {created} 家店铺")


@admin_router.post("/{activity_id}/enrollments/{enrollment_id}/review")
def admin_review_enrollment(
    activity_id: int,
    enrollment_id: int,
    body: ActivityReviewIn,
    _: User = Depends(require_role("biz_admin", "tech_admin")),
    db: Session = Depends(get_db),
):
    enrollment = (
        _enrollment_query(db)
        .filter(
            ActivityEnrollment.id == enrollment_id,
            ActivityEnrollment.activity_id == activity_id,
        )
        .first()
    )
    if not enrollment:
        raise HTTPException(status_code=404, detail=fail(404, "报名记录不存在"))
    expire_hot_enrollments(db)
    db.refresh(enrollment)
    if enrollment.status != "pending":
        raise HTTPException(status_code=400, detail=fail(400, "仅待审核报名可通过或驳回"))
    if body.action == "approve":
        theme = enrollment.activity.theme if enrollment.activity else ""
        if theme == "hot":
            if not enrollment.products:
                raise HTTPException(status_code=400, detail=fail(400, "报名缺少秒杀商品"))
            for row in enrollment.products:
                if Decimal(row.seckill_price or 0) <= 0 or int(row.quota or 0) < 1 or not (row.slots or "").strip():
                    raise HTTPException(status_code=400, detail=fail(400, "请核对折后价、数量和场次"))
        else:
            pc_map = enrollment_product_coupon_map(enrollment)
            if not pc_map or not any(pc_map.values()):
                raise HTTPException(status_code=400, detail=fail(400, "报名缺少商品或优惠券"))
    enrollment.status = "approved" if body.action == "approve" else "rejected"
    enrollment.review_note = (body.note or "").strip()
    enrollment.reviewed_at = _dt.utcnow()
    db.commit()
    enrollment = (
        _enrollment_query(db).filter(ActivityEnrollment.id == enrollment_id).first()
    )
    msg = "已通过，商品将出现在活动会场" if body.action == "approve" else "已驳回"
    return ok(serialize_enrollment(enrollment), message=msg)
