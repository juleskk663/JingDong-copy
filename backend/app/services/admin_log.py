"""管理员操作日志服务"""
from sqlalchemy.orm import Session
from fastapi import Request

from app.models import AdminLog, User


def log_admin_action(
    db: Session,
    admin: User,
    action: str,
    target_type: str = "",
    target_id: int = 0,
    detail: str = "",
    request: Request | None = None,
):
    """
    记录管理员操作日志
    
    Args:
        db: 数据库会话
        admin: 管理员用户对象
        action: 操作类型（refund_arbitrate, user_ban, merchant_suspend 等）
        target_type: 目标类型（refund, user, merchant, order 等）
        target_id: 目标 ID
        detail: 操作详情
        request: FastAPI Request 对象（用于获取 IP）
    """
    ip = ""
    if request:
        # 尝试获取真实 IP（考虑代理）
        ip = request.headers.get("x-forwarded-for", "")
        if not ip:
            ip = request.headers.get("x-real-ip", "")
        if not ip and request.client:
            ip = request.client.host
    
    log = AdminLog(
        admin_id=admin.id,
        admin_username=admin.username,
        action=action,
        target_type=target_type,
        target_id=target_id,
        detail=detail,
        ip=ip,
    )
    db.add(log)
    # 不自动 commit，由调用方决定
    return log
