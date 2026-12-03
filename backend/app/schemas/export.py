"""
Pydantic Schemas cho Data Export (B5 — xuất dữ liệu theo GDPR Art.20).

GDPR Art.20 — Quyền chuyển dữ liệu (Data Portability):
  User có quyền yêu cầu nhận toàn bộ dữ liệu của mình dưới dạng có thể đọc được.
"""

from __future__ import annotations
from typing import Optional, List, Any
from pydantic import BaseModel


class ExportEnrollment(BaseModel):
    """Thông tin 1 khóa đăng ký trong file export."""
    course_title: str
    enrolled_at:  Optional[str] = None
    amount_paid:  Optional[float] = None


class UserDataExport(BaseModel):
    """
    Toàn bộ dữ liệu của 1 user — trả về cho endpoint GET /me/export.
    Tất cả trường nhạy cảm đã được GIẢI MÃ trước khi đưa vào đây.
    """
    # Thông tin tài khoản
    email:         str
    role:          str
    created_at:    Optional[str] = None

    # Thông tin cá nhân (đã giải mã)
    full_name:     Optional[str] = None
    phone:         Optional[str] = None
    date_of_birth: Optional[str] = None
    address:       Optional[str] = None

    # Lịch sử đăng ký khóa học
    enrollments:   List[ExportEnrollment] = []

    # Metadata về export
    exported_at:   str   # thời điểm xuất (ISO 8601)
    note:          str = "Xuất dữ liệu theo GDPR Art.20 — Quyền chuyển dữ liệu."
