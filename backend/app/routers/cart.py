from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.deps import ok, fail, get_current_user
from app.models import User, CartItem, Product
from app.schemas import CartAddIn, CartUpdateIn, CartItemOut

router = APIRouter(prefix="/cart", tags=["购物车"])


def serialize_cart_item(item: CartItem) -> dict:
    p = item.product
    if not p:
        status = "deleted"
        available = False
    else:
        status = p.status or "off_sale"
        available = status == "on_sale"
    return CartItemOut(
        id=item.id,
        product_id=item.product_id,
        quantity=item.quantity,
        title=p.title if p else "商品已失效",
        price=p.price if p else 0,
        stock=p.stock if p else 0,
        cover_url=p.cover_url if p else "",
        status=status,
        available=available,
        category_id=p.category_id if p else 0,
    ).model_dump(mode="json")


@router.get("")
def list_cart(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    items = (
        db.query(CartItem)
        .options(joinedload(CartItem.product))
        .filter(CartItem.user_id == user.id)
        .all()
    )
    return ok([serialize_cart_item(i) for i in items])


@router.post("")
def add_cart(
    body: CartAddIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    product = db.get(Product, body.product_id)
    if not product or product.status != "on_sale":
        raise HTTPException(status_code=404, detail=fail(404, "商品不存在"))
    if body.quantity < 1:
        raise HTTPException(status_code=400, detail=fail(400, "数量无效"))
    item = (
        db.query(CartItem)
        .filter(CartItem.user_id == user.id, CartItem.product_id == body.product_id)
        .first()
    )
    if item:
        item.quantity += body.quantity
    else:
        item = CartItem(user_id=user.id, product_id=body.product_id, quantity=body.quantity)
        db.add(item)
    db.commit()
    db.refresh(item)
    item = (
        db.query(CartItem)
        .options(joinedload(CartItem.product))
        .filter(CartItem.id == item.id)
        .first()
    )
    return ok(serialize_cart_item(item))


@router.patch("/{item_id}")
def update_cart(
    item_id: int,
    body: CartUpdateIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    item = (
        db.query(CartItem)
        .options(joinedload(CartItem.product))
        .filter(CartItem.id == item_id, CartItem.user_id == user.id)
        .first()
    )
    if not item:
        raise HTTPException(status_code=404, detail=fail(404, "购物车项不存在"))
    if not item.product or item.product.status != "on_sale":
        raise HTTPException(status_code=400, detail=fail(400, "商品已失效，无法修改数量"))
    if body.quantity < 1:
        raise HTTPException(status_code=400, detail=fail(400, "数量无效"))
    item.quantity = body.quantity
    db.commit()
    item = (
        db.query(CartItem)
        .options(joinedload(CartItem.product))
        .filter(CartItem.id == item_id)
        .first()
    )
    return ok(serialize_cart_item(item))


@router.delete("/{item_id}")
def delete_cart(
    item_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    item = db.get(CartItem, item_id)
    if not item or item.user_id != user.id:
        raise HTTPException(status_code=404, detail=fail(404, "购物车项不存在"))
    db.delete(item)
    db.commit()
    return ok({"id": item_id})
