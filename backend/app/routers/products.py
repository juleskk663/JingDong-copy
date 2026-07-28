from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.deps import ok, fail
from app.models import Product, Category, Merchant
from app.schemas import ProductOut, CategoryOut

router = APIRouter(tags=["商品"])


def serialize_product(p: Product) -> dict:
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
    )
    return data.model_dump(mode="json")


@router.get("/categories")
def list_categories(db: Session = Depends(get_db)):
    rows = db.query(Category).order_by(Category.sort.asc(), Category.id.asc()).all()
    return ok([CategoryOut.model_validate(c).model_dump() for c in rows])


@router.get("/products")
def list_products(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    category_id: int | None = None,
    merchant_id: int | None = None,
    keyword: str | None = None,
    db: Session = Depends(get_db),
):
    q = (
        db.query(Product)
        .options(joinedload(Product.merchant))
        .filter(Product.status == "on_sale")
    )
    if category_id:
        q = q.filter(Product.category_id == category_id)
    if merchant_id:
        q = q.filter(Product.merchant_id == merchant_id)
    if keyword:
        q = q.filter(Product.title.contains(keyword))
    total = q.count()
    items = (
        q.order_by(Product.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    return ok(
        {
            "items": [serialize_product(p) for p in items],
            "total": total,
            "page": page,
            "page_size": page_size,
        }
    )


@router.get("/products/{product_id}")
def get_product(product_id: int, db: Session = Depends(get_db)):
    p = (
        db.query(Product)
        .options(joinedload(Product.merchant))
        .filter(Product.id == product_id)
        .first()
    )
    if not p or p.status != "on_sale":
        raise HTTPException(status_code=404, detail=fail(404, "商品不存在"))
    return ok(serialize_product(p))
