from datetime import datetime
from decimal import Decimal
from typing import Optional
import re

from pydantic import BaseModel, Field, field_validator


def _validate_password_strength(v: str) -> str:
    if len(v) < 6:
        raise ValueError("密码至少 6 位")
    has_upper = bool(re.search(r"[A-Z]", v))
    has_lower = bool(re.search(r"[a-z]", v))
    if not (has_upper and has_lower):
        raise ValueError("密码需同时包含大小写字母")
    kinds = 0
    if re.search(r"[0-9]", v):
        kinds += 1
    if re.search(r"[A-Za-z]", v):
        kinds += 1
    if re.search(r"[!@#$%^&*()_+\-=\[\]{};':\"\\|,.<>/?`~]", v):
        kinds += 1
    if kinds < 2:
        raise ValueError("密码需包含数字、英文字母、简单符号中至少两种")
    return v


class RegisterIn(BaseModel):
    username: str = Field(min_length=3, max_length=50)
    password: str = Field(min_length=6, max_length=50)
    nickname: str = ""
    email: str = Field(min_length=5, max_length=100)
    gender: str = Field(default="secret")  # male/female/secret

    @field_validator("email")
    @classmethod
    def validate_email(cls, v: str) -> str:
        v = (v or "").strip()
        if not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", v):
            raise ValueError("邮箱格式不正确")
        return v

    @field_validator("gender")
    @classmethod
    def validate_gender(cls, v: str) -> str:
        if v not in ("male", "female", "secret"):
            raise ValueError("性别取值无效")
        return v

    @field_validator("password")
    @classmethod
    def validate_password(cls, v: str) -> str:
        return _validate_password_strength(v)

class LoginIn(BaseModel):
    username: str
    password: str


class ForgotPasswordIn(BaseModel):
    username: str = Field(min_length=1, max_length=50)
    email: str = Field(min_length=5, max_length=100)

    @field_validator("email")
    @classmethod
    def validate_forgot_email(cls, v: str) -> str:
        v = (v or "").strip()
        if not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", v):
            raise ValueError("邮箱格式不正确")
        return v


class ResetPasswordIn(BaseModel):
    token: str
    password: str = Field(min_length=6, max_length=50)

    @field_validator("password")
    @classmethod
    def validate_reset_password(cls, v: str) -> str:
        return _validate_password_strength(v)


class UserOut(BaseModel):
    id: int
    username: str
    nickname: str
    role: str
    avatar: str = ""
    gender: str = "secret"
    birthday: str = ""
    email: str = ""
    coins: int = 0
    created_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class UserUpdateIn(BaseModel):
    nickname: Optional[str] = Field(default=None, max_length=50)
    avatar: Optional[str] = Field(default=None, max_length=200)
    gender: Optional[str] = None  # male/female/secret
    birthday: Optional[str] = None  # YYYY-MM-DD
    email: Optional[str] = Field(default=None, max_length=100)


class UserStatsOut(BaseModel):
    month_amount: Decimal
    year_amount: Decimal
    joined_days: int
    order_count: int


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


class AddressIn(BaseModel):
    receiver_name: str = Field(min_length=1, max_length=50)
    phone: str = Field(min_length=6, max_length=20)
    region: str = Field(default="", max_length=120)
    detail: str = Field(default="", max_length=200)
    tag: str = Field(default="", max_length=20)
    is_default: bool = False


class AddressOut(BaseModel):
    id: int
    receiver_name: str
    phone: str
    region: str
    detail: str
    tag: str
    is_default: bool
    created_at: Optional[datetime] = None

    class Config:
        from_attributes = True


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
    province: str = ""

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
    status: str = "on_sale"  # on_sale / off_sale / deleted
    available: bool = True  # False 表示下架或商品已不存在，前端显示「失效」
    category_id: int = 0


class OrderCreateIn(BaseModel):
    address: str = "默认地址"
    items: list[dict] = Field(default_factory=list)  # [{product_id, quantity}]
    cart_ids: list[int] = Field(default_factory=list)
    user_coupon_id: Optional[int] = None
    seckill_activity_id: Optional[int] = None


class OrderItemOut(BaseModel):
    id: int
    product_id: int
    product_title: str
    product_name: str = ""  # 商品名称（兼容前端）
    product_cover: str = ""  # 商品封面图
    price: Decimal
    quantity: int
    reviewed: bool = False
    review_id: Optional[int] = None
    appended: bool = False


class OrderOut(BaseModel):
    id: int
    order_no: str = ""  # 订单号
    status: str
    total_amount: Decimal
    address: str
    address_info: str = ""  # 格式化的地址信息
    created_at: datetime
    paid_at: Optional[datetime] = None
    items: list[OrderItemOut] = []
    has_unreviewed: bool = False
    is_reviewed: bool = False  # 是否已评价（兼容前端）
    refund_status: Optional[str] = None
    refund_id: Optional[int] = None
    user_coupon_id: Optional[int] = None
    coupon_discount: Decimal = Decimal("0")
    official_discount: Decimal = Decimal("0")
    merchant_id: Optional[int] = None  # 商家ID
    merchant_name: str = ""  # 商家名称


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
    cover_url: str = Field(min_length=1, max_length=500)  # 封面图必填：外链 URL 或 /uploads 路径
    province: str = Field(default="", max_length=20)


