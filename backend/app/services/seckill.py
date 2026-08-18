"""限时秒杀：每日三场、折后价库存、预约提醒、跨日清空。"""
from __future__ import annotations

from datetime import datetime, timedelta
from decimal import Decimal

from fastapi import HTTPException
from sqlalchemy.orm import Session, selectinload

from app.deps import fail
from app.models import (
    Activity,
    ActivityEnrollment,
    ActivityEnrollmentCoupon,
    ActivityEnrollmentProduct,
    ActivityEnrollmentProductCoupon,
    ActivityNotify,
    Product,
    SeckillReminder,
)

SLOT_DEFS = [
    {"key": "morning", "label": "08:00", "name": "上午场", "start_h": 8, "end_h": 12},
    {"key": "noon", "label": "12:00", "name": "中午场", "start_h": 12, "end_h": 20},
    {"key": "evening", "label": "20:00", "name": "晚上场", "start_h": 20, "end_h": 24},
]
SLOT_KEYS = {s["key"] for s in SLOT_DEFS}
SLOT_LABEL = {s["key"]: s["name"] for s in SLOT_DEFS}


def cn_now(now: datetime | None = None) -> datetime:
    if now is not None:
        return now.replace(tzinfo=None)
    return datetime.utcnow() + timedelta(hours=8)


def biz_date(now: datetime | None = None) -> str:
    return cn_now(now).strftime("%Y-%m-%d")


def parse_slots(raw) -> list[str]:
    if isinstance(raw, (list, tuple)):
        vals = [str(x).strip() for x in raw]
    else:
        vals = [x.strip() for x in str(raw or "").split(",")]
    out = []
    for v in vals:
        if v in SLOT_KEYS and v not in out:
            out.append(v)
    return out


def dump_slots(slots) -> str:
    return ",".join(parse_slots(slots))


def _slot_spec(key: str) -> dict:
    for s in SLOT_DEFS:
        if s["key"] == key:
            return s
    raise ValueError(key)


def slot_window(slot_key: str, day: datetime) -> tuple[datetime, datetime]:
    spec = _slot_spec(slot_key)
    start = day.replace(hour=spec["start_h"], minute=0, second=0, microsecond=0)
    if spec["end_h"] >= 24:
        end = day.replace(hour=0, minute=0, second=0, microsecond=0) + timedelta(days=1)
    else:
        end = day.replace(hour=spec["end_h"], minute=0, second=0, microsecond=0)
    return start, end


def session_state(now: datetime | None = None) -> dict:
    n = cn_now(now)
    day = n.replace(hour=0, minute=0, second=0, microsecond=0)
    current = None
    slots = []
    for spec in SLOT_DEFS:
        start, end = slot_window(spec["key"], n)
        item = {
            "key": spec["key"],
            "label": spec["label"],
            "name": spec["name"],
            "start_at": start.isoformat(sep=" ", timespec="seconds"),
            "end_at": end.isoformat(sep=" ", timespec="seconds"),
            "status": "upcoming",
            "remain_seconds": 0,
        }
        if start <= n < end:
            item["status"] = "live"
            item["remain_seconds"] = max(0, int((end - n).total_seconds()))
            current = item
        elif n >= end:
            item["status"] = "ended"
        else:
            item["remain_seconds"] = max(0, int((start - n).total_seconds()))
        slots.append(item)
    nxt = next((s for s in slots if s["status"] == "upcoming"), None)
    return {
        "biz_date": day.strftime("%Y-%m-%d"),
        "now": n.isoformat(sep=" ", timespec="seconds"),
        "current": current,
        "next": nxt,
        "slots": slots,
    }


def _hot_activity_ids(db: Session) -> list[int]:
    return [r[0] for r in db.query(Activity.id).filter(Activity.theme == "hot").all()]


def _cn_date_from_utc(ts: datetime | None) -> str:
    if not ts:
        return ""
    return (ts + timedelta(hours=8)).strftime("%Y-%m-%d")


