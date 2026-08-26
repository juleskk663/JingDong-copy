from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    String,
    Integer,
    Text,
    DateTime,
    ForeignKey,
    Numeric,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    username: Mapped[str] = mapped_column(String(50), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    nickname: Mapped[str] = mapped_column(String(50), default="")
    role: Mapped[str] = mapped_column(String(20), default="user")
    avatar: Mapped[str] = mapped_column(String(200), default="")
    gender: Mapped[str] = mapped_column(String(20), default="secret")  # male/female/secret
    birthday: Mapped[str] = mapped_column(String(20), default="")  # YYYY-MM-DD
    email: Mapped[str] = mapped_column(String(100), default="")
    coins: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    merchant: Mapped["Merchant | None"] = relationship(back_populates="user", uselist=False)
    addresses: Mapped[list["Address"]] = relationship(back_populates="user", cascade="all, delete-orphan")


class Merchant(Base):
    __tablename__ = "merchants"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), unique=True)
    shop_name: Mapped[str] = mapped_column(String(100))
    contact_phone: Mapped[str] = mapped_column(String(20), default="")
    status: Mapped[str] = mapped_column(String(20), default="active")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    user: Mapped["User"] = relationship(back_populates="merchant")
    products: Mapped[list["Product"]] = relationship(back_populates="merchant")


class Category(Base):
    __tablename__ = "categories"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(50))
    sort: Mapped[int] = mapped_column(Integer, default=0)

    products: Mapped[list["Product"]] = relationship(back_populates="category")


