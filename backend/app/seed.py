from decimal import Decimal
from pathlib import Path
import shutil

from sqlalchemy.orm import Session, selectinload

from app.auth.jwt import hash_password
from app.models import (
    User,
    Merchant,
    Category,
    Product,
    Activity,
    ActivityCoupon,
    ActivityEnrollment,
    ActivityEnrollmentProduct,
    ActivityEnrollmentCoupon,
    ActivityEnrollmentProductCoupon,
)


PRODUCT_SEED = [
    ("ON 金标乳清蛋白粉 5磅", "健身更给力", "99.90", "129.00", 1),
    ("Apple iPhone 16 Pro Max", "A18 Pro 芯片", "9999.00", "10999.00", 2),
    ("SK-II 神仙水 230ml", "经典护肤", "899.00", "1190.00", 3),
    ("美的 空气炸锅 5L", "少油健康", "199.00", "299.00", 4),
    ("三只松鼠 坚果礼包", "年货必备", "89.90", "128.00", 5),
    ("戴森吹风机 HD15", "快速干发", "2990.00", "3490.00", 4),
    ("小米手环 9", "健康监测", "249.00", "299.00", 2),
    ("华为 FreeBuds Pro", "降噪耳机", "899.00", "1099.00", 2),
    ("优衣库 基础T恤", "纯棉舒适", "79.00", "99.00", 3),
    ("耐克 跑鞋 Revolution", "轻便缓震", "399.00", "499.00", 3),
    ("雀巢 咖啡礼盒", "提神醒脑", "59.90", "79.00", 5),
    ("联想 ThinkPad X1", "商务本", "8999.00", "9999.00", 2),
    ("海尔 洗衣机 8kg", "家用变频", "1299.00", "1599.00", 4),
    ("珀莱雅 双抗精华", "抗初老", "259.00", "329.00", 3),
    ("良品铺子 零食大礼包", "追剧必备", "69.90", "99.00", 5),
]


def seed_if_empty(db: Session) -> None:
    if db.query(User).count() > 0:
        return

    # 管理员
    admins = [
        ("cs01", "普通客服", "cs"),
        ("biz01", "业务管理员", "biz_admin"),
        ("tech01", "技术管理员", "tech_admin"),
    ]
    for username, nickname, role in admins:
        db.add(
            User(
                username=username,
                password_hash=hash_password("123456"),
                nickname=nickname,
                role=role,
            )
        )

    # 普通用户（含演示账号）
    for i in range(1, 11):
        db.add(
            User(
                username=f"user{i:02d}",
                password_hash=hash_password("123456"),
                nickname=f"用户{i}",
                role="user",
            )
        )

    # 商家
    merchants_meta = [
        ("merchant01", "UASports 健身工作室"),
        ("merchant02", "京东自营旗舰店"),
        ("merchant03", "美妆优选旗舰店"),
    ]
    merchant_rows = []
    for username, shop_name in merchants_meta:
        u = User(
            username=username,
            password_hash=hash_password("123456"),
            nickname=shop_name,
            role="merchant",
        )
        db.add(u)
        db.flush()
        m = Merchant(user_id=u.id, shop_name=shop_name, status="active")
        db.add(m)
        db.flush()
        merchant_rows.append(m)

    # 分类
    cat_names = ["推荐", "手机数码", "美妆服饰", "家电", "食品生鲜"]
    categories = []
    for i, name in enumerate(cat_names):
        c = Category(name=name, sort=i)
        db.add(c)
        db.flush()
        categories.append(c)

    # 商品（复制扩展到 30+）
    provinces = ["广东", "北京", "浙江", "上海", "江苏"]
    for idx in range(30):
        title, desc, price, original, cat_idx = PRODUCT_SEED[idx % len(PRODUCT_SEED)]
        merchant = merchant_rows[idx % len(merchant_rows)]
        category = categories[cat_idx - 1] if cat_idx <= len(categories) else categories[0]
        suffix = f" #{idx + 1}" if idx >= len(PRODUCT_SEED) else ""
        db.add(
            Product(
                merchant_id=merchant.id,
                category_id=category.id,
                title=title + suffix,
                desc=desc,
                price=Decimal(price),
                original_price=Decimal(original),
                stock=100 + idx,
                cover_url=seed_cover_url(idx),
                status="on_sale",
                sold=10 + idx * 3,
                province=provinces[idx % len(provinces)],
            )
        )

    db.commit()


