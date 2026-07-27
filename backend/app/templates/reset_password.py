RESET_PASSWORD_HTML = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1, maximum-scale=1" />
  <title>重置密码</title>
  <style>
    * { box-sizing: border-box; }
    body {
      margin: 0; min-height: 100vh; background: #f5f5f5;
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", "PingFang SC", "Microsoft YaHei", sans-serif;
      display: flex; align-items: flex-start; justify-content: center; padding: 40px 16px;
    }
    .card {
      width: 100%; max-width: 420px; background: #fff; border-radius: 14px;
      padding: 28px 24px; box-shadow: 0 2px 16px rgba(0,0,0,.06);
    }
    h1 { margin: 0 0 6px; font-size: 22px; color: #222; }
    .sub { margin: 0 0 24px; color: #999; font-size: 13px; }
    label { display: block; font-size: 13px; color: #666; margin-bottom: 8px; }
    input {
      width: 100%; height: 44px; border: 1px solid #e8e8e8; border-radius: 8px;
      padding: 0 12px; font-size: 15px; background: #f7f7f7; outline: none;
    }
    input:focus { border-color: #e1251b; background: #fff; }
    .field { margin-bottom: 16px; }
    .rules { margin: 8px 0 0; padding: 0; list-style: none; }
    .rules li { font-size: 12px; color: #bbb; margin: 4px 0; }
    .rules li.ok { color: #1a9b5c; font-weight: 500; }
    .btn {
      width: 100%; height: 44px; border: none; border-radius: 22px;
      background: #e1251b; color: #fff; font-size: 15px; font-weight: 600;
      margin-top: 8px; cursor: pointer;
    }
    .btn:disabled { opacity: .6; cursor: not-allowed; }
    .msg { margin-top: 14px; font-size: 13px; text-align: center; min-height: 20px; }
    .msg.err { color: #e1251b; }
    .msg.ok { color: #1a9b5c; }
    .error-box { color: #e1251b; text-align: center; padding: 24px 0; }
  </style>
</head>
<body>
  <div class="card" id="app">
    <h1>设置新密码</h1>
    <p class="sub">请输入新密码并确认提交</p>
    <div id="formWrap">
      <div class="field">
        <label>新密码</label>
        <input id="password" type="password" maxlength="50" placeholder="请输入新密码" />
        <ul class="rules">
          <li id="r1">● 长度至少 6 位</li>
          <li id="r2">● 同时包含大写和小写字母</li>
          <li id="r3">● 数字、英文字母、简单符号至少两种</li>
        </ul>
      </div>
      <div class="field">
        <label>确认密码</label>
        <input id="confirm" type="password" maxlength="50" placeholder="再次输入新密码" />
      </div>
      <button class="btn" id="submitBtn" type="button">确认修改</button>
      <div class="msg" id="msg"></div>
    </div>
  </div>
  <script>
    const API = "/api/v1/auth/reset-password";
    const params = new URLSearchParams(location.search);
    const token = params.get("token") || "";
    const password = document.getElementById("password");
    const confirm = document.getElementById("confirm");
    const btn = document.getElementById("submitBtn");
    const msg = document.getElementById("msg");
    const r1 = document.getElementById("r1");
    const r2 = document.getElementById("r2");
    const r3 = document.getElementById("r3");

    if (!token) {
      document.getElementById("formWrap").innerHTML = '<div class="error-box">链接无效，请重新申请找回密码</div>';
    }

    function checkRules(p) {
      const len = p.length >= 6;
      const cases = /[A-Z]/.test(p) && /[a-z]/.test(p);
      let kinds = 0;
      if (/[0-9]/.test(p)) kinds++;
      if (/[A-Za-z]/.test(p)) kinds++;
      if (/[!@#$%^&*()_+\\-=[\\]{};':"\\\\|,.<>/?`~]/.test(p)) kinds++;
      const mix = kinds >= 2;
      r1.className = len ? "ok" : "";
      r2.className = cases ? "ok" : "";
      r3.className = mix ? "ok" : "";
      return len && cases && mix;
    }

    password.addEventListener("input", () => checkRules(password.value));

    btn.addEventListener("click", async () => {
      msg.textContent = "";
      msg.className = "msg";
      const p = password.value;
      const c = confirm.value;
      if (!checkRules(p)) {
        msg.className = "msg err";
        msg.textContent = "密码未满足全部要求";
        return;
      }
      if (p !== c) {
        msg.className = "msg err";
        msg.textContent = "两次密码不一致";
        return;
      }
      btn.disabled = true;
      btn.textContent = "提交中...";
      try {
        const res = await fetch(API, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ token, password: p }),
        });
        const body = await res.json();
        if (!res.ok || body.code !== 0) {
          let err = "重置失败";
          if (body && body.message) err = body.message;
          else if (body && body.detail) {
            if (typeof body.detail === "string") err = body.detail;
            else if (body.detail.message) err = body.detail.message;
            else if (Array.isArray(body.detail) && body.detail[0] && body.detail[0].msg)
              err = String(body.detail[0].msg).replace(/^Value error,\\s*/i, "");
          }
          throw new Error(err);
        }
        msg.className = "msg ok";
        msg.textContent = "密码已修改，请返回 App 登录";
        btn.textContent = "已完成";
      } catch (e) {
        msg.className = "msg err";
        msg.textContent = e.message || "网络错误";
        btn.disabled = false;
        btn.textContent = "确认修改";
      }
    });
  </script>
</body>
</html>
"""
