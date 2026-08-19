"""商家侧接口 pytest 用例（内存 SQLite，独立运行不依赖外部服务）。

覆盖：鉴权边界 / 商品 CRUD 与上下架联动 / 越权隔离 / 发货状态机 /
退款审核全分支 / 拒绝理由必填 / 仲裁入口 / 48h 超时自动通过 / 催办优先排序。
"""
from datetime import datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.auth.jwt import create_access_token, hash_password
from app.database import Base, get_db
from app.main import app
from app.models import Category, Merchant, Product, Refund, User

PREFIX = "/api/v1"


# ---------- fixtures ----------


@pytest.fixture()
def db_session():
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    Base.metadata.create_all(bind=engine)
    Session = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    session = Session()

    session.add(Category(id=1, name="手机数码", sort=1))
    session.add_all(
        [
            User(id=1, username="user01", password_hash=hash_password("123456"),
                 nickname="测试用户", role="user"),
            User(id=2, username="merchant01", password_hash=hash_password("123456"),
                 nickname="UASports", role="merchant"),
            User(id=3, username="merchant02", password_hash=hash_password("123456"),
                 nickname="别家店铺", role="merchant"),
        ]
    )
    session.add_all(
        [
            Merchant(id=1, user_id=2, shop_name="UASports 健身工作室"),
            Merchant(id=2, user_id=3, shop_name="别家店铺"),
        ]
    )
    session.add_all(
        [
            Product(id=1, merchant_id=1, category_id=1, title="本店哑铃",
                    price=99.00, stock=100, status="on_sale", sold=0),
            Product(id=2, merchant_id=2, category_id=1, title="别家商品",
                    price=66.00, stock=50, status="on_sale", sold=0),
        ]
    )
    session.commit()
    yield session
    session.close()


@pytest.fixture()
def client(db_session):
    def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db
    yield TestClient(app)  # 不进入 with 上下文，避免 lifespan 触碰真实库
    app.dependency_overrides.clear()


def token_of(user_id: int, role: str) -> dict:
    token = create_access_token({"sub": str(user_id), "role": role})
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture()
def user_h():
    return token_of(1, "user")


@pytest.fixture()
def merchant_h():
    return token_of(2, "merchant")


@pytest.fixture()
def other_merchant_h():
    return token_of(3, "merchant")


def create_paid_order(client, user_h, product_id=1):
    """下单并支付，返回 order_id（状态应为 pending_ship）。"""
    resp = client.post(
        f"{PREFIX}/orders",
        json={"address": "测试地址", "items": [{"product_id": product_id, "quantity": 1}]},
        headers=user_h,
    )
    assert resp.status_code == 200, resp.text
    oid = resp.json()["data"]["id"]
    resp = client.post(f"{PREFIX}/orders/{oid}/pay", headers=user_h)
    assert resp.json()["data"]["status"] == "pending_ship"
    return oid


def create_refund_until(client, user_h, merchant_h, product_id=1):
    """走通 下单→支付→发货→收货→申请退款，返回 refund_id（pending）。"""
    oid = create_paid_order(client, user_h, product_id)
    client.post(f"{PREFIX}/merchant/orders/{oid}/ship", headers=merchant_h)
    client.post(f"{PREFIX}/orders/{oid}/confirm", headers=user_h)
    resp = client.post(f"{PREFIX}/refunds", json={"order_id": oid, "reason": "测试退款"}, headers=user_h)
    return resp.json()["data"]["id"]


# ---------- 鉴权边界 ----------


def test_unauthenticated_401(client):
    assert client.get(f"{PREFIX}/merchant/profile").status_code == 401


def test_user_role_forbidden_403(client, user_h):
    resp = client.get(f"{PREFIX}/merchant/profile", headers=user_h)
    assert resp.status_code == 403
    assert resp.json()["code"] == 403  # 统一响应格式，不包 detail


def test_merchant_profile(client, merchant_h):
    resp = client.get(f"{PREFIX}/merchant/profile", headers=merchant_h)
    data = resp.json()["data"]
    assert data["shop_name"] == "UASports 健身工作室"
    assert data["product_count"] == 1


# ---------- 商品管理 ----------


def test_product_crud_and_visibility(client, merchant_h):
    resp = client.post(f"{PREFIX}/merchant/products", json={
        "category_id": 1, "title": "新商品", "price": "19.90", "stock": 5,
        "cover_url": "https://example.com/img.jpg",
    }, headers=merchant_h)
    assert resp.status_code == 200
    pid = resp.json()["data"]["id"]

    resp = client.patch(f"{PREFIX}/merchant/products/{pid}",
                        json={"stock": 3, "price": "15.00"}, headers=merchant_h)
    assert resp.json()["data"]["stock"] == 3

    client.patch(f"{PREFIX}/merchant/products/{pid}", json={"status": "off_sale"}, headers=merchant_h)
    visible = any(p["id"] == pid for p in client.get(f"{PREFIX}/products?page_size=100").json()["data"]["items"])
    assert not visible, "下架商品不应在用户端可见"


def test_product_cover_url_required(client, merchant_h):
    """新建商品不带封面图应被拒绝（422）：保证主页商品都有图。"""
    resp = client.post(f"{PREFIX}/merchant/products", json={
        "category_id": 1, "title": "无图商品", "price": "9.90", "stock": 1,
    }, headers=merchant_h)
    assert resp.status_code == 422


def test_merchant_cannot_touch_others_product(client, other_merchant_h):
    resp = client.patch(f"{PREFIX}/merchant/products/1", json={"stock": 1}, headers=other_merchant_h)
    assert resp.status_code == 404


