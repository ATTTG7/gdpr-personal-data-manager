"""
Pydantic Schemas cho User và Profile.

Quy tắc đặt tên:
  - *Out    → trả về cho client (response)
  - *Update → nhận từ client khi sửa (request body)
  - *Create → nhận từ client khi tạo mới

Lưu ý bảo mật:
  - UserOut KHÔNG bao giờ trả về password_hash
  - ProfileOut trả về phone/dob/address đã GIẢI MÃ
    (việc giải mã thực hiện ở tầng router, không phải ở đây)
"""

from __future__ import annotations
from typing import Optional
from pydantic import BaseModel, EmailStr, field_validator


# ------------------------------------------------------------------
# USER schemas
# ------------------------------------------------------------------

class UserOut(BaseModel):
    """
    Thông tin user trả về cho client.
    Không bao gồm password_hash — không bao giờ lộ ra ngoài.
    """
    id:         int
    email:      EmailStr
    role:       str
    status:     str
    created_at: Optional[str] = None

    # model_config cho phép đọc dữ liệu từ ORM object (SQLAlchemy)
    model_config = {"from_attributes": True}


# ------------------------------------------------------------------
# PROFILE schemas
# ------------------------------------------------------------------

class ProfileOut(BaseModel):
    """
    Thông tin profile trả về cho client.
    Các trường phone/date_of_birth/address đã được GIẢI MÃ trước khi
    đưa vào schema này (xử lý ở router).
    """
    id:            int
    user_id:       int
    full_name:     Optional[str] = None
    phone:         Optional[str] = None   # đã giải mã
    date_of_birth: Optional[str] = None   # đã giải mã
    address:       Optional[str] = None   # đã giải mã
    avatar_url:    Optional[str] = None
    updated_at:    Optional[str] = None

    model_config = {"from_attributes": True}


class ProfileUpdate(BaseModel):
    """
    Dữ liệu client gửi lên khi muốn sửa profile.
    Tất cả trường đều Optional — client chỉ gửi trường muốn sửa.
    Router sẽ MÃ HÓA phone/date_of_birth/address trước khi lưu DB.
    """
    full_name:     Optional[str] = None
    phone:         Optional[str] = None
    date_of_birth: Optional[str] = None
    address:       Optional[str] = None
    avatar_url:    Optional[str] = None

    @field_validator("phone")
    @classmethod
    def phone_format(cls, v: Optional[str]) -> Optional[str]:
        """Kiểm tra số điện thoại chỉ chứa chữ số và +, độ dài 9-15 ký tự."""
        if v is None:
            return v
        digits = v.replace("+", "").replace(" ", "")
        if not digits.isdigit() or not (9 <= len(digits) <= 15):
            raise ValueError("Số điện thoại không hợp lệ (9–15 chữ số).")
        return v


class MeDataOut(BaseModel):
    """
    Gộp thông tin user + profile trả về cho endpoint GET /me/data.
    Đây là endpoint chính của B4.
    """
    user:    UserOut
    profile: Optional[ProfileOut] = None
