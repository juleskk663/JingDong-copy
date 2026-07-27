import json
import urllib.request


def call(method, path, data=None, token=None):
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    body = None if data is None else json.dumps(data).encode()
    req = urllib.request.Request(
        f"http://127.0.0.1:8000/api/v1{path}",
        data=body,
        method=method,
        headers=headers,
    )
    with urllib.request.urlopen(req) as r:
        return json.loads(r.read().decode())


login = call("POST", "/auth/login", {"username": "user01", "password": "123456"})
assert login["code"] == 0, login
token = login["data"]["access_token"]
products = call("GET", "/products?page=1&page_size=2", token=token)
pid = products["data"]["items"][0]["id"]
cart = call("POST", "/cart", {"product_id": pid, "quantity": 1}, token)
order = call("POST", "/orders", {"address": "demo", "cart_ids": [cart["data"]["id"]]}, token)
pay = call("POST", f"/orders/{order['data']['id']}/pay", {}, token)
refund = call("POST", "/refunds", {"order_id": order["data"]["id"], "reason": "test"}, token)
urge = call("POST", f"/refunds/{refund['data']['id']}/urge", {}, token)
print(
    "OK",
    {
        "order": order["data"]["id"],
        "pay_status": pay["data"]["status"],
        "refund": refund["data"]["id"],
        "urged": bool(urge["data"].get("urged_at")),
    },
)
