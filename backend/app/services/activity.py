from datetime import datetime, date, timedelta, timezone
from decimal import Decimal

from fastapi import HTTPException
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.deps import fail
from app.models import (
    Activity,
    ActivityCoupon,
    ActivityEnrollment,
    ActivityEnrollmentCoupon,
    ActivityEnrollmentProduct,
    ActivityEnrollmentProductCoupon,
    ActivityNotify,
    CheckInLog,
    NewcomerProgress,
    Product,
    User,
    UserCoupon,
)
from app.schemas import ProductOut

CN_TZ = timezone(timedelta(hours=8))
CHECKIN_REWARDS = [10, 15, 20, 25, 30, 40, 80]
NEWCOMER_MAX_AGE = timedelta(days=30)
STAGE_HOURS = 24
KIND_LABEL = {
    "full_reduce": "满减券",
    "no_threshold": "无门槛券",
    "hot": "爆品券",
}
STAGE_HINT = {1: "注册即得", 2: "下第1单得", 3: "下第2单得"}
STAGE_DISCOUNT = {1: "5", 2: "10", 3: "20"}


def now_cn() -> datetime:
    return datetime.now(CN_TZ)


def today_cn() -> date:
    return now_cn().date()


def hour_key(now: datetime | None = None) -> str:
    return (now or now_cn()).strftime("%Y-%m-%d-%H")


def next_hour_iso(now: datetime | None = None) -> str:
    current = now or now_cn()
    nxt = current.replace(minute=0, second=0, microsecond=0) + timedelta(hours=1)
    return nxt.isoformat()


def iso_utc(dt: datetime | None) -> str | None:
    if not dt:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.isoformat()


def checkin_state(db: Session, user: User | None) -> dict:
    rewards = CHECKIN_REWARDS
    empty_days = [
        {"day": i + 1, "coins": rewards[i], "status": "today" if i == 0 else "future"}
        for i in range(7)
    ]
    if not user:
        return {
            "checked_today": False,
            "consecutive": 0,
            "next_day": 1,
            "next_coins": rewards[0],
            "days": empty_days,
        }

    today = today_cn()
    yesterday = today - timedelta(days=1)
    last = (
        db.query(CheckInLog)
        .filter(CheckInLog.user_id == user.id)
        .order_by(CheckInLog.check_date.desc())
        .first()
    )
    if not last:
        return {
            "checked_today": False,
            "consecutive": 0,
            "next_day": 1,
            "next_coins": rewards[0],
            "days": empty_days,
        }

    last_date = date.fromisoformat(last.check_date)
    if last_date == today:
        checked_today = True
        consecutive = last.consecutive
        next_day = 1 if consecutive >= 7 else consecutive + 1
    elif last_date == yesterday:
        checked_today = False
        consecutive = last.consecutive
        next_day = 1 if consecutive >= 7 else consecutive + 1
    else:
        checked_today = False
        consecutive = 0
        next_day = 1

    days = []
    for i in range(7):
        day = i + 1
        if checked_today:
            if day <= consecutive:
                status = "done"
            elif consecutive < 7 and day == consecutive + 1:
                status = "tomorrow"
            else:
                status = "future"
        else:
            if day == next_day:
                status = "today"
            else:
                status = "future"
        days.append({"day": day, "coins": rewards[i], "status": status})

    return {
        "checked_today": checked_today,
        "consecutive": consecutive if checked_today else (consecutive if last_date == yesterday else 0),
        "next_day": next_day,
        "next_coins": rewards[next_day - 1],
        "days": days,
    }


def do_checkin(db: Session, user: User) -> dict:
    state = checkin_state(db, user)
    if state["checked_today"]:
        raise HTTPException(status_code=400, detail=fail(400, "今日已签到"))
    day = state["next_day"]
    coins = CHECKIN_REWARDS[day - 1]
    user.coins = int(user.coins or 0) + coins
    db.add(
        CheckInLog(
            user_id=user.id,
            check_date=today_cn().isoformat(),
            coins=coins,
            consecutive=day,
        )
    )
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=400, detail=fail(400, "今日已签到"))
    db.refresh(user)
    return {
        "coins": user.coins,
        "gained": coins,
        "consecutive": day,
        **checkin_state(db, user),
    }


