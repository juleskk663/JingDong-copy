# AGENTS 协作说明

## 项目概览

四工程电商系统，详见 `初步计划.md`。

| 工程 | 技术栈 | 职责 |
| --- | --- | --- |
| `backend/` | FastAPI + SQLAlchemy + SQLite | 统一 API，JWT 角色认证 |
| `app-user/` | uni-app (Vue3) + uni-ui | 用户端 H5 / 小程序 / APP |
| `web-merchant/` | Vue3 + Element Plus | 商家后台（B） |
| `web-admin/` | Vue3 + Element Plus | 管理员后台（C，待建） |

## 角色与权限

- **用户 (user)**：浏览、下单、退款申请/催办/寄回/申请介入
- **商家 (merchant)**：商品管理、发货、退款审核
- **普通客服 (cs) < 业务管理员 (biz_admin) < 技术管理员 (tech_admin)**：逐级递增的管理权限
- 后端鉴权：`deps.require_role("merchant", ...)` 依赖工厂，接口级角色校验（403）

## API 约定

- 基础路径：`/api/v1`
- 认证：`Authorization: Bearer <token>`
- 响应格式：`{ "code": 0, "data": {}, "message": "ok" }`（业务错误也是同构，HTTP 状态码同步）
- 详细规范见 `docs/api-convention.md`

## 订单状态机

```
pending_pay →(pay)→ pending_ship →(商家 ship)→ pending_receive →(confirm)→ completed
```

## 退款状态机

```
pending →(商家 approve)→ approved →(用户 return)→ returning →(商家 confirm-return)→ completed
pending →(商家 reject, 理由必填)→ rejected →(用户 arbitrate)→ arbitrating →(客服裁决, C 待做)
pending 超 48h 未审 → 自动 approved（services.apply_refund_auto_approve，查询时惰性判定）
催办：pending 时可 urge，商家端列表催办优先
```

## 开发优先级

1. 第 1 周：数据库/接口冻结、三端工具链验证
2. H5 端优先完整，再用 `#ifdef MP-WEIXIN / APP-PLUS` 适配
3. 小程序/APP 请求后端用局域网 IP，禁止 `localhost`

## AI 交互记录

每轮 AI 协作存档至 `docs/ai-interactions/`，格式：**提示词 → AI 回复 → 我的思考 → 下一步动作**
