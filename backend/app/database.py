from sqlalchemy import create_engine, text, inspect
from sqlalchemy.orm import sessionmaker, DeclarativeBase

from app.config import settings

connect_args = {"check_same_thread": False} if settings.database_url.startswith("sqlite") else {}
engine = create_engine(settings.database_url, connect_args=connect_args)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class Base(DeclarativeBase):
    pass


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def ensure_schema():
    """SQLite create_all 不会补已有表的新列，启动时手动补齐。"""
    if not settings.database_url.startswith("sqlite"):
        return
    insp = inspect(engine)
    tables = insp.get_table_names()
    if "users" in tables:
        cols = {c["name"] for c in insp.get_columns("users")}
        alters = []
        if "avatar" not in cols:
            alters.append("ALTER TABLE users ADD COLUMN avatar VARCHAR(200) DEFAULT ''")
        if "gender" not in cols:
            alters.append("ALTER TABLE users ADD COLUMN gender VARCHAR(20) DEFAULT 'secret'")
        if "birthday" not in cols:
            alters.append("ALTER TABLE users ADD COLUMN birthday VARCHAR(20) DEFAULT ''")
        if "email" not in cols:
            alters.append("ALTER TABLE users ADD COLUMN email VARCHAR(100) DEFAULT ''")
        if "coins" not in cols:
            alters.append("ALTER TABLE users ADD COLUMN coins INTEGER DEFAULT 0")
        if alters:
            with engine.begin() as conn:
                for sql in alters:
                    conn.execute(text(sql))

    if "product_reviews" in tables:
        rcols = {c["name"] for c in insp.get_columns("product_reviews")}
        if "is_anonymous" not in rcols:
            with engine.begin() as conn:
                conn.execute(
                    text(
                        "ALTER TABLE product_reviews ADD COLUMN is_anonymous INTEGER DEFAULT 0"
                    )
                )

    if "refunds" in tables:
        rcols = {c["name"] for c in insp.get_columns("refunds")}
        alters = []
        if "reject_reason" not in rcols:
            alters.append("ALTER TABLE refunds ADD COLUMN reject_reason TEXT DEFAULT ''")
        if "return_tracking" not in rcols:
            alters.append(
                "ALTER TABLE refunds ADD COLUMN return_tracking VARCHAR(100) DEFAULT ''"
            )
        if "urged_at" not in rcols:
            alters.append("ALTER TABLE refunds ADD COLUMN urged_at DATETIME")
        # 仲裁相关字段
        if "arbitrate_note" not in rcols:
            alters.append("ALTER TABLE refunds ADD COLUMN arbitrate_note TEXT DEFAULT ''")
        if "arbitrated_at" not in rcols:
            alters.append("ALTER TABLE refunds ADD COLUMN arbitrated_at DATETIME")
        if "arbitrated_by" not in rcols:
            alters.append("ALTER TABLE refunds ADD COLUMN arbitrated_by INTEGER")
        if alters:
            with engine.begin() as conn:
                for sql in alters:
                    conn.execute(text(sql))

    if "merchants" in tables:
        mcols = {c["name"] for c in insp.get_columns("merchants")}
        if "contact_phone" not in mcols:
            with engine.begin() as conn:
                conn.execute(
                    text("ALTER TABLE merchants ADD COLUMN contact_phone VARCHAR(20) DEFAULT ''")
                )

    if "products" in tables:
        pcols = {c["name"] for c in insp.get_columns("products")}
        if "province" not in pcols:
            with engine.begin() as conn:
                conn.execute(
                    text("ALTER TABLE products ADD COLUMN province VARCHAR(20) DEFAULT ''")
                )

    if "cs_sessions" in tables:
        ccols = {c["name"] for c in insp.get_columns("cs_sessions")}
        if "hidden_by_user" not in ccols:
            with engine.begin() as conn:
                conn.execute(
                    text("ALTER TABLE cs_sessions ADD COLUMN hidden_by_user INTEGER DEFAULT 0")
                )

    if "orders" in tables:
        ocols = {c["name"] for c in insp.get_columns("orders")}
        oalters = []
        if "user_coupon_id" not in ocols:
            oalters.append("ALTER TABLE orders ADD COLUMN user_coupon_id INTEGER")
        if "coupon_discount" not in ocols:
            oalters.append(
                "ALTER TABLE orders ADD COLUMN coupon_discount NUMERIC(10, 2) DEFAULT 0"
            )
        if "official_discount" not in ocols:
            oalters.append(
                "ALTER TABLE orders ADD COLUMN official_discount NUMERIC(10, 2) DEFAULT 0"
            )
        if oalters:
            with engine.begin() as conn:
                for sql in oalters:
                    conn.execute(text(sql))

    if "activity_coupons" in tables:
        acols = {c["name"] for c in insp.get_columns("activity_coupons")}
        aalters = []
        if "stage" not in acols:
            aalters.append("ALTER TABLE activity_coupons ADD COLUMN stage INTEGER DEFAULT 0")
        if "valid_hours" not in acols:
            aalters.append(
                "ALTER TABLE activity_coupons ADD COLUMN valid_hours INTEGER DEFAULT 168"
            )
        if aalters:
            with engine.begin() as conn:
                for sql in aalters:
                    conn.execute(text(sql))

    if "user_coupons" in tables:
        ucols = {c["name"] for c in insp.get_columns("user_coupons")}
        if "expires_at" not in ucols:
            with engine.begin() as conn:
                conn.execute(text("ALTER TABLE user_coupons ADD COLUMN expires_at DATETIME"))

    if "activity_enrollment_products" in tables:
        ecols = {c["name"] for c in insp.get_columns("activity_enrollment_products")}
        ealters = []
        if "seckill_price" not in ecols:
            ealters.append(
                "ALTER TABLE activity_enrollment_products ADD COLUMN seckill_price NUMERIC(10, 2) DEFAULT 0"
            )
        if "quota" not in ecols:
            ealters.append(
                "ALTER TABLE activity_enrollment_products ADD COLUMN quota INTEGER DEFAULT 0"
            )
        if "sold_qty" not in ecols:
            ealters.append(
                "ALTER TABLE activity_enrollment_products ADD COLUMN sold_qty INTEGER DEFAULT 0"
            )
        if "slots" not in ecols:
            ealters.append(
                "ALTER TABLE activity_enrollment_products ADD COLUMN slots VARCHAR(40) DEFAULT ''"
            )
        if "biz_date" not in ecols:
            ealters.append(
                "ALTER TABLE activity_enrollment_products ADD COLUMN biz_date VARCHAR(10) DEFAULT ''"
            )
        if ealters:
            with engine.begin() as conn:
                for sql in ealters:
                    conn.execute(text(sql))

    # 管理员操作日志表（如果不存在则创建）
    if "admin_logs" not in tables:
        # 表不存在，通过 create_all 创建
        from app.models import AdminLog
        Base.metadata.create_all(bind=engine, tables=[AdminLog.__table__])