def _claimed_count(db: Session, coupon_id: int, hk: str) -> int:
    return (
        db.query(func.count(UserCoupon.id))
        .filter(UserCoupon.coupon_id == coupon_id, UserCoupon.hour_key == hk)
        .scalar()
        or 0
    )


def serialize_coupon(
    db: Session,
    coupon: ActivityCoupon,
    user: User | None,
    hk: str | None = None,
) -> dict:
    hk = hk or hour_key()
    claimed = _claimed_count(db, coupon.id, hk)
    remaining = max(0, int(coupon.stock_per_hour) - claimed)
    claimed_this_hour = False
    if user:
        claimed_this_hour = (
            db.query(UserCoupon.id)
            .filter(
                UserCoupon.user_id == user.id,
                UserCoupon.coupon_id == coupon.id,
                UserCoupon.hour_key == hk,
            )
            .first()
            is not None
        )
    return {
        "id": coupon.id,
        "activity_id": coupon.activity_id,
        "name": coupon.name,
        "kind": coupon.kind,
        "kind_label": KIND_LABEL.get(coupon.kind, coupon.name),
        "min_amount": str(coupon.min_amount),
        "discount_amount": str(coupon.discount_amount),
        "coin_cost": coupon.coin_cost,
        "stock_per_hour": coupon.stock_per_hour,
        "remaining": remaining,
        "sold_out": remaining <= 0,
        "claimed_this_hour": claimed_this_hour,
        "category_id": coupon.category_id,
        "hour_key": hk,
        "stage": int(coupon.stage or 0),
        "valid_hours": int(coupon.valid_hours or 168),
    }


def serialize_activity(a: Activity) -> dict:
    return {
        "id": a.id,
        "title": a.title,
        "subtitle": a.subtitle,
        "cover_url": a.cover_url,
        "theme": a.theme,
        "status": a.status,
        "sort": a.sort,
    }


def enrollment_product_coupon_map(e: ActivityEnrollment) -> dict[int, list[int]]:
    """单条报名：商品 → 可用券。有逐商品映射则用之，否则退回全店统一勾选。"""
    mapping: dict[int, list[int]] = {}
    pairs = getattr(e, "product_coupons", None) or []
    if pairs:
        for row in pairs:
            mapping.setdefault(row.product_id, [])
            if row.coupon_id not in mapping[row.product_id]:
                mapping[row.product_id].append(row.coupon_id)
        return mapping
    cids = [c.coupon_id for c in (e.coupons or [])]
    for p in e.products or []:
        mapping[p.product_id] = list(cids)
    return mapping


def approved_product_coupon_map(db: Session, activity_id: int) -> dict[int, list[int]]:
    """已审核通过的活动商品 → 该商品勾选的券 id 列表。"""
    rows = (
        db.query(ActivityEnrollment)
        .options(
            selectinload(ActivityEnrollment.products),
            selectinload(ActivityEnrollment.coupons),
            selectinload(ActivityEnrollment.product_coupons),
        )
        .filter(
            ActivityEnrollment.activity_id == activity_id,
            ActivityEnrollment.status == "approved",
        )
        .all()
    )
    mapping: dict[int, list[int]] = {}
    for e in rows:
        for pid, cids in enrollment_product_coupon_map(e).items():
            mapping.setdefault(pid, [])
            for cid in cids:
                if cid not in mapping[pid]:
                    mapping[pid].append(cid)
    return mapping


def coupon_allowed_product_ids(db: Session, activity_id: int, coupon_id: int) -> set[int]:
    mapping = approved_product_coupon_map(db, activity_id)
    return {pid for pid, cids in mapping.items() if coupon_id in cids}


def eligible_subtotal(
    db: Session,
    uc: UserCoupon,
    lines: list[tuple[Product, int]],
) -> Decimal:
    allowed = coupon_allowed_product_ids(db, uc.activity_id, uc.coupon_id)
    total = Decimal("0")
    for product, qty in lines:
        if product.id not in allowed:
            continue
        if uc.kind == "hot" and uc.category_id and product.category_id != uc.category_id:
            continue
        total += Decimal(product.price) * qty
    return total


