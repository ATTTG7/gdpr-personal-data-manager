"""
Router: /api/v1/me — Dữ liệu cá nhân của user đang đăng nhập.

Endpoints (B4 + B5):
  GET   /me/data                 — xem thông tin cá nhân (nhóm theo mục đích P1–P5 + giải mã)
  PATCH /me/data                 — sửa thông tin cá nhân (từ chối trường cấm, mã hóa trước khi lưu)
  GET   /me/export?format=json|csv — xuất toàn bộ dữ liệu (GDPR Art.20)
"""

import csv
import io
from datetime import datetime, timezone
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response, status
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.models.course import Course, Enrollment
from app.models.invoice import Invoice
from app.models.user import Consent, Profile, User
from app.schemas.export import ExportEnrollment, UserDataExport
from app.schemas.user import (
    MeDataOut,
    ProfileOut,
    ProfileUpdate,
    PurposeSectionOut,
    UserOut,
)
from app.security.audit import get_client_ip, record_access
from app.security.auth import TokenPayload, get_current_user
from app.security.crypto import decrypt_field, encrypt_field

router = APIRouter(prefix="/me", tags=["Me — Dữ liệu cá nhân"])

# Thông tin mục đích xử lý & cơ sở pháp lý khớp docs/02-ropa.md
ROPA_PURPOSES = {
    "P1": {
        "purpose_name": "Tạo và quản lý tài khoản, cung cấp dịch vụ học cốt lõi",
        "legal_basis": "Điều 6(1)(b) - thực hiện hợp đồng",
        "retention": "Trong thời gian tài khoản hoạt động; xóa/ẩn danh trong 30 ngày sau khi đóng",
    },
    "P2": {
        "purpose_name": "Ghi nhận tiến độ học tập",
        "legal_basis": "Điều 6(1)(b) - thực hiện hợp đồng",
        "retention": "Cùng vòng đời tài khoản (P1)",
    },
    "P3": {
        "purpose_name": "Thanh toán và lưu trữ hóa đơn",
        "legal_basis": "Điều 6(1)(b) thanh toán và Điều 6(1)(c) nghĩa vụ pháp lý",
        "retention": "7 năm kể từ ngày phát hành",
    },
    "P5": {
        "purpose_name": "Gửi bản tin và khuyến mãi",
        "legal_basis": "Điều 6(1)(a) - sự đồng ý",
        "retention": "Đến khi rút lại đồng ý hoặc 24 tháng không tương tác",
    },
}


def _build_me_data(user: User, db: Session) -> MeDataOut:
    """Tạo MeDataOut gồm user, profile (đã giải mã) và purposes (nhóm theo RoPA)."""
    profile_out = None
    account_data = {
        "id": user.id,
        "email": user.email,
        "role": user.role,
        "status": user.status,
        "created_at": user.created_at,
    }
    if user.profile:
        p = user.profile
        dec_phone = decrypt_field(p.phone)
        dec_dob = decrypt_field(p.date_of_birth)
        dec_addr = decrypt_field(p.address)
        profile_out = ProfileOut(
            id=p.id,
            user_id=p.user_id,
            full_name=p.full_name,
            phone=dec_phone,
            date_of_birth=dec_dob,
            address=dec_addr,
            updated_at=p.updated_at,
        )
        account_data.update({
            "full_name": p.full_name,
            "phone": dec_phone,
            "date_of_birth": dec_dob,
            "address": dec_addr,
        })

    enrollments = db.query(Enrollment).filter(Enrollment.user_id == user.id).all()
    learning_data = []
    for enr in enrollments:
        course = db.query(Course).filter(Course.id == enr.course_id).first()
        learning_data.append({
            "course_id": enr.course_id,
            "course_title": course.title if course else "Không rõ",
            "enrolled_at": enr.enrolled_at,
        })

    invoices = db.query(Invoice).filter(Invoice.user_id == user.id).all()
    invoice_data = [
        {
            "id": inv.id,
            "amount": inv.amount,
            "billing_address": decrypt_field(inv.billing_address) if inv.billing_address else None,
            "issued_at": inv.issued_at,
            "retain_until": inv.retain_until,
        }
        for inv in invoices
    ]

    consent = (
        db.query(Consent)
        .filter(Consent.user_id == user.id, Consent.purpose == "marketing")
        .first()
    )
    consent_data = {
        "marketing": bool(consent.granted) if consent else False,
        "granted_at": consent.granted_at if consent else None,
        "withdrawn_at": consent.withdrawn_at if consent else None,
    }

    purposes = {
        "account": PurposeSectionOut(purpose="P1", **ROPA_PURPOSES["P1"], data=account_data),
        "learning": PurposeSectionOut(purpose="P2", **ROPA_PURPOSES["P2"], data=learning_data),
        "invoices": PurposeSectionOut(purpose="P3", **ROPA_PURPOSES["P3"], data=invoice_data),
        "consents": PurposeSectionOut(purpose="P5", **ROPA_PURPOSES["P5"], data=consent_data),
    }

    return MeDataOut(
        user=UserOut.model_validate(user),
        profile=profile_out,
        purposes=purposes,
    )


