from urllib.parse import quote

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import HTMLResponse
from sqlalchemy.orm import Session

from app.auth.jwt import hash_password, verify_password, create_access_token, decode_token
from app.config import settings
from app.database import get_db
from app.deps import ok, fail
from app.models import User
from app.schemas import RegisterIn, LoginIn, UserOut, TokenOut, ForgotPasswordIn, ResetPasswordIn
from app.services.mail import smtp_configured, send_email, build_reset_email

router = APIRouter(prefix="/auth", tags=["认证"])


@router.post("/register")
def register(body: RegisterIn, db: Session = Depends(get_db)):
    if db.query(User).filter(User.username == body.username).first():
        raise HTTPException(status_code=400, detail=fail(400, "用户名已存在"))
    if body.email and db.query(User).filter(User.email == body.email).first():
        raise HTTPException(status_code=400, detail=fail(400, "邮箱已被注册"))
    user = User(
        username=body.username,
        password_hash=hash_password(body.password),
        nickname=body.nickname or body.username,
        email=body.email,
        gender=body.gender,
        role="user",
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    token = create_access_token({"sub": str(user.id), "role": user.role})
    return ok(
        TokenOut(
            access_token=token,
            user=UserOut.model_validate(user),
        ).model_dump(mode="json")
    )


@router.post("/login")
def login(body: LoginIn, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.username == body.username).first()
    if not user or not verify_password(body.password, user.password_hash):
        raise HTTPException(status_code=400, detail=fail(400, "用户名或密码错误"))
    token = create_access_token({"sub": str(user.id), "role": user.role})
    return ok(
        TokenOut(
            access_token=token,
            user=UserOut.model_validate(user),
        ).model_dump(mode="json")
    )


@router.post("/forgot-password")
def forgot_password(body: ForgotPasswordIn, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.username == body.username).first()
    if not user or not user.email or user.email.lower() != body.email.lower():
        raise HTTPException(status_code=400, detail=fail(400, "账号与邮箱不匹配"))

    reset_token = create_access_token(
        {"sub": str(user.id), "type": "password_reset"},
        expires_minutes=settings.reset_token_expire_minutes,
    )
    reset_url = f"{settings.public_base_url.rstrip('/')}/reset-password?token={quote(reset_token)}"

    mailed = False
    mail_error = ""
    if smtp_configured():
        try:
            subject, html, text = build_reset_email(user.username, reset_url)
            send_email(user.email, subject, html, text)
            mailed = True
        except Exception as exc:  # noqa: BLE001
            mail_error = str(exc)
            if not settings.mail_debug:
                raise HTTPException(status_code=500, detail=fail(500, f"邮件发送失败：{mail_error}"))
    elif not settings.mail_debug:
        raise HTTPException(
            status_code=500,
            detail=fail(500, "未配置 QQ 邮箱 SMTP，请在 backend/.env 填写 SMTP_USER / SMTP_PASSWORD"),
        )

    data = {
        "mailed": mailed,
        "email": user.email,
        "expire_minutes": settings.reset_token_expire_minutes,
    }
    # 仅在调试回退时附带网页链接
    if not mailed and settings.mail_debug:
        data["reset_url"] = reset_url
        if mail_error:
            data["mail_error"] = mail_error

    if mailed:
        message = "重置邮件已发送，请查收邮箱"
    elif mail_error:
        message = f"邮件发送失败（已返回调试链接）：{mail_error}"
    else:
        message = "未配置 SMTP，已返回调试链接"
    return ok(data, message=message)


@router.post("/reset-password")
def reset_password(body: ResetPasswordIn, db: Session = Depends(get_db)):
    payload = decode_token(body.token)
    if not payload or payload.get("type") != "password_reset" or "sub" not in payload:
        raise HTTPException(status_code=400, detail=fail(400, "重置链接无效或已过期"))
    user = db.get(User, int(payload["sub"]))
    if not user:
        raise HTTPException(status_code=400, detail=fail(400, "用户不存在"))
    user.password_hash = hash_password(body.password)
    db.add(user)
    db.commit()
    return ok({}, message="密码已修改，请使用新密码登录")
