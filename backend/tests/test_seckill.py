"""限时秒杀：三场次、折后价库存、未开场不可买、跨日清空、预约提醒。"""

from datetime import datetime, timedelta
from decimal import Decimal

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.auth.jwt import create_access_token, hash_password
from app.database import Base, get_db
from app.main import app
from app.models import (
    Activity,
    ActivityEnrollment,
    ActivityEnrollmentProduct,
    ActivityNotify,
    Category,
    Merchant,
    Product,
    SeckillReminder,
    User,
)
from app.services.seckill import expire_hot_enrollments, flush_seckill_reminders, session_state

PREFIX = "/api/v1"


@pytest.fixture()
def db_session():
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    Base.metadata.create_all(bind=engine)
    Session = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    session = Session()

    now = datetime.utcnow()
    session.add_all(
        [
            User(
                id=1,
                username="user01",
                password_hash=hash_password("123456"),
                nickname="用户",
                role="user",
                created_at=now,
            ),
            User(
                id=3,
                username="merchant01",
                password_hash=hash_password("123456"),
                nickname="商家",
                role="merchant",
                created_at=now,
            ),
        ]
    )
    session.flush()
    session.add(Merchant(id=1, user_id=3, shop_name="演示店", status="active"))
    session.add(Category(id=1, name="食品生鲜", sort=0))
    session.flush()
    session.add(
        Product(
            id=1,
            merchant_id=1,
            category_id=1,
            title="秒杀测试商品",
            price=Decimal("100.00"),
            original_price=Decimal("120.00"),
            stock=50,
            status="on_sale",
        )
    )
    session.add(
        Activity(
            id=1,
            title="限时秒杀",
            subtitle="每日三场",
            cover_url="/uploads/activity-hot.png",
            theme="hot",
            status="online",
            sort=0,
        )
    )
    session.flush()
    session.add(
        ActivityEnrollment(
            id=1,
            activity_id=1,
            merchant_id=1,
            status="invited",
            invited_at=now,
        )
    )
    session.commit()

    def override():
        yield session

    app.dependency_overrides[get_db] = override
    yield session
    app.dependency_overrides.clear()
    session.close()


@pytest.fixture()
def client(db_session):
    return TestClient(app)


def user_auth():
    return {"Authorization": f"Bearer {create_access_token({'sub': '1', 'role': 'user'})}"}


def merchant_auth():
    return {"Authorization": f"Bearer {create_access_token({'sub': '3', 'role': 'merchant'})}"}


def _approve(db_session):
    e = db_session.get(ActivityEnrollment, 1)
    e.status = "approved"
    e.reviewed_at = datetime.utcnow()
    db_session.commit()


def test_merchant_enroll_seckill_and_list(client, db_session):
    res = client.put(
        f"{PREFIX}/merchant/activities/1/enroll",
        headers=merchant_auth(),
        json={
            "items": [
                {
                    "product_id": 1,
                    "seckill_price": "69.00",
                    "quota": 10,
                    "slots": ["morning", "noon", "evening"],
                }
            ]
        },
    )
    assert res.status_code == 200, res.text
    assert res.json()["data"]["status"] == "pending"
    prod = res.json()["data"]["products"][0]
    assert prod["seckill_price"] == "69.00"
    assert prod["quota"] == 10
    assert "morning" in prod["slots"]

    _approve(db_session)
    listed = client.get(f"{PREFIX}/activities/1/products")
    assert listed.status_code == 200
    items = listed.json()["data"]["items"]
    assert items
    assert items[0]["seckill_price"] == "69.00"
    assert items[0]["remain_qty"] == 10


def test_cannot_buy_before_slot(client, db_session):
    state = session_state()
    current = (state.get("current") or {}).get("key")
    other = next((s["key"] for s in state["slots"] if s["key"] != current), "evening")
    db_session.add(
        ActivityEnrollmentProduct(
            enrollment_id=1,
            product_id=1,
            seckill_price=Decimal("69.00"),
            quota=10,
            sold_qty=0,
            slots=other,
            biz_date=state["biz_date"],
        )
    )
    _approve(db_session)
    res = client.post(
        f"{PREFIX}/orders",
        headers=user_auth(),
        json={
            "address": "测试地址",
            "items": [{"product_id": 1, "quantity": 1}],
            "seckill_activity_id": 1,
        },
    )
    assert res.status_code == 400


def test_buy_live_seckill_records_official_discount(client, db_session):
    state = session_state()
    if not state.get("current"):
        pytest.skip("当前不在秒杀开售时段")
    db_session.add(
        ActivityEnrollmentProduct(
            enrollment_id=1,
            product_id=1,
            seckill_price=Decimal("69.00"),
            quota=10,
            sold_qty=0,
            slots="morning,noon,evening",
            biz_date=state["biz_date"],
        )
    )
    _approve(db_session)
    res = client.post(
        f"{PREFIX}/orders",
        headers=user_auth(),
        json={
            "address": "测试地址",
            "items": [{"product_id": 1, "quantity": 1}],
            "seckill_activity_id": 1,
        },
    )
    assert res.status_code == 200, res.text
    data = res.json()["data"]
    assert float(data["total_amount"]) == 69
    assert float(data["official_discount"]) == 51
    row = db_session.get(ActivityEnrollmentProduct, 1)
    db_session.refresh(row)
    assert row.sold_qty == 1


def test_daily_expire_requires_reapply(client, db_session):
    yesterday = (datetime.utcnow() + timedelta(hours=8) - timedelta(days=1)).strftime("%Y-%m-%d")
    db_session.add(
        ActivityEnrollmentProduct(
            enrollment_id=1,
            product_id=1,
            seckill_price=Decimal("69.00"),
            quota=10,
            sold_qty=2,
            slots="morning,noon,evening",
            biz_date=yesterday,
        )
    )
    _approve(db_session)
    expire_hot_enrollments(db_session)
    db_session.commit()
    e = db_session.get(ActivityEnrollment, 1)
    db_session.refresh(e)
    assert e.status == "invited"
    listed = client.get(f"{PREFIX}/activities/1/products")
    assert listed.json()["data"]["items"] == []


def test_remind_flushes_near_start(client, db_session):
    state = session_state()
    slot = (state.get("current") or state.get("next") or state["slots"][0])["key"]
    res = client.post(
        f"{PREFIX}/activities/1/remind",
        headers=user_auth(),
        json={"product_id": 1, "slot": slot},
    )
    assert res.status_code == 200, res.text
    reminder = db_session.query(SeckillReminder).first()
    assert reminder is not None
    if state.get("current") or (
        state.get("next") and int(state["next"].get("remain_seconds") or 0) <= 30 * 60
    ):
        assert reminder.notified == 1
        assert db_session.query(ActivityNotify).count() == 1
        inbox = client.get(f"{PREFIX}/inbox/reminders", headers=user_auth())
        assert inbox.status_code == 200
        assert inbox.json()["data"]["items"]
    else:
        flush_seckill_reminders(db_session, now=datetime.utcnow() + timedelta(hours=8))
        db_session.commit()
