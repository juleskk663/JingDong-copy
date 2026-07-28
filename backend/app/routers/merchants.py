from sqlalchemy import func
from sqlalchemy.orm import Session, joinedload
from fastapi import APIRouter, Depends, HTTPException, Query

from app.database import get_db
from app.deps import ok, fail, get_current_user, get_current_user_optional
from app.models import (
    Merchant,
    Product,
    ProductReview,
    Order,
    OrderItem,
    User,
)
from app.schemas import ReviewCreateIn, ReviewOut, MerchantOut
from app.routers.products import serialize_product

router = APIRouter(tags=["店铺与评价"])

PAID_STATUSES = ("pending_ship", "pending_receive", "completed")
NEW_SHOP_THRESHOLD = 10


def _avg(vals: list) -> float | None:
    if not vals:
        return None
    return round(sum(vals) / len(vals), 1)


def merchant_stats(db: Session, merchant_id: int) -> dict:
    rows = db.query(ProductReview).filter(ProductReview.merchant_id == merchant_id).all()
    count = len(rows)
    is_new = count < NEW_SHOP_THRESHOLD
    product_count = (
        db.query(func.count(Product.id))
        .filter(Product.merchant_id == merchant_id, Product.status == "on_sale")
        .scalar()
        or 0
    )
    data = {
        "review_count": count,
        "is_new_shop": is_new,
        "product_count": int(product_count),
        "score_overall": None,
        "score_logistics": None,
        "score_aftersale": None,
        "score_consult": None,
    }
    if not is_new:
        data["score_overall"] = _avg([r.score_overall for r in rows])
        data["score_logistics"] = _avg([r.score_logistics for r in rows])
        data["score_aftersale"] = _avg([r.score_aftersale for r in rows])
        data["score_consult"] = _avg([r.score_consult for r in rows])
    return data


def serialize_review(r: ProductReview) -> dict:
    anonymous = bool(getattr(r, "is_anonymous", 0))
    nickname = "匿名用户"
    avatar = ""
    if not anonymous and r.user:
        nickname = r.user.nickname or r.user.username
        avatar = r.user.avatar or "preset:0"
    return ReviewOut(
        id=r.id,
        product_id=r.product_id,
        merchant_id=r.merchant_id,
        level=r.level,
        content=r.content or "",
        score_overall=r.score_overall,
        score_logistics=r.score_logistics,
        score_aftersale=r.score_aftersale,
        score_consult=r.score_consult,
        is_anonymous=anonymous,
        nickname=nickname,
        avatar=avatar,
        created_at=r.created_at,
    ).model_dump(mode="json")


def user_purchased_product(db: Session, user_id: int, product_id: int) -> Order | None:
    return (
        db.query(Order)
        .join(OrderItem, OrderItem.order_id == Order.id)
        .filter(
            Order.user_id == user_id,
            OrderItem.product_id == product_id,
            Order.status.in_(PAID_STATUSES),
        )
        .order_by(Order.id.desc())
        .first()
    )


@router.get("/merchants/{merchant_id}")
def get_merchant(merchant_id: int, db: Session = Depends(get_db)):
    m = db.get(Merchant, merchant_id)
    if not m or m.status != "active":
        raise HTTPException(status_code=404, detail=fail(404, "店铺不存在"))
    stats = merchant_stats(db, merchant_id)
    return ok(
        MerchantOut(
            id=m.id,
            shop_name=m.shop_name,
            status=m.status,
            **stats,
        ).model_dump(mode="json")
    )