def expire_hot_enrollments(db: Session, now: datetime | None = None) -> int:
    """跨日后清空昨日秒杀申报，商家需重新报名。"""
    today = biz_date(now)
    ids = _hot_activity_ids(db)
    if not ids:
        return 0
    rows = (
        db.query(ActivityEnrollment)
        .options(selectinload(ActivityEnrollment.products))
        .filter(
            ActivityEnrollment.activity_id.in_(ids),
            ActivityEnrollment.status.in_(("pending", "approved")),
        )
        .all()
    )
    cleared = 0
    for e in rows:
        stale = False
        dates = [p.biz_date for p in (e.products or []) if p.biz_date]
        if dates and any(d != today for d in dates):
            stale = True
        elif e.products and not dates:
            submitted = _cn_date_from_utc(e.submitted_at or e.reviewed_at)
            if submitted and submitted != today:
                stale = True
        if not stale:
            continue
        db.query(ActivityEnrollmentProduct).filter(
            ActivityEnrollmentProduct.enrollment_id == e.id
        ).delete(synchronize_session=False)
        db.query(ActivityEnrollmentCoupon).filter(
            ActivityEnrollmentCoupon.enrollment_id == e.id
        ).delete(synchronize_session=False)
        db.query(ActivityEnrollmentProductCoupon).filter(
            ActivityEnrollmentProductCoupon.enrollment_id == e.id
        ).delete(synchronize_session=False)
        e.status = "invited"
        e.submitted_at = None
        e.reviewed_at = None
        e.review_note = "昨日秒杀已结束，请重新申报"
        cleared += 1
    return cleared


def flush_seckill_reminders(db: Session, now: datetime | None = None) -> int:
    """开场前 30 分钟（或已开场未结束）发出消息提醒。"""
    n = cn_now(now)
    today = biz_date(now)
    rows = (
        db.query(SeckillReminder)
        .filter(SeckillReminder.biz_date == today, SeckillReminder.notified == 0)
        .all()
    )
    sent = 0
    for r in rows:
        if r.slot not in SLOT_KEYS:
            continue
        start, end = slot_window(r.slot, n)
        if n < start - timedelta(minutes=30) or n >= end:
            continue
        product = db.get(Product, r.product_id)
        title = product.title if product else "秒杀商品"
        db.add(
            ActivityNotify(
                user_id=r.user_id,
                activity_id=r.activity_id,
                product_id=r.product_id,
                kind="seckill_remind",
                title="限时秒杀提醒",
                preview=f"{SLOT_LABEL.get(r.slot, '')}即将开抢：{title}",
            )
        )
        r.notified = 1
        sent += 1
    return sent


def subscribe_seckill(
    db: Session,
    user_id: int,
    activity_id: int,
    product_id: int,
    slot: str,
    now: datetime | None = None,
) -> dict:
    if slot not in SLOT_KEYS:
        raise HTTPException(status_code=400, detail=fail(400, "场次无效"))
    state = session_state(now)
    spec = next(s for s in state["slots"] if s["key"] == slot)
    if spec["status"] == "ended":
        raise HTTPException(status_code=400, detail=fail(400, "本场已结束"))
    today = state["biz_date"]
    row = (
        db.query(SeckillReminder)
        .filter(
            SeckillReminder.user_id == user_id,
            SeckillReminder.product_id == product_id,
            SeckillReminder.slot == slot,
            SeckillReminder.biz_date == today,
        )
        .first()
    )
    if not row:
        row = SeckillReminder(
            user_id=user_id,
            activity_id=activity_id,
            product_id=product_id,
            slot=slot,
            biz_date=today,
            notified=0,
        )
        db.add(row)
        db.flush()
    flush_seckill_reminders(db, now)
    return {"id": row.id, "slot": slot, "notified": bool(row.notified)}


def _hot_rows(db: Session, activity_id: int, today: str) -> list[ActivityEnrollmentProduct]:
    enrolls = (
        db.query(ActivityEnrollment)
        .options(
            selectinload(ActivityEnrollment.products).selectinload(
                ActivityEnrollmentProduct.product
            ).selectinload(Product.merchant)
        )
        .filter(
            ActivityEnrollment.activity_id == activity_id,
            ActivityEnrollment.status == "approved",
        )
        .all()
    )
    out = []
    for e in enrolls:
        for row in e.products or []:
            if row.biz_date and row.biz_date != today:
                continue
            if not row.product or row.product.status != "on_sale":
                continue
            out.append(row)
    return out


