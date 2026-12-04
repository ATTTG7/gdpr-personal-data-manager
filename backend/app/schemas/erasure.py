"""
Pydantic Schemas cho ErasureRequest (yêu cầu xóa dữ liệu — GDPR Art.17).

Luồng:
  1. User tạo request: POST /me/erasure  → body: ErasureRequestCreate
  2. User xem list:    GET  /me/erasure  → trả về List[ErasureRequestOut]
  3. DPO duyệt/từ chối: PATCH /admin/erasure/{id} → body: ErasureDecision
"""

from __future__ import annotations

from typing import Literal, Optional
from pydantic import BaseModel, model_validator


class ErasureRequestCreate(BaseModel):
    """Body khi user tạo yêu cầu xóa. Chỉ cần lý do (tùy chọn)."""
    reason: Optional[str] = None


class ErasureRequestOut(BaseModel):
    """Thông tin yêu cầu xóa trả về cho client."""
    id:               int
    user_id:          int
    reason:           Optional[str] = None
    status:           str            # pending | approved | rejected | completed
    requested_at:     Optional[str] = None
    due_at:           Optional[str] = None
    decided_at:       Optional[str] = None
    notes:            Optional[str] = None
    retained_summary: Optional[str] = None

    model_config = {"from_attributes": True}


class ErasureDecision(BaseModel):
    """
    Body DPO gửi lên khi duyệt hoặc từ chối.
    decision = 'approve' → thực thi xóa ngay, status = completed
    decision = 'reject'  → status = rejected (bắt buộc có notes)
    """
    decision: Literal["approve", "reject"]
    notes:    Optional[str] = None

    @model_validator(mode="after")
    def require_notes_on_reject(self):
        if self.decision == "reject" and (not self.notes or not self.notes.strip()):
            raise ValueError("Khi từ chối yêu cầu xóa, bắt buộc phải ghi chú lý do (notes).")
        return self
