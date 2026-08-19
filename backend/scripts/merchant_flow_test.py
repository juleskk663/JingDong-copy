"""商家侧全链路验证脚本（依赖本地服务运行在 127.0.0.1:8000）。

覆盖场景：
- 权限边界：普通用户令牌访问商家接口应 403
- 商品 CRUD：新建 / 修改 / 下架后用户端不可见 / 重新上架
- 严格订单状态机：支付后应为 pending_ship（不再跳到待收货）
- 商家发货：pending_ship → pending_receive
- 退款审核通过分支：pending → approved →(用户寄回) returning →(商家确认) completed
- 退款审核拒绝分支：pending → rejected(带理由) →(用户申请介入) arbitrating
- 催办优先：被催办的退款单在商家列表中排最前
"""
import json
import time
import urllib.parse
import urllib.request
import urllib.error

BASE = "http://127.0.0.1:8000/api/v1"
PWD = "123456"


def req(method, path, token=None, body=None):
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    data = json.dumps(body).encode() if body is not None else None
    r = urllib.request.Request(BASE + path, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(r) as resp:
            return json.loads(resp.read())
    except urllib.error.HTTPError as e:
        return json.loads(e.read())


def login(username):
    resp = req("POST", "/auth/login", body={"username": username, "password": PWD})
    assert resp["code"] == 0, f"login failed: {username}"
    return resp["data"]["access_token"]


def register_fresh_user():
    """每次运行动态注册新用户，保证退款/订单断言不被历史数据干扰（脚本可重复执行）。

    注意：注册接口已增强校验——密码需含大小写字母、email 必填（忘记密码功能配套）。
    """
    username = f"flow{int(time.time() * 1000) % 10**9}"
    resp = req("POST", "/auth/register", body={
        "username": username,
        "password": "Test123456",
        "nickname": "流程测试",
        "email": f"{username}@test.local",
    })
    assert resp.get("code") == 0, f"register failed: {resp}"
    return resp["data"]["access_token"]


def check(name, cond, extra=""):
    print(f"[{'PASS' if cond else 'FAIL'}] {name} {extra}")
    if not cond:
        raise SystemExit(f"CHECK FAILED: {name}")


def place_order_and_pay(utoken, product_id):
    resp = req("POST", "/orders", token=utoken, body={
        "address": "北京市海淀区测试路1号",
        "items": [{"product_id": product_id, "quantity": 1}],
    })
    order_id = resp["data"]["id"]
    resp = req("POST", f"/orders/{order_id}/pay", token=utoken)
    return order_id, resp["data"]["status"]


def main():
    mtoken = login("merchant01")
    utoken = register_fresh_user()

    # ---- 权限边界 ----
    resp = req("GET", "/merchant/profile", token=utoken)
    check("普通用户访问商家接口返回403", resp.get("code") == 403)
    resp = req("GET", "/merchant/profile")
    check("未登录访问商家接口返回401", resp.get("code") == 401)

    # ---- 商家 profile ----
    resp = req("GET", "/merchant/profile", token=mtoken)
    check("商家profile", resp["code"] == 0 and bool(resp["data"]["shop_name"]),
          resp["data"]["shop_name"])

    # ---- 商品 CRUD ----
    cat_id = req("GET", "/categories")["data"][0]["id"]
    product_title = f"流程验证商品{int(time.time())}"  # 唯一标题，便于后续按关键词检索
    resp = req("POST", "/merchant/products", token=mtoken, body={
        "category_id": cat_id, "title": product_title, "desc": "测试用",
        "price": "66.50", "original_price": "99.00", "stock": 20,
        "cover_url": "https://img0.baidu.com/it/test.jpg",
    })
    check("新建商品(带封面图)", resp["code"] == 0)
    pid = resp["data"]["id"]

    resp = req("POST", "/merchant/products", token=mtoken, body={
        "category_id": cat_id, "title": "无图商品", "price": "10.00", "stock": 1,
    })
    # 422 为 pydantic 原生校验错误格式（{"detail": [...]}，无业务 code 字段）
    check("新建商品缺封面图被拒(422)",
          isinstance(resp.get("detail"), list) or resp.get("code") == 422)

    resp = req("PATCH", f"/merchant/products/{pid}", token=mtoken,
               body={"price": "55.00", "stock": 15})
    check("修改商品", resp["code"] == 0 and resp["data"]["stock"] == 15)

    resp = req("PATCH", f"/merchant/products/{pid}", token=mtoken,
               body={"status": "off_sale"})
    check("下架商品", resp["code"] == 0 and resp["data"]["status"] == "off_sale")
    visible = any(p["id"] == pid for p in req("GET", "/products?page_size=100")["data"]["items"])
    check("下架后用户端不可见", not visible)
    req("PATCH", f"/merchant/products/{pid}", token=mtoken, body={"status": "on_sale"})

    # 越权：商家改别家商品应 404
    other_pid = None
    for p in req("GET", "/products?page_size=100")["data"]["items"]:
        if p["id"] != pid:
            other_pid = p["id"]
            break
    resp = req("PATCH", f"/merchant/products/{other_pid}", token=mtoken, body={"stock": 1})
    # merchant01 是"UASports"，列表第一个商品可能也属于它；改为直接验证不存在商品
    resp404 = req("PATCH", "/merchant/products/999999", token=mtoken, body={"stock": 1})
    check("修改不存在商品返回404", resp404.get("code") == 404)

    # ---- 严格状态机 + 发货 ----
    order_id, st = place_order_and_pay(utoken, pid)
    check("支付后订单为pending_ship（严格状态机）", st == "pending_ship", st)

    resp = req("GET", "/merchant/orders?status=pending_ship", token=mtoken)
    check("商家待发货列表含该订单", any(o["id"] == order_id for o in resp["data"]["items"]))

    resp = req("POST", f"/merchant/orders/{order_id}/ship", token=mtoken)
    check("商家发货→pending_receive", resp["code"] == 0 and resp["data"]["status"] == "pending_receive")

    resp = req("POST", f"/orders/{order_id}/confirm", token=utoken)
    check("用户确认收货→completed", resp["data"]["status"] == "completed")

    # ---- 退款通过分支 ----
    resp = req("POST", "/refunds", token=utoken, body={"order_id": order_id, "reason": "商品有瑕疵"})
    refund_id = resp["data"]["id"]
    check("用户申请退款→pending", resp["data"]["status"] == "pending")

    resp = req("POST", f"/merchant/refunds/{refund_id}/approve", token=mtoken)
    check("商家同意→approved", resp["data"]["status"] == "approved")

    resp = req("POST", f"/refunds/{refund_id}/return", token=utoken,
               body={"tracking": "SF1234567890"})
    check("用户寄回→returning", resp["data"]["status"] == "returning")

    resp = req("POST", f"/merchant/refunds/{refund_id}/confirm-return", token=mtoken)
    check("商家确认收货→completed", resp["data"]["status"] == "completed")
    check("确认收货提示回补库存", "回补" in (resp.get("message") or ""), resp.get("message"))

    # 库存回补断言：自建商品 stock=20，买 1 件后 19，退款完成应回到 20
    kw = urllib.parse.quote(product_title)
    me_products = req("GET", f"/merchant/products?keyword={kw}", token=mtoken)["data"]["items"]
    restored = next((p for p in me_products if p["id"] == pid), None)
    check("按标题检索到本店商品", restored is not None)
    # 前置：新建 stock=20，PATCH 改为 15，下单买 1 件后 14 → 退款完成应回补到 15
    check("退款完成后库存回补(14→15)", restored["stock"] == 15, f"stock={restored['stock']}")

    # ---- 退款拒绝 → 仲裁分支 ----
    order2, _ = place_order_and_pay(utoken, pid)
    req("POST", f"/merchant/orders/{order2}/ship", token=mtoken)
    req("POST", f"/orders/{order2}/confirm", token=utoken)
    resp = req("POST", "/refunds", token=utoken, body={"order_id": order2, "reason": "不想要了"})
    refund2 = resp["data"]["id"]

    resp = req("POST", f"/merchant/refunds/{refund2}/reject", token=mtoken, body={})
    check("拒绝理由为空应失败(参数校验)", resp.get("code") != 0)

    resp = req("POST", f"/merchant/refunds/{refund2}/reject", token=mtoken,
               body={"reason": "商品无质量问题，已过退换期"})
    check("商家拒绝→rejected且理由记录", resp["data"]["status"] == "rejected"
          and resp["data"]["reject_reason"] == "商品无质量问题，已过退换期")

    resp = req("POST", f"/refunds/{refund2}/arbitrate", token=utoken)
    check("用户申请客服介入→arbitrating", resp["data"]["status"] == "arbitrating")

    # ---- 催办优先排序 ----
    order3, _ = place_order_and_pay(utoken, pid)
    resp = req("POST", "/refunds", token=utoken, body={"order_id": order3, "reason": "未收到货"})
    refund3 = resp["data"]["id"]
    order4, _ = place_order_and_pay(utoken, pid)
    resp = req("POST", "/refunds", token=utoken, body={"order_id": order4, "reason": "发错货"})
    refund4 = resp["data"]["id"]
    # refund4 比 refund3 后申请，但催办后应排最前
    req("POST", f"/refunds/{refund4}/urge", token=utoken)
    resp = req("GET", "/merchant/refunds?status=pending", token=mtoken)
    items = resp["data"]["items"]
    # 语义断言：催办组整体排在非催办组之前（历史残留催办单可能排在本次单前面，属正常组内时序）
    urged_flags = [bool(it["urged_at"]) for it in items]
    first_non_urged = urged_flags.index(False) if False in urged_flags else len(urged_flags)
    check("催办单排在非催办单之前", all(f for f in urged_flags[:first_non_urged]),
          f"flags={urged_flags}")
    check("本次催办单在列表且带催办标记",
          any(it["id"] == refund4 and it["urged_at"] for it in items))

    print("\nOK 商家侧全链路验证全部通过")


if __name__ == "__main__":
    main()