def serialize_enrollment(e: ActivityEnrollment) -> dict:
    shop = e.merchant.shop_name if e.merchant else ""
    pc_map = enrollment_product_coupon_map(e)
    coupon_name = {}
    coupons = []
    for row in e.coupons:
        c = row.coupon
        item = {
            "id": row.coupon_id,
            "name": c.name if c else "",
            "kind": c.kind if c else "",
            "min_amount": str(c.min_amount) if c else "0",
            "discount_amount": str(c.discount_amount) if c else "0",
        }
        coupons.append(item)
        coupon_name[row.coupon_id] = item["name"]
    products = []
    for row in e.products:
        p = row.product
        cids = pc_map.get(row.product_id, [])
        products.append(
            {
                "id": row.product_id,
                "title": p.title if p else "",
                "price": str(p.price) if p else "0",
                "status": p.status if p else "",
                "coupon_ids": cids,
                "coupon_names": [coupon_name.get(cid, "") for cid in cids if coupon_name.get(cid)],
                "seckill_price": str(row.seckill_price or 0),
                "quota": int(row.quota or 0),
                "sold_qty": int(row.sold_qty or 0),
                "slots": [s for s in str(row.slots or "").split(",") if s],
                "biz_date": row.biz_date or "",
            }
        )
    activity = e.activity
    return {
        "id": e.id,
        "activity_id": e.activity_id,
        "activity_title": activity.title if activity else "",
        "activity_theme": activity.theme if activity else "",
        "merchant_id": e.merchant_id,
        "shop_name": shop,
        "status": e.status,
        "review_note": e.review_note or "",
        "invited_at": e.invited_at.isoformat() if e.invited_at else None,
        "submitted_at": e.submitted_at.isoformat() if e.submitted_at else None,
        "reviewed_at": e.reviewed_at.isoformat() if e.reviewed_at else None,
        "products": products,
        "coupons": coupons,
        "product_ids": [p["id"] for p in products],
        "coupon_ids": [c["id"] for c in coupons],
        "items": [
            {
                "product_id": p["id"],
                "coupon_ids": p["coupon_ids"],
                "seckill_price": p.get("seckill_price"),
                "quota": p.get("quota"),
                "slots": p.get("slots") or [],
            }
            for p in products
        ],
    }


def recommend_products(
    db: Session,
    activity: Activity,
    keyword: str | None = None,
    limit: int = 20,
) -> list[dict]:
    mapping = approved_product_coupon_map(db, activity.id)
    if not mapping:
        return []
    q = (
        db.query(Product)
        .options(selectinload(Product.merchant))
        .filter(Product.status == "on_sale", Product.id.in_(list(mapping.keys())))
    )
    if keyword and keyword.strip():
        q = q.filter(Product.title.contains(keyword.strip()))

    rows = q.order_by(Product.sold.desc(), Product.id.desc()).limit(limit).all()
    out = []
    for p in rows:
        shop_name = p.merchant.shop_name if p.merchant else ""
        data = ProductOut(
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
            shop_name=shop_name,
            province=p.province or "",
        ).model_dump(mode="json")
        data["coupon_ids"] = mapping.get(p.id, [])
        out.append(data)
    return out


def claim_coupon(db: Session, user: User, activity_id: int, coupon_id: int) -> dict:
    coupon = (
        db.query(ActivityCoupon)
        .filter(ActivityCoupon.id == coupon_id, ActivityCoupon.activity_id == activity_id)
        .first()
    )
    if not coupon:
        raise HTTPException(status_code=404, detail=fail(404, "优惠券不存在"))
    if int(coupon.stage or 0) > 0:
        raise HTTPException(status_code=400, detail=fail(400, "新人券请在活动会场领取，不可金币抢购"))
    hk = hour_key()
    remaining = coupon.stock_per_hour - _claimed_count(db, coupon.id, hk)
    if remaining <= 0:
        raise HTTPException(status_code=400, detail=fail(400, "已抢完，请等下一整点"))
    exists = (
        db.query(UserCoupon.id)
        .filter(
            UserCoupon.user_id == user.id,
            UserCoupon.coupon_id == coupon.id,
            UserCoupon.hour_key == hk,
        )
        .first()
    )
    if exists:
        raise HTTPException(status_code=400, detail=fail(400, "本小时已抢过该券"))
    if int(user.coins or 0) < coupon.coin_cost:
        raise HTTPException(status_code=400, detail=fail(400, "金币不足，请先签到"))

    user.coins = int(user.coins or 0) - coupon.coin_cost
    uc = UserCoupon(
        user_id=user.id,
        coupon_id=coupon.id,
        activity_id=activity_id,
        name=coupon.name,
        kind=coupon.kind,
        min_amount=coupon.min_amount,
        discount_amount=coupon.discount_amount,
        category_id=coupon.category_id,
        hour_key=hk,
        status="unused",
        expires_at=datetime.utcnow() + timedelta(hours=int(coupon.valid_hours or 168)),
    )
    db.add(uc)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=400, detail=fail(400, "本小时已抢过该券"))
    db.refresh(uc)
    db.refresh(user)
    return {
        "coins": user.coins,
        "coupon": serialize_user_coupon(uc),
    }


