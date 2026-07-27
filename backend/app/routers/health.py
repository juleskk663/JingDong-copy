from fastapi import APIRouter

router = APIRouter(tags=["健康检查"])


@router.get("/health")
def health_check():
    return {"code": 0, "message": "ok", "data": {"status": "healthy"}}
