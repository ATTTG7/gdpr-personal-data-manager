"""
Router: /api/v1/me — Dữ liệu cá nhân của user đang đăng nhập.

Endpoints (B4 + B5):
  GET  /me/data    — xem thông tin cá nhân (user + profile đã giải mã)
  PATCH /me/data   — sửa thông tin cá nhân (mã hóa trước khi lưu)
  GET  /me/export  — xuất toàn bộ dữ liệu (GDPR Art.20)

Tất cả endpoint yêu cầu Bearer token (đăng nhập trước).
Chỉ user xem được dữ liệu của chính mình (chống IDOR).
"""

from datetime import timezone, datetime
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.security.auth import TokenPayload, get_current_user, ensure_owner_or_roles, Role
from app.security.crypto import decrypt_field, encrypt_field, decrypt_profile_dict, encrypt_profile_dict
from app.models.user import User, Profile
from app.models.course import Enrollment, Course
from app.models.invoice import Invoice
from app.schemas.user import MeDataOut, UserOut, ProfileOut, ProfileUpdate
from app.schemas.export import UserDataExport, ExportEnrollment

router = APIRouter(prefix="/me", tags=["Me — Dữ liệu cá nhân"])


# ------------------------------------------------------------------
# GET /me/data — xem dữ liệu cá nhân
# ------------------------------------------------------------------
@router.get(
    "/data",
    response_model=MeDataOut,
    summary="Xem dữ liệu cá nhân",
    description=(
        "Trả về thông tin tài khoản và profile của user đang đăng nhập. "
        "Các trường nhạy cảm (phone, date_of_birth, address) đã được giải mã."
    ),
)
def get_my_data(
    current_user: TokenPayload = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    # Lấy user từ DB
    user = db.query(User).filter(
        User.id == int(current_user.sub),
        User.status == "active",
    ).first()

    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,
                            detail="Không tìm thấy tài khoản.")

    # Lấy profile và giải mã 3 trường nhạy cảm
    profile_out = None
    if user.profile:
        p = user.profile
        profile_out = ProfileOut(
            id=p.id,
            user_id=p.user_id,
            full_name=p.full_name,
            phone=decrypt_field(p.phone),
            date_of_birth=decrypt_field(p.date_of_birth),
            address=decrypt_field(p.address),
            avatar_url=p.avatar_url,
            updated_at=p.updated_at,
        )

    return MeDataOut(
        user=UserOut.model_validate(user),
        profile=profile_out,
    )


# ------------------------------------------------------------------
# PATCH /me/data — sửa dữ liệu cá nhân
# ------------------------------------------------------------------
@router.patch(
    "/data",
    response_model=MeDataOut,
    summary="Sửa dữ liệu cá nhân",
    description=(
        "Cập nhật profile. Chỉ gửi các trường muốn sửa. "
        "phone/date_of_birth/address sẽ được mã hóa trước khi lưu DB."
    ),
)
def update_my_data(
    body: ProfileUpdate,
    current_user: TokenPayload = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    user = db.query(User).filter(
        User.id == int(current_user.sub),
        User.status == "active",
    ).first()

    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,
                            detail="Không tìm thấy tài khoản.")

    # Tạo profile nếu chưa có
    if not user.profile:
        profile = Profile(user_id=user.id)
        db.add(profile)
        db.flush()  # flush để lấy id mà không cần commit
        user.profile = profile

    p = user.profile
    now = datetime.now(timezone.utc).isoformat()

    # Chỉ cập nhật trường nào client gửi (không phải None)
    # Trường nhạy cảm → mã hóa trước khi lưu
    if body.full_name is not None:
        p.full_name = body.full_name
    if body.phone is not None:
        p.phone = encrypt_field(body.phone)
    if body.date_of_birth is not None:
        p.date_of_birth = encrypt_field(body.date_of_birth)
    if body.address is not None:
        p.address = encrypt_field(body.address)
    if body.avatar_url is not None:
        p.avatar_url = body.avatar_url

    p.updated_at = now
    db.commit()
    db.refresh(p)

    # Giải mã để trả về
    profile_out = ProfileOut(
        id=p.id,
        user_id=p.user_id,
        full_name=p.full_name,
        phone=decrypt_field(p.phone),
        date_of_birth=decrypt_field(p.date_of_birth),
        address=decrypt_field(p.address),
        avatar_url=p.avatar_url,
        updated_at=p.updated_at,
    )

    return MeDataOut(
        user=UserOut.model_validate(user),
        profile=profile_out,
    )


# ------------------------------------------------------------------
# GET /me/export — xuất toàn bộ dữ liệu (GDPR Art.20)
# ------------------------------------------------------------------
@router.get(
    "/export",
    response_model=UserDataExport,
    summary="Xuất toàn bộ dữ liệu cá nhân (GDPR Art.20)",
    description=(
        "Trả về toàn bộ dữ liệu cá nhân của user dưới dạng JSON có thể đọc được. "
        "Thực hiện quyền chuyển dữ liệu theo GDPR Điều 20."
    ),
)
def export_my_data(
    current_user: TokenPayload = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    user = db.query(User).filter(
        User.id == int(current_user.sub),
        User.status == "active",
    ).first()

    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,
                            detail="Không tìm thấy tài khoản.")

    # Lấy danh sách enrollment + tên khóa học + hóa đơn
    enrollments_data = []
    enrollments = db.query(Enrollment).filter(
        Enrollment.user_id == user.id
    ).all()

    for enr in enrollments:
        course = db.query(Course).filter(Course.id == enr.course_id).first()
        invoice = db.query(Invoice).filter(
            Invoice.enrollment_id == enr.id
        ).first()
        enrollments_data.append(ExportEnrollment(
            course_title=course.title if course else "Không rõ",
            enrolled_at=enr.enrolled_at,
            amount_paid=invoice.amount if invoice else None,
        ))

    p = user.profile
    return UserDataExport(
        email=user.email,
        role=user.role,
        created_at=user.created_at,
        full_name=p.full_name if p else None,
        phone=decrypt_field(p.phone) if p and p.phone else None,
        date_of_birth=decrypt_field(p.date_of_birth) if p and p.date_of_birth else None,
        address=decrypt_field(p.address) if p and p.address else None,
        enrollments=enrollments_data,
        exported_at=datetime.now(timezone.utc).isoformat(),
    )
