"""
Router: /api/v1/me/erasure và /api/v1/admin/erasure
Yêu cầu xóa dữ liệu — GDPR Art.17 (Right to Erasure / Right to be Forgotten).

Endpoints (B6):
  POST  /me/erasure           — user tạo yêu cầu xóa (gán due_at = +30 ngày theo Điều 12(3))
  GET   /me/erasure           — user xem danh sách yêu cầu của mình
  GET   /admin/erasure        — DPO xem yêu cầu xóa (mặc định pending, hỗ trợ lọc status/overdue)
  PATCH /admin/erasure/{id}   — DPO duyệt hoặc từ chối (1 bước; từ chối bắt buộc có notes)

Khi DPO approve:
  - Xóa profile (phone, dob, address)
  - Xóa enrollments và consents của user
  - Ẩn danh hóa tài khoản users (email -> deleted-<id>@anonymized.invalid, vô hiệu hóa mật khẩu, status='deleted')
  - Hóa đơn hết hạn (retain_until <= now): xóa; hóa đơn còn hạn: tách liên kết (user_id=NULL), xóa billing_address, ghi retained_summary
  - Đặt erasure_request.status = 'completed' và ghi retained_summary
"""

import json
from datetime import datetime, timedelta, timezone
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.models.course import Enrollment
from app.models.erasure import ErasureRequest
from app.models.invoice import Invoice
from app.models.user import Consent, User
from app.schemas.erasure import ErasureDecision, ErasureRequestCreate, ErasureRequestOut
from app.security.audit import get_client_ip, record_access
from app.security.auth import Role, TokenPayload, get_current_user, require_roles

user_router = APIRouter(prefix="/me/erasure", tags=["Erasure — Yêu cầu xóa (User)"])
admin_router = APIRouter(prefix="/admin/erasure", tags=["Erasure — Duyệt xóa (DPO)"])


@user_router.post(
    "",
    response_model=ErasureRequestOut,
    status_code=status.HTTP_201_CREATED,
    summary="Tạo yêu cầu xóa dữ liệu (GDPR Art.17)",
)
def create_erasure_request(
    body: ErasureRequestCreate,
    request: Request,
    current_user: TokenPayload = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    existing = (
        db.query(ErasureRequest)
        .filter(
            ErasureRequest.user_id == int(current_user.sub),
            ErasureRequest.status == "pending",
        )
        .first()
    )
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Bạn đã có yêu cầu xóa đang chờ xử lý.",
        )

    now_dt = datetime.now(timezone.utc)
    req = ErasureRequest(
        user_id=int(current_user.sub),
        reason=body.reason,
        status="pending",
        requested_at=now_dt.isoformat(),
        due_at=(now_dt + timedelta(days=30)).isoformat(),
    )
    db.add(req)
    db.flush()
    record_access(
        db=db,
        actor_id=int(current_user.sub),
        actor_role=current_user.role.value,
        subject_id=int(current_user.sub),
        action="deletion_request",
        resource=f"erasure/{req.id}",
        result="success",
        ip=get_client_ip(request),
        commit=False,
    )
    db.commit()
    db.refresh(req)
    return req


