"""
Router: /api/v1/admin/access-logs — Xem nhật ký truy cập (DPO).

Chỉ vai trò `dpo` mới được phép truy cập (Phụ lục A).
"""

from typing import List, Optional

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.models.erasure import AccessLog
from app.security.auth import Role, TokenPayload, require_roles

router = APIRouter(prefix="/admin/access-logs", tags=["Audit — Nhật ký truy cập (DPO)"])


class AccessLogOut(BaseModel):
    id:         int
    actor_id:   Optional[int] = None
    actor_role: Optional[str] = None
    subject_id: Optional[int] = None
    action:     str
    resource:   str
    result:     str
    ip:         Optional[str] = None
    created_at: Optional[str] = None

    model_config = {"from_attributes": True}


@router.get(
    "",
    response_model=List[AccessLogOut],
    summary="[DPO] Xem nhật ký truy cập dữ liệu cá nhân",
    description="Chỉ DPO được xem. Hỗ trợ lọc theo actor_id, subject_id, action, result.",
)
def list_access_logs(
    actor_id: Optional[int] = Query(default=None, description="Lọc theo ID người thực hiện"),
    subject_id: Optional[int] = Query(default=None, description="Lọc theo ID chủ thể dữ liệu"),
    action: Optional[str] = Query(default=None, description="Lọc theo hành động (view, edit, export, login, ...)"),
    result: Optional[str] = Query(default=None, description="Lọc theo kết quả (success, denied, error)"),
    limit: int = Query(default=100, ge=1, le=500, description="Số bản ghi tối đa"),
    current_user: TokenPayload = Depends(require_roles(Role.DPO)),
    db: Session = Depends(get_db),
):
    query = db.query(AccessLog)
    if actor_id is not None:
        query = query.filter(AccessLog.actor_id == actor_id)
    if subject_id is not None:
        query = query.filter(AccessLog.subject_id == subject_id)
    if action:
        query = query.filter(AccessLog.action == action)
    if result:
        query = query.filter(AccessLog.result == result)

    return query.order_by(AccessLog.id.desc()).limit(limit).all()
