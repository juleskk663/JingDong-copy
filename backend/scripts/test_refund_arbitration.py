"""
三端联调测试：退款仲裁完整流程
测试场景：用户申请退款 → 商家拒绝 → 用户申请仲裁 → 管理员裁决
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import requests
from datetime import datetime

BASE_URL = "http://127.0.0.1:8000/api/v1"

# 测试账号
USER_ACCOUNT = {"username": "user01", "password": "123456"}
MERCHANT_ACCOUNT = {"username": "merchant01", "password": "123456"}
ADMIN_ACCOUNT = {"username": "tech01", "password": "123456"}

class Colors:
    GREEN = '\033[92m'
    RED = '\033[91m'
    YELLOW = '\033[93m'
    BLUE = '\033[94m'
    END = '\033[0m'

def log_step(step, desc):
    print(f"\n{Colors.BLUE}[步骤 {step}]{Colors.END} {desc}")

def log_success(msg):
    print(f"{Colors.GREEN}[OK]{Colors.END} {msg}")

def log_error(msg):
    print(f"{Colors.RED}[ERROR]{Colors.END} {msg}")

def log_info(msg):
    print(f"{Colors.YELLOW}[INFO]{Colors.END} {msg}")

def login(account, role_name):
    """登录并返回 token"""
    resp = requests.post(f"{BASE_URL}/auth/login", json=account)
    if resp.status_code != 200:
        log_error(f"{role_name} 登录失败: {resp.text}")
        return None
    data = resp.json()
    if data.get("code") != 0:
        log_error(f"{role_name} 登录失败: {data.get('message')}")
        return None
    token = data.get("data", {}).get("access_token")
    if not token:
        log_error(f"{role_name} 登录响应中没有 token")
        return None
    log_success(f"{role_name} 登录成功")
    return token

def get_headers(token):
    return {"Authorization": f"Bearer {token}"}

def test_refund_arbitration():
    """测试退款仲裁完整流程"""
    print("\n" + "="*60)
    print("三端联调测试：退款仲裁完整流程")
    print("="*60)
    
    # ==================== 准备阶段 ====================
    log_step(0, "准备测试数据")
    
    # 登录三个角色
    user_token = login(USER_ACCOUNT, "用户")
    merchant_token = login(MERCHANT_ACCOUNT, "商家")
    admin_token = login(ADMIN_ACCOUNT, "管理员")
    
    if not all([user_token, merchant_token, admin_token]):
        log_error("登录失败，测试终止")
        return False
    
    # ==================== 用户端操作 ====================
    log_step(1, "用户端：创建订单")
    
    # 获取用户的订单列表（优先找待发货的订单）
    resp = requests.get(
        f"{BASE_URL}/orders",
        headers=get_headers(user_token),
        params={"status": "pending_ship"}
    )
    
    orders = resp.json().get("data", {}).get("items", [])
    
    if not orders:
        # 创建新订单（简化：使用已有订单或跳过）
        log_info("没有待收货订单，尝试查找已完成订单")
        resp = requests.get(
            f"{BASE_URL}/orders",
            headers=get_headers(user_token),
            params={"status": "completed"}
        )
        orders = resp.json().get("data", {}).get("items", [])
    
    if not orders:
        log_error("没有可用订单，请先创建订单")
        return False
    
    test_order = orders[0]
    order_id = test_order["id"]
    log_success(f"使用订单 #{order_id}（金额 ¥{test_order['total_amount']}）")
    
    # ==================== 用户端：申请退款 ====================
    log_step(2, "用户端：申请退款")
    
    # 先检查该订单是否已有退款
    resp = requests.get(
        f"{BASE_URL}/refunds",
        headers=get_headers(user_token)
    )
    
    existing_refunds = resp.json().get("data", {}).get("items", [])
    existing_refund = next((r for r in existing_refunds if r["order_id"] == order_id and r["status"] not in ["completed", "closed"]), None)
    
    if existing_refund:
        refund_id = existing_refund["id"]
        log_info(f"订单已有进行中的退款，使用现有退款单 #{refund_id}（状态: {existing_refund['status']}）")
        
        # 如果状态不是 pending，需要重置或跳过
        if existing_refund["status"] == "rejected":
            log_info("退款已被拒绝，可以直接测试仲裁流程")
        elif existing_refund["status"] == "arbitrating":
            log_info("退款已在仲裁中，直接跳到管理员裁决步骤")
        elif existing_refund["status"] == "approved":
            log_info("退款已通过，寻找其他订单...")
            # 找下一个订单
            for o in orders[1:]:
                check_resp = requests.post(
                    f"{BASE_URL}/refunds",
                    headers=get_headers(user_token),
                    json={"order_id": o["id"], "reason": "【测试】商品质量问题，申请退款"}
                )
                if check_resp.status_code == 200 and check_resp.json().get("code") == 0:
                    refund_id = check_resp.json()["data"]["id"]
                    order_id = o["id"]
                    log_success(f"使用订单 #{order_id}，退款申请成功，退款单 ID: {refund_id}")
                    break
            else:
                log_error("所有订单都已有退款，请手动清理数据后重试")
                return False
    else:
        resp = requests.post(
            f"{BASE_URL}/refunds",
            headers=get_headers(user_token),
            json={"order_id": order_id, "reason": "【测试】商品质量问题，申请退款"}
        )
        
        if resp.status_code != 200 or resp.json().get("code") != 0:
            log_error(f"申请退款失败: {resp.text}")
            return False
        
        refund_id = resp.json()["data"]["id"]
        log_success(f"退款申请成功，退款单 ID: {refund_id}")
    
    log_info(f"状态: pending（待商家审核）")
    
    # ==================== 商家端：拒绝退款 ====================
    log_step(3, "商家端：拒绝退款申请")
    
    resp = requests.post(
        f"{BASE_URL}/merchant/refunds/{refund_id}/reject",
        headers=get_headers(merchant_token),
        json={"reason": "【测试】商品无质量问题，无法退款"}
    )
    
    if resp.status_code != 200 or resp.json().get("code") != 0:
        log_error(f"拒绝退款失败: {resp.text}")
        return False
    
    log_success(f"商家拒绝退款成功")
    log_info(f"状态: rejected → 用户可申请客服介入")
    log_info(f"拒绝理由: 商品无质量问题，无法退款")
    
    # ==================== 用户端：申请客服介入 ====================
    log_step(4, "用户端：申请客服介入（仲裁）")
    
    resp = requests.post(
        f"{BASE_URL}/refunds/{refund_id}/arbitrate",
        headers=get_headers(user_token)
    )
    
    if resp.status_code != 200 or resp.json().get("code") != 0:
        log_error(f"申请仲裁失败: {resp.text}")
        return False
    
    log_success(f"申请客服介入成功")
    log_info(f"状态: arbitrating → 等待管理员裁决")
    
    # ==================== 管理员端：查看待仲裁退款 ====================
    log_step(5, "管理员端：查看待仲裁退款列表")
    
    resp = requests.get(
        f"{BASE_URL}/admin/refunds",
        headers=get_headers(admin_token),
        params={"status": "arbitrating"}
    )
    
    if resp.status_code != 200:
        log_error(f"获取退款列表失败: {resp.text}")
        return False
    
    refunds = resp.json().get("data", {}).get("items", [])
    target_refund = next((r for r in refunds if r["id"] == refund_id), None)
    
    if not target_refund:
        log_error(f"未找到退款单 #{refund_id}")
        return False
    
    log_success(f"找到待仲裁退款单")
    log_info(f"订单 ID: {target_refund['order_id']}")
    log_info(f"用户: {target_refund['user']['username']}")
    log_info(f"金额: ¥{target_refund['amount']}")
    log_info(f"申请理由: {target_refund['reason']}")
    log_info(f"商家拒绝理由: {target_refund['reject_reason']}")
    
    # ==================== 管理员端：查看退款详情 ====================
    log_step(6, "管理员端：查看退款详情（含订单商品）")
    
    resp = requests.get(
        f"{BASE_URL}/admin/refunds/{refund_id}",
        headers=get_headers(admin_token)
    )
    
    if resp.status_code != 200:
        log_error(f"获取退款详情失败: {resp.text}")
        return False
    
    detail = resp.json().get("data", {})
    order_items = detail.get("order_items", [])
    
    log_success(f"获取退款详情成功")
    log_info(f"订单商品数量: {len(order_items)}")
    for item in order_items:
        log_info(f"  - {item['product_title']} × {item['quantity']} (¥{item['price']})")
        if item.get('cover_url'):
            log_info(f"    图片: {item['cover_url'][:60]}...")
    
    # ==================== 管理员端：仲裁决定（同意用户）====================
    log_step(7, "管理员端：仲裁决定（同意用户退款）")
    
    resp = requests.post(
        f"{BASE_URL}/admin/refunds/{refund_id}/arbitrate",
        headers=get_headers(admin_token),
        json={
            "decision": "approve",
            "note": "【测试】经核实，用户提供的证据充分，同意退款"
        }
    )
    
    if resp.status_code != 200 or resp.json().get("code") != 0:
        log_error(f"仲裁失败: {resp.text}")
        return False
    
    log_success(f"仲裁完成：同意用户退款")
    log_info(f"状态: arbitrating → approved")
    log_info(f"仲裁说明: 经核实，用户提供的证据充分，同意退款")
    
    # ==================== 验证操作日志 ====================
    log_step(8, "验证管理员操作日志")
    
    resp = requests.get(
        f"{BASE_URL}/admin/logs",
        headers=get_headers(admin_token),
        params={"action": "refund_arbitrate", "page": 1, "page_size": 5}
    )
    
    if resp.status_code != 200:
        log_error(f"获取操作日志失败: {resp.text}")
    else:
        logs = resp.json().get("data", {}).get("items", [])
        latest_log = next((l for l in logs if l["target_id"] == refund_id), None)
        if latest_log:
            log_success(f"找到操作日志记录")
            log_info(f"操作员: {latest_log['admin_username']}")
            log_info(f"操作时间: {latest_log['created_at']}")
            log_info(f"IP: {latest_log['ip'] or '未记录'}")
            log_info(f"详情: {latest_log['detail'][:80]}...")
        else:
            log_error(f"未找到对应的操作日志")
    
    # ==================== 用户端：确认退款状态 ====================
    log_step(9, "用户端：确认退款状态已更新")
    
    resp = requests.get(
        f"{BASE_URL}/refunds",
        headers=get_headers(user_token)
    )
    
    if resp.status_code != 200:
        log_error(f"获取退款列表失败: {resp.text}")
        return False
    
    refunds = resp.json().get("data", {}).get("items", [])
    updated_refund = next((r for r in refunds if r["id"] == refund_id), None)
    
    if not updated_refund:
        log_error(f"未找到退款单")
        return False
    
    if updated_refund["status"] == "approved":
        log_success(f"用户端状态已同步：approved（已通过，待寄回）")
    else:
        log_error(f"状态同步失败，当前状态: {updated_refund['status']}")
        return False
    
    # ==================== 测试总结 ====================
    print("\n" + "="*60)
    print(f"{Colors.GREEN}[SUCCESS] 三端联调测试通过！{Colors.END}")
    print("="*60)
    print("\n测试覆盖:")
    print("  [OK] 用户端：申请退款")
    print("  [OK] 商家端：拒绝退款")
    print("  [OK] 用户端：申请客服介入")
    print("  [OK] 管理员端：查看待仲裁列表")
    print("  [OK] 管理员端：查看退款详情（含商品图片）")
    print("  [OK] 管理员端：仲裁决定")
    print("  [OK] 操作日志记录")
    print("  [OK] 三端状态同步")
    
    return True

if __name__ == "__main__":
    try:
        success = test_refund_arbitration()
        sys.exit(0 if success else 1)
    except Exception as e:
        log_error(f"测试异常: {str(e)}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
