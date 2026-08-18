# 2026-08-18 用户消费统计排除退款

## 提示词

年度消费和本月消费把退款的金额也算进去了，这个不应该。

## AI 回复

已改 `GET /users/me/stats`：统计月/年消费与订单数时，排除退款状态为 `approved` / `returning` / `arbitrating` / `completed` 的订单（商家拒绝 `rejected` 或关闭 `closed` 仍计入）。补了 `backend/tests/test_user_stats.py`。

## 我的思考

原实现直接对 `orders.total_amount` 求和，退款成功或进行中的单也会算进「已消费」。按净消费口径排除已同意及之后的退款单更合理。

## 下一步动作

刷新个人主页「我的主页」消费数字，用一笔已退款订单核对是否不再计入。