def seed_cover_url(idx: int) -> str:
    """商品封面图 URL：优先真实图直链（seed_images，百度图源），坑位为空时回退 PIL 本地图。

    图片规则：
    - app/seed_images.py 的 SEED_IMAGE_URLS[idx % 15]（scripts/fetch_product_images.py 抓取）
    - 兜底 /uploads/seed_pXX.jpg（scripts/gen_product_images.py 生成）
    """
    from app.seed_images import SEED_IMAGE_URLS

    remote = SEED_IMAGE_URLS.get(idx % len(PRODUCT_SEED))
    if remote:
        return remote
    return f"/uploads/seed_p{idx % len(PRODUCT_SEED) + 1:02d}.jpg"


def fill_product_provinces(db: Session) -> None:
    """已有库为商品补发货地，便于地区筛选演示。"""
    fallback = ["广东", "北京", "浙江", "上海", "江苏"]
    rows = db.query(Product).order_by(Product.id.asc()).all()
    changed = False
    for i, p in enumerate(rows):
        if p.province:
            continue
        p.province = fallback[i % len(fallback)]
        changed = True
    if changed:
        db.commit()


COVER_SIGNIN = "activity-signin.png"
COVER_NEWUSER = "activity-newuser.png"
COVER_HOT = "activity-hot.png"


def ensure_activity_cover(filename: str) -> str:
    """把种子主图拷到 uploads，返回可被 /uploads 访问的路径。"""
    root = Path(__file__).resolve().parent.parent
    src = root / "seed_assets" / filename
    dest_dir = root / "uploads"
    dest_dir.mkdir(parents=True, exist_ok=True)
    dest = dest_dir / filename
    if src.exists() and (not dest.exists() or dest.stat().st_size != src.stat().st_size):
        shutil.copyfile(src, dest)
    return f"/uploads/{filename}"


