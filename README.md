# 暑期作业电商项目

## 快速启动

### 后端

```bash
cd backend
py -3 -m pip install -r requirements.txt
py -3 -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

- Swagger：http://127.0.0.1:8000/docs
- 演示账号：`user01` / `123456`

### 用户端 H5

```bash
cd app-user
npm install
npm run dev:h5
```

打开 http://localhost:5173/

## 已实现（A 角色）

- 数据表：users / merchants / categories / products / cart_items / orders / order_items / refunds
- 用户侧 API：登录注册、商品分类、购物车、下单/模拟支付/确认收货、退款申请与催办
- 页面：首页、分类、详情、购物车、确认订单、订单、退款、登录、个人中心

## 说明

- 模拟支付后订单直接进入「待收货」，便于演示确认收货与退款
- 商品图暂用占位；小程序/APP 请把 `app-user/src/utils/request.js` 中 BASE_URL 改为局域网 IP
