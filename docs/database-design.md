# 数据库设计（冻结）

> SQLite + SQLAlchemy。A 角色用户端依赖下列表；商家/管理员后台后续复用。

## 角色枚举

`user` | `merchant` | `cs` | `biz_admin` | `tech_admin`

## users

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| id | INTEGER PK | |
| username | VARCHAR(50) UNIQUE | 登录名 |
| password_hash | VARCHAR(255) | |
| nickname | VARCHAR(50) | 昵称 |
| role | VARCHAR(20) | 角色 |
| created_at | DATETIME | |

## merchants

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| id | INTEGER PK | |
| user_id | INTEGER FK UNIQUE | 关联 users |
| shop_name | VARCHAR(100) | 店铺名 |
| status | VARCHAR(20) | active / disabled |
| created_at | DATETIME | |

## categories

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| id | INTEGER PK | |
| name | VARCHAR(50) | 分类名 |
| sort | INTEGER | 排序 |

## products

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| id | INTEGER PK | |
| merchant_id | INTEGER FK | |
| category_id | INTEGER FK | |
| title | VARCHAR(200) | |
| desc | VARCHAR(500) | 简述 |
| price | NUMERIC(10,2) | |
| original_price | NUMERIC(10,2) | 可空 |
| stock | INTEGER | |
| cover_url | VARCHAR(500) | 可空，占位 |
| status | VARCHAR(20) | on_sale / off_sale |
| sold | INTEGER | 已售 |
| created_at | DATETIME | |

## cart_items

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| id | INTEGER PK | |
| user_id | INTEGER FK | |
| product_id | INTEGER FK | |
| quantity | INTEGER | |
| UNIQUE(user_id, product_id) | | |

## orders

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| id | INTEGER PK | |
| user_id | INTEGER FK | |
| status | VARCHAR(30) | pending_pay / pending_ship / pending_receive / completed / cancelled |
| total_amount | NUMERIC(10,2) | |
| address | VARCHAR(255) | 收货地址（简版文本） |
| created_at | DATETIME | |
| paid_at | DATETIME | 可空 |
| shipped_at | DATETIME | 可空 |
| completed_at | DATETIME | 可空 |

## order_items

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| id | INTEGER PK | |
| order_id | INTEGER FK | |
| product_id | INTEGER FK | |
| product_title | VARCHAR(200) | 快照 |
| price | NUMERIC(10,2) | 成交单价 |
| quantity | INTEGER | |

## refunds

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| id | INTEGER PK | |
| order_id | INTEGER FK | |
| user_id | INTEGER FK | |
| status | VARCHAR(30) | pending / approved / rejected / returning / completed / arbitrating |
| reason | TEXT | 用户申请理由 |
| reject_reason | TEXT | 商家拒绝理由（拒绝时必填，展示给用户） |
| return_tracking | VARCHAR(100) | 用户寄回物流单号 |
| created_at | DATETIME | |
| urged_at | DATETIME | 催办时间，可空 |

## 订单状态机

```
pending_pay →(pay)→ pending_ship →(ship)→ pending_receive →(confirm)→ completed
```

## 退款状态机

```
pending →(商家 approve)→ approved →(用户 return)→ returning →(商家 confirm-return)→ completed
pending →(商家 reject)→ rejected →(用户 arbitrate)→ arbitrating →(客服裁决, C 待做)
pending 超 48h 未审 → 自动 approved（惰性判定）
```
