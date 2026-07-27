from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.auth.jwt import decode_token
from app.database import get_db
from app.models import User

security = HTTPBearer(auto_error=False)


def ok(data=None, message: str = "ok"):
    return {"code": 0, "message": message, "data": data if data is not None else {}}


def fail(code: int, message: str, data=None):
    return {"code": code, "message": message, "data": data if data is not None else {}}


def get_current_user(
    cred: HTTPAuthorizationCredentials | None = Depends(security),
    db: Session = Depends(get_db),
) -> User:
    if not cred or not cred.credentials:
        raise HTTPException(status_code=401, detail=fail(401, "未登录"))
    payload = decode_token(cred.credentials)
    if not payload or "sub" not in payload:
        raise HTTPException(status_code=401, detail=fail(401, "登录已失效"))
    user = db.get(User, int(payload["sub"]))
    if not user:
        raise HTTPException(status_code=401, detail=fail(401, "用户不存在"))
    return user


def get_current_user_optional(
    cred: HTTPAuthorizationCredentials | None = Depends(security),
    db: Session = Depends(get_db),
) -> User | None:
    if not cred or not cred.credentials:
        return None
    payload = decode_token(cred.credentials)
    if not payload or "sub" not in payload:
        return None
    return db.get(User, int(payload["sub"]))
