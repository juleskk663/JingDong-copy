"""管理员接口（客服/业务管理员/技术管理员）"""
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, or_, desc
from sqlalchemy.orm import Session
from typing import Optional
from datetime import datetime, timedelta

from app.database import get_db
from app.deps import ok, fail, require_role
from app.models import User, Merchant, Order, Refund, Product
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
    """退款详情"""
    refund = db.get(Refund, refund_id)
    if not refund:
        raise HTTPException(status_code=404, detail=fail(404, "退款单不存在"))
    
    return ok({
        "id": refund.id,
        "order_id": refund.order_id,
        "reason": refund.reason,
        "amount": float(refund.order.total_amount) if refund.order else 0.0,  # 从订单获取金额
        "status": refund.status,
        "reject_reason": refund.reject_reason,
        "created_at": refund.created_at.strftime("%Y-%m-%d %H:%M:%S") if refund.created_at else None,
    })


@router.post("/refunds/{refund_id}/arbitrate")
def arbitrate_refund(
    refund_id: int,
    data: schemas.RefundArbitrateRequest,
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
