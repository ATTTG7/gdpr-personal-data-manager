"""
Pydantic Schemas cho User và Profile.

Quy tắc đặt tên:
  - *Out    → trả về cho client (response)
  - *Update → nhận từ client khi sửa (request body)
  - *Create → nhận từ client khi tạo mới

Lưu ý bảo mật:
  - UserOut KHÔNG bao giờ trả về password_hash
  - ProfileOut trả về phone/dob/address đã GIẢI MÃ
"""

from __future__ import annotations

from datetime import date
from typing import Any, Dict, Optional
from pydantic import BaseModel, ConfigDict, EmailStr, field_validator, model_validator


class UserOut(BaseModel):
    """Thông tin user trả về cho client (không bao gồm password_hash)."""
    id:         int
    email:      EmailStr
    role:       str
    status:     str
    created_at: Optional[str] = None

    model_config = {"from_attributes": True}


class ProfileOut(BaseModel):
    """Thông tin profile trả về cho client (các trường nhạy cảm đã giải mã)."""
    id:            int
    user_id:       int
    full_name:     Optional[str] = None
    phone:         Optional[str] = None
    date_of_birth: Optional[str] = None
    address:       Optional[str] = None
    updated_at:    Optional[str] = None

    model_config = {"from_attributes": True}


class ProfileUpdate(BaseModel):
    """
    Dữ liệu client gửi lên khi muốn sửa profile.
    extra="forbid" → gửi trường cấm (email, id, role...) sẽ trả về 422.
    """
    model_config = ConfigDict(extra="forbid")

    full_name:         Optional[str] = None
    phone:             Optional[str] = None
    date_of_birth:     Optional[str] = None
    address:           Optional[str] = None
    marketing_consent: Optional[bool] = None

    @field_validator("full_name")
    @classmethod
    def full_name_length(cls, v: Optional[str]) -> Optional[str]:
        if v is not None and not (1 <= len(v.strip()) <= 100):
            raise ValueError("Họ tên phải từ 1 đến 100 ký tự.")
        return v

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

    @field_validator("date_of_birth")
    @classmethod
    def dob_valid(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return v
        try:
            parsed = date.fromisoformat(v)
        except ValueError as exc:
            raise ValueError("Ngày sinh phải đúng định dạng YYYY-MM-DD.") from exc
        if parsed >= date.today():
            raise ValueError("Ngày sinh phải nằm trong quá khứ.")
        return v

    @field_validator("address")
    @classmethod
    def address_length(cls, v: Optional[str]) -> Optional[str]:
        if v is not None and len(v) > 200:
            raise ValueError("Địa chỉ tối đa 200 ký tự.")
        return v

    @model_validator(mode="after")
    def require_at_least_one_field(self):
        if not self.model_fields_set:
            raise ValueError("Phải gửi ít nhất một trường cần cập nhật.")
        return self


class PurposeSectionOut(BaseModel):
    """Nhóm dữ liệu theo mục đích xử lý kèm cơ sở pháp lý và thời hạn lưu (RoPA)."""
    purpose:      str
    purpose_name: str
    legal_basis:  str
    retention:    str
    data:         Any


class MeDataOut(BaseModel):
    """
    Trả về thông tin user + profile và dữ liệu phân nhóm theo mục đích (P1–P5)
    cho endpoint GET /me/data.
    """
    user:     UserOut
    profile:  Optional[ProfileOut] = None
    purposes: Dict[str, PurposeSectionOut] = {}
