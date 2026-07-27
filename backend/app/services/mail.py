import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.header import Header
from email.utils import formataddr

from app.config import settings


def smtp_configured() -> bool:
    return bool(settings.smtp_user and settings.smtp_password)


def send_email(to_addr: str, subject: str, html_body: str, text_body: str = "") -> None:
    if not smtp_configured():
        raise RuntimeError("未配置 QQ 邮箱 SMTP（请在 backend/.env 填写 SMTP_USER / SMTP_PASSWORD）")

    msg = MIMEMultipart("alternative")
    msg["Subject"] = Header(subject, "utf-8")
    msg["From"] = formataddr((settings.smtp_from_name, settings.smtp_user))
    msg["To"] = to_addr
    if text_body:
        msg.attach(MIMEText(text_body, "plain", "utf-8"))
    msg.attach(MIMEText(html_body, "html", "utf-8"))

    with smtplib.SMTP_SSL(settings.smtp_host, settings.smtp_port, timeout=20) as server:
        server.login(settings.smtp_user, settings.smtp_password)
        server.sendmail(settings.smtp_user, [to_addr], msg.as_string())


def build_reset_email(username: str, reset_url: str) -> tuple[str, str, str]:
    subject = "找回密码 - 请确认修改"
    text = (
        f"您好 {username}，\n\n"
        f"请打开以下链接重置密码（{settings.reset_token_expire_minutes} 分钟内有效）：\n"
        f"{reset_url}\n\n"
        f"如非本人操作，请忽略本邮件。"
    )
    html = f"""
<!DOCTYPE html>
<html>
<head><meta charset="utf-8" /></head>
<body style="margin:0;padding:0;background:#f5f5f5;font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif;">
  <div style="max-width:560px;margin:32px auto;background:#fff;border-radius:12px;overflow:hidden;box-shadow:0 2px 12px rgba(0,0,0,.06);">
    <div style="background:#e1251b;color:#fff;padding:20px 28px;font-size:18px;font-weight:700;">找回密码</div>
    <div style="padding:28px;">
      <p style="color:#333;font-size:15px;line-height:1.6;">您好，<strong>{username}</strong>：</p>
      <p style="color:#666;font-size:14px;line-height:1.7;">我们收到了您的找回密码请求。请点击下方按钮，在网页中设置新密码。</p>
      <p style="text-align:center;margin:32px 0;">
        <a href="{reset_url}"
           style="display:inline-block;background:#e1251b;color:#fff;text-decoration:none;
                  padding:14px 36px;border-radius:24px;font-size:15px;font-weight:600;">
          打开重置密码页面
        </a>
      </p>
      <p style="color:#999;font-size:12px;line-height:1.6;word-break:break-all;">
        若按钮无法点击，请复制链接到浏览器打开：<br/>{reset_url}
      </p>
      <p style="color:#999;font-size:12px;">链接 {settings.reset_token_expire_minutes} 分钟内有效。如非本人操作，请忽略本邮件。</p>
    </div>
  </div>
</body>
</html>
"""
    return subject, html, text