def serialize_user_coupon(uc: UserCoupon) -> dict:
    now = datetime.utcnow()
    remaining = None
    if uc.status == "unused" and uc.expires_at:
        remaining = max(0, int((uc.expires_at - now).total_seconds()))
    return {
        "id": uc.id,
        "activity_id": uc.activity_id,
        "coupon_id": uc.coupon_id,
        "name": uc.name,
        "kind": uc.kind,
        "kind_label": KIND_LABEL.get(uc.kind, uc.name),
        "min_amount": str(uc.min_amount),
        "discount_amount": str(uc.discount_amount),
        "category_id": uc.category_id,
        "status": uc.status,
        "hour_key": uc.hour_key,
        "used_order_id": uc.used_order_id,
        "expires_at": iso_utc(uc.expires_at),
        "remaining_seconds": remaining,
        "created_at": uc.created_at.isoformat() if uc.created_at else None,
    }


def apply_user_coupon(
    db: Session,
    user: User,
    user_coupon_id: int,
    lines: list[tuple[Product, int]],
) -> tuple[UserCoupon, Decimal]:
    uc = db.get(UserCoupon, user_coupon_id)
    if not uc or uc.user_id != user.id:
        raise HTTPException(status_code=400, detail=fail(400, "优惠券无效"))
    expire_stale_coupons(db, user.id)
    if uc.status == "expired" or (
        uc.expires_at and uc.expires_at <= datetime.utcnow()
    ):
        uc.status = "expired"
        raise HTTPException(status_code=400, detail=fail(400, "优惠券已过期"))
    if uc.status != "unused":
        raise HTTPException(status_code=400, detail=fail(400, "优惠券已使用"))
    eligible = eligible_subtotal(db, uc, lines)
    if eligible <= 0:
        raise HTTPException(status_code=400, detail=fail(400, "订单中没有可使用该券的活动商品"))
    if Decimal(uc.min_amount) > eligible:
        raise HTTPException(
            status_code=400,
            detail=fail(400, f"活动商品未满{uc.min_amount}元，无法使用该券"),
        )
    discount = min(Decimal(uc.discount_amount), eligible)
    uc.status = "used"
    return uc, discount


def _coupon_valid_hours(uc: UserCoupon) -> int:
    coupon = uc.coupon
    if coupon and coupon.valid_hours:
        return int(coupon.valid_hours)
    if (uc.hour_key or "").startswith("stage-"):
        return 24
    return 168


def expire_stale_coupons(db: Session, user_id: int | None = None) -> None:
    now = datetime.utcnow()
    q = db.query(UserCoupon).filter(UserCoupon.status == "unused")
    if user_id is not None:
        q = q.filter(UserCoupon.user_id == user_id)
    for uc in q.all():
        if uc.expires_at is None:
            created = uc.created_at or now
            uc.expires_at = created + timedelta(hours=_coupon_valid_hours(uc))
        if uc.expires_at and uc.expires_at <= now:
            uc.status = "expired"


COUPON_EXPIRE_REMIND_MINUTES = 30


