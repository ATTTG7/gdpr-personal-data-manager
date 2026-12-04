"""
Nhật ký truy cập (M8 / A6) — GDPR Điều 5(2) Trách nhiệm giải trình & Điều 32.

Ghi nhận ai (actor_id, actor_role), tác động lên dữ liệu của ai (subject_id),
hành động gì (action), tài nguyên nào (resource), kết quả (result), IP và thời điểm.
Tuyệt đối KHÔNG ghi giá trị dữ liệu cá nhân nhạy cảm vào log.
"""

from datetime import datetime, timezone
from typing import Optional

from fastapi import Request
from sqlalchemy.orm import Session

from app.models.erasure import AccessLog


def get_client_ip(request: Optional[Request]) -> Optional[str]:
    """Lấy IP client an toàn từ FastAPI Request."""
    if request is None or request.client is None:
        return None
    return request.client.host


def record_access(
    db: Session,
    actor_id: Optional[int],
    actor_role: Optional[str],
    subject_id: Optional[int],
    action: str,
    resource: str,
    result: str = "success",
    ip: Optional[str] = None,
    commit: bool = True,
) -> AccessLog:
    """
    Ghi một bản ghi vào bảng access_logs.
    Không lưu giá trị dữ liệu cá nhân (chỉ lưu tên hành động và tên tài nguyên).
    """
    entry = AccessLog(
        actor_id=actor_id,
        actor_role=actor_role,
        subject_id=subject_id,
        action=action,
        resource=resource,
        result=result,
        ip=ip,
        created_at=datetime.now(timezone.utc).isoformat(),
    )
    db.add(entry)
    if commit:
        db.commit()
        db.refresh(entry)
    else:
        db.flush()
    return entry
