from datetime import datetime, timedelta

from sqlalchemy.orm import Session

from app.config import settings
from app.models import Refund


def apply_refund_auto_approve(db: Session) -> int:
    """超时自动通过：pending 状态的退款申请超过配置时长未被商家审核，自动置为 approved。

    采用惰性判定：在用户/商家查询退款列表时触发，无需后台定时任务。
    返回本次自动通过的退款单数量。
    """
    deadline = datetime.utcnow() - timedelta(hours=settings.refund_auto_approve_hours)
    rows = (
        db.query(Refund)
        .filter(Refund.status == "pending", Refund.created_at < deadline)
        .all()
    )
    for r in rows:
        r.status = "approved"
    if rows:
        db.commit()
    return len(rows)