def seed_activities(db: Session) -> None:
    """内置活动入口（已有用户的库也会补种）。"""
    ensure_activity_cover(COVER_SIGNIN)
    ensure_activity_cover(COVER_NEWUSER)
    ensure_activity_cover(COVER_HOT)
    if db.query(Activity).count() > 0:
        return

    cover = ensure_activity_cover(COVER_SIGNIN)
    newuser_cover = ensure_activity_cover(COVER_NEWUSER)
    hot_cover = ensure_activity_cover(COVER_HOT)
    food = db.query(Category).filter(Category.name == "食品生鲜").first()
    food_id = food.id if food else None

    a1 = Activity(
        title="签到领好券",
        subtitle="连续签到7天 解锁大额券",
        cover_url=cover,
        theme="signin",
        status="online",
        sort=0,
    )
    a2 = Activity(
        title="新人专享",
        subtitle="注册成功 好礼到账",
        cover_url=newuser_cover,
        theme="newuser",
        status="online",
        sort=1,
    )
    a3 = Activity(
        title="限时秒杀",
        subtitle="这场福利不等你 · 每日三场",
        cover_url=hot_cover,
        theme="hot",
        status="online",
        sort=2,
    )
    db.add_all([a1, a2, a3])
    db.flush()

    db.add_all(
        [
            ActivityCoupon(
                activity_id=a1.id,
                name="无门槛券",
                kind="no_threshold",
                min_amount=Decimal("0"),
                discount_amount=Decimal("3.00"),
                coin_cost=20,
                stock_per_hour=8,
                sort=0,
                valid_hours=168,
            ),
            ActivityCoupon(
                activity_id=a1.id,
                name="满减券",
                kind="full_reduce",
                min_amount=Decimal("40.00"),
                discount_amount=Decimal("8.00"),
                coin_cost=30,
                stock_per_hour=10,
                sort=1,
                valid_hours=168,
            ),
            ActivityCoupon(
                activity_id=a1.id,
                name="爆品券",
                kind="hot",
                min_amount=Decimal("20.00"),
                discount_amount=Decimal("5.00"),
                coin_cost=15,
                stock_per_hour=6,
                category_id=food_id,
                sort=2,
                valid_hours=168,
            ),
            ActivityCoupon(
                activity_id=a2.id,
                name="新人无门槛5元",
                kind="no_threshold",
                min_amount=Decimal("0"),
                discount_amount=Decimal("5.00"),
                coin_cost=0,
                stock_per_hour=0,
                sort=0,
                stage=1,
                valid_hours=24,
            ),
            ActivityCoupon(
                activity_id=a2.id,
                name="新人无门槛10元",
                kind="no_threshold",
                min_amount=Decimal("0"),
                discount_amount=Decimal("10.00"),
                coin_cost=0,
                stock_per_hour=0,
                sort=1,
                stage=2,
                valid_hours=24,
            ),
            ActivityCoupon(
                activity_id=a2.id,
                name="新人无门槛20元",
                kind="no_threshold",
                min_amount=Decimal("0"),
                discount_amount=Decimal("20.00"),
                coin_cost=0,
                stock_per_hour=0,
                sort=2,
                stage=3,
                valid_hours=24,
            ),
            ActivityCoupon(
                activity_id=a3.id,
                name="生鲜爆品券",
                kind="hot",
                min_amount=Decimal("30.00"),
                discount_amount=Decimal("6.00"),
                coin_cost=18,
                stock_per_hour=8,
                category_id=food_id,
                sort=0,
                valid_hours=168,
            ),
        ]
    )
    db.commit()


def seed_activity_enrollments(db: Session) -> None:
    """邀请全部商家参与活动；merchant01 的签到/新人活动默认审核通过便于演示。"""
    from datetime import datetime

    if db.query(Activity).count() == 0:
        seed_activities(db)
    if db.query(ActivityEnrollment).count() > 0:
        return

    now = datetime.utcnow()
    activities = db.query(Activity).order_by(Activity.id.asc()).all()
    merchants = db.query(Merchant).order_by(Merchant.id.asc()).all()
    enroll_map: dict[tuple[int, int], ActivityEnrollment] = {}
    for a in activities:
        for m in merchants:
            e = ActivityEnrollment(
                activity_id=a.id,
                merchant_id=m.id,
                status="invited",
                invited_at=now,
            )
            db.add(e)
            db.flush()
            enroll_map[(a.id, m.id)] = e

    m01 = (
        db.query(Merchant)
        .join(User, User.id == Merchant.user_id)
        .filter(User.username == "merchant01")
        .first()
    )
    demo_themes = {"signin", "newuser"}
    for a in activities:
        if a.theme not in demo_themes or not m01:
            continue
        e = enroll_map.get((a.id, m01.id))
        _fill_demo_enrollment(db, e, m01, a, now)
    db.commit()


