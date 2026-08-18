from decimal import Decimal

from sqlalchemy.orm import Session

from app.auth.jwt import hash_password
from app.models import User, Merchant, Category, Product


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
