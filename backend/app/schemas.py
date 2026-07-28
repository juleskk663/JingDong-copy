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
    reject_reason: str = ""
    return_tracking: str = ""
    created_at: datetime
    urged_at: Optional[datetime] = None


class RefundReturnIn(BaseModel):
    tracking: str = Field(min_length=1, max_length=100)  # 寄回物流单号


# ---------- 商家后台（B） ----------


class MerchantProductIn(BaseModel):
    category_id: int
    title: str = Field(min_length=1, max_length=200)
    desc: str = ""
    price: Decimal = Field(gt=0)
    original_price: Optional[Decimal] = None
    stock: int = Field(ge=0)
    cover_url: str = ""


class MerchantProductPatchIn(BaseModel):
    category_id: Optional[int] = None
    title: Optional[str] = Field(default=None, min_length=1, max_length=200)
    desc: Optional[str] = None
    price: Optional[Decimal] = Field(default=None, gt=0)
    original_price: Optional[Decimal] = None
    stock: Optional[int] = Field(default=None, ge=0)
    cover_url: Optional[str] = None
    status: Optional[str] = None  # on_sale / off_sale


class MerchantProfileOut(BaseModel):
    shop_name: str
    product_count: int
    pending_ship_count: int
    pending_refund_count: int


class MerchantOrderOut(BaseModel):
    id: int
    status: str
    total_amount: Decimal
    address: str
    buyer_nickname: str
    created_at: datetime
    paid_at: Optional[datetime] = None
    items: list[OrderItemOut] = []


class RefundRejectIn(BaseModel):
    reason: str = Field(min_length=1, max_length=500)  # 拒绝理由必填，会展示给用户


class MerchantRefundOut(BaseModel):
    id: int
    order_id: int
    status: str
    reason: str
    reject_reason: str = ""
    return_tracking: str = ""
    buyer_nickname: str
    order_amount: Decimal
    created_at: datetime
    urged_at: Optional[datetime] = None
