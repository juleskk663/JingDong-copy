"""管理员接口（客服/业务管理员/技术管理员）"""
from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy import func, or_, desc
from sqlalchemy.orm import Session
from typing import Optional
from datetime import datetime, timedelta
import json

from app.database import get_db
from app.deps import ok, fail, require_role
from app.models import User, Merchant, Order, Refund, Product, CsSession, AdminLog
from app.services import cs as cs_svc
from app.services.realtime import push_cs
from app.services.admin_log import log_admin_action
from app import schemas

router = APIRouter(prefix="/admin", tags=["管理员"])


# ========== 数据看板 ==========
@router.get("/dashboard/stats")
def get_dashboard_stats(
    _: User = Depends(require_role("cs", "biz_admin", "tech_admin")),
    db: Session = Depends(get_db),
):
    """数据看板统计"""
    user_count = db.query(func.count(User.id)).filter(User.role == "user").scalar()
    merchant_count = db.query(func.count(User.id)).filter(User.role == "merchant").scalar()
    order_count = db.query(func.count(Order.id)).scalar()
    refund_count = (
        db.query(func.count(Refund.id))
        .filter(Refund.status.in_(["rejected", "arbitrating"]))
        .scalar()
    )

    return ok({
        "userCount": user_count or 0,
        "merchantCount": merchant_count or 0,
        "orderCount": order_count or 0,
        "refundCount": refund_count or 0,
    })


# ========== 用户管理 ==========
@router.get("/users")
def get_user_list(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    keyword: Optional[str] = None,
    _: User = Depends(require_role("cs", "biz_admin", "tech_admin")),
    db: Session = Depends(get_db),
):
    """用户列表"""
    query = db.query(User)
    
    if keyword:
        query = query.filter(
            or_(
                User.username.contains(keyword),
            )
        )
    
    total = query.count()
    users = query.offset((page - 1) * page_size).limit(page_size).all()
    
    return ok({
        "items": [
            {
                "id": u.id,
                "username": u.username,
                "role": u.role,
                "is_active": True,  # 简化版，默认激活
                "created_at": u.created_at.strftime("%Y-%m-%d %H:%M:%S") if u.created_at else None,
            }
            for u in users
        ],
        "total": total,
        "page": page,
        "page_size": page_size,
    })


@router.get("/users/{user_id}")
def get_user_detail(
    user_id: int,
    _: User = Depends(require_role("cs", "biz_admin", "tech_admin")),
    db: Session = Depends(get_db),
):
    """用户详情"""
    user = db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail=fail(404, "用户不存在"))
    
    return ok({
        "id": user.id,
        "username": user.username,
        "role": user.role,
        "is_active": True,
        "created_at": user.created_at.strftime("%Y-%m-%d %H:%M:%S") if user.created_at else None,
    })


@router.patch("/users/{user_id}/status")
def update_user_status(
    user_id: int,
    data: schemas.UserStatusUpdate,
    _: User = Depends(require_role("biz_admin", "tech_admin")),  # 只有管理员可以禁用
    db: Session = Depends(get_db),
):
    """更新用户状态（禁用/启用）- 简化版，暂不实现"""
    user = db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail=fail(404, "用户不存在"))
    
    # 简化版：暂不实现真实的禁用功能
    return ok({"message": "功能暂未实现，仅返回成功"})


# ========== 退款仲裁 ==========
@router.get("/refunds")
def get_refund_list(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    status: Optional[str] = None,
    _: User = Depends(require_role("cs", "biz_admin", "tech_admin")),
    db: Session = Depends(get_db),
):
    """退款列表（含待仲裁）"""
    query = db.query(Refund)
    
    if status:
        # "待仲裁"：商家已拒绝或用户已申请介入；"已完成"：退款完成或仲裁维持商家
        if status == "arbitrating":
            query = query.filter(Refund.status.in_(["rejected", "arbitrating"]))
        elif status == "completed":
            query = query.filter(Refund.status.in_(["completed", "closed"]))
        else:
            query = query.filter(Refund.status == status)
    
    # 优先显示待仲裁的
    query = query.order_by(
        desc(Refund.status == "arbitrating"),
        desc(Refund.created_at)
    )
    
    total = query.count()
    refunds = query.offset((page - 1) * page_size).limit(page_size).all()
    
    return ok({
        "items": [
            {
                "id": r.id,
                "order_id": r.order_id,
                "user": {"username": r.order.user.username} if r.order and r.order.user else None,
                "merchant": {"shop_name": "商家店铺"},  # 简化：暂时使用固定值
                "reason": r.reason,
                "amount": float(r.order.total_amount) if r.order else 0.0,
                "reject_reason": r.reject_reason,
                "status": r.status,
                "created_at": r.created_at.strftime("%Y-%m-%d %H:%M:%S") if r.created_at else None,
            }
            for r in refunds
        ],
        "total": total,
        "page": page,
        "page_size": page_size,
    })


