"""创建测试订单用于退款仲裁测试"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import requests

BASE_URL = "http://127.0.0.1:8000/api/v1"

# 登录用户
token_resp = requests.post(f"{BASE_URL}/auth/login", json={"username": "user01", "password": "123456"})
token = token_resp.json()["data"]["access_token"]
headers = {"Authorization": f"Bearer {token}"}

# 创建新订单
order_data = {
    "items": [{"product_id": 1, "quantity": 1}],
    "address": "测试地址 - 广东省深圳市南山区科技园",
}
order_resp = requests.post(f"{BASE_URL}/orders", json=order_data, headers=headers)

if order_resp.status_code == 200:
    order = order_resp.json()["data"]
    print(f"✓ 创建订单成功: #{order['id']}, 金额: ¥{order['total_amount']}")
    
    # 支付订单
    pay_resp = requests.post(f"{BASE_URL}/orders/{order['id']}/pay", headers=headers)
    if pay_resp.status_code == 200:
        print(f"✓ 支付成功，订单状态: pending_ship")
        print(f"\n测试订单 ID: {order['id']}")
    else:
        print(f"✗ 支付失败: {pay_resp.text}")
else:
    print(f"✗ 创建订单失败: {order_resp.text}")
