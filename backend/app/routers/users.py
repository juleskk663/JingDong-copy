from fastapi import APIRouter, Depends

from app.deps import ok, get_current_user
from app.models import User
from app.schemas import UserOut

router = APIRouter(prefix="/users", tags=["用户"])


@router.get("/me")
def me(user: User = Depends(get_current_user)):
    return ok(UserOut.model_validate(user).model_dump())
