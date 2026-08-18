from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_user, ok
from app.models import SearchLog, User

router = APIRouter(tags=["搜索"])


class SearchLogIn(BaseModel):
    keyword: str = Field(min_length=1, max_length=100)


@router.post("/search/logs")
def create_search_log(
    body: SearchLogIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    keyword = body.keyword.strip()
    db.add(SearchLog(user_id=user.id, keyword=keyword))
    db.commit()
    return ok({"keyword": keyword})
