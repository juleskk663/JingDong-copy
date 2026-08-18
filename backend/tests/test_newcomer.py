"""新人三阶段活动：资格、发券、支付解锁、超时停发、券过期。"""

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
    ActivityCoupon,
    ActivityEnrollment,
    ActivityEnrollmentCoupon,
    ActivityEnrollmentProduct,
    Category,
    Merchant,
    NewcomerProgress,
    Product,
    User,
    UserCoupon,
)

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
                username="newbie",
                password_hash=hash_password("123456"),
                nickname="新人",
                role="user",
                created_at=now - timedelta(days=3),
            ),
            User(
                id=2,
                username="oldie",
                password_hash=hash_password("123456"),
                nickname="老人",
                role="user",
                created_at=now - timedelta(days=45),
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
            title="测试商品",
            price=Decimal("99.00"),
            stock=20,
            status="on_sale",
        )
    )
    act = Activity(
        id=1,
        title="新人专享",
        subtitle="注册成功 好礼到账",
        theme="newuser",
        status="online",
        sort=0,
    )
    session.add(act)
    session.flush()
    for stage, amount in ((1, "5.00"), (2, "10.00"), (3, "20.00")):
        session.add(
            ActivityCoupon(
                activity_id=1,
                name=f"新人无门槛{amount[:-3]}元",
                kind="no_threshold",
                min_amount=Decimal("0"),
                discount_amount=Decimal(amount),
                coin_cost=0,
                stock_per_hour=0,
                sort=stage - 1,
                stage=stage,
                valid_hours=24,
            )
        )
    session.flush()
    coupons = session.query(ActivityCoupon).filter(ActivityCoupon.activity_id == 1).all()
    e = ActivityEnrollment(
        activity_id=1,
        merchant_id=1,
        status="approved",
        submitted_at=now,
        reviewed_at=now,
    )
    session.add(e)
    session.flush()
    session.add(ActivityEnrollmentProduct(enrollment_id=e.id, product_id=1))
    for c in coupons:
        session.add(ActivityEnrollmentCoupon(enrollment_id=e.id, coupon_id=c.id))
    session.commit()
    yield session
    session.close()


@pytest.fixture()
def client(db_session):
    def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db
    yield TestClient(app)
    app.dependency_overrides.clear()


def auth(user_id: int = 1) -> dict:
    return {"Authorization": f"Bearer {create_access_token({'sub': str(user_id), 'role': 'user'})}"}


def claim(client, user_id: int = 1):
    res = client.post(f"{PREFIX}/activities/1/newcomer/claim", headers=auth(user_id))
    assert res.status_code == 200
    return res


def test_newcomer_visit_does_not_auto_grant(client):
    res = client.get(f"{PREFIX}/activities/1", headers=auth())
    assert res.status_code == 200
    nc = res.json()["data"]["newcomer"]
    assert nc["joined"] is False
    assert nc["claimed"] is False
    assert nc["stages"][0]["status"] == "claimable"
    assert nc["stage_ends_at"] is None
    coupons = client.get(f"{PREFIX}/users/me/coupons", headers=auth()).json()["data"]
    assert coupons == []


def test_newcomer_claim_starts_timer(client):
    claim(client)
    nc = client.get(f"{PREFIX}/activities/1", headers=auth()).json()["data"]["newcomer"]
    assert nc["joined"] is True
    assert nc["claimed"] is True
    assert nc["current_stage"] == 1
    assert nc["stages"][0]["status"] == "active"
    assert nc["stages"][1]["status"] == "locked"
    assert nc["stage_ends_at"]
    coupons = client.get(f"{PREFIX}/users/me/coupons", headers=auth()).json()["data"]
    unused = [c for c in coupons if c["status"] == "unused"]
    assert len(unused) == 1
    assert float(unused[0]["discount_amount"]) == 5
    assert unused[0]["remaining_seconds"] > 20 * 3600


def test_old_user_not_eligible(client):
    res = client.get(f"{PREFIX}/activities/1", headers=auth(2))
    assert res.status_code == 200
    nc = res.json()["data"]["newcomer"]
    assert nc["joined"] is False
    assert nc["reason"] == "too_old"
    assert client.post(f"{PREFIX}/activities/1/newcomer/claim", headers=auth(2)).status_code == 400
    coupons = client.get(f"{PREFIX}/users/me/coupons", headers=auth(2)).json()["data"]
    assert coupons == []


