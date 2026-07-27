# AGENTS 协作说明

## 项目概览

三工程电商系统，详见 `初步计划.md`。

| 工程 | 技术栈 | 职责 |
| --- | --- | --- |
| `backend/` | FastAPI + SQLAlchemy + SQLite | 统一 API，JWT 三角色认证 |
| `app-user/` | uni-app (Vue3) + uni-ui | 用户端 H5 / 小程序 / APP |
| `web-admin/` | Vue3 + Element Plus | 商家 + 管理员合并后台 |

## 角色与权限

- **用户**：浏览、下单、退款申请
- **商家**：商品管理、发货、退款审核
- **普通客服 < 业务管理员 < 技术管理员**：逐级递增的管理权限

## API 约定

- 基础路径：`/api/v1`
- 认证：`Authorization: Bearer <token>`
- 响应格式：`{ "code": 0, "data": {}, "message": "ok" }`
- 详细规范见 `docs/api-convention.md`

## 订单状态机

```
待付款 → 待发货 → 待收货 → 已完成
退款：用户申请 → 商家审核 → 寄回/仲裁 → 退款完成
```

## 开发优先级

1. 第 1 周：数据库/接口冻结、三端工具链验证
2. H5 端优先完整，再用 `#ifdef MP-WEIXIN / APP-PLUS` 适配
3. 小程序/APP 请求后端用局域网 IP，禁止 `localhost`

## AI 交互记录

每轮 AI 协作存档至 `docs/ai-interactions/`，格式：**提示词 → AI 回复 → 我的思考 → 下一步动作**