@router.get("/refunds/{refund_id}")
def get_refund_detail(
    refund_id: int,
    _: User = Depends(require_role("cs", "biz_admin", "tech_admin")),
    db: Session = Depends(get_db),
):
    """退款详情（含订单商品信息）"""
    refund = db.get(Refund, refund_id)
    if not refund:
        raise HTTPException(status_code=404, detail=fail(404, "退款单不存在"))
    
    # 获取订单商品列表
    order_items = []
    if refund.order:
        for item in refund.order.items:
            product = db.get(Product, item.product_id) if item.product_id else None
            order_items.append({
                "id": item.id,
                "product_id": item.product_id,
                "product_title": item.product_title,
                "price": float(item.price),
                "quantity": item.quantity,
                "cover_url": product.cover_url if product else "",
            })
    
    return ok({
        "id": refund.id,
        "order_id": refund.order_id,
        "reason": refund.reason,
        "amount": float(refund.order.total_amount) if refund.order else 0.0,
        "status": refund.status,
        "reject_reason": refund.reject_reason,
        "return_tracking": refund.return_tracking,
        "arbitrate_note": refund.arbitrate_note,
        "created_at": refund.created_at.strftime("%Y-%m-%d %H:%M:%S") if refund.created_at else None,
        "order_items": order_items,
        "user": {
            "id": refund.order.user.id,
            "username": refund.order.user.username,
        } if refund.order and refund.order.user else None,
    })


@router.post("/refunds/{refund_id}/arbitrate")
def arbitrate_refund(
    refund_id: int,
    data: schemas.RefundArbitrateRequest,
    request: Request,
    admin: User = Depends(require_role("cs", "biz_admin", "tech_admin")),
    db: Session = Depends(get_db),
):
    """退款仲裁（同意用户 / 支持商家）"""
    refund = db.get(Refund, refund_id)
    if not refund:
        raise HTTPException(status_code=404, detail=fail(404, "退款单不存在"))
    
    # 允许 rejected 和 arbitrating 状态进行仲裁
    if refund.status not in ["rejected", "arbitrating"]:
        raise HTTPException(
            status_code=400,
            detail=fail(400, f"当前状态 {refund.status} 不可仲裁")
        )
    
    if not data.note or not data.note.strip():
        raise HTTPException(status_code=400, detail=fail(400, "仲裁说明不能为空"))
    
    # 仲裁决定
    old_status = refund.status
    if data.decision == "approve":
        # 同意用户，退款通过
        refund.status = "approved"
        refund.arbitrate_note = f"[管理员 {admin.username} 仲裁] {data.note}"
    elif data.decision == "reject":
        # 支持商家：终态 closed（区别于商家初次拒绝的 rejected，避免仍出现在待仲裁列表）
        refund.status = "closed"
        refund.arbitrate_note = f"[管理员 {admin.username} 仲裁] {data.note}"
    else:
        raise HTTPException(status_code=400, detail=fail(400, "无效的仲裁决定"))
    
    refund.arbitrated_at = datetime.now()
    refund.arbitrated_by = admin.id
    
    # 记录操作日志
    log_admin_action(
        db=db,
        admin=admin,
        action="refund_arbitrate",
        target_type="refund",
        target_id=refund_id,
        detail=json.dumps({
            "decision": data.decision,
            "note": data.note,
            "old_status": old_status,
            "new_status": refund.status,
            "order_id": refund.order_id,
        }, ensure_ascii=False),
        request=request,
    )
    
    db.commit()
    db.refresh(refund)
    
    return ok({"message": "仲裁完成", "status": refund.status})


# ========== 商家管理 ==========
@router.get("/merchants")
def get_merchant_list(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    _: User = Depends(require_role("biz_admin", "tech_admin")),
    db: Session = Depends(get_db),
):
    """商家列表"""
    query = db.query(User).filter(User.role == "merchant")
    
    total = query.count()
    merchants = query.offset((page - 1) * page_size).limit(page_size).all()
    
    merchant_data = []
    for m in merchants:
        merchant_profile = db.query(Merchant).filter(Merchant.user_id == m.id).first()
        merchant_data.append({
            "id": m.id,
            "merchant_id": merchant_profile.id if merchant_profile else None,
            "username": m.username,
            "shop_name": merchant_profile.shop_name if merchant_profile else None,
            "contact_phone": merchant_profile.contact_phone if merchant_profile else None,
            "is_active": True,
            "created_at": m.created_at.strftime("%Y-%m-%d %H:%M:%S") if m.created_at else None,
        })
    
    return ok({
        "items": merchant_data,
        "total": total,
        "page": page,
        "page_size": page_size,
    })


