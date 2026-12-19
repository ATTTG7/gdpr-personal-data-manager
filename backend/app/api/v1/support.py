"""
Router: /api/v1/support — Màn hình hỗ trợ khách hàng (che dữ liệu nhạy cảm).

Chỉ vai trò `support` được truy cập (Phụ lục A).
Mọi lượt xem đều ghi bản ghi vào access_logs.
"""

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.models.user import User
from app.security.audit import get_client_ip, record_access
from app.security.auth import Role, TokenPayload, require_roles
from app.security.crypto import decrypt_field

router = APIRouter(prefix="/support", tags=["Support — Hỗ trợ (Dữ liệu bị che)"])


class MaskedUserOut(BaseModel):
    id:        int
    email:     str
    status:    str
    full_name: Optional[str] = None
    phone:     Optional[str] = None


def _mask_email(email: str) -> str:
    if "@" not in email:
        return "***"
    local, domain = email.split("@", 1)
    return f"{local[:1]}***@{domain}"


def _mask_name(name: Optional[str]) -> Optional[str]:
    if not name:
        return None
    return f"{name[:1]}***"


def _mask_tail(value: Optional[str]) -> Optional[str]:
    if not value:
        return None
    return f"***{value[-3:]}"


@router.get(
    "/users/{user_id}",
    response_model=MaskedUserOut,
    summary="[Support] Xem hồ sơ người dùng đã che dữ liệu nhạy cảm",
    description="Chỉ vai trò support được gọi. Email, họ tên và số điện thoại được che mờ; ghi nhật ký truy cập.",
)
def view_user_masked(
    user_id: int,
    request: Request,
    current_user: TokenPayload = Depends(require_roles(Role.SUPPORT)),
    db: Session = Depends(get_db),
):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Không tìm thấy người dùng.",
        )

    phone_plain = decrypt_field(user.profile.phone) if user.profile and user.profile.phone else None
    full_name_plain = user.profile.full_name if user.profile else None

    record_access(
        db=db,
        actor_id=int(current_user.sub),
        actor_role=current_user.role.value,
        subject_id=user.id,
        action="view_masked",
        resource=f"support/users/{user.id}",
        result="success",
        ip=get_client_ip(request),
    )

    return MaskedUserOut(
        id=user.id,
        email=_mask_email(user.email),
        status=user.status,
        full_name=_mask_name(full_name_plain),
        phone=_mask_tail(phone_plain),
    )