def test_pay_unlocks_next_coupons(client, db_session):
    claim(client)
    created = client.post(
        f"{PREFIX}/orders",
        headers=auth(),
        json={"items": [{"product_id": 1, "quantity": 1}]},
    )
    assert created.status_code == 200
    oid = created.json()["data"]["id"]
    pay = client.post(f"{PREFIX}/orders/{oid}/pay", headers=auth())
    assert pay.status_code == 200

    detail = client.get(f"{PREFIX}/activities/1", headers=auth()).json()["data"]["newcomer"]
    assert detail["paid_orders"] == 1
    assert detail["current_stage"] == 2
    assert detail["stages"][0]["status"] == "done"
    assert detail["stages"][1]["status"] == "active"

    created2 = client.post(
        f"{PREFIX}/orders",
        headers=auth(),
        json={"items": [{"product_id": 1, "quantity": 1}]},
    )
    oid2 = created2.json()["data"]["id"]
    client.post(f"{PREFIX}/orders/{oid2}/pay", headers=auth())
    detail2 = client.get(f"{PREFIX}/activities/1", headers=auth()).json()["data"]["newcomer"]
    assert detail2["paid_orders"] == 2
    assert detail2["current_stage"] == 3
    assert all(s["status"] == "done" for s in detail2["stages"])
    coupons = client.get(f"{PREFIX}/users/me/coupons", headers=auth()).json()["data"]
    amounts = sorted(float(c["discount_amount"]) for c in coupons if c["status"] == "unused")
    assert amounts == [5.0, 10.0, 20.0]


def test_stage_timeout_stops_next_coupon(client, db_session):
    claim(client)
    progress = db_session.query(NewcomerProgress).filter(NewcomerProgress.user_id == 1).first()
    progress.stage_started_at = datetime.utcnow() - timedelta(hours=25)
    db_session.commit()

    detail = client.get(f"{PREFIX}/activities/1", headers=auth()).json()["data"]["newcomer"]
    assert detail["stopped"] is True
    assert detail["stages"][0]["status"] == "missed"

    created = client.post(
        f"{PREFIX}/orders",
        headers=auth(),
        json={"items": [{"product_id": 1, "quantity": 1}]},
    )
    oid = created.json()["data"]["id"]
    client.post(f"{PREFIX}/orders/{oid}/pay", headers=auth())
    coupons = client.get(f"{PREFIX}/users/me/coupons", headers=auth()).json()["data"]
    amounts = [float(c["discount_amount"]) for c in coupons]
    assert amounts == [5.0]


def test_cannot_claim_newcomer_coupon_with_coins(client, db_session):
    coupon = (
        db_session.query(ActivityCoupon)
        .filter(ActivityCoupon.activity_id == 1, ActivityCoupon.stage == 1)
        .first()
    )
    res = client.post(
        f"{PREFIX}/activities/1/coupons/{coupon.id}/claim",
        headers=auth(),
    )
    assert res.status_code == 400


def test_expired_coupon_not_usable(client, db_session):
    claim(client)
    uc = db_session.query(UserCoupon).filter(UserCoupon.user_id == 1).first()
    uc.expires_at = datetime.utcnow() - timedelta(minutes=1)
    db_session.commit()

    res = client.post(
        f"{PREFIX}/orders",
        headers=auth(),
        json={"items": [{"product_id": 1, "quantity": 1}], "user_coupon_id": uc.id},
    )
    assert res.status_code == 400
    coupons = client.get(f"{PREFIX}/users/me/coupons", headers=auth()).json()["data"]
    assert coupons[0]["status"] == "expired"


def test_coupon_expiry_inbox_remind(client, db_session):
    claim(client)
    now = datetime.utcnow()
    uc = db_session.query(UserCoupon).filter(UserCoupon.user_id == 1).first()
    uc.expires_at = now + timedelta(minutes=20)
    db_session.add(
        UserCoupon(
            user_id=1,
            coupon_id=uc.coupon_id,
            activity_id=1,
            name="还早的券",
            hour_key="later",
            status="unused",
            expires_at=now + timedelta(hours=2),
        )
    )
    db_session.commit()

    unread = client.get(f"{PREFIX}/inbox/unread", headers=auth())
    assert unread.status_code == 200
    assert unread.json()["data"]["remind"] >= 1

    items = client.get(f"{PREFIX}/inbox/reminders", headers=auth()).json()["data"]["items"]
    expire_items = [x for x in items if x["kind"] == "coupon_expire"]
    assert len(expire_items) == 1
    assert "分钟" in expire_items[0]["preview"]

    client.get(f"{PREFIX}/inbox/unread", headers=auth())
    again = client.get(f"{PREFIX}/inbox/reminders", headers=auth()).json()["data"]["items"]
    assert len([x for x in again if x["kind"] == "coupon_expire"]) == 1


def merchant_auth() -> dict:
    return {
        "Authorization": f"Bearer {create_access_token({'sub': '3', 'role': 'merchant'})}"
    }


def test_merchant_withdraw_removes_activity_products(client):
    before = client.get(f"{PREFIX}/activities/1/products").json()["data"]["items"]
    assert any(p["id"] == 1 for p in before)

    res = client.post(f"{PREFIX}/merchant/activities/1/withdraw", headers=merchant_auth())
    assert res.status_code == 200
    assert res.json()["data"]["status"] == "withdrawn"
    assert res.json()["data"]["products"] == []

    after = client.get(f"{PREFIX}/activities/1/products").json()["data"]["items"]
    assert after == []

    again = client.post(f"{PREFIX}/merchant/activities/1/withdraw", headers=merchant_auth())
    assert again.status_code == 400