# ========== 订单管理 ==========
@router.get("/orders")
def get_order_list(
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=100),
    status: Optional[str] = None,
    _: User = Depends(require_role("biz_admin", "tech_admin")),
    db: Session = Depends(get_db),
):
    """订单列表"""
    query = db.query(Order)
    
    if status:
        query = query.filter(Order.status == status)
    
    query = query.order_by(desc(Order.created_at))
    
    total = query.count()
    orders = query.offset((page - 1) * page_size).limit(page_size).all()
    
    return ok({
        "items": [
            {
                "id": o.id,
                "user": {"username": o.user.username} if o.user else None,
                "total_amount": float(o.total_amount),
                "status": o.status,
                "created_at": o.created_at.strftime("%Y-%m-%d %H:%M:%S") if o.created_at else None,
                "paid_at": o.paid_at.strftime("%Y-%m-%d %H:%M:%S") if o.paid_at else None,
            }
            for o in orders
        ],
        "total": total,
        "page": page,
        "page_size": page_size,
    })


# ========== 官方客服 ==========
@router.get("/cs/sessions")
def admin_cs_sessions(
    status: Optional[str] = Query("human", description="human / closed / all"),
    page: int = Query(1, ge=1),
    page_size: int = Query(30, ge=1, le=100),
    _: User = Depends(require_role("cs", "biz_admin", "tech_admin")),
    db: Session = Depends(get_db),
):
    """客服信息列表：转人工后的会话会出现在此。"""
    q = db.query(CsSession)
    if status == "human":
        q = q.filter(CsSession.status == "human")
    elif status == "closed":
        q = q.filter(CsSession.status == "closed")
    elif status != "all":
        q = q.filter(CsSession.status == status)
    rows = q.order_by(desc(CsSession.cs_unread), desc(CsSession.last_message_at)).all()
    items = []
    for s in rows:
        s = cs_svc.close_if_idle(db, s)
        if status == "human" and s.status != "human":
            continue
        if status == "closed" and s.status != "closed":
            continue
        items.append(cs_svc.serialize_session(db, s))
    total = len(items)
    start = (page - 1) * page_size
    return ok({
        "items": items[start:start + page_size],
        "total": total,
        "page": page,
        "page_size": page_size,
    })


@router.get("/cs/sessions/{session_id}")
def admin_cs_session_detail(
    session_id: int,
    admin: User = Depends(require_role("cs", "biz_admin", "tech_admin")),
    db: Session = Depends(get_db),
):
    session = db.get(CsSession, session_id)
    if not session:
        raise HTTPException(status_code=404, detail=fail(404, "会话不存在"))
    session = cs_svc.close_if_idle(db, session)
    cs_svc.claim_session(db, session, admin)
    return ok(cs_svc.serialize_session(db, session, include_messages=True, mark_read="cs"))


@router.post("/cs/sessions/{session_id}/messages")
def admin_cs_reply(
    session_id: int,
    data: schemas.CsMessageIn,
    admin: User = Depends(require_role("cs", "biz_admin", "tech_admin")),
    db: Session = Depends(get_db),
):
    session = db.get(CsSession, session_id)
    if not session:
        raise HTTPException(status_code=404, detail=fail(404, "会话不存在"))
    session = cs_svc.close_if_idle(db, session)
    if session.status != "human":
        raise HTTPException(status_code=400, detail=fail(400, "当前会话不可回复"))
    content = data.content.strip()
    if not content:
        raise HTTPException(status_code=400, detail=fail(400, "请输入内容"))
    cs_svc.claim_session(db, session, admin)
    cs_svc.add_message(db, session, "cs", content, sender_id=admin.id)
    db.commit()
    db.refresh(session)
    push_cs(session)
    return ok(cs_svc.serialize_session(db, session, include_messages=True, mark_read="cs"))


# ========== 操作日志 ==========
@router.get("/logs")
def get_admin_logs(
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
    action: Optional[str] = None,
    admin_username: Optional[str] = None,
    _: User = Depends(require_role("biz_admin", "tech_admin")),  # 仅高级管理员可查看
    db: Session = Depends(get_db),
):
    """管理员操作日志列表"""
    query = db.query(AdminLog)
    
    if action:
        query = query.filter(AdminLog.action == action)
    
    if admin_username:
        query = query.filter(AdminLog.admin_username.contains(admin_username))
    
    query = query.order_by(desc(AdminLog.created_at))
    
    total = query.count()
    logs = query.offset((page - 1) * page_size).limit(page_size).all()
    
    return ok({
        "items": [
            {
                "id": log.id,
                "admin_username": log.admin_username,
                "action": log.action,
                "target_type": log.target_type,
                "target_id": log.target_id,
                "detail": log.detail,
                "ip": log.ip,
                "created_at": log.created_at.strftime("%Y-%m-%d %H:%M:%S") if log.created_at else None,
            }
            for log in logs
        ],
        "total": total,
        "page": page,
        "page_size": page_size,
    })
