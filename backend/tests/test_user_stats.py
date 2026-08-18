"""用户统计 pytest：年度/本月消费需排除已退款订单金额。"""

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
from app.models import Refund, Order, User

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
    session.add(
        User(
            id=1,
            username="user01",
            password_hash=hash_password("123456"),
            nickname="测试用户",
            role="user",
            created_at=now - timedelta(days=60),
        )
    )

    # 同一时间点，确保落在“本月 + 本年度”范围内
    paid_at = now - timedelta(days=1)

    session.add_all(
        [
            Order(
                id=1,
                user_id=1,
                status="completed",
                total_amount=Decimal("100.00"),
                paid_at=paid_at,
                created_at=paid_at,
                address="addr",
            ),
            Order(
                id=2,
                user_id=1,
                status="completed",
                total_amount=Decimal("50.00"),
                paid_at=paid_at,
                created_at=paid_at,
                address="addr",
            ),
            Order(
                id=3,
                user_id=1,
                status="completed",
                total_amount=Decimal("30.00"),
                paid_at=paid_at,
                created_at=paid_at,
                address="addr",
            ),
        ]
    )

    # 订单 2：退款已完成 -> 不应计入消费
    session.add(
        Refund(
            id=1,
            order_id=2,
            user_id=1,
            status="completed",
            reason="test",
            created_at=paid_at,
        )
    )
    # 订单 3：退款被驳回 -> 应继续计入消费
    session.add(
        Refund(
            id=2,
            order_id=3,
            user_id=1,
            status="rejected",
            reason="test",
            created_at=paid_at,
        )
    )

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


def auth_header(user_id: int = 1, role: str = "user") -> dict:
    token = create_access_token({"sub": str(user_id), "role": role})
    return {"Authorization": f"Bearer {token}"}


def test_user_stats_exclude_completed_refund(client):
    res = client.get(
        f"{PREFIX}/users/me/stats",
        headers=auth_header(),
    )
    assert res.status_code == 200
    body = res.json()
    assert body["code"] == 0

    data = body["data"]
    # 订单 1（100）+ 订单 3（30）= 130；订单 2（50）因退款 completed 被排除
    assert float(data["month_amount"]) == 130.0
    assert float(data["year_amount"]) == 130.0


def test_user_stats_rejected_refund_still_counted(client, db_session):
    # 把订单 2 的退款状态从 completed 改成 rejected -> 应重新计入消费
    r = db_session.query(Refund).filter(Refund.id == 1).first()
    assert r is not None
    r.status = "rejected"
    db_session.commit()

    res = client.get(
        f"{PREFIX}/users/me/stats",
        headers=auth_header(),
    )
    assert res.status_code == 200
    body = res.json()
    data = body["data"]
    # 订单 1（100）+ 订单 2（50）+ 订单 3（30）= 180
    assert float(data["month_amount"]) == 180.0
    assert float(data["year_amount"]) == 180.0

