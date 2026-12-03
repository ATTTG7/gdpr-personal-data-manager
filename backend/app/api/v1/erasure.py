"""
Router: /api/v1/me/erasure và /api/v1/admin/erasure
Yêu cầu xóa dữ liệu — GDPR Art.17 (Right to Erasure / Right to be Forgotten).

Endpoints (B6):
  POST  /me/erasure           — user tạo yêu cầu xóa
  GET   /me/erasure           — user xem danh sách yêu cầu của mình
  GET   /admin/erasure        — DPO xem tất cả yêu cầu đang chờ
  PATCH /admin/erasure/{id}   — DPO duyệt hoặc từ chối (1 bước)

Khi DPO approve:
  - Xóa profile (phone, dob, address)
  - Set user.status = 'deleted' (không thể đăng nhập)
  - Giữ lại invoice với retained_summary (ngoại lệ pháp lý Art.17.3.b)
  - Set erasure_request.status = 'completed'
"""

from datetime import timezone, datetime
from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.security.auth import TokenPayload, get_current_user, require_roles, Role
from app.models.user import User, Profile
from app.models.erasure import ErasureRequest
from app.models.invoice import Invoice
from app.schemas.erasure import ErasureRequestCreate, ErasureRequestOut, ErasureDecision

# 2 router riêng biệt: 1 cho user, 1 cho DPO
user_router  = APIRouter(prefix="/me/erasure",    tags=["Erasure — Yêu cầu xóa (User)"])
admin_router = APIRouter(prefix="/admin/erasure", tags=["Erasure — Duyệt xóa (DPO)"])


# ------------------------------------------------------------------
# POST /me/erasure — user tạo yêu cầu xóa
# ------------------------------------------------------------------
@user_router.post(
    "",
    response_model=ErasureRequestOut,
    status_code=status.HTTP_201_CREATED,
    summary="Tạo yêu cầu xóa dữ liệu (GDPR Art.17)",
)
def create_erasure_request(
    body: ErasureRequestCreate,
    current_user: TokenPayload = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    # Kiểm tra đã có yêu cầu đang chờ chưa
    existing = db.query(ErasureRequest).filter(
        ErasureRequest.user_id == int(current_user.sub),
        ErasureRequest.status == "pending",
    ).first()

    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Bạn đã có yêu cầu xóa đang chờ xử lý.",
        )

    now = datetime.now(timezone.utc).isoformat()
    req = ErasureRequest(
        user_id=int(current_user.sub),
        reason=body.reason,
        status="pending",
        requested_at=now,
    )
    db.add(req)
    db.commit()
    db.refresh(req)
    return req


# ------------------------------------------------------------------
# GET /me/erasure — user xem danh sách yêu cầu của mình
# ------------------------------------------------------------------
@user_router.get(
    "",
    response_model=List[ErasureRequestOut],
    summary="Xem danh sách yêu cầu xóa của tôi",
)
def list_my_erasure_requests(
    current_user: TokenPayload = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return db.query(ErasureRequest).filter(
        ErasureRequest.user_id == int(current_user.sub)
    ).order_by(ErasureRequest.requested_at.desc()).all()


# ------------------------------------------------------------------
# GET /admin/erasure — DPO xem tất cả yêu cầu đang pending
# ------------------------------------------------------------------
@admin_router.get(
    "",
    response_model=List[ErasureRequestOut],
    summary="[DPO] Xem tất cả yêu cầu xóa đang chờ",
)
def list_all_erasure_requests(
    current_user: TokenPayload = Depends(require_roles(Role.DPO)),
    db: Session = Depends(get_db),
):
    return db.query(ErasureRequest).filter(
        ErasureRequest.status == "pending"
    ).order_by(ErasureRequest.requested_at).all()


# ------------------------------------------------------------------
# PATCH /admin/erasure/{id} — DPO duyệt hoặc từ chối (1 bước)
# ------------------------------------------------------------------
@admin_router.patch(
    "/{request_id}",
    response_model=ErasureRequestOut,
    summary="[DPO] Duyệt hoặc từ chối yêu cầu xóa",
    description=(
        "decision='approve' → thực thi xóa ngay, trả về status=completed. "
        "decision='reject'  → từ chối, trả về status=rejected. "
        "Hóa đơn được giữ lại với retained_summary (ngoại lệ Art.17.3.b)."
    ),
)
def decide_erasure_request(
    request_id: int,
    body: ErasureDecision,
    current_user: TokenPayload = Depends(require_roles(Role.DPO)),
    db: Session = Depends(get_db),
):
    req = db.query(ErasureRequest).filter(
        ErasureRequest.id == request_id,
        ErasureRequest.status == "pending",
    ).first()

    if not req:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Không tìm thấy yêu cầu hoặc yêu cầu không còn ở trạng thái pending.",
        )

    now = datetime.now(timezone.utc).isoformat()
    req.decided_at = now
    req.decided_by = int(current_user.sub)
    req.notes = body.notes

    if body.decision == "reject":
        req.status = "rejected"

    elif body.decision == "approve":
        # Thực thi xóa dữ liệu
        user = db.query(User).filter(User.id == req.user_id).first()

        if user:
            # 1. Xóa profile (thông tin cá nhân)
            if user.profile:
                db.delete(user.profile)

            # 2. Vô hiệu hóa tài khoản (không được đăng nhập nữa)
            user.status = "deleted"
            user.updated_at = now

            # 3. Giữ lại hóa đơn nhưng thêm retained_summary (ngoại lệ pháp lý)
            invoices = db.query(Invoice).filter(Invoice.user_id == user.id).all()
            for inv in invoices:
                inv.retained_summary = (
                    f"Hóa đơn giữ lại vì nghĩa vụ pháp lý (GDPR Art.17.3.b). "
                    f"Dữ liệu cá nhân đã xóa ngày {now[:10]}. "
                    f"Số tiền: {inv.amount} VNĐ."
                )
                # Xóa địa chỉ thanh toán (dữ liệu cá nhân)
                inv.billing_address = None

        req.status = "completed"

    db.commit()
    db.refresh(req)
    return req