@user_router.get(
    "",
    response_model=List[ErasureRequestOut],
    summary="Xem danh sách yêu cầu xóa của tôi",
)
def list_my_erasure_requests(
    current_user: TokenPayload = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return (
        db.query(ErasureRequest)
        .filter(ErasureRequest.user_id == int(current_user.sub))
        .order_by(ErasureRequest.requested_at.desc())
        .all()
    )


@admin_router.get(
    "",
    response_model=List[ErasureRequestOut],
    summary="[DPO] Xem danh sách yêu cầu xóa",
)
def list_all_erasure_requests(
    status_filter: Optional[str] = Query(default=None, alias="status", description="Lọc theo trạng thái (mặc định pending nếu không truyền)"),
    overdue: bool = Query(default=False, description="Chỉ lấy yêu cầu pending đã quá hạn 30 ngày"),
    current_user: TokenPayload = Depends(require_roles(Role.DPO)),
    db: Session = Depends(get_db),
):
    query = db.query(ErasureRequest)
    if overdue:
        now_iso = datetime.now(timezone.utc).isoformat()
        query = query.filter(
            ErasureRequest.status == "pending",
            ErasureRequest.due_at.isnot(None),
            ErasureRequest.due_at < now_iso,
        )
    elif status_filter:
        query = query.filter(ErasureRequest.status == status_filter)
    else:
        query = query.filter(ErasureRequest.status == "pending")

    return query.order_by(ErasureRequest.requested_at).all()


@admin_router.patch(
    "/{request_id}",
    response_model=ErasureRequestOut,
    summary="[DPO] Duyệt hoặc từ chối yêu cầu xóa",
    description=(
        "decision='approve' → thực thi xóa/ẩn danh ngay, trả về status=completed. "
        "decision='reject' → từ chối (bắt buộc có notes), trả về status=rejected. "
        "Hóa đơn còn hạn được giữ lại và ẩn danh liên kết (ngoại lệ Art.17.3.b)."
    ),
)
def decide_erasure_request(
    request_id: int,
    body: ErasureDecision,
    request: Request,
    current_user: TokenPayload = Depends(require_roles(Role.DPO)),
    db: Session = Depends(get_db),
):
    req = (
        db.query(ErasureRequest)
        .filter(
            ErasureRequest.id == request_id,
            ErasureRequest.status == "pending",
        )
        .first()
    )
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
        record_access(
            db=db,
            actor_id=int(current_user.sub),
            actor_role=current_user.role.value,
            subject_id=req.user_id,
            action="deletion_reject",
            resource=f"erasure/{req.id}",
            result="success",
            ip=get_client_ip(request),
            commit=False,
        )
    elif body.decision == "approve":
        user = db.query(User).filter(User.id == req.user_id).first()
        expired_deleted = 0
        invoices_retained = 0

        if user:
            if user.profile:
                db.delete(user.profile)

            db.query(Enrollment).filter(Enrollment.user_id == user.id).delete()
            db.query(Consent).filter(Consent.user_id == user.id).delete()

            invoices = db.query(Invoice).filter(Invoice.user_id == user.id).all()
            for inv in invoices:
                if inv.retain_until and inv.retain_until <= now:
                    db.delete(inv)
                    expired_deleted += 1
                else:
                    inv.user_id = None
                    inv.billing_address = None
                    inv.retained_summary = (
                        f"Hóa đơn giữ lại vì nghĩa vụ pháp lý (GDPR Art.17.3.b). "
                        f"Dữ liệu cá nhân đã ẩn danh ngày {now[:10]}. "
                        f"Số tiền: {inv.amount} VNĐ."
                    )
                    invoices_retained += 1

            # Ẩn danh hóa tài khoản users (giữ id để khóa ngoại và log nhất quán)
            user.email = f"deleted-{user.id}@anonymized.invalid"
            user.password_hash = "!"
            user.status = "deleted"
            user.closed_at = user.closed_at or now
            user.updated_at = now

        req.retained_summary = json.dumps(
            {
                "deleted": ["profiles", "enrollments", "consents"],
                "anonymized": ["users"],
                "invoices_expired_deleted": expired_deleted,
                "invoices_retained": invoices_retained,
                "retained_reason": "Nghĩa vụ pháp lý kế toán/thuế (GDPR Điều 17(3)(b))",
            },
            ensure_ascii=False,
        )
        req.status = "completed"
        record_access(
            db=db,
            actor_id=int(current_user.sub),
            actor_role=current_user.role.value,
            subject_id=req.user_id,
            action="deletion_execute",
            resource=f"erasure/{req.id}",
            result="success",
            ip=get_client_ip(request),
            commit=False,
        )

    db.commit()
    db.refresh(req)
    return req
