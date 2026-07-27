from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import ok, fail, get_current_user
from app.models import User, Address
from app.schemas import AddressIn, AddressOut

router = APIRouter(prefix="/addresses", tags=["收货地址"])


def _addr_dict(addr: Address) -> dict:
    data = AddressOut(
        id=addr.id,
        receiver_name=addr.receiver_name,
        phone=addr.phone,
        region=addr.region,
        detail=addr.detail,
        tag=addr.tag,
        is_default=bool(addr.is_default),
        created_at=addr.created_at,
    )
    return data.model_dump(mode="json")


def _clear_default(db: Session, user_id: int):
    db.query(Address).filter(Address.user_id == user_id, Address.is_default == 1).update(
        {"is_default": 0}
    )


@router.get("")
def list_addresses(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = (
        db.query(Address)
        .filter(Address.user_id == user.id)
        .order_by(Address.is_default.desc(), Address.id.desc())
        .all()
    )
    return ok([_addr_dict(a) for a in rows])


@router.post("")
def create_address(
    body: AddressIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    count = db.query(Address).filter(Address.user_id == user.id).count()
    is_default = 1 if body.is_default or count == 0 else 0
    if is_default:
        _clear_default(db, user.id)
    addr = Address(
        user_id=user.id,
        receiver_name=body.receiver_name.strip(),
        phone=body.phone.strip(),
        region=body.region.strip(),
        detail=body.detail.strip(),
        tag=body.tag.strip(),
        is_default=is_default,
    )
    db.add(addr)
    db.commit()
    db.refresh(addr)
    return ok(_addr_dict(addr))


@router.patch("/{address_id}")
def update_address(
    address_id: int,
    body: AddressIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    addr = db.query(Address).filter(Address.id == address_id, Address.user_id == user.id).first()
    if not addr:
        raise HTTPException(status_code=404, detail=fail(404, "地址不存在"))
    if body.is_default:
        _clear_default(db, user.id)
        addr.is_default = 1
    else:
        addr.is_default = 0
    addr.receiver_name = body.receiver_name.strip()
    addr.phone = body.phone.strip()
    addr.region = body.region.strip()
    addr.detail = body.detail.strip()
    addr.tag = body.tag.strip()
    db.add(addr)
    db.commit()
    db.refresh(addr)
    # 若取消默认且没有任何默认，则把最新一条设为默认
    if not addr.is_default:
        has_default = (
            db.query(Address)
            .filter(Address.user_id == user.id, Address.is_default == 1)
            .first()
        )
        if not has_default:
            latest = (
                db.query(Address)
                .filter(Address.user_id == user.id)
                .order_by(Address.id.desc())
                .first()
            )
            if latest:
                latest.is_default = 1
                db.add(latest)
                db.commit()
                db.refresh(addr)
    return ok(_addr_dict(addr))


@router.delete("/{address_id}")
def delete_address(
    address_id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    addr = db.query(Address).filter(Address.id == address_id, Address.user_id == user.id).first()
    if not addr:
        raise HTTPException(status_code=404, detail=fail(404, "地址不存在"))
    was_default = bool(addr.is_default)
    db.delete(addr)
    db.commit()
    if was_default:
        latest = (
            db.query(Address)
            .filter(Address.user_id == user.id)
            .order_by(Address.id.desc())
            .first()
        )
        if latest:
            latest.is_default = 1
            db.add(latest)
            db.commit()
    return ok({})
