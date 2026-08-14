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