def flush_coupon_expiry_reminders(db: Session, now: datetime | None = None) -> int:
    """未使用券进入过期前 30 分钟窗口时，写入消息中心「提醒」。"""
    now = now or datetime.utcnow()
    expire_stale_coupons(db)
    deadline = now + timedelta(minutes=COUPON_EXPIRE_REMIND_MINUTES)
    rows = (
        db.query(UserCoupon)
        .filter(
            UserCoupon.status == "unused",
            UserCoupon.expires_at.isnot(None),
            UserCoupon.expires_at > now,
            UserCoupon.expires_at <= deadline,
        )
        .all()
    )
    sent = 0
    for uc in rows:
        exists = (
            db.query(ActivityNotify.id)
            .filter(
                ActivityNotify.user_id == uc.user_id,
                ActivityNotify.kind == "coupon_expire",
                ActivityNotify.product_id == uc.id,
            )
            .first()
        )
        if exists:
            continue
        mins = max(1, int((uc.expires_at - now).total_seconds() // 60))
        db.add(
            ActivityNotify(
                user_id=uc.user_id,
                activity_id=uc.activity_id or 0,
                product_id=uc.id,
                kind="coupon_expire",
                title="优惠券即将过期",
                preview=f"「{uc.name or '优惠券'}」还剩约 {mins} 分钟，尽快使用",
            )
        )
        sent += 1
    return sent


def is_newcomer_eligible(user: User | None) -> bool:
    if not user or user.role != "user":
        return False
    created = user.created_at
    if not created:
        return True
    now = datetime.utcnow()
    if created.tzinfo is not None:
        now = datetime.now(created.tzinfo)
    return (now - created) < NEWCOMER_MAX_AGE


def _maybe_stop_stage(progress: NewcomerProgress, now: datetime | None = None) -> None:
    now = now or datetime.utcnow()
    if progress.stopped:
        return
    current = int(progress.current_stage or 1)
    paid = int(progress.paid_orders or 0)
    if current >= 3:
        return
    started = progress.stage_started_at or progress.created_at or now
    if now > started + timedelta(hours=STAGE_HOURS) and paid < current:
        progress.stopped = 1


def grant_newcomer_coupon(
    db: Session, user: User, activity: Activity, stage: int
) -> UserCoupon | None:
    coupon = (
        db.query(ActivityCoupon)
        .filter(
            ActivityCoupon.activity_id == activity.id,
            ActivityCoupon.stage == stage,
        )
        .first()
    )
    if not coupon:
        return None
    hk = f"stage-{stage}"
    exists = (
        db.query(UserCoupon)
        .filter(
            UserCoupon.user_id == user.id,
            UserCoupon.coupon_id == coupon.id,
            UserCoupon.hour_key == hk,
        )
        .first()
    )
    if exists:
        return exists
    hours = int(coupon.valid_hours or 24)
    uc = UserCoupon(
        user_id=user.id,
        coupon_id=coupon.id,
        activity_id=activity.id,
        name=coupon.name,
        kind=coupon.kind,
        min_amount=coupon.min_amount,
        discount_amount=coupon.discount_amount,
        category_id=coupon.category_id,
        hour_key=hk,
        status="unused",
        expires_at=datetime.utcnow() + timedelta(hours=hours),
    )
    db.add(uc)
    db.flush()
    return uc


def ensure_newcomer_joined(
    db: Session, user: User | None, activity: Activity
) -> NewcomerProgress | None:
    """只读取进度，不再自动发第 1 张券。"""
    if activity.theme != "newuser":
        return None
    if user:
        expire_stale_coupons(db, user.id)
    if not user:
        return None
    progress = (
        db.query(NewcomerProgress)
        .filter(
            NewcomerProgress.user_id == user.id,
            NewcomerProgress.activity_id == activity.id,
        )
        .first()
    )
    if progress:
        _maybe_stop_stage(progress)
    return progress


def claim_newcomer_stage1(db: Session, user: User, activity: Activity) -> dict:
    if activity.theme != "newuser":
        raise HTTPException(status_code=400, detail=fail(400, "该活动无需领取新人券"))
    if not is_newcomer_eligible(user):
        raise HTTPException(status_code=400, detail=fail(400, "仅限注册未满一个月的用户参加"))
    expire_stale_coupons(db, user.id)
    progress = (
        db.query(NewcomerProgress)
        .filter(
            NewcomerProgress.user_id == user.id,
            NewcomerProgress.activity_id == activity.id,
        )
        .first()
    )
    if progress:
        raise HTTPException(status_code=400, detail=fail(400, "已领取过新人礼"))
    now = datetime.utcnow()
    progress = NewcomerProgress(
        user_id=user.id,
        activity_id=activity.id,
        current_stage=1,
        paid_orders=0,
        stopped=0,
        stage_started_at=now,
    )
    db.add(progress)
    db.flush()
    grant_newcomer_coupon(db, user, activity, 1)
    return serialize_newcomer_state(db, user, activity)


def try_advance_newcomer(db: Session, user: User) -> None:
    if not user:
        return
    expire_stale_coupons(db, user.id)
    rows = (
        db.query(NewcomerProgress)
        .filter(NewcomerProgress.user_id == user.id, NewcomerProgress.stopped == 0)
        .all()
    )
    now = datetime.utcnow()
    for progress in rows:
        _maybe_stop_stage(progress, now)
        if progress.stopped:
            continue
        progress.paid_orders = int(progress.paid_orders or 0) + 1
        if (
            progress.paid_orders >= progress.current_stage
            and progress.current_stage < 3
        ):
            activity = db.get(Activity, progress.activity_id)
            if not activity:
                continue
            next_stage = int(progress.current_stage) + 1
            grant_newcomer_coupon(db, user, activity, next_stage)
            progress.current_stage = next_stage
            progress.stage_started_at = now


def _stage_status(
    progress: NewcomerProgress | None,
    stage: int,
    user: User | None,
    eligible: bool,
) -> str:
    if not user:
        return "need_login" if stage == 1 else "locked"
    if not progress:
        if not eligible:
            return "ineligible"
        return "claimable" if stage == 1 else "locked"
    paid = int(progress.paid_orders or 0)
    current = int(progress.current_stage or 1)
    stopped = bool(progress.stopped)
    received_at = {1: 0, 2: 1, 3: 2}[stage]
    if stage < 3 and paid >= received_at + 1:
        return "done"
    if stage == 3 and paid >= 2:
        return "done"
    if stopped:
        if paid >= received_at:
            return "done" if stage < current else "missed"
        return "locked"
    if paid >= received_at:
        return "active"
    return "locked"


def serialize_newcomer_state(db: Session, user: User | None, activity: Activity) -> dict:
    progress = ensure_newcomer_joined(db, user, activity)
    defs = (
        db.query(ActivityCoupon)
        .filter(ActivityCoupon.activity_id == activity.id, ActivityCoupon.stage > 0)
        .order_by(ActivityCoupon.stage.asc())
        .all()
    )
    uc_map: dict[int, UserCoupon] = {}
    if user:
        rows = (
            db.query(UserCoupon)
            .filter(
                UserCoupon.user_id == user.id,
                UserCoupon.activity_id == activity.id,
            )
            .all()
        )
        for uc in rows:
            coupon = uc.coupon
            st = int(coupon.stage or 0) if coupon else 0
            if not st and (uc.hour_key or "").startswith("stage-"):
                try:
                    st = int(uc.hour_key.split("-")[1])
                except (IndexError, ValueError):
                    st = 0
            if st:
                uc_map[st] = uc

    eligible = is_newcomer_eligible(user) if user else False
    stages = []
    for i in (1, 2, 3):
        c = next((x for x in defs if int(x.stage or 0) == i), None)
        uc = uc_map.get(i)
        stages.append(
            {
                "stage": i,
                "discount_amount": str(c.discount_amount) if c else STAGE_DISCOUNT[i],
                "min_amount": str(c.min_amount) if c else "0",
                "name": c.name if c else f"新人无门槛{STAGE_DISCOUNT[i]}元",
                "status": _stage_status(progress, i, user, eligible),
                "coupon": serialize_user_coupon(uc) if uc else None,
                "hint": STAGE_HINT[i],
            }
        )

    stage_ends_at = None
    if progress and not progress.stopped and int(progress.current_stage or 1) < 3:
        started = progress.stage_started_at
        if started:
            stage_ends_at = iso_utc(started + timedelta(hours=STAGE_HOURS))

    reason = ""
    if not user:
        reason = "login"
    elif not progress and not eligible:
        reason = "too_old"

    return {
        "eligible": bool(progress) or eligible,
        "joined": bool(progress),
        "claimed": bool(progress),
        "reason": reason,
        "stopped": bool(progress and progress.stopped),
        "current_stage": progress.current_stage if progress else 0,
        "paid_orders": progress.paid_orders if progress else 0,
        "stage_ends_at": stage_ends_at,
        "stages": stages,
    }
