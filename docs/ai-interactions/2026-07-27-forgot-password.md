# 忘记密码：QQ 邮箱发重置网页

## 提示词

登录界面加忘记密码；输入账号和邮箱核对后，用 QQ 邮箱把重置密码网页发到目标邮箱，在网页中确认修改新密码。

## AI 回复

1. 登录页增加「忘记密码？」→ `pages/auth/forgot`
2. `POST /auth/forgot-password`：校验账号+邮箱 → JWT 重置令牌 → QQ SMTP 发信
3. 邮件内链接打开 `GET /reset-password?token=...` 网页，提交新密码到 `POST /auth/reset-password`
4. 配置见 `backend/.env.example`（`SMTP_USER` / `SMTP_PASSWORD` 为 QQ 授权码）
5. `MAIL_DEBUG=true` 时若未发信成功，接口会返回 `reset_url` 便于本地调试

## 我的思考

作业环境常无 SMTP，调试模式返回链接可保证流程可演示；配置真实 QQ 授权码后即可走真实邮件。

## 下一步动作

复制 `.env.example` 为 `.env` 填入 QQ 授权码；用带邮箱的注册账号测试找回流程。
