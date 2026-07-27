from datetime import datetime
from decimal import Decimal
from typing import Optional

from pydantic import BaseModel, Field


class RegisterIn(BaseModel):
    username: str = Field(min_length=3, max_length=50)
    password: str = Field(min_length=6, max_length=50)
    nickname: str = ""


class LoginIn(BaseModel):
    username: str
    password: str


class UserOut(BaseModel):
    id: int
    username: str
    nickname: str
    role: str

    class Config:
        from_attributes = True


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


class CategoryOut(BaseModel):
    id: int
    name: str
    sort: int

    class Config:
        from_attributes = True


class ProductOut(BaseModel):
    id: int
    merchant_id: int
    category_id: int
    title: str
    desc: str
    price: Decimal
    original_price: Optional[Decimal] = None
    stock: int
    cover_url: str
    status: str
    sold: int
    shop_name: str = ""

    class Config:
        from_attributes = True


class CartAddIn(BaseModel):
    product_id: int
    quantity: int = 1


class CartUpdateIn(BaseModel):
    quantity: int = Field(ge=1)


class CartItemOut(BaseModel):
    id: int
    product_id: int
    quantity: int
    title: str
    price: Decimal
    stock: int
    cover_url: str


class OrderCreateIn(BaseModel):
    address: str = "默认地址"
    items: list[dict] = Field(default_factory=list)  # [{product_id, quantity}]
    cart_ids: list[int] = Field(default_factory=list)


class OrderItemOut(BaseModel):
    id: int
    product_id: int
    product_title: str
    price: Decimal
    quantity: int


class OrderOut(BaseModel):
    id: int
    status: str
    total_amount: Decimal
    address: str
    created_at: datetime
    paid_at: Optional[datetime] = None
    items: list[OrderItemOut] = []


class RefundCreateIn(BaseModel):
    order_id: int
    reason: str = ""


class RefundOut(BaseModel):
    id: int
    order_id: int
    status: str
    reason: str
    created_at: datetime
    urged_at: Optional[datetime] = None