class Product(Base):
    __tablename__ = "products"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    merchant_id: Mapped[int] = mapped_column(ForeignKey("merchants.id"))
    category_id: Mapped[int] = mapped_column(ForeignKey("categories.id"))
    title: Mapped[str] = mapped_column(String(200))
    desc: Mapped[str] = mapped_column(String(500), default="")
    price: Mapped[Decimal] = mapped_column(Numeric(10, 2))
    original_price: Mapped[Decimal | None] = mapped_column(Numeric(10, 2), nullable=True)
    stock: Mapped[int] = mapped_column(Integer, default=0)
    cover_url: Mapped[str] = mapped_column(String(500), default="")
    status: Mapped[str] = mapped_column(String(20), default="on_sale")
    sold: Mapped[int] = mapped_column(Integer, default=0)
    province: Mapped[str] = mapped_column(String(20), default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    merchant: Mapped["Merchant"] = relationship(back_populates="products")
    category: Mapped["Category"] = relationship(back_populates="products")


class Address(Base):
    __tablename__ = "addresses"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    receiver_name: Mapped[str] = mapped_column(String(50))
    phone: Mapped[str] = mapped_column(String(20))
    region: Mapped[str] = mapped_column(String(120), default="")  # 省市区
    detail: Mapped[str] = mapped_column(String(200), default="")  # 详细地址/门牌号
    tag: Mapped[str] = mapped_column(String(20), default="")  # 家/公司/学校
    is_default: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    user: Mapped["User"] = relationship(back_populates="addresses")


class CartItem(Base):
    __tablename__ = "cart_items"
    __table_args__ = (UniqueConstraint("user_id", "product_id", name="uq_cart_user_product"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id"))
    quantity: Mapped[int] = mapped_column(Integer, default=1)

    product: Mapped["Product"] = relationship()


class Order(Base):
    __tablename__ = "orders"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    status: Mapped[str] = mapped_column(String(30), default="pending_pay")
    total_amount: Mapped[Decimal] = mapped_column(Numeric(10, 2))
    address: Mapped[str] = mapped_column(String(255), default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    paid_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    shipped_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    user_coupon_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    coupon_discount: Mapped[Decimal] = mapped_column(Numeric(10, 2), default=0)
    official_discount: Mapped[Decimal] = mapped_column(Numeric(10, 2), default=0)

    items: Mapped[list["OrderItem"]] = relationship(back_populates="order", cascade="all, delete-orphan")
    refunds: Mapped[list["Refund"]] = relationship(back_populates="order")
    user: Mapped["User"] = relationship()  # 添加user关系


class OrderItem(Base):
    __tablename__ = "order_items"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    order_id: Mapped[int] = mapped_column(ForeignKey("orders.id"), index=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id"))
    product_title: Mapped[str] = mapped_column(String(200))
    price: Mapped[Decimal] = mapped_column(Numeric(10, 2))
    quantity: Mapped[int] = mapped_column(Integer)

    order: Mapped["Order"] = relationship(back_populates="items")
    product: Mapped["Product"] = relationship()  # 添加product关系


class Refund(Base):
    __tablename__ = "refunds"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    order_id: Mapped[int] = mapped_column(ForeignKey("orders.id"), index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    status: Mapped[str] = mapped_column(String(30), default="pending")
    reason: Mapped[str] = mapped_column(Text, default="")
    reject_reason: Mapped[str] = mapped_column(Text, default="")
    return_tracking: Mapped[str] = mapped_column(String(100), default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    urged_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    arbitrate_note: Mapped[str] = mapped_column(Text, default="")
    arbitrated_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    arbitrated_by: Mapped[int | None] = mapped_column(Integer, nullable=True)

    order: Mapped["Order"] = relationship(back_populates="refunds")


class ProductReview(Base):
    """商品评价：好/中/差评 + 物流/售后/咨询/整体打分。"""

    __tablename__ = "product_reviews"
    __table_args__ = (
        UniqueConstraint("user_id", "product_id", name="uq_review_user_product"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id"), index=True)
    merchant_id: Mapped[int] = mapped_column(ForeignKey("merchants.id"), index=True)
    order_id: Mapped[int | None] = mapped_column(ForeignKey("orders.id"), nullable=True)
    # good / mid / bad
    level: Mapped[str] = mapped_column(String(10), default="good")
    content: Mapped[str] = mapped_column(String(500), default="")
    # 1~10 分
    score_overall: Mapped[int] = mapped_column(Integer, default=10)
    score_logistics: Mapped[int] = mapped_column(Integer, default=10)
    score_aftersale: Mapped[int] = mapped_column(Integer, default=10)
    score_consult: Mapped[int] = mapped_column(Integer, default=10)
    is_anonymous: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    user: Mapped["User"] = relationship()
    product: Mapped["Product"] = relationship()


class CsSession(Base):
    """官方客服会话：bot 智能回复 / human 人工 / closed 已结束。"""

    __tablename__ = "cs_sessions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    status: Mapped[str] = mapped_column(String(20), default="bot")  # bot / human / closed
    assigned_cs_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    last_message_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, index=True)
    last_preview: Mapped[str] = mapped_column(String(200), default="")
    last_sender_role: Mapped[str] = mapped_column(String(20), default="bot")
    cs_unread: Mapped[int] = mapped_column(Integer, default=0)
    user_unread: Mapped[int] = mapped_column(Integer, default=0)
    hidden_by_user: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    closed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    user: Mapped["User"] = relationship()
    messages: Mapped[list["CsMessage"]] = relationship(
        back_populates="session", cascade="all, delete-orphan"
    )


class CsMessage(Base):
    __tablename__ = "cs_messages"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    session_id: Mapped[int] = mapped_column(ForeignKey("cs_sessions.id"), index=True)
    sender_role: Mapped[str] = mapped_column(String(20))  # user / bot / cs / system
    sender_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    content: Mapped[str] = mapped_column(Text, default="")
    message_type: Mapped[str] = mapped_column(String(20), default="text")  # text / order_card
    extra_data: Mapped[str] = mapped_column(Text, default="")  # JSON 数据（订单信息等）
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    session: Mapped["CsSession"] = relationship(back_populates="messages")


class MerchantSession(Base):
    """用户与店铺客服的会话（每对用户+商家一条）。"""

    __tablename__ = "merchant_sessions"
    __table_args__ = (
        UniqueConstraint("user_id", "merchant_id", name="uq_merchant_session_user"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    merchant_id: Mapped[int] = mapped_column(ForeignKey("merchants.id"), index=True)
    last_message_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, index=True)
    last_preview: Mapped[str] = mapped_column(String(200), default="")
    last_sender_role: Mapped[str] = mapped_column(String(20), default="bot")
    merchant_unread: Mapped[int] = mapped_column(Integer, default=0)
    user_unread: Mapped[int] = mapped_column(Integer, default=0)
    hidden_by_user: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    user: Mapped["User"] = relationship()
    merchant: Mapped["Merchant"] = relationship()
    messages: Mapped[list["MerchantMessage"]] = relationship(
        back_populates="session", cascade="all, delete-orphan"
    )


class MerchantMessage(Base):
    __tablename__ = "merchant_messages"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    session_id: Mapped[int] = mapped_column(ForeignKey("merchant_sessions.id"), index=True)
    sender_role: Mapped[str] = mapped_column(String(20))  # user / merchant / bot
    sender_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    content: Mapped[str] = mapped_column(Text, default="")
    message_type: Mapped[str] = mapped_column(String(20), default="text")  # text / order_card
    extra_data: Mapped[str] = mapped_column(Text, default="")  # JSON 数据
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    session: Mapped["MerchantSession"] = relationship(back_populates="messages")


class ReviewLike(Base):
    __tablename__ = "review_likes"
    __table_args__ = (
        UniqueConstraint("review_id", "user_id", name="uq_review_like_user"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    review_id: Mapped[int] = mapped_column(ForeignKey("product_reviews.id"), index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class ReviewComment(Base):
    __tablename__ = "review_comments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    review_id: Mapped[int] = mapped_column(ForeignKey("product_reviews.id"), index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    parent_id: Mapped[int | None] = mapped_column(
        ForeignKey("review_comments.id"), nullable=True, index=True
    )
    content: Mapped[str] = mapped_column(String(200), default="")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    user: Mapped["User"] = relationship()


class ReviewAppend(Base):
    """追评：仅文字 + 图片，不可再次打分。每条评价最多一条。"""

    __tablename__ = "review_appends"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    review_id: Mapped[int] = mapped_column(ForeignKey("product_reviews.id"), unique=True)
    content: Mapped[str] = mapped_column(String(500), default="")
    images: Mapped[str] = mapped_column(Text, default="[]")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class SearchLog(Base):
    """用户搜索关键词记录，用于首页个性化推荐。"""

    __tablename__ = "search_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    keyword: Mapped[str] = mapped_column(String(100))
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, index=True)

    user: Mapped["User"] = relationship()


class ReviewNotify(Base):
    """评价互动通知：点赞 / 评论 / 回复，发给被互动的用户。"""

    __tablename__ = "review_notifies"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    actor_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    review_id: Mapped[int] = mapped_column(ForeignKey("product_reviews.id"), index=True)
    kind: Mapped[str] = mapped_column(String(20), default="comment")  # like / comment / reply
    comment_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    preview: Mapped[str] = mapped_column(String(200), default="")
    is_read: Mapped[int] = mapped_column(Integer, default=0)
    hidden: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    actor: Mapped["User"] = relationship(foreign_keys=[actor_id])
    review: Mapped["ProductReview"] = relationship()


class Activity(Base):
    __tablename__ = "activities"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    title: Mapped[str] = mapped_column(String(80))
    subtitle: Mapped[str] = mapped_column(String(120), default="")
    cover_url: Mapped[str] = mapped_column(String(500), default="")
    theme: Mapped[str] = mapped_column(String(20), default="signin")
    status: Mapped[str] = mapped_column(String(20), default="online")
    sort: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    coupons: Mapped[list["ActivityCoupon"]] = relationship(back_populates="activity")


class ActivityCoupon(Base):
    __tablename__ = "activity_coupons"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    activity_id: Mapped[int] = mapped_column(ForeignKey("activities.id"), index=True)
    name: Mapped[str] = mapped_column(String(50))
    kind: Mapped[str] = mapped_column(String(20), default="full_reduce")  # full_reduce / no_threshold / hot
    min_amount: Mapped[Decimal] = mapped_column(Numeric(10, 2), default=0)
    discount_amount: Mapped[Decimal] = mapped_column(Numeric(10, 2), default=0)
    coin_cost: Mapped[int] = mapped_column(Integer, default=0)
    stock_per_hour: Mapped[int] = mapped_column(Integer, default=10)
    category_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    sort: Mapped[int] = mapped_column(Integer, default=0)
    stage: Mapped[int] = mapped_column(Integer, default=0)  # 0=普通；1/2/3=新人阶段
    valid_hours: Mapped[int] = mapped_column(Integer, default=168)  # 领取后有效小时

    activity: Mapped["Activity"] = relationship(back_populates="coupons")


class CheckInLog(Base):
    __tablename__ = "checkin_logs"
    __table_args__ = (UniqueConstraint("user_id", "check_date", name="uq_checkin_user_date"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    check_date: Mapped[str] = mapped_column(String(10), index=True)  # YYYY-MM-DD
    coins: Mapped[int] = mapped_column(Integer, default=0)
    consecutive: Mapped[int] = mapped_column(Integer, default=1)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class UserCoupon(Base):
    __tablename__ = "user_coupons"
    __table_args__ = (
        UniqueConstraint("user_id", "coupon_id", "hour_key", name="uq_user_coupon_hour"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    coupon_id: Mapped[int] = mapped_column(ForeignKey("activity_coupons.id"), index=True)
    activity_id: Mapped[int] = mapped_column(ForeignKey("activities.id"), index=True)
    name: Mapped[str] = mapped_column(String(50), default="")
    kind: Mapped[str] = mapped_column(String(20), default="full_reduce")
    min_amount: Mapped[Decimal] = mapped_column(Numeric(10, 2), default=0)
    discount_amount: Mapped[Decimal] = mapped_column(Numeric(10, 2), default=0)
    category_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    hour_key: Mapped[str] = mapped_column(String(20), default="")
    status: Mapped[str] = mapped_column(String(20), default="unused")  # unused / used / expired
    used_order_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    coupon: Mapped["ActivityCoupon"] = relationship()
    activity: Mapped["Activity"] = relationship()


class NewcomerProgress(Base):
    """新人三阶段进度：每个阶段 24h 内需支付成功，否则停发后续券。"""

    __tablename__ = "newcomer_progress"
    __table_args__ = (
        UniqueConstraint("user_id", "activity_id", name="uq_newcomer_user_activity"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    activity_id: Mapped[int] = mapped_column(ForeignKey("activities.id"), index=True)
    current_stage: Mapped[int] = mapped_column(Integer, default=1)
    paid_orders: Mapped[int] = mapped_column(Integer, default=0)
    stopped: Mapped[int] = mapped_column(Integer, default=0)
    stage_started_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class ActivityEnrollment(Base):
    """平台邀请商家参与活动；商家提交选品/用券后待审核。"""

    __tablename__ = "activity_enrollments"
    __table_args__ = (
        UniqueConstraint("activity_id", "merchant_id", name="uq_activity_merchant"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    activity_id: Mapped[int] = mapped_column(ForeignKey("activities.id"), index=True)
    merchant_id: Mapped[int] = mapped_column(ForeignKey("merchants.id"), index=True)
    status: Mapped[str] = mapped_column(String(20), default="invited")  # invited/pending/approved/rejected/withdrawn
    review_note: Mapped[str] = mapped_column(String(200), default="")
    invited_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    submitted_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    reviewed_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    activity: Mapped["Activity"] = relationship()
    merchant: Mapped["Merchant"] = relationship()
    products: Mapped[list["ActivityEnrollmentProduct"]] = relationship(
        back_populates="enrollment", cascade="all, delete-orphan"
    )
    coupons: Mapped[list["ActivityEnrollmentCoupon"]] = relationship(
        back_populates="enrollment", cascade="all, delete-orphan"
    )
    product_coupons: Mapped[list["ActivityEnrollmentProductCoupon"]] = relationship(
        back_populates="enrollment", cascade="all, delete-orphan"
    )


class ActivityEnrollmentProduct(Base):
    __tablename__ = "activity_enrollment_products"
    __table_args__ = (
        UniqueConstraint("enrollment_id", "product_id", name="uq_enroll_product"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    enrollment_id: Mapped[int] = mapped_column(ForeignKey("activity_enrollments.id"), index=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id"), index=True)
    seckill_price: Mapped[Decimal] = mapped_column(Numeric(10, 2), default=0)
    quota: Mapped[int] = mapped_column(Integer, default=0)
    sold_qty: Mapped[int] = mapped_column(Integer, default=0)
    slots: Mapped[str] = mapped_column(String(40), default="")  # morning,noon,evening
    biz_date: Mapped[str] = mapped_column(String(10), default="")  # YYYY-MM-DD 东八区

    enrollment: Mapped["ActivityEnrollment"] = relationship(back_populates="products")
    product: Mapped["Product"] = relationship()


class ActivityEnrollmentCoupon(Base):
    __tablename__ = "activity_enrollment_coupons"
    __table_args__ = (
        UniqueConstraint("enrollment_id", "coupon_id", name="uq_enroll_coupon"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    enrollment_id: Mapped[int] = mapped_column(ForeignKey("activity_enrollments.id"), index=True)
    coupon_id: Mapped[int] = mapped_column(ForeignKey("activity_coupons.id"), index=True)

    enrollment: Mapped["ActivityEnrollment"] = relationship(back_populates="coupons")
    coupon: Mapped["ActivityCoupon"] = relationship()


class ActivityEnrollmentProductCoupon(Base):
    """单个商品可选的活动券（不再全店统一）。"""

    __tablename__ = "activity_enrollment_product_coupons"
    __table_args__ = (
        UniqueConstraint(
            "enrollment_id", "product_id", "coupon_id", name="uq_enroll_prod_coupon"
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    enrollment_id: Mapped[int] = mapped_column(ForeignKey("activity_enrollments.id"), index=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id"), index=True)
    coupon_id: Mapped[int] = mapped_column(ForeignKey("activity_coupons.id"), index=True)

    enrollment: Mapped["ActivityEnrollment"] = relationship(back_populates="product_coupons")


class SeckillReminder(Base):
    """用户预约某场秒杀开抢提醒。"""

    __tablename__ = "seckill_reminders"
    __table_args__ = (
        UniqueConstraint(
            "user_id", "product_id", "slot", "biz_date", name="uq_seckill_remind"
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    activity_id: Mapped[int] = mapped_column(ForeignKey("activities.id"), index=True)
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id"), index=True)
    slot: Mapped[str] = mapped_column(String(20), default="morning")
    biz_date: Mapped[str] = mapped_column(String(10), default="")
    notified: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class ActivityNotify(Base):
    """活动提醒（秒杀开抢），展示在消息中心「提醒」。"""

    __tablename__ = "activity_notifies"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    activity_id: Mapped[int] = mapped_column(Integer, default=0)
    product_id: Mapped[int] = mapped_column(Integer, default=0)
    kind: Mapped[str] = mapped_column(String(30), default="seckill_remind")
    title: Mapped[str] = mapped_column(String(80), default="限时秒杀")
    preview: Mapped[str] = mapped_column(String(200), default="")
    is_read: Mapped[int] = mapped_column(Integer, default=0)
    hidden: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class AdminLog(Base):
    """管理员操作日志：记录关键操作便于追溯。"""

    __tablename__ = "admin_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    admin_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    admin_username: Mapped[str] = mapped_column(String(50), default="")
    action: Mapped[str] = mapped_column(String(50), index=True)  # 操作类型：refund_arbitrate / user_ban / merchant_suspend 等
    target_type: Mapped[str] = mapped_column(String(30), default="")  # 目标类型：refund / user / merchant / order
    target_id: Mapped[int] = mapped_column(Integer, default=0)  # 目标 ID
    detail: Mapped[str] = mapped_column(Text, default="")  # 操作详情（JSON 或纯文本）
    ip: Mapped[str] = mapped_column(String(50), default="")  # IP 地址
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, index=True)

    admin: Mapped["User"] = relationship()


