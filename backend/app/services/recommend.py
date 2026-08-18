"""首页个性化推荐：搜索 / 消费 / 购物车三类品类信号融合召回。"""

from __future__ import annotations

from collections import defaultdict
from datetime import datetime, timedelta
from math import exp

from sqlalchemy.orm import Session, joinedload, selectinload

from app.models import CartItem, Category, Order, OrderItem, Product, SearchLog

TAU_SEARCH_DAYS = 7.0
TAU_CONSUME_DAYS = 30.0
W_SEARCH = 1.0
W_CONSUME = 2.5
ALPHA, BETA, GAMMA = 0.25, 0.45, 0.30
TOP_K = 4
QUOTAS = [8, 6, 4, 2]
MERCHANT_MAX_RATIO = 0.4


def _decay(created_at: datetime, tau_days: float, now: datetime | None = None) -> float:
    now = now or datetime.utcnow()
    delta = max(0.0, (now - created_at).total_seconds() / 86400.0)
    return exp(-delta / tau_days)


def _l1_normalize(scores: dict[int, float]) -> dict[int, float]:
    total = sum(scores.values())
    if total <= 0:
        return {}
    return {k: v / total for k, v in scores.items()}


def keyword_category_share(db: Session, keyword: str) -> dict[int, float]:
    kw = keyword.strip()
    if not kw:
        return {}
    products = (
        db.query(Product)
        .filter(Product.status == "on_sale", Product.title.contains(kw))
        .limit(50)
        .all()
    )
    if not products:
        return {}
    counts: dict[int, float] = defaultdict(float)
    for p in products:
        counts[p.category_id] += 1
    return _l1_normalize(dict(counts))


def category_scores_from_search(db: Session, user_id: int) -> dict[int, float]:
    logs = (
        db.query(SearchLog)
        .filter(SearchLog.user_id == user_id)
        .order_by(SearchLog.created_at.desc())
        .limit(30)
        .all()
    )
    scores: dict[int, float] = defaultdict(float)
    for log in logs:
        share = keyword_category_share(db, log.keyword)
        d = _decay(log.created_at, TAU_SEARCH_DAYS)
        for cat_id, s in share.items():
            scores[cat_id] += W_SEARCH * d * s
    return dict(scores)


def category_scores_from_orders(db: Session, user_id: int) -> dict[int, float]:
    scores: dict[int, float] = defaultdict(float)

    completed = (
        db.query(Order)
        .options(joinedload(Order.items).joinedload(OrderItem.product))
        .filter(Order.user_id == user_id, Order.status == "completed")
        .order_by(Order.completed_at.desc())
        .limit(50)
        .all()
    )
    for order in completed:
        if not order.completed_at or not order.items:
            continue
        order_amount = sum(float(oi.price) * oi.quantity for oi in order.items)
        if order_amount <= 0:
            continue
        cat_amounts: dict[int, float] = defaultdict(float)
        for oi in order.items:
            cat_id = oi.product.category_id if oi.product else None
            if cat_id:
                cat_amounts[cat_id] += float(oi.price) * oi.quantity
        d = _decay(order.completed_at, TAU_CONSUME_DAYS)
        for cat_id, amt in cat_amounts.items():
            scores[cat_id] += W_CONSUME * d * (amt / order_amount)

    paid = (
        db.query(Order)
        .options(joinedload(Order.items).joinedload(OrderItem.product))
        .filter(
            Order.user_id == user_id,
            Order.status.in_(["pending_ship", "pending_receive"]),
            Order.paid_at.isnot(None),
        )
        .order_by(Order.paid_at.desc())
        .limit(20)
        .all()
    )
    for order in paid:
        if not order.paid_at or not order.items:
            continue
        order_amount = sum(float(oi.price) * oi.quantity for oi in order.items)
        if order_amount <= 0:
            continue
        cat_amounts: dict[int, float] = defaultdict(float)
        for oi in order.items:
            cat_id = oi.product.category_id if oi.product else None
            if cat_id:
                cat_amounts[cat_id] += float(oi.price) * oi.quantity
        d = _decay(order.paid_at, TAU_CONSUME_DAYS) * 0.5
        for cat_id, amt in cat_amounts.items():
            scores[cat_id] += W_CONSUME * d * (amt / order_amount)

    return dict(scores)


def category_scores_from_cart(db: Session, user_id: int) -> dict[int, float]:
    rows = (
        db.query(CartItem, Product)
        .join(Product, CartItem.product_id == Product.id)
        .filter(CartItem.user_id == user_id, Product.status == "on_sale")
        .all()
    )
    counts: dict[int, float] = defaultdict(float)
    for ci, p in rows:
        counts[p.category_id] += ci.quantity
    return dict(counts)


def fuse_category_scores(
    s: dict[int, float],
    c: dict[int, float],
    b: dict[int, float],
) -> dict[int, float]:
    s_n = _l1_normalize(s)
    c_n = _l1_normalize(c)
    b_n = _l1_normalize(b)
    all_cats = set(s_n) | set(c_n) | set(b_n)
    fused: dict[int, float] = {}
    for cat_id in all_cats:
        fused[cat_id] = (
            ALPHA * s_n.get(cat_id, 0)
            + BETA * c_n.get(cat_id, 0)
            + GAMMA * b_n.get(cat_id, 0)
        )
    return fused


