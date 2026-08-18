"""首页个性化推荐 pytest。"""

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
    CartItem,
    Category,
    Merchant,
    Order,
    OrderItem,
    Product,
    SearchLog,
    User,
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

    session.add_all(
        [
            Category(id=1, name="推荐", sort=0),
            Category(id=2, name="手机数码", sort=1),
            Category(id=3, name="食品生鲜", sort=2),
        ]
    )
    session.add(
        User(
            id=1,
            username="user01",
            password_hash=hash_password("123456"),
            nickname="测试用户",
            role="user",
        )
    )
    session.add(Merchant(id=1, user_id=1, shop_name="测试店"))
    session.add_all(
        [
            Product(
                id=1,
                merchant_id=1,
                category_id=2,
                title="智能手机 Pro",
                price=Decimal("2999"),
                stock=10,
                status="on_sale",
                sold=100,
            ),
            Product(
                id=2,
                merchant_id=1,
                category_id=2,
                title="手机壳",
                price=Decimal("29"),
                stock=50,
                status="on_sale",
                sold=50,
            ),
            Product(
                id=3,
                merchant_id=1,
                category_id=3,
                title="蛋白粉",
                price=Decimal("199"),
                stock=30,
                status="on_sale",
                sold=80,
            ),
            Product(
                id=4,
                merchant_id=1,
                category_id=3,
                title="坚果礼盒",
                price=Decimal("88"),
                stock=20,
                status="on_sale",
                sold=40,
            ),
            Product(
                id=5,
                merchant_id=1,
                category_id=1,
                title="热销推荐",
                price=Decimal("66"),
                stock=99,
                status="on_sale",
                sold=200,
            ),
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
    yield TestClient(app)
    app.dependency_overrides.clear()


def auth_header(user_id: int = 1) -> dict:
    token = create_access_token({"sub": str(user_id), "role": "user"})
    return {"Authorization": f"Bearer {token}"}


def test_recommend_hot_without_login(client):
    res = client.get(f"{PREFIX}/products/recommend")
    assert res.status_code == 200
    body = res.json()
    assert body["code"] == 0
    assert body["data"]["strategy"] == "hot"
    assert len(body["data"]["items"]) >= 1
    assert body["data"]["items"][0]["sold"] >= body["data"]["items"][-1]["sold"]


def test_recommend_personalized_from_cart(client, db_session):
    db_session.add(CartItem(user_id=1, product_id=3, quantity=2))
    db_session.commit()

    res = client.get(f"{PREFIX}/products/recommend", headers=auth_header())
    assert res.status_code == 200
    body = res.json()
    assert body["data"]["strategy"] == "personalized"
    cat_ids = {p["category_id"] for p in body["data"]["items"]}
    assert 3 in cat_ids
    assert body["data"]["top_categories"][0]["category_id"] == 3


def test_recommend_from_search_log(client, db_session):
    db_session.add(
        SearchLog(user_id=1, keyword="蛋白粉", created_at=datetime.utcnow())
    )
    db_session.commit()

    res = client.get(f"{PREFIX}/products/recommend", headers=auth_header())
    assert res.status_code == 200
    items = res.json()["data"]["items"]
    titles = [p["title"] for p in items]
    assert any("蛋白粉" in t for t in titles)


def test_search_log_api(client):
    res = client.post(
        f"{PREFIX}/search/logs",
        json={"keyword": "手机"},
        headers=auth_header(),
    )
    assert res.status_code == 200
    assert res.json()["data"]["keyword"] == "手机"


def test_recommend_from_completed_order(client, db_session):
    order = Order(
        user_id=1,
        status="completed",
        total_amount=Decimal("2999"),
        completed_at=datetime.utcnow(),
    )
    db_session.add(order)
    db_session.flush()
    db_session.add(
        OrderItem(
            order_id=order.id,
            product_id=1,
            product_title="智能手机 Pro",
            price=Decimal("2999"),
            quantity=1,
        )
    )
    db_session.commit()

    res = client.get(f"{PREFIX}/products/recommend", headers=auth_header())
    assert res.status_code == 200
    top = res.json()["data"]["top_categories"]
    assert top and top[0]["category_id"] == 2