def test_invalid_product_status_rejected(client, merchant_h):
    resp = client.patch(f"{PREFIX}/merchant/products/1", json={"status": "bad"}, headers=merchant_h)
    assert resp.status_code == 400


# ---------- 发货 ----------


def test_ship_flow_and_idempotency(client, user_h, merchant_h):
    oid = create_paid_order(client, user_h)
    resp = client.post(f"{PREFIX}/merchant/orders/{oid}/ship", headers=merchant_h)
    assert resp.json()["data"]["status"] == "pending_receive"
    # 重复发货应失败（状态机约束）
    resp = client.post(f"{PREFIX}/merchant/orders/{oid}/ship", headers=merchant_h)
    assert resp.status_code == 400


def test_ship_other_merchant_order_404(client, user_h, other_merchant_h):
    oid = create_paid_order(client, user_h, product_id=1)  # 本店商品订单
    resp = client.post(f"{PREFIX}/merchant/orders/{oid}/ship", headers=other_merchant_h)
    assert resp.status_code == 404


# ---------- 退款审核 ----------


def test_refund_approve_full_flow(client, user_h, merchant_h):
    rid = create_refund_until(client, user_h, merchant_h)

    # approved 状态直接确认收货应失败（须先寄回）
    client.post(f"{PREFIX}/merchant/refunds/{rid}/approve", headers=merchant_h)
    resp = client.post(f"{PREFIX}/merchant/refunds/{rid}/confirm-return", headers=merchant_h)
    assert resp.status_code == 400

    resp = client.post(f"{PREFIX}/refunds/{rid}/return", json={"tracking": "SF001"}, headers=user_h)
    assert resp.json()["data"]["status"] == "returning"

    resp = client.post(f"{PREFIX}/merchant/refunds/{rid}/confirm-return", headers=merchant_h)
    assert resp.json()["data"]["status"] == "completed"


def test_refund_confirm_return_restores_stock(client, user_h, merchant_h, db_session):
    """退款完成后应回补本店商品库存、回退已售（P0 修复：原实现只改状态不回补）。"""
    # 购买 2 件：stock 100 -> 98, sold 0 -> 2
    resp = client.post(
        f"{PREFIX}/orders",
        json={"address": "测试地址", "items": [{"product_id": 1, "quantity": 2}]},
        headers=user_h,
    )
    oid = resp.json()["data"]["id"]
    client.post(f"{PREFIX}/orders/{oid}/pay", headers=user_h)
    client.post(f"{PREFIX}/merchant/orders/{oid}/ship", headers=merchant_h)
    client.post(f"{PREFIX}/orders/{oid}/confirm", headers=user_h)

    p = db_session.get(Product, 1)
    assert p.stock == 98 and p.sold == 2, "前置：下单已扣库存累已售"

    # 退款全流程
    resp = client.post(f"{PREFIX}/refunds", json={"order_id": oid, "reason": "退货"},
                       headers=user_h)
    rid = resp.json()["data"]["id"]
    client.post(f"{PREFIX}/merchant/refunds/{rid}/approve", headers=merchant_h)
    client.post(f"{PREFIX}/refunds/{rid}/return", json={"tracking": "SF002"}, headers=user_h)
    resp = client.post(f"{PREFIX}/merchant/refunds/{rid}/confirm-return", headers=merchant_h)
    assert resp.json()["data"]["status"] == "completed"

    db_session.refresh(p)
    assert p.stock == 100, "退款完成应回补库存"
    assert p.sold == 0, "退款完成应回退已售"


def test_refund_reject_requires_reason(client, user_h, merchant_h):
    rid = create_refund_until(client, user_h, merchant_h)
    resp = client.post(f"{PREFIX}/merchant/refunds/{rid}/reject", json={}, headers=merchant_h)
    assert resp.status_code == 422  # pydantic 校验：理由必填


def test_refund_reject_then_arbitrate(client, user_h, merchant_h):
    rid = create_refund_until(client, user_h, merchant_h)
    resp = client.post(f"{PREFIX}/merchant/refunds/{rid}/reject",
                       json={"reason": "已过退换期"}, headers=merchant_h)
    data = resp.json()["data"]
    assert data["status"] == "rejected" and data["reject_reason"] == "已过退换期"

    resp = client.post(f"{PREFIX}/refunds/{rid}/arbitrate", headers=user_h)
    assert resp.json()["data"]["status"] == "arbitrating"


def test_refund_auto_approve_after_timeout(client, user_h, merchant_h, db_session):
    rid = create_refund_until(client, user_h, merchant_h)
    # 把申请时间拨回 49 小时前，模拟商家迟迟未审核
    refund = db_session.get(Refund, rid)
    refund.created_at = datetime.utcnow() - timedelta(hours=49)
    db_session.commit()

    resp = client.get(f"{PREFIX}/refunds", headers=user_h)  # 用户查询触发惰性判定
    item = next(r for r in resp.json()["data"]["items"] if r["id"] == rid)
    assert item["status"] == "approved", "超 48h 未审应自动通过"


def test_urged_refund_listed_first(client, user_h, merchant_h):
    rid1 = create_refund_until(client, user_h, merchant_h)
    rid2 = create_refund_until(client, user_h, merchant_h)
    client.post(f"{PREFIX}/refunds/{rid2}/urge", headers=user_h)  # 后申请的被催办

    resp = client.get(f"{PREFIX}/merchant/refunds?status=pending", headers=merchant_h)
    items = resp.json()["data"]["items"]
    assert items[0]["id"] == rid2, "被催办的退款应排在最前"
    assert items[0]["urged_at"] is not None