@router.get("/merchants/{merchant_id}/products")
def merchant_products(
    merchant_id: int,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    m = db.get(Merchant, merchant_id)
    if not m or m.status != "active":
        raise HTTPException(status_code=404, detail=fail(404, "店铺不存在"))

    base = (
        db.query(Product)
        .options(joinedload(Product.merchant))
        .filter(Product.merchant_id == merchant_id, Product.status == "on_sale")
    )
    hot = base.order_by(Product.sold.desc(), Product.id.desc()).limit(3).all()
    new = base.order_by(Product.created_at.desc(), Product.id.desc()).limit(3).all()

    total = base.count()
    items = (
        base.order_by(Product.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    return ok(
        {
            "hot": [serialize_product(p) for p in hot],
            "new": [serialize_product(p) for p in new],
            "items": [serialize_product(p) for p in items],
            "total": total,
            "page": page,
            "page_size": page_size,
        }
    )


@router.get("/products/{product_id}/reviews")
def list_reviews(
    product_id: int,
    level: str | None = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=50),
    db: Session = Depends(get_db),
):
    p = db.get(Product, product_id)
    if not p:
        raise HTTPException(status_code=404, detail=fail(404, "商品不存在"))
    q = (
        db.query(ProductReview)
        .options(joinedload(ProductReview.user))
        .filter(ProductReview.product_id == product_id)
    )
    if level in ("good", "mid", "bad"):
        q = q.filter(ProductReview.level == level)
    total = q.count()
    rows = q.order_by(ProductReview.id.desc()).offset((page - 1) * page_size).limit(page_size).all()
    counts = {
        "all": db.query(func.count(ProductReview.id))
        .filter(ProductReview.product_id == product_id)
        .scalar()
        or 0,
        "good": db.query(func.count(ProductReview.id))
        .filter(ProductReview.product_id == product_id, ProductReview.level == "good")
        .scalar()
        or 0,
        "mid": db.query(func.count(ProductReview.id))
        .filter(ProductReview.product_id == product_id, ProductReview.level == "mid")
        .scalar()
        or 0,
        "bad": db.query(func.count(ProductReview.id))
        .filter(ProductReview.product_id == product_id, ProductReview.level == "bad")
        .scalar()
        or 0,
    }
    return ok(
        {
            "items": [serialize_review(r) for r in rows],
            "total": total,
            "counts": {k: int(v) for k, v in counts.items()},
            "page": page,
            "page_size": page_size,
        }
    )


@router.get("/products/{product_id}/reviews/eligibility")
def review_eligibility(
    product_id: int,
    user: User | None = Depends(get_current_user_optional),
    db: Session = Depends(get_db),
):
    p = db.get(Product, product_id)
    if not p:
        raise HTTPException(status_code=404, detail=fail(404, "商品不存在"))
    if not user:
        return ok({"can_review": False, "reason": "未登录", "reviewed": False})
    exists = (
        db.query(ProductReview)
        .filter(ProductReview.user_id == user.id, ProductReview.product_id == product_id)
        .first()
    )
    if exists:
        return ok({"can_review": False, "reason": "已评价过", "reviewed": True})
    order = user_purchased_product(db, user.id, product_id)
    if not order:
        return ok({"can_review": False, "reason": "购买后可评价", "reviewed": False})
    return ok({"can_review": True, "reason": "", "reviewed": False, "order_id": order.id})


@router.post("/products/{product_id}/reviews")
def create_review(
    product_id: int,
    body: ReviewCreateIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    p = db.get(Product, product_id)
    if not p or p.status != "on_sale":
        raise HTTPException(status_code=404, detail=fail(404, "商品不存在"))
    exists = (
        db.query(ProductReview)
        .filter(ProductReview.user_id == user.id, ProductReview.product_id == product_id)
        .first()
    )
    if exists:
        raise HTTPException(status_code=400, detail=fail(400, "您已评价过该商品"))
    order = user_purchased_product(db, user.id, product_id)
    if not order:
        raise HTTPException(status_code=400, detail=fail(400, "仅已购买用户可评价"))

    review = ProductReview(
        user_id=user.id,
        product_id=product_id,
        merchant_id=p.merchant_id,
        order_id=order.id,
        level=body.level,
        content=body.content.strip(),
        score_overall=body.score_overall,
        score_logistics=body.score_logistics,
        score_aftersale=body.score_aftersale,
        score_consult=body.score_consult,
        is_anonymous=1 if body.is_anonymous else 0,
    )
    db.add(review)
    db.commit()
    db.refresh(review)
    review = (
        db.query(ProductReview)
        .options(joinedload(ProductReview.user))
        .filter(ProductReview.id == review.id)
        .first()
    )
    return ok(serialize_review(review))
