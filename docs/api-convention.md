# API 接口约定

## 通用规范

| 项 | 说明 |
| --- | --- |
| Base URL | `http://<host>:8000/api/v1` |
| Content-Type | `application/json` |
| 认证 | `Authorization: Bearer <jwt_token>` |

## 统一响应

```json
{
  "code": 0,
  "message": "ok",
  "data": {}
}
```

## 用户侧接口（A）

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| POST | `/auth/register` | 注册 |
| POST | `/auth/login` | 登录 |
| GET | `/users/me` | 当前用户 |
| GET | `/categories` | 分类列表 |
| GET | `/products` | 商品列表（page/page_size/category_id/keyword） |
| GET | `/products/{id}` | 商品详情 |
| GET/POST | `/cart` | 购物车列表 / 加购 |
| PATCH/DELETE | `/cart/{id}` | 改数量 / 删除 |
| POST | `/orders` | 下单（cart_ids 或 items） |
| GET | `/orders` | 订单列表 |
| GET | `/orders/{id}` | 订单详情 |
| POST | `/orders/{id}/pay` | 模拟支付（进入待发货 pending_ship） |
| POST | `/orders/{id}/confirm` | 确认收货 |
| POST | `/refunds` | 申请退款 |
| GET | `/refunds` | 退款列表（含超时自动通过惰性判定） |
| POST | `/refunds/{id}/urge` | 催办（仅 pending） |
| POST | `/refunds/{id}/return` | 用户寄回商品（approved → returning，填物流单号） |
| POST | `/refunds/{id}/arbitrate` | 用户申请客服介入（rejected → arbitrating） |

演示账号：`user01` / `123456`

## 商家侧接口（B）

统一前缀 `/merchant`，要求 JWT 角色为 `merchant`（否则 403），未登录 401。

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| GET | `/merchant/profile` | 店铺概览：店名 + 商品数/待发货数/待审核退款数 |
| GET | `/merchant/products` | 本店商品列表（status/keyword 筛选，含下架，分页） |
| POST | `/merchant/products` | 新建商品 |
| PATCH | `/merchant/products/{id}` | 修改商品 / 上下架（status=on_sale/off_sale） |
| GET | `/merchant/orders` | 本店订单列表（status 筛选，仅展示本店商品明细） |
| POST | `/merchant/orders/{id}/ship` | 发货（pending_ship → pending_receive，写 shipped_at） |
| GET | `/merchant/refunds` | 本店退款单列表（催办优先、按申请时间正序；查询时惰性触发超时自动通过） |
| POST | `/merchant/refunds/{id}/approve` | 同意退款（pending → approved） |
| POST | `/merchant/refunds/{id}/reject` | 拒绝退款（pending → rejected，`{reason}` 必填，展示给用户） |
| POST | `/merchant/refunds/{id}/confirm-return` | 确认收到寄回商品（returning → completed，退款完成） |

演示商家账号：`merchant01` ~ `merchant03` / `123456`

## 退款超时自动通过机制

退款申请处于 `pending` 超过 48 小时（`config.refund_auto_approve_hours`）未被商家审核，
在用户或商家查询退款列表时自动流转为 `approved`（惰性判定，无需后台任务）。

## 已知设计局限

订单未按商家拆单：一个订单可含多家店铺商品，商家发货为整单发货（真实京东按店铺拆单）。
演示时请按单店商品下单；该问题作为系统设计部分的讨论点。