@router.get(
    "/data",
    response_model=MeDataOut,
    summary="Xem dữ liệu cá nhân",
    description=(
        "Trả về thông tin tài khoản, profile đã giải mã và dữ liệu phân nhóm theo "
        "từng mục đích xử lý (P1–P5) kèm cơ sở pháp lý và thời hạn lưu trữ."
    ),
)
def get_my_data(
    request: Request,
    current_user: TokenPayload = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    user = (
        db.query(User)
        .filter(User.id == int(current_user.sub), User.status == "active")
        .first()
    )
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Không tìm thấy tài khoản.",
        )
    data = _build_me_data(user, db)
    record_access(
        db=db,
        actor_id=user.id,
        actor_role=user.role,
        subject_id=user.id,
        action="view",
        resource="me/data",
        result="success",
        ip=get_client_ip(request),
    )
    return data


@router.patch(
    "/data",
    response_model=MeDataOut,
    summary="Sửa dữ liệu cá nhân",
    description=(
        "Cập nhật profile và/hoặc tùy chọn đồng ý bản tin. "
        "Từ chối trường cấm (422). phone/date_of_birth/address được mã hóa trước khi lưu DB."
    ),
)
def update_my_data(
    body: ProfileUpdate,
    request: Request,
    current_user: TokenPayload = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    user = (
        db.query(User)
        .filter(User.id == int(current_user.sub), User.status == "active")
        .first()
    )
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Không tìm thấy tài khoản.",
        )

    now = datetime.now(timezone.utc).isoformat()

    if any(
        f is not None
        for f in (body.full_name, body.phone, body.date_of_birth, body.address)
    ):
        if not user.profile:
            profile = Profile(user_id=user.id, created_at=now)
            db.add(profile)
            db.flush()
            user.profile = profile

        p = user.profile
        if body.full_name is not None:
            p.full_name = body.full_name
        if body.phone is not None:
            p.phone = encrypt_field(body.phone)
        if body.date_of_birth is not None:
            p.date_of_birth = encrypt_field(body.date_of_birth)
        if body.address is not None:
            p.address = encrypt_field(body.address)
        p.updated_at = now

    if body.marketing_consent is not None:
        consent = (
            db.query(Consent)
            .filter(Consent.user_id == user.id, Consent.purpose == "marketing")
            .first()
        )
        granted_val = 1 if body.marketing_consent else 0
        if not consent:
            consent = Consent(
                user_id=user.id,
                purpose="marketing",
                granted=granted_val,
                granted_at=now if granted_val == 1 else None,
                withdrawn_at=now if granted_val == 0 else None,
            )
            db.add(consent)
        else:
            consent.granted = granted_val
            if granted_val == 1:
                consent.granted_at = now
                consent.withdrawn_at = None
            else:
                consent.withdrawn_at = now

    user.last_activity_at = now
    changed_fields = sorted(body.model_fields_set)
    # Chỉ ghi TÊN trường đã sửa, tuyệt đối không ghi giá trị dữ liệu cá nhân
    record_access(
        db=db,
        actor_id=user.id,
        actor_role=user.role,
        subject_id=user.id,
        action="edit",
        resource="me/data:" + ",".join(changed_fields),
        result="success",
        ip=get_client_ip(request),
        commit=False,
    )
    db.commit()
    db.refresh(user)
    return _build_me_data(user, db)


@router.get(
    "/export",
    response_model=UserDataExport,
    summary="Xuất toàn bộ dữ liệu cá nhân (GDPR Art.20)",
    description=(
        "Trả về toàn bộ dữ liệu cá nhân của user dưới dạng JSON hoặc CSV (?format=json|csv). "
        "Thực hiện quyền di chuyển dữ liệu theo GDPR Điều 20."
    ),
)
def export_my_data(
    request: Request,
    format: Literal["json", "csv"] = Query(default="json", description="Định dạng xuất: json hoặc csv"),
    current_user: TokenPayload = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    user = (
        db.query(User)
        .filter(User.id == int(current_user.sub), User.status == "active")
        .first()
    )
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Không tìm thấy tài khoản.",
        )

    enrollments_data = []
    enrollments = db.query(Enrollment).filter(Enrollment.user_id == user.id).all()
    for enr in enrollments:
        course = db.query(Course).filter(Course.id == enr.course_id).first()
        invoice = db.query(Invoice).filter(Invoice.enrollment_id == enr.id).first()
        enrollments_data.append(
            ExportEnrollment(
                course_title=course.title if course else "Không rõ",
                enrolled_at=enr.enrolled_at,
                amount_paid=invoice.amount if invoice else None,
            )
        )

    p = user.profile
    export_obj = UserDataExport(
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

    record_access(
        db=db,
        actor_id=user.id,
        actor_role=user.role,
        subject_id=user.id,
        action="export",
        resource=f"me/export:{format}",
        result="success",
        ip=get_client_ip(request),
    )

    if format == "json":
        return export_obj

    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["section", "record", "field", "value"])
    for field_name in ("email", "role", "created_at", "full_name", "phone", "date_of_birth", "address"):
        writer.writerow(["account", 0, field_name, getattr(export_obj, field_name)])
    for idx, enr in enumerate(export_obj.enrollments):
        writer.writerow(["enrollments", idx, "course_title", enr.course_title])
        writer.writerow(["enrollments", idx, "enrolled_at", enr.enrolled_at])
        writer.writerow(["enrollments", idx, "amount_paid", enr.amount_paid])

    return Response(
        content=buf.getvalue(),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="my-data.csv"'},
    )