def _exclude_product_ids(db: Session, user_id: int) -> set[int]:
    """排除购物车中已有 + 近 7 天已完成订单中的商品。"""
    exclude: set[int] = set()
    cart_rows = db.query(CartItem.product_id).filter(CartItem.user_id == user_id).all()
    exclude.update(r[0] for r in cart_rows)

    since = datetime.utcnow() - timedelta(days=7)
    recent_orders = (
        db.query(Order)
        .options(joinedload(Order.items))
        .filter(
            Order.user_id == user_id,
            Order.status == "completed",
            Order.completed_at >= since,
        )
        .all()
    )
    for order in recent_orders:
        for oi in order.items:
            exclude.add(oi.product_id)
    return exclude


def hot_products(
    db: Session,
    n: int,
    exclude: set[int] | None = None,
) -> list[Product]:
    exclude = exclude or set()
    q = (
        db.query(Product)
        .options(selectinload(Product.merchant))
        .filter(Product.status == "on_sale")
    )
    if exclude:
        q = q.filter(Product.id.notin_(list(exclude)))
    return q.order_by(Product.sold.desc(), Product.id.desc()).limit(n).all()


def mixed_cold_start(db: Session, n: int) -> list[Product]:
    """登录但无行为：70% 热销 + 30% 新上架。"""
    hot_n = max(1, int(n * 0.7))
    new_n = n - hot_n
    hot = hot_products(db, hot_n)
    seen = {p.id for p in hot}
    q_new = (
        db.query(Product)
        .options(selectinload(Product.merchant))
        .filter(Product.status == "on_sale")
    )
    if seen:
        q_new = q_new.filter(Product.id.notin_(list(seen)))
    new_items = q_new.order_by(Product.id.desc()).limit(new_n).all()
    return hot + new_items


def _diversify_merchant(products: list[Product], max_ratio: float) -> list[Product]:
    if not products:
        return products
    max_per = max(1, int(len(products) * max_ratio))
    merchant_count: dict[int, int] = defaultdict(int)
    picked: list[Product] = []
    deferred: list[Product] = []
    for p in products:
        if merchant_count[p.merchant_id] < max_per:
            picked.append(p)
            merchant_count[p.merchant_id] += 1
        else:
            deferred.append(p)
    return picked + deferred


def _interleave_categories(products: list[Product], max_adjacent: int = 3) -> list[Product]:
    if len(products) <= max_adjacent:
        return products
    result: list[Product] = []
    remaining = list(products)
    while remaining:
        if len(result) >= max_adjacent:
            last_cats = [result[-i].category_id for i in range(1, min(max_adjacent, len(result)) + 1)]
            if len(set(last_cats)) == 1 and len(last_cats) == max_adjacent:
                swapped = False
                for i, p in enumerate(remaining):
                    if p.category_id != last_cats[0]:
                        result.append(remaining.pop(i))
                        swapped = True
                        break
                if not swapped:
                    result.append(remaining.pop(0))
                continue
        result.append(remaining.pop(0))
    return result


def recommend_for_user(
    db: Session,
    user_id: int | None,
    n: int = 20,
) -> tuple[list[Product], str, list[dict]]:
    """返回 (商品列表, strategy, top_categories)。"""
    if not user_id:
        return hot_products(db, n), "hot", []

    s = category_scores_from_search(db, user_id)
    c = category_scores_from_orders(db, user_id)
    b = category_scores_from_cart(db, user_id)

    if not s and not c and not b:
        return mixed_cold_start(db, n), "mixed", []

    cat_score = fuse_category_scores(s, c, b)
    top_cats = sorted(cat_score.items(), key=lambda x: x[1], reverse=True)[:TOP_K]

    exclude = _exclude_product_ids(db, user_id)
    picked: list[Product] = []
    seen: set[int] = set()

    for (cat_id, _), quota in zip(top_cats, QUOTAS):
        if quota <= 0:
            continue
        candidates = (
            db.query(Product)
            .options(selectinload(Product.merchant))
            .filter(
                Product.category_id == cat_id,
                Product.status == "on_sale",
            )
            .order_by(Product.sold.desc(), Product.id.desc())
            .limit(quota * 3)
            .all()
        )
        cat_count = 0
        for p in candidates:
            if p.id in seen or p.id in exclude:
                continue
            picked.append(p)
            seen.add(p.id)
            cat_count += 1
            if cat_count >= quota:
                break

    picked = _diversify_merchant(picked, MERCHANT_MAX_RATIO)
    picked = _interleave_categories(picked)

    if len(picked) < n:
        filler = hot_products(db, n - len(picked), exclude=seen | exclude)
        for p in filler:
            if p.id not in seen:
                picked.append(p)
                seen.add(p.id)
            if len(picked) >= n:
                break

    cat_names = {
        c.id: c.name
        for c in db.query(Category).filter(Category.id.in_([cid for cid, _ in top_cats])).all()
    }
    top_meta = [
        {
            "category_id": cid,
            "name": cat_names.get(cid, ""),
            "score": round(score, 4),
        }
        for cid, score in top_cats
    ]

    return picked[:n], "personalized", top_meta
