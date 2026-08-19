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
| GET | `/activities` | 首页活动入口列表 |
| GET | `/activities/{id}` | 活动详情（签到/新人；`theme=hot` 返回 `seckill` 三场次与秒杀商品） |
| POST | `/activities/{id}/checkin` | 每日签到领金币 |
| POST | `/activities/{id}/coupons/{id}/claim` | 整点限量抢券（耗金币；新人阶段券不可抢） |
| POST | `/activities/{id}/newcomer/claim` | 领取新人第 1 阶段券（领取后开始 24h 计时） |
| GET | `/activities/{id}/products` | 活动会场商品（keyword；秒杀可传 slot=morning/noon/evening） |
| POST | `/activities/{id}/remind` | 预约秒杀开抢提醒 `{product_id, slot}`，开场前 30 分钟写入消息「提醒」 |
| GET | `/inbox/unread` | 未读数；惰性刷新秒杀开抢提醒 + 券过期前 30 分钟提醒 |
| GET | `/inbox/reminders` | 消息「提醒」列表（`seckill_remind` / `coupon_expire`） |
| GET | `/users/me/coupons` | 我的券包（status=unused/used/expired；返回 `expires_at`/`remaining_seconds`；可传 product_ids/quantities 判断是否可用） |
| GET/POST | `/cart` | 购物车列表 / 加购 |
| PATCH/DELETE | `/cart/{id}` | 改数量 / 删除 |
| POST | `/orders` | 下单（cart_ids 或 items；可选 user_coupon_id；秒杀传 seckill_activity_id，应付为折后价并记 official_discount） |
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
| POST | `/merchant/refunds/{id}/confirm-return` | 确认收到寄回商品（returning → completed，退款完成；**回补本店商品库存并回退已售**） |
| GET | `/merchant/activities` | 本店收到的活动邀请/报名 |
| GET | `/merchant/activities/{id}` | 活动详情 + 当前选品/用券 |
| PUT | `/merchant/activities/{id}/enroll` | 提交报名。普通活动 `{items:[{product_id, coupon_ids}]}`；秒杀 `{items:[{product_id, seckill_price, quota, slots}]}` |
| POST | `/merchant/activities/{id}/withdraw` | 审核通过后中止参与：商品立即退出会场，需重新申报 |

演示商家账号：`merchant01` ~ `merchant03` / `123456`

## 平台侧活动管理（C）

统一前缀 `/admin`，要求 JWT 角色为 `biz_admin` 或 `tech_admin`。

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| GET | `/admin/activities` | 活动列表（含各状态报名数） |
| GET | `/admin/activities/enrollments` | 全部商家报名（含活动名称，可按活动筛选） |
| GET | `/admin/activities/{id}` | 活动详情 + 商家报名（商品/券） |
| POST | `/admin/activities/{id}/invite` | 邀请商家 `{merchant_ids:[...]}` |
| POST | `/admin/activities/{id}/enrollments/{id}/review` | 审核报名 `{action: approve/reject, note}` |

用户端活动会场只展示 **审核通过** 的商品；优惠券仅能抵扣 **该商品勾选了对应券** 的活动商品。

## 退款超时自动通过机制

退款申请处于 `pending` 超过 48 小时（`config.refund_auto_approve_hours`）未被商家审核，
在用户或商家查询退款列表时自动流转为 `approved`（惰性判定，无需后台任务）。

## 已知设计局限

订单未按商家拆单：一个订单可含多家店铺商品，商家发货为整单发货（真实京东按店铺拆单）。
演示时请按单店商品下单；该问题作为系统设计部分的讨论点。
