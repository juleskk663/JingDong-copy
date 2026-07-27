from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.auth.jwt import hash_password, verify_password, create_access_token
from app.database import get_db
from app.deps import ok, fail
from app.models import User
from app.schemas import RegisterIn, LoginIn, UserOut, TokenOut

router = APIRouter(prefix="/auth", tags=["认证"])


@router.post("/register")
def register(body: RegisterIn, db: Session = Depends(get_db)):
    if db.query(User).filter(User.username == body.username).first():
        raise HTTPException(status_code=400, detail=fail(400, "用户名已存在"))
    user = User(
        username=body.username,
        password_hash=hash_password(body.password),
        nickname=body.nickname or body.username,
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
        ).model_dump()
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
        ).model_dump()
    )