class MerchantProductPatchIn(BaseModel):
    category_id: Optional[int] = None
    title: Optional[str] = Field(default=None, min_length=1, max_length=200)
    desc: Optional[str] = None
    price: Optional[Decimal] = Field(default=None, gt=0)
    original_price: Optional[Decimal] = None
    stock: Optional[int] = Field(default=None, ge=0)
    cover_url: Optional[str] = None
    province: Optional[str] = Field(default=None, max_length=20)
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


class ReviewCreateIn(BaseModel):
    level: str = Field(default="good")  # good/mid/bad
    content: str = Field(default="", max_length=500)
    score_overall: int = Field(default=10, ge=1, le=10)
    score_logistics: int = Field(default=10, ge=1, le=10)
    score_aftersale: int = Field(default=10, ge=1, le=10)
    score_consult: int = Field(default=10, ge=1, le=10)
    is_anonymous: bool = False

    @field_validator("level")
    @classmethod
    def validate_level(cls, v: str) -> str:
        if v not in ("good", "mid", "bad"):
            raise ValueError("评价等级须为 good/mid/bad")
        return v


class ReviewCommentIn(BaseModel):
    content: str = Field(min_length=1, max_length=200)
    parent_id: Optional[int] = None


class ReviewAppendIn(BaseModel):
    content: str = Field(default="", max_length=500)
    images: list[str] = Field(default_factory=list)

    @field_validator("images")
    @classmethod
    def validate_images(cls, v: list[str]) -> list[str]:
        if len(v) > 6:
            raise ValueError("追评图片最多 6 张")
        return v[:6]


class ChatMessageIn(BaseModel):
    content: str = Field(min_length=1, max_length=1000)
    message_type: str = "text"  # text / order_card
    extra_data: str = ""  # JSON 字符串


class ReviewCommentOut(BaseModel):
    id: int
    user_id: int
    nickname: str = ""
    avatar: str = ""
    content: str
    parent_id: Optional[int] = None
    reply_to: str = ""
    created_at: Optional[datetime] = None


class ReviewAppendOut(BaseModel):
    content: str = ""
    images: list[str] = []
    created_at: Optional[datetime] = None


class ReviewOut(BaseModel):
    id: int
    product_id: int
    merchant_id: int
    level: str
    content: str
    score_overall: int
    score_logistics: int
    score_aftersale: int
    score_consult: int
    is_anonymous: bool = False
    nickname: str = ""
    avatar: str = ""
    created_at: Optional[datetime] = None
    like_count: int = 0
    liked: bool = False
    comments: list[ReviewCommentOut] = []
    append: Optional[ReviewAppendOut] = None


class MerchantOut(BaseModel):
    id: int
    shop_name: str
    status: str
    is_new_shop: bool
    review_count: int
    score_overall: Optional[float] = None
    score_logistics: Optional[float] = None
    score_aftersale: Optional[float] = None
    score_consult: Optional[float] = None
    product_count: int = 0


# ---------- 管理员后台（C） ----------

class UserStatusUpdate(BaseModel):
    """用户状态更新"""
    is_active: bool


class CsMessageIn(BaseModel):
    content: str = Field(min_length=1, max_length=1000)


class RefundArbitrateRequest(BaseModel):
    """退款仲裁请求"""
    decision: str = Field(...)  # approve / reject
    note: str = Field(min_length=1, max_length=500)  # 仲裁说明

    @field_validator("decision")
    @classmethod
    def validate_decision(cls, v: str) -> str:
        if v not in ("approve", "reject"):
            raise ValueError("仲裁决定须为 approve 或 reject")
        return v


class ActivityInviteIn(BaseModel):
    merchant_ids: list[int] = Field(default_factory=list)


class ActivityEnrollItemIn(BaseModel):
    product_id: int
    coupon_ids: list[int] = Field(default_factory=list)
    seckill_price: Optional[Decimal] = None
    quota: Optional[int] = None
    slots: list[str] = Field(default_factory=list)


class ActivityEnrollIn(BaseModel):
    product_ids: list[int] = Field(default_factory=list)
    coupon_ids: list[int] = Field(default_factory=list)
    items: list[ActivityEnrollItemIn] = Field(default_factory=list)


class SeckillRemindIn(BaseModel):
    product_id: int
    slot: str = ""


class ActivityReviewIn(BaseModel):
    action: str
    note: str = ""

    @field_validator("action")
    @classmethod
    def validate_action(cls, v: str) -> str:
        if v not in ("approve", "reject"):
            raise ValueError("审核须为 approve 或 reject")
        return v