def list_seckill_products(
    db: Session,
    activity: Activity,
    slot: str | None = None,
    keyword: str | None = None,
    user_id: int | None = None,
    now: datetime | None = None,
    limit: int = 40,
) -> list[dict]:
    expire_hot_enrollments(db, now)
    state = session_state(now)
    today = state["biz_date"]
    wanted = slot if slot in SLOT_KEYS else None
    if not wanted:
        if state["current"]:
            wanted = state["current"]["key"]
        elif state["next"]:
            wanted = state["next"]["key"]
        else:
            wanted = "evening"
    spec = next(s for s in state["slots"] if s["key"] == wanted)
    reminded: set[int] = set()
    if user_id:
        reminded = {
            r[0]
            for r in db.query(SeckillReminder.product_id)
            .filter(
                SeckillReminder.user_id == user_id,
                SeckillReminder.activity_id == activity.id,
                SeckillReminder.slot == wanted,
                SeckillReminder.biz_date == today,
            )
            .all()
        }
    rows = _hot_rows(db, activity.id, today)
    out = []
    kw = (keyword or "").strip()
    for row in rows:
        slots = parse_slots(row.slots)
        if wanted not in slots:
            continue
        p = row.product
        if kw and kw not in (p.title or ""):
            continue
        origin = Decimal(p.original_price or p.price)
        sale = Decimal(row.seckill_price or 0)
        if sale <= 0:
            continue
        quota = int(row.quota or 0)
        sold = int(row.sold_qty or 0)
        remain = max(0, quota - sold)
        grabbed = int(round(sold * 100 / quota)) if quota else 0
        out.append(
            {
                "id": p.id,
                "merchant_id": p.merchant_id,
                "category_id": p.category_id,
                "title": p.title,
                "desc": p.desc or "",
                "price": str(sale),
                "original_price": str(origin),
                "seckill_price": str(sale),
                "official_discount": str(max(Decimal("0"), origin - sale)),
                "stock": remain,
                "quota": quota,
                "sold_qty": sold,
                "remain_qty": remain,
                "grabbed_pct": min(100, grabbed),
                "cover_url": p.cover_url or "",
                "status": p.status,
                "sold": p.sold,
                "shop_name": p.merchant.shop_name if p.merchant else "",
                "slots": slots,
                "slot": wanted,
                "sale_status": spec["status"],
                "reminded": p.id in reminded,
                "coupon_ids": [],
            }
        )
        if len(out) >= limit:
            break
    return out


def live_seckill_line(
    db: Session,
    activity_id: int,
    product_id: int,
    qty: int,
    now: datetime | None = None,
) -> tuple[ActivityEnrollmentProduct, Decimal, Decimal]:
    expire_hot_enrollments(db, now)
    state = session_state(now)
    current = state["current"]
    if not current:
        raise HTTPException(status_code=400, detail=fail(400, "本场尚未开售"))
    today = state["biz_date"]
    row = (
        db.query(ActivityEnrollmentProduct)
        .join(
            ActivityEnrollment,
            ActivityEnrollment.id == ActivityEnrollmentProduct.enrollment_id,
        )
        .options(selectinload(ActivityEnrollmentProduct.product))
        .filter(
            ActivityEnrollment.activity_id == activity_id,
            ActivityEnrollment.status == "approved",
            ActivityEnrollmentProduct.product_id == product_id,
        )
        .first()
    )
    if not row or (row.biz_date and row.biz_date != today):
        raise HTTPException(status_code=400, detail=fail(400, "商品未参与本场秒杀"))
    if current["key"] not in parse_slots(row.slots):
        raise HTTPException(status_code=400, detail=fail(400, "该商品本场未开售"))
    remain = max(0, int(row.quota or 0) - int(row.sold_qty or 0))
    if remain < qty:
        raise HTTPException(status_code=400, detail=fail(400, "秒杀库存不足"))
    p = row.product
    origin = Decimal(p.original_price or p.price) if p else Decimal("0")
    sale = Decimal(row.seckill_price or 0)
    if sale <= 0:
        raise HTTPException(status_code=400, detail=fail(400, "秒杀价无效"))
    return row, origin, sale