def _fill_demo_enrollment(
    db: Session,
    enrollment: ActivityEnrollment | None,
    merchant: Merchant,
    activity: Activity,
    now,
) -> None:
    if not enrollment:
        return
    products = (
        db.query(Product)
        .filter(Product.merchant_id == merchant.id, Product.status == "on_sale")
        .order_by(Product.id.asc())
        .limit(8)
        .all()
    )
    coupons = (
        db.query(ActivityCoupon)
        .filter(ActivityCoupon.activity_id == activity.id)
        .all()
    )
    if not products or not coupons:
        return
    existing_pids = {p.product_id for p in enrollment.products}
    existing_cids = {c.coupon_id for c in enrollment.coupons}
    existing_pairs = {
        (row.product_id, row.coupon_id) for row in (enrollment.product_coupons or [])
    }
    enrollment.status = "approved"
    enrollment.submitted_at = enrollment.submitted_at or now
    enrollment.reviewed_at = now
    for p in products:
        if p.id not in existing_pids:
            db.add(ActivityEnrollmentProduct(enrollment_id=enrollment.id, product_id=p.id))
    for c in coupons:
        if c.id not in existing_cids:
            db.add(ActivityEnrollmentCoupon(enrollment_id=enrollment.id, coupon_id=c.id))
    for p in products:
        for c in coupons:
            if (p.id, c.id) not in existing_pairs:
                db.add(
                    ActivityEnrollmentProductCoupon(
                        enrollment_id=enrollment.id,
                        product_id=p.id,
                        coupon_id=c.id,
                    )
                )


def upgrade_newcomer_activity(db: Session) -> None:
    """已有库升级：新人活动主图 + 三阶段无门槛券 + merchant01 会场商品。"""
    from datetime import datetime

    from app.models import UserCoupon

    ensure_activity_cover(COVER_SIGNIN)
    newuser_cover = ensure_activity_cover(COVER_NEWUSER)
    act = db.query(Activity).filter(Activity.theme == "newuser").first()
    if not act:
        return

    act.title = "新人专享"
    act.subtitle = "注册成功 好礼到账"
    act.cover_url = newuser_cover

    wanted = [
        (1, "新人无门槛5元", Decimal("5.00")),
        (2, "新人无门槛10元", Decimal("10.00")),
        (3, "新人无门槛20元", Decimal("20.00")),
    ]
    existing = (
        db.query(ActivityCoupon).filter(ActivityCoupon.activity_id == act.id).all()
    )
    by_stage = {int(c.stage or 0): c for c in existing if int(c.stage or 0) > 0}
    for stage, name, amount in wanted:
        row = by_stage.get(stage)
        if row:
            row.name = name
            row.kind = "no_threshold"
            row.min_amount = Decimal("0")
            row.discount_amount = amount
            row.coin_cost = 0
            row.stock_per_hour = 0
            row.valid_hours = 24
            row.sort = stage - 1
        else:
            db.add(
                ActivityCoupon(
                    activity_id=act.id,
                    name=name,
                    kind="no_threshold",
                    min_amount=Decimal("0"),
                    discount_amount=amount,
                    coin_cost=0,
                    stock_per_hour=0,
                    sort=stage - 1,
                    stage=stage,
                    valid_hours=24,
                )
            )

    leftovers = [c for c in existing if int(c.stage or 0) == 0]
    for c in leftovers:
        claimed = (
            db.query(UserCoupon.id).filter(UserCoupon.coupon_id == c.id).first()
        )
        if claimed:
            continue
        db.query(ActivityEnrollmentCoupon).filter(
            ActivityEnrollmentCoupon.coupon_id == c.id
        ).delete(synchronize_session=False)
        db.delete(c)

    signin = db.query(Activity).filter(Activity.theme == "signin").first()
    if signin:
        for c in (
            db.query(ActivityCoupon)
            .filter(ActivityCoupon.activity_id == signin.id)
            .all()
        ):
            c.valid_hours = 168

    db.flush()

    m01 = (
        db.query(Merchant)
        .join(User, User.id == Merchant.user_id)
        .filter(User.username == "merchant01")
        .first()
    )
    if m01:
        now = datetime.utcnow()
        e = (
            db.query(ActivityEnrollment)
            .filter(
                ActivityEnrollment.activity_id == act.id,
                ActivityEnrollment.merchant_id == m01.id,
            )
            .first()
        )
        if not e:
            e = ActivityEnrollment(
                activity_id=act.id,
                merchant_id=m01.id,
                status="invited",
                invited_at=now,
            )
            db.add(e)
            db.flush()
        _fill_demo_enrollment(db, e, m01, act, now)

    for e in db.query(ActivityEnrollment).all():
        if e.product_coupons or not e.products or not e.coupons:
            continue
        pairs = {(row.product_id, row.coupon_id) for row in e.product_coupons}
        for p in e.products:
            for c in e.coupons:
                if (p.product_id, c.coupon_id) not in pairs:
                    db.add(
                        ActivityEnrollmentProductCoupon(
                            enrollment_id=e.id,
                            product_id=p.product_id,
                            coupon_id=c.coupon_id,
                        )
                    )
    db.commit()


