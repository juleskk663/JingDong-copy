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
| POST | `/orders/{id}/pay` | 模拟支付（进入待收货） |
| POST | `/orders/{id}/confirm` | 确认收货 |
| POST | `/refunds` | 申请退款 |
| GET | `/refunds` | 退款列表 |
| POST | `/refunds/{id}/urge` | 催办 |

演示账号：`user01` / `123456`