def _fill_hot_enrollment(
    db: Session,
    enrollment: ActivityEnrollment | None,
    merchant: Merchant,
    now,
) -> None:
    from app.services.seckill import biz_date, dump_slots

    if not enrollment:
        return
    products = (
        db.query(Product)
        .filter(Product.merchant_id == merchant.id, Product.status == "on_sale")
        .order_by(Product.id.asc())
        .limit(6)
        .all()
    )
    if not products:
        return
    today = biz_date()
    existing = {p.product_id: p for p in (enrollment.products or [])}
    enrollment.status = "approved"
    enrollment.submitted_at = enrollment.submitted_at or now
    enrollment.reviewed_at = now
    enrollment.review_note = ""
    slots = dump_slots(["morning", "noon", "evening"])
    for p in products:
        sale = (Decimal(p.price) * Decimal("0.69")).quantize(Decimal("0.01"))
        if sale >= Decimal(p.price):
            sale = max(Decimal("1.00"), Decimal(p.price) - Decimal("1.00"))
        row = existing.get(p.id)
        if row:
            row.seckill_price = sale
            row.quota = 30
            row.sold_qty = 0
            row.slots = slots
            row.biz_date = today
        else:
            db.add(
                ActivityEnrollmentProduct(
                    enrollment_id=enrollment.id,
                    product_id=p.id,
                    seckill_price=sale,
                    quota=30,
                    sold_qty=0,
                    slots=slots,
                    biz_date=today,
                )
            )


def upgrade_hot_activity(db: Session) -> None:
    """已有库升级：秒杀主图、三场次 demo 商品。"""
    from datetime import datetime

    hot_cover = ensure_activity_cover(COVER_HOT)
    act = db.query(Activity).filter(Activity.theme == "hot").first()
    if not act:
        return
    act.title = "限时秒杀"
    act.subtitle = "这场福利不等你 · 每日三场"
    act.cover_url = hot_cover

    m01 = (
        db.query(Merchant)
        .join(User, User.id == Merchant.user_id)
        .filter(User.username == "merchant01")
        .first()
    )
    now = datetime.utcnow()
    if m01:
        e = (
            db.query(ActivityEnrollment)
            .options(selectinload(ActivityEnrollment.products))
            .filter(
                ActivityEnrollment.activity_id == act.id,
                ActivityEnrollment.merchant_id == m01.id,
            )
            .first()
        )
        if not e:
            e = ActivityEnrollment(
                activity_id=act.id,
                merchant_id=m01.id,
                status="invited",
                invited_at=now,
            )
            db.add(e)
            db.flush()
        _fill_hot_enrollment(db, e, m01, now)
    db.commit()


def fill_product_covers(db: Session) -> None:
    """已有库为商品补封面图（仅覆盖空值，保留商家自行上传的图）。

    图片由 scripts/gen_product_images.py 生成，规则见 seed_cover_url。
    """
    rows = db.query(Product).order_by(Product.id.asc()).all()
    changed = False
    for i, p in enumerate(rows):
        if p.cover_url:
            continue
        p.cover_url = seed_cover_url(i)
        changed = True
    if changed:
        db.commit()
